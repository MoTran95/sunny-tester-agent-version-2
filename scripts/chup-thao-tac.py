#!/usr/bin/env python3
"""Chạy các bước thao tác trên trang bằng Playwright và tự lưu bằng chứng (ảnh + chữ hiện trên màn hình).

Mục đích: câu thông báo, nhãn, chữ trên màn hình ghi vào SRS phải là chữ THẬT SỰ HIỆN cho người dùng thấy,
không phải chữ đọc từ mã trang hay thuộc tính ẩn của ô nhập (ví dụ validationMessage khi form có novalidate).
Script này là cách duy nhất tạo ảnh bằng chứng: mỗi ảnh có một tệp `<ảnh>.chup.json` đi kèm, ghi
  - chu_hien: toàn bộ chữ đang hiện trên trang (page.inner_text("body"), không gồm chữ bị ẩn),
  - bong_bong: câu bong bóng báo lỗi của trình duyệt nếu nó thật sự bật lên (form KHÔNG có novalidate),
  - phan_hoi: máy chủ trả gì kể từ lần chụp trước ("POST /api/auth/login 401"), cookie_dat: tên cookie máy chủ đặt
    (không ghi giá trị) — để kiểm sơ đồ khám phá;
  - yeu_cau_gui: các lệnh gửi đi (POST/PUT/PATCH/DELETE) kể từ bước trước,
  - sha256 của ảnh, để `kiem-bang-chung-srs.py` biết ảnh không bị thay.
Không ghi giá trị ô mật khẩu: chữ hiện không gồm giá trị trong ô nhập; giá trị lấy từ .env thì không in ra.

Tệp bước (JSON):
{
  "dia_chi": "https://staging.vi-du.test/",
  "ten": "khach-trong-ca-hai",
  "buoc": [
    {"lam": "mo", "duong_dan": "/"},
    {"lam": "dien", "o": "Email address", "gia_tri": ""},
    {"lam": "dien", "o": "Email address", "tai_khoan": "KH01", "phan": "ten"},
    {"lam": "dien", "o": "Password", "tai_khoan": "KH01", "phan": "mat_khau"},
    {"lam": "bam", "nut": "Sign in"},
    {"lam": "cho_chu", "chu": "Enter your email address."},
    {"lam": "chup", "ten": "sau-khi-bam"}
  ]
}
  - "o": nhãn của ô (get_by_label) hoặc "css=<bộ chọn>".
  - Giá trị ô: "gia_tri" (chữ gõ thẳng), hoặc "tai_khoan" + "phan" ("ten" / "mat_khau") lấy từ .env của dự án
    (khóa <DỰ_ÁN>_<MÃ>_USER / _PASSWORD như scripts/nhap-tai-khoan.py ghi), hoặc "gia_tri_env" (tên biến). Không in ra.
    Biến thể của mật khẩu (thừa dấu cách, viết hoa…): "gia_tri": "${<DỰ_ÁN>_<MÃ>_PASSWORD}   ", không gõ mật khẩu thật vào tệp bước.
    Lỡ gõ thẳng mật khẩu thì máy vẫn thay bằng "${KHÓA}" trong nhật ký bước và bước gốc ghi kèm ảnh.
  - "nut": tên nút (get_by_role button) hoặc "css=<bộ chọn>" hoặc "link=<tên liên kết>".
  - "bam" tự chụp sau khi bấm (chờ trang yên). "chup" chụp thêm khi cần. Thông báo hiện rồi tắt nhanh (toast):
    thêm "doi_chu": "<chữ>" vào bước bam/chup để chụp đúng lúc chữ đó hiện, hoặc "chup_ngay": true để không chờ.
    Chữ hiện ra rồi biến mất giữa hai lần chụp vẫn được ghi vào "chu_thoang_qua".
  - .chup.json có thêm "vi_tri": vị trí (px của ảnh) các nút, ô, chữ nhìn thấy; khung khoanh nút trong báo cáo khám phá
    lấy toạ độ từ đây, không đo tay. Chữ cho trình đọc màn hình (ẩn với mắt), chữ trong suốt, ngoài trang không tính là chữ hiện.
  - Các bước khác: "go" (gõ từng phím, như "dien"), "phim" (nhấn phím, "phim": "Enter"), "chon" (ô chọn),
    "tick"/"bo_tick" (ô đánh dấu), "cho" (chờ số giây, "giay": 2), "cho_chu" (chờ chữ hiện).

Lệnh (ảnh vào evidence/<dự-án>/features/<tính-năng>/screenshots/, dự án mặc định là .du-an-hien-tai):
    python -X utf8 scripts/chup-thao-tac.py <tệp-bước.json> --tinh-nang <tính-năng> [--du-an <slug>] [--hien]
Tệp bước là tệp tạm: để ngoài repo, không commit.
"""
import argparse
import hashlib
import json
import os
import re
from urllib.parse import urlparse
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import _venv  # noqa: E402  (toolkit: tự chạy lại bằng .venv nếu chưa có Playwright)
    _venv.ensure_playwright()
except ImportError:
    pass
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# Câu bong bóng của trình duyệt chỉ hiện khi bấm nút gửi của form KHÔNG có novalidate và form đang sai.
JS_BONG_BONG = """(el) => {
  const nut = el.closest('button, input[type=submit], input[type=image]');
  if (!nut) return null;
  const f = nut.form;
  if (!f || f.noValidate || nut.formNoValidate) return null;
  if ((nut.type || '').toLowerCase() !== 'submit' && (nut.type || '').toLowerCase() !== 'image') return null;
  if (f.checkValidity()) return null;
  const o = [...f.elements].find(e => e.willValidate && !e.checkValidity());
  return o ? {o: o.name || o.id || o.type, cau: o.validationMessage} : null;
}"""


# Phần tử có trong trang nhưng mắt không thấy: chữ cho trình đọc màn hình (clip, clip-path, 1x1 overflow ẩn),
# trong suốt, nằm ngoài trang. innerText vẫn tính các chữ này, nên phải bỏ ra trước khi đọc chữ.
# Phân biệt hai loại (lỗi 2026-12-23: trang Angular ghi 0 chữ vì thẻ bọc 0x0 bị coi là "ngoài trang"):
#   - thứ khung cha áp lên mọi thứ bên trong (display none, trong suốt, cắt khung): xét cả các khung cha;
#   - thứ chỉ nói về chính phần tử đó (visibility, vị trí ngoài trang): KHÔNG suy từ khung cha, vì con có thể vẫn hiện.
# Khung không có hộp riêng (display: contents, thẻ inline) không cắt được gì, nên bỏ qua cỡ và overflow của nó.
# Đi lên qua slot và shadow root để dùng được với Web Component.
JS_LA_AN = """(el) => {
  const cha = (e) => e.assignedSlot || e.parentElement || (e.getRootNode() instanceof ShadowRoot ? e.getRootNode().host : null);
  if (getComputedStyle(el).visibility !== 'visible') return true;
  for (let e = el; e && e.nodeType === 1; e = cha(e)) {
    const s = getComputedStyle(e);
    if (s.display === 'none') return true;
    if (s.display === 'contents') continue;
    if (parseFloat(s.opacity) === 0) return true;
    if (/rect\\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\\)/.test(s.clip)) return true;
    if (/inset\\(50%/.test(s.clipPath)) return true;
    const r = e.getBoundingClientRect();
    if ((r.width <= 1 || r.height <= 1) && s.overflow !== 'visible' && s.display !== 'inline') return true;
  }
  const r = el.getBoundingClientRect();
  if (!(r.width > 0 || r.height > 0)) return false;
  if (r.right + scrollX <= 0 || r.bottom + scrollY <= 0) return true;
  if (r.left + scrollX < Math.max(innerWidth, document.documentElement.scrollWidth)) return false;
  for (let e = cha(el); e; e = cha(e)) if (/auto|scroll/.test(getComputedStyle(e).overflowX)) return false;   // bảng cuộn ngang: vẫn tính
  return true;   // ngoài mép phải (menu trượt đang đóng)
}"""

# Mọi đoạn chữ của trang, kể cả trong shadow root mở, kèm "mắt có thấy không": đoạn chữ phải có khung thật nằm trong trang.
# Dùng chung cho JS_CHU_HIEN và JS_NGHI_SOT.
JS_DOAN_CHU = """(an) => {
  const goc = [document.body], doan = [];
  for (let i = 0; i < goc.length; i++) {
    for (const e of goc[i].querySelectorAll('*')) if (e.shadowRoot) goc.push(e.shadowRoot);
    const w = document.createTreeWalker(goc[i], NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      const cha = t.parentElement || t.getRootNode().host;
      if (!t.nodeValue.trim() || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(cha.tagName)) continue;
      const kh = document.createRange(); kh.selectNodeContents(t);
      const khung = [...kh.getClientRects()].filter(r => r.width > 0 && r.height > 0 && r.right + scrollX > 0 && r.bottom + scrollY > 0);
      doan.push({t, cha, khung, hien: khung.length > 0 && !an(cha)});
    }
  }
  return {goc, doan};
}"""

JS_CHU_HIEN = """([laAn, doanChu]) => {
  const an = eval(laAn), {goc, doan} = eval(doanChu)(an);
  const tra = [], chuaChuHien = new Set();   // mọi nút có chữ đang hiện bên trong (tra nhanh cho trang nhiều chữ)
  for (const d of doan) if (d.hien) for (let n = d.t; n && !chuaChuHien.has(n); n = n.parentNode) chuaChuHien.add(n);
  for (const d of doan) {
    if (d.hien || getComputedStyle(d.cha).visibility !== 'visible') continue;   // innerText tự bỏ chữ visibility: hidden
    if (d.cha.shadowRoot || chuaChuHien.has(d.cha)) {   // cùng khung với chữ đang hiện: chỉ bỏ đúng đoạn chữ này
      const v = d.t.nodeValue; d.t.nodeValue = ''; tra.push(() => { d.t.nodeValue = v; });
    } else {
      const v = d.cha.getAttribute('style');
      d.cha.style.setProperty('display', 'none', 'important');
      tra.push(() => { d.cha.setAttribute('style', v || ''); if (v === null) d.cha.removeAttribute('style'); });
    }
  }
  const phan = [document.body.innerText];
  for (const g of goc.slice(1)) for (const n of g.childNodes) {   // innerText của trang không gồm chữ trong shadow root
    if (chuaChuHien.has(n)) phan.push(n.nodeType === 3 ? n.nodeValue.trim() : n.innerText);
  }
  tra.reverse().forEach(f => f());
  return phan.filter(x => x && x.trim()).join('\\n');
}"""

# Máy tự soi lại chính nó: chữ bị bỏ nhưng bấm vào đúng chỗ đó lại trúng nó (nghĩa là mắt có thể thấy), và khung nhúng
# (iframe) mà máy không đọc chữ bên trong. Có thì cảnh báo ngay lúc chụp, không để tới lúc viết SRS mới lộ.
JS_NGHI_SOT = """([laAn, doanChu]) => {
  const an = eval(laAn), {doan} = eval(doanChu)(an);
  const trongSuot = (e) => { for (; e; e = e.parentElement || (e.getRootNode().host || null)) if (parseFloat(getComputedStyle(e).opacity) === 0) return true; return false; };
  const sot = [];
  for (const d of doan) {
    if (d.hien || !d.khung.length || sot.length >= 5) continue;
    const r = d.khung[0], goc = d.t.getRootNode();
    const trung = goc.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (trung && (trung === d.cha || d.cha.contains(trung)) && !trongSuot(d.cha)) sot.push(d.t.nodeValue.trim().replace(/\\s+/g, ' ').slice(0, 60));
  }
  const khungNhung = [...document.querySelectorAll('iframe')].filter(f => { const r = f.getBoundingClientRect(); return r.width > 100 && r.height > 50 && !an(f); })
    .map(f => { try { return new URL(f.src, location.href).host + new URL(f.src, location.href).pathname; } catch (e) { return 'không rõ địa chỉ'; } });
  return {sot, khung_nhung: khungNhung};
}"""

# Vị trí (px của ảnh chụp cả trang) các phần tử nhìn thấy: nút, ô, liên kết, nhãn, vùng thông báo, chữ ngắn.
# Báo cáo khám phá lấy khung khoanh nút từ đây, kiem-bang-chung-srs.py đối chiếu khung với vị trí này.
JS_VI_TRI = """(laAn) => {
  const an = eval(laAn), kq = [], goc = [document.body];
  for (let i = 0; i < goc.length; i++) for (const e of goc[i].querySelectorAll('*')) if (e.shadowRoot) goc.push(e.shadowRoot);
  const chon = 'button,a,input,select,textarea,label,[role],h1,h2,h3,h4,p,li,span,div,td,th,small,strong,b';
  for (const e of goc.flatMap(g => [...g.querySelectorAll(chon)])) {
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || an(e)) continue;
    const rieng = [...e.childNodes].some(n => {
      if (n.nodeType !== 3 || !n.textContent.trim()) return false;
      const kh = document.createRange(); kh.selectNodeContents(n);
      return [...kh.getClientRects()].some(k => k.right + scrollX > 0 && k.bottom + scrollY > 0);   // text-indent đẩy chữ ra ngoài: không tính
    });
    const tuongTac = /^(BUTTON|A|INPUT|SELECT|TEXTAREA|LABEL)$/.test(e.tagName) || e.getAttribute('role');
    if (!rieng && !tuongTac) continue;
    const oNhap = /^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName);
    const nutNhap = e.tagName === 'INPUT' && /^(submit|button|reset)$/.test(e.type);
    // ô nhập: tên lấy từ nhãn, KHÔNG lấy giá trị (tránh ghi mật khẩu); nút dạng input thì giá trị là chữ trên nút
    const ten = ((oNhap && !nutNhap) ? ((e.labels && e.labels[0] ? e.labels[0].innerText : '') || e.getAttribute('aria-label') || e.placeholder || e.name || '')
                 : (e.getAttribute('aria-label') || e.innerText || (nutNhap ? e.value : '') || '')).trim().replace(/\\s+/g, ' ').slice(0, 80);
    const muc = {the: e.tagName.toLowerCase(), vai_tro: e.getAttribute('role') || '', ten,
             x: Math.round(r.left + scrollX), y: Math.round(r.top + scrollY), w: Math.round(r.width), h: Math.round(r.height)};
    if (oNhap || e.tagName === 'BUTTON') {   // trạng thái nhìn thấy được, không phải chữ
      const cs = getComputedStyle(e);
      muc.trang_thai = {vo_hieu: !!e.disabled, bao_loi: e.getAttribute('aria-invalid') === 'true', dang_chon: document.activeElement === e,
                        vien: cs.borderTopColor, chu: cs.color, nen: cs.backgroundColor};
      if (oNhap && !nutNhap && !/^(checkbox|radio)$/.test(e.type)) muc.trang_thai.rong = !e.value;
      if (e.type === 'checkbox' || e.type === 'radio') muc.trang_thai.danh_dau = !!e.checked;
    }
    kq.push(muc);
    if (kq.length >= 600) break;
  }
  return kq;
}"""

# Ghi chữ hiện ra rồi biến mất (toast, "Signing in…") giữa hai lần chụp.
JS_THEO_DOI = """(laAn) => {
  if (window.__chupThoangQua) return;
  window.__chupThoangQua = [];
  const an = eval(laAn);
  const ghi = (n) => {
    const e = n.nodeType === 1 ? n : n.parentElement;
    if (!e) return;
    requestAnimationFrame(() => {
      if (!e.isConnected || an(e)) return;
      const phan = [], w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode()) {
        const s = t.textContent.trim();
        if (s && t.parentElement && !an(t.parentElement)) phan.push(s);
      }
      const t = phan.join(' ').replace(/\\s+/g, ' ').trim();
      if (t && t.length < 300 && !window.__chupThoangQua.includes(t)) window.__chupThoangQua.push(t);
    });
  };
  new MutationObserver(ms => ms.forEach(m => { m.addedNodes.forEach(ghi); if (m.type === 'characterData') ghi(m.target); }))
    .observe(document, {childList: true, subtree: true, characterData: true});
}"""

JS_TEN = """(e) => (e.labels && e.labels[0] ? e.labels[0].innerText : '') || e.getAttribute('aria-label') || e.innerText || (e.tagName === 'INPUT' && /^(submit|button|reset)$/.test(e.type) ? e.value : '') || e.placeholder || e.name || e.id || ''"""   # không đọc giá trị ô nhập (có thể là mật khẩu)


def doc_env(ten):
    if ten in os.environ:
        return os.environ[ten]
    env = ROOT / ".env"
    if env.exists():
        for dong in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", dong)
            if m and m.group(1) == ten:
                return m.group(2).strip().strip('"').strip("'")
    sys.exit(f"LỖI: không thấy biến {ten} trong môi trường hay .env")


def gia_tri_o(b, du_an):
    if "tai_khoan" in b:
        tien_to = du_an.upper().replace("-", "_") + "_" + b["tai_khoan"].upper()
        if b.get("phan", "mat_khau") == "mat_khau":
            return doc_env(tien_to + "_PASSWORD")
        try:
            return doc_env(tien_to + "_USER")
        except SystemExit:
            return b["tai_khoan"]
    if "gia_tri_env" in b:
        return doc_env(b["gia_tri_env"])
    # "${KHOA}" trong chữ gõ thẳng = giá trị của biến KHOA trong .env (ví dụ "${DU_AN_KH01_PASSWORD}   " để thử mật khẩu thừa dấu cách)
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", lambda m: doc_env(m.group(1)), b.get("gia_tri", ""))


def tim_o(page, o):
    return page.locator(o[4:]).first if o.startswith("css=") else page.get_by_label(o, exact=True).first


def tim_nut(page, nut):
    if nut.startswith("css="):
        return page.locator(nut[4:]).first
    if nut.startswith("link="):
        return page.get_by_role("link", name=nut[5:], exact=True).first
    return page.get_by_role("button", name=nut, exact=True).first


def vung_che(du_an):
    """Bộ chọn vùng phải che (mật khẩu mẫu trang tự hiện…): "screenshot_hide" trong testing/<dự-án>/auto-config.json."""
    f = ROOT / "testing" / du_an / "auto-config.json"
    try:
        return list(json.loads(f.read_text(encoding="utf-8")).get("screenshot_hide", []))
    except Exception:
        return []


def mat_khau_env_khoa():
    """[(khóa, giá trị)] mọi *_PASSWORD trong .env, dài nhất trước. Không in."""
    env = ROOT / ".env"
    if not env.exists():
        return []
    out = []
    for dong in env.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*PASSWORD)\s*=\s*(.*)\s*$", dong)
        if m and len(m.group(2).strip().strip('"').strip("'")) >= 4:
            out.append((m.group(1), m.group(2).strip().strip('"').strip("'")))
    return sorted(out, key=lambda kv: -len(kv[1]))


def mat_khau_env():
    """Mọi giá trị *_PASSWORD trong .env (để xoá khỏi chữ ghi kèm ảnh nếu trang tự hiện ra). Không in."""
    return [v for _, v in mat_khau_env_khoa()]


def an_mat_khau(chu, khoa_gia_tri):
    """Thay mọi mật khẩu của .env trong chữ gõ thẳng bằng "${KHÓA}": nhật ký bước và bước gốc (để chạy lại) không chứa mật khẩu,
    chạy lại vẫn gõ đúng (gia_tri_o đổi "${KHÓA}" về giá trị). Lỗi 17/12/2026: ca "mật khẩu thừa dấu cách" ghi lộ mật khẩu."""
    for k, v in khoa_gia_tri:
        chu = chu.replace(v, "${" + k + "}")
    return chu


def bo_chu_bi_che(chu, chu_che, bi_mat):
    """Bỏ khỏi chữ ghi kèm ảnh: các dòng thuộc vùng che, mọi giá trị mật khẩu của .env."""
    che = {" ".join(x.split()) for t in chu_che for x in t.splitlines() if x.strip()}
    dong = [x for x in chu.splitlines() if " ".join(x.split()) not in che]
    kq = "\n".join(dong)
    for v in bi_mat:
        kq = kq.replace(v, "•••")
    return kq


def so_tiep(thu_muc):
    so = [int(m.group(1)) for p in thu_muc.iterdir() if (m := re.match(r"(\d+)-", p.name))]
    return max(so, default=0) + 1


def slug(s):
    s = re.sub(r"[^\w-]+", "-", s.lower(), flags=re.UNICODE).strip("-")
    return s or "anh"


def capture_warnings(text, suspect):
    """Câu cảnh báo khi chữ ghi kèm ảnh có vẻ thiếu so với ảnh. Rỗng = không thấy gì bất thường."""
    out = []
    if not text.strip():
        out.append("máy không ghi được chữ nào trên trang này. Mở ảnh xem: ảnh có chữ thì công cụ chụp đang đọc sót")
    if suspect.get("sot"):
        out.append("có chữ trông như đang hiện nhưng máy không ghi: " + "; ".join(f"“{x}”" for x in suspect["sot"]))
    if suspect.get("khung_nhung"):
        out.append("trang có khung nhúng (iframe), chữ bên trong chưa được ghi: " + ", ".join(suspect["khung_nhung"]))
    return out


def dong_chu(chu):
    return [" ".join(x.split()) for x in chu.splitlines() if x.strip()]


def main():
    ap = argparse.ArgumentParser(description="Chạy thao tác và lưu ảnh + chữ hiện trên màn hình")
    ap.add_argument("tep_buoc")
    ap.add_argument("--tinh-nang", help="slug tính năng, ví dụ dang-nhap")
    ap.add_argument("--du-an", help="slug dự án (mặc định đọc .du-an-hien-tai)")
    ap.add_argument("--thu-muc", help="thư mục lưu ảnh, thay cho --tinh-nang")
    ap.add_argument("--hien", action="store_true", help="mở cửa sổ trình duyệt để xem")
    ap.add_argument("--rong", type=int, default=1280)
    ap.add_argument("--cao", type=int, default=900)
    a = ap.parse_args()

    kb = json.loads(Path(a.tep_buoc).read_text(encoding="utf-8"))
    du_an = a.du_an or ((ROOT / ".du-an-hien-tai").read_text(encoding="utf-8").strip()
                        if (ROOT / ".du-an-hien-tai").exists() else "")
    if a.thu_muc:
        thu_muc = Path(a.thu_muc)
    elif a.tinh_nang and du_an:
        thu_muc = ROOT / "evidence" / du_an / "features" / a.tinh_nang / "screenshots"
    else:
        sys.exit("LỖI: cần --tinh-nang (và dự án trong .du-an-hien-tai hoặc --du-an), hoặc --thu-muc")
    thu_muc.mkdir(parents=True, exist_ok=True)
    goc = kb["dia_chi"].rstrip("/")
    ten_lan = slug(kb.get("ten", "thao-tac"))
    da_chup = []
    hide = vung_che(du_an)      # che trong ảnh VÀ bỏ khỏi chữ ghi kèm (mật khẩu mẫu trang tự hiện)
    bi_mat = mat_khau_env()
    khoa_bi_mat = mat_khau_env_khoa()

    with sync_playwright() as p:
        try:
            tr = p.chromium.launch(channel="chrome", headless=not a.hien)
        except Exception:
            tr = p.chromium.launch(headless=not a.hien)
        page = tr.new_page(viewport={"width": a.rong, "height": a.cao})
        page.add_init_script(f"({JS_THEO_DOI})({json.dumps(JS_LA_AN)})")
        gui = []
        page.on("request", lambda r: gui.append(f"{r.method} {r.url}") if r.method not in ("GET", "HEAD", "OPTIONS") else None)
        phan_hoi, cookie_dat = [], []

        def ghi_phan_hoi(r):   # máy chủ trả gì: "PHƯƠNG_THỨC /đường-dẫn MÃ" (bỏ phần ?... vì có thể chứa mã bí mật), tên cookie được đặt
            try:
                if r.request.resource_type in ("xhr", "fetch", "document"):
                    phan_hoi.append(f"{r.request.method} {urlparse(r.url).path} {r.status}")
                    sc = r.headers.get("set-cookie", "")
                    cookie_dat.extend(x for x in re.findall(r"(?:^|\n)\s*([^=;\s]+)=", sc) if x not in cookie_dat)
            except Exception:
                pass
        page.on("response", ghi_phan_hoi)
        bong_bong = []
        nhat_ky = []
        moc_chu = [""]     # chữ đang hiện ở mốc trước (lần chụp trước, hoặc ngay sau lần mở trang gần nhất)
        so_buoc = [0]

        def ten_de_doc(loc, goc_ten):
            try:
                t = re.sub(r"\s+", " ", loc.evaluate(JS_TEN)).strip()[:80]
            except Exception:
                t = ""
            return t if t and t != goc_ten else ""

        def chup(ten, doi_chu=None, ngay=False):
            if doi_chu:   # chụp đúng lúc chữ này hiện (toast, thông báo ngắn)
                page.get_by_text(doi_chu, exact=False).first.wait_for(timeout=10000)
            elif not ngay:
                try:
                    page.wait_for_load_state("networkidle", timeout=5000)
                except Exception:
                    pass
                page.wait_for_timeout(400)
            nn = so_tiep(thu_muc)
            anh = thu_muc / f"{nn:02d}-{ten_lan}-{slug(ten)}.jpg"
            che = [page.locator(x) for x in hide]
            page.screenshot(path=str(anh), type="jpeg", quality=80, full_page=True, mask=che, mask_color="#3a3a3a")
            chu_che = [t for loc in che for t in loc.all_inner_texts()]
            chu = bo_chu_bi_che(page.evaluate(JS_CHU_HIEN, [JS_LA_AN, JS_DOAN_CHU]), chu_che, bi_mat)
            che_dong = {" ".join(x.split()) for t in chu_che for x in t.splitlines() if x.strip()}
            vi_tri = [v for v in page.evaluate(JS_VI_TRI, JS_LA_AN)
                      if " ".join(str(v.get("ten", "")).split()) not in che_dong and not any(m in str(v.get("ten", "")) for m in bi_mat)]
            nghi = page.evaluate(JS_NGHI_SOT, [JS_LA_AN, JS_DOAN_CHU])
            nghi["sot"] = [x for x in nghi["sot"] if x not in che_dong and not any(m in x for m in bi_mat)]
            thoang_qua = [bo_chu_bi_che(t, chu_che, bi_mat) for t in
                          page.evaluate("() => { const t = window.__chupThoangQua || []; window.__chupThoangQua = []; return t; }")]
            thoang_qua = [t for t in thoang_qua if t.strip() and not any(c in " ".join(t.split()) for c in che_dong)]
            du_lieu = {
                "cong_cu": "chup-thao-tac.py",
                "anh": anh.name,
                "sha256_anh": hashlib.sha256(anh.read_bytes()).hexdigest(),
                "thoi_gian": datetime.now().astimezone().isoformat(timespec="seconds"),
                "dia_chi_trang": page.url,
                "tieu_de_trang": page.title(),
                "cac_buoc_truoc_do": list(nhat_ky),
                "buoc_goc": {"dia_chi": kb["dia_chi"], "ten": kb.get("ten", "thao-tac"), "rong": a.rong, "cao": a.cao,
                             "buoc": [dict(x, gia_tri=an_mat_khau(x["gia_tri"], khoa_bi_mat)) if isinstance(x.get("gia_tri"), str) else x
                                      for x in kb["buoc"][:so_buoc[0]]]},   # để scripts/su-that-srs.py chạy lại đúng các bước này
                "chu_moi": [x for x in dong_chu(chu) if x not in set(dong_chu(moc_chu[0]))],
                "chu_mat": [x for x in dong_chu(moc_chu[0]) if x not in set(dong_chu(chu))],
                "chu_hien": chu,
                "chu_thoang_qua": [t for t in thoang_qua if " ".join(t.split()) not in " ".join(chu.split())],
                "vi_tri": vi_tri,
                "canh_bao_chup": capture_warnings(chu, nghi),   # chữ ghi kèm có vẻ thiếu so với ảnh
                "bong_bong": list(bong_bong),
                "yeu_cau_gui": list(gui),
                "phan_hoi": list(phan_hoi),
                "cookie_dat": list(cookie_dat),
                "vung_che": hide,   # vùng đã che trong ảnh và bỏ khỏi chữ (screenshot_hide của dự án)
            }
            Path(str(anh) + ".chup.json").write_text(json.dumps(du_lieu, ensure_ascii=False, indent=1), encoding="utf-8")
            da_chup.append(anh.name)
            moc_chu[0] = chu
            bong_bong.clear()
            gui.clear()
            phan_hoi.clear()
            cookie_dat.clear()
            print(f"Đã chụp {anh.name}  (bong bóng: {len(du_lieu['bong_bong'])}, lệnh gửi: {len(du_lieu['yeu_cau_gui'])})")
            for x in du_lieu["canh_bao_chup"]:
                print(f"CẢNH BÁO {anh.name}: {x}. Ảnh đúng mà chữ ghi thiếu là lỗi của bộ kit: tự sửa trên máy này theo "
                      f"memories/conventions/kit-repair.md (scripts/repair-kit.py), không viết chữ từ ảnh vào SRS.")

        for i, b in enumerate(kb["buoc"], 1):
            lam = b["lam"]
            so_buoc[0] = i
            if lam == "mo":
                page.goto(goc + "/" + b.get("duong_dan", "/").lstrip("/"), wait_until="networkidle")
                nhat_ky.append(f"mở {page.url}")
                page.wait_for_timeout(400)
                moc_chu[0] = bo_chu_bi_che(page.evaluate(JS_CHU_HIEN, [JS_LA_AN, JS_DOAN_CHU]),
                                            [t for x in hide for t in page.locator(x).all_inner_texts()], bi_mat)
            elif lam in ("dien", "go"):
                gt = gia_tri_o(b, du_an)
                o = tim_o(page, b["o"])
                if lam == "dien":
                    o.fill(gt)
                else:
                    o.fill("")
                    o.press_sequentially(gt, delay=30)
                if "tai_khoan" in b:
                    hien = f"<tài khoản {b['tai_khoan']}, {'mật khẩu' if b.get('phan', 'mat_khau') == 'mat_khau' else 'tên đăng nhập'} từ .env>"
                else:
                    hien = "<từ .env>" if "gia_tri_env" in b else repr(an_mat_khau(gt, khoa_bi_mat))
                nhan = ten_de_doc(o, b["o"])
                nhat_ky.append(f"điền ô {b['o']!r}{f' ({nhan!r})' if nhan else ''}: {hien}")
            elif lam == "bam":
                nut = tim_nut(page, b["nut"])
                bb = nut.evaluate(JS_BONG_BONG)
                if bb:
                    bong_bong.append(bb)
                nhan = ten_de_doc(nut, b["nut"])
                nut.click()
                nhat_ky.append(f"bấm {b['nut']!r}{f' ({nhan!r})' if nhan else ''}")
                chup(b.get("ten", f"bam-{b['nut']}"), doi_chu=b.get("doi_chu"), ngay=b.get("chup_ngay", False))
            elif lam == "phim":
                page.keyboard.press(b["phim"])
                nhat_ky.append(f"nhấn phím {b['phim']}")
            elif lam == "chon":
                tim_o(page, b["o"]).select_option(label=b["gia_tri"])
                nhat_ky.append(f"chọn {b['gia_tri']!r} ở {b['o']!r}")
            elif lam in ("tick", "bo_tick"):
                o = tim_o(page, b["o"])
                o.check() if lam == "tick" else o.uncheck()
                nhat_ky.append(f"{'tick' if lam == 'tick' else 'bỏ tick'} {b['o']!r}")
            elif lam == "cho":
                page.wait_for_timeout(int(float(b.get("giay", 1)) * 1000))
            elif lam == "cho_chu":
                page.get_by_text(b["chu"], exact=False).first.wait_for(timeout=int(b.get("giay", 10)) * 1000)
            elif lam == "chup":
                chup(b.get("ten", f"buoc-{i}"), doi_chu=b.get("doi_chu"), ngay=b.get("chup_ngay", False))
            else:
                sys.exit(f"LỖI: bước {i} không hiểu 'lam': {lam}")
        tr.close()
    print(f"Xong: {len(da_chup)} ảnh trong {thu_muc}")


if __name__ == "__main__":
    main()
