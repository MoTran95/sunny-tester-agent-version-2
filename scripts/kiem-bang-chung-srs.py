#!/usr/bin/env python3
"""Kiểm bằng chứng khám phá: mọi chữ ghi là "thấy trên màn hình" phải thật sự có trên màn hình lúc chụp.

Dùng cho mọi tính năng, mọi dự án. `check-srs.py` gọi `kiem()`; trang tổng (`build_docs.py`) cũng gọi để hiện khung đỏ
ở thẻ tính năng; `build-embed.py` (báo cáo khám phá) gọi `kiem_bao_cao()`. Bằng chứng hợp lệ là ảnh do
`scripts/chup-thao-tac.py` chụp: có tệp `<ảnh>.chup.json` kèm (chữ đang hiện, chữ thoáng qua, bong bóng lỗi trình duyệt,
các bước đã chạy, vị trí phần tử), mã sha256 khớp với ảnh.

Trong SRS, mỗi dòng AC / quy tắc (R) / thông báo (M) không mang nhãn "chưa rõ", "đã bỏ", "theo tài liệu":
  1. Chữ hiển thị (câu trong `...` từ hai chữ trở lên không giống mã; ô Tiếng Việt / English của bảng thông báo)
     phải có NGUYÊN VĂN trong chữ của ít nhất một ảnh dòng đó trỏ tới. Chữ đọc từ mã trang (validationMessage,
     placeholder ẩn, tệp JavaScript), chữ ẩn với mắt (cho trình đọc màn hình, trong suốt) không có trong đó → LỖI.
  2. Dòng AC: mỗi giá trị trong `...` ở cột "Người dùng làm" (nút bấm, chữ gõ, ô điền) phải có trong các bước đã
     chạy của ảnh được trỏ → bắt trường hợp trỏ ảnh của một tình huống khác có cùng câu thông báo.
  3. Nhãn "đã xác nhận" phải trỏ tới câu trả lời TL-xx có trong bảng soát (ghi bằng ghi-tl.py), cột "Áp dụng cho"
     có mã dòng, ngày khớp. Ghi nhãn bằng `scripts/su-that-srs.py xac-nhan`, không gõ tay.
  3b. AC ghi "đã thấy": ô "Người dùng làm" và "Hệ thống phản hồi" phải ĐÚNG TỪNG CHỮ bản máy sinh từ
     evidence/<dự-án>/features/<tính-năng>/su-that.json (AI chỉ chọn ảnh và câu; `scripts/su-that-srs.py dien` điền).
  3c. Quy tắc (R) là điều suy ra → không được ghi "đã thấy" (ghi "suy ra").
Ngoài SRS, với tính năng đã chụp bằng script:
  4. Nhật ký `evidence/<dự-án>/features/<tính-năng>/bao-cao.md` và nguồn báo cáo khám phá `_src/*.src.html`:
     câu có dạng thông báo (trong `...`, “...”, <code>; kết thúc bằng . ! ? … hoặc viết HOA) phải có trên màn hình ở
     một ảnh nào đó của tính năng; dòng nói rõ là thuộc tính / tệp giao diện / chưa rõ / không hiện thì bỏ qua.
  5. Khung khoanh nút trong báo cáo (<i class="mk" style="--x;--y;--w;--h">) phải trùng vị trí một phần tử thật
     trong "vi_tri" của ảnh đó (độ trùng ≥ 0.4).
SRS khám phá TRƯỚC NGAY_AP_DUNG mà ảnh chưa có `.chup.json` (chụp kiểu cũ): mọi điều trên chỉ là CẢNH BÁO.
Thoát mã 1 khi có lỗi.

    python -X utf8 scripts/kiem-bang-chung-srs.py srs/<dự-án>/<tính-năng>.md
"""
import difflib
import hashlib
import os
import importlib.util
import html as html_mod
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kit_source  # noqa: E402

NGAY_AP_DUNG = "2026-12-17"
ID_DONG = re.compile(r"[A-Z][A-Z0-9]*-(?:S\d+-)?(?:AC|R|M)\d+")
ID_MA = re.compile(r"^[A-Z][A-Z0-9]*-[A-Z0-9-]+$")
ID_E = re.compile(r"(?:[A-Z][A-Z0-9]*-)?E(\d+)\b")
BO_QUA = ("chưa rõ", "đã bỏ", "theo tài liệu")
MIEN_NGOAI = re.compile(r"thuộc tính|tệp giao diện|mã trang|chưa rõ|không hiện|validationMessage|chưa thấy trên màn hình|placeholder", re.I)
HTTP = re.compile(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s")


def chuan(s):
    s = s.replace(" ", " ").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


def cac_o(dong):
    return [c.strip() for c in dong.strip().strip("|").split("|")]


def bo_dinh_dang(s):
    s = re.sub(r"<a [^>]*></a>", "", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return s.replace("**", "").replace("`", "").strip()


def la_chu_hien(s):
    s = s.strip()
    if len(s.split()) < 2 or not re.search(r"[A-Za-zÀ-ỹ]", s):
        return False
    if re.search(r"[=(){}<>]", s) or s.startswith("/") or s.startswith("http") or HTTP.match(s):
        return False
    return True


def dang_thong_bao(s):
    s = s.strip()
    return la_chu_hien(s) and (s[-1:] in ".!?…" or (s.upper() == s and re.search(r"[A-Z]", s) is not None))


def doc_env_gia_tri(goc):
    env = goc / ".env"
    if not env.exists():
        return set()
    kq = set()
    for d in env.read_text(encoding="utf-8").splitlines():
        if "=" in d and not d.lstrip().startswith("#"):
            kq.add(d.split("=", 1)[1].strip().strip('"').strip("'").lower())
    return kq


def goc_repo(srs):
    return srs.parents[2] if len(srs.parents) > 2 and srs.parent.parent.name == "srs" else ROOT


def thu_muc_tinh_nang(srs):
    return goc_repo(srs) / "evidence" / srs.parent.name / "features" / srs.stem


def doc_bang_chung(dong_srs, srs):
    """{số E: {'loai':..., 'anh': [Path]}} từ mọi dòng bảng có ID ...-Exx ở ô đầu."""
    kq = {}
    for d in dong_srs:
        if not d.lstrip().startswith("|"):
            continue
        o = cac_o(d)
        m = re.fullmatch(r"(?:<a [^>]*></a>)?`?\[?(?:[A-Z][A-Z0-9]*-)?E(\d+)\]?(?:\([^)]*\))?`?", o[0].strip()) if o else None
        if not m:
            continue
        loai = bo_dinh_dang(o[1]).lower() if len(o) > 1 else ""
        anh = []
        for duong in re.findall(r"[\w./%\\-]+\.(?:jpe?g|png|webp)", d, flags=re.I):
            duong = duong.replace("%20", " ")
            for goc in (srs.parent, goc_repo(srs)):
                p = (goc / duong).resolve()
                if p.exists():
                    anh.append(p)
                    break
            else:
                anh.append(Path(duong))
        kq[int(m.group(1))] = {"loai": loai, "anh": anh}
    return kq


def doc_chup(anh):
    """(dữ liệu chụp hoặc None, lý do lỗi). Dữ liệu có thêm 'chu' = chữ hiện + thoáng qua + bong bóng."""
    if not anh.exists():
        return None, f"không thấy tệp ảnh {anh.as_posix()}"
    kem = Path(str(anh) + ".chup.json")
    if not kem.exists():
        return None, f"ảnh {anh.name} không do scripts/chup-thao-tac.py chụp (thiếu {kem.name})"
    dl = json.loads(kem.read_text(encoding="utf-8"))
    if dl.get("sha256_anh") != hashlib.sha256(anh.read_bytes()).hexdigest():
        return None, f"ảnh {anh.name} đã bị thay sau khi chụp (sha256 không khớp)"
    dl["chu"] = "\n".join([dl.get("chu_hien", "")] + dl.get("chu_thoang_qua", []) + [b.get("cau", "") for b in dl.get("bong_bong", [])])
    dl["buoc"] = chuan(" | ".join(dl.get("cac_buoc_truoc_do", []))).lower()
    return dl, None


# ---- ô sự thật do máy điền (su-that.json): AI chỉ CHỌN, không viết ----
CHUOI = r"('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")"


def _chuoi(s):
    import ast
    try:
        return ast.literal_eval(s)
    except Exception:
        return s.strip("'\"")


def _duong(url):
    from urllib.parse import urlparse
    u = urlparse(url)
    # giữ phần sau "#": nhiều trang chuyển màn hình bằng nó (…/#profile); bỏ đi thì SRS ghi sai trang đã mở (2026-12-17)
    return (u.path or "/") + (f"?{u.query}" if u.query else "") + (f"#{u.fragment}" if u.fragment else "")


def dich_buoc(s):
    """Một dòng trong cac_buoc_truoc_do → lời đọc được, giá trị trong `…` (nguyên văn)."""
    m = re.match(r"^mở (\S+)$", s)
    if m:
        return f"mở `{_duong(m.group(1))}`"
    m = re.match(rf"^điền ô {CHUOI}(?: \({CHUOI}\))?: (.+)$", s)
    if m:
        o = _chuoi(m.group(2)) if m.group(2) else _chuoi(m.group(1)).replace("css=", "")
        gt = m.group(3)
        k = re.match(r"^<tài khoản (\S+), (mật khẩu|tên đăng nhập) từ \.env>$", gt)
        if k:
            return f"điền `{o}`: {k.group(2)} của tài khoản {k.group(1)} (lấy từ .env)"
        if gt == "<từ .env>":
            return f"điền `{o}`: giá trị lấy từ .env"
        gt = _chuoi(gt)
        return f"để trống `{o}`" if gt == "" else f"điền `{o}`: `{gt}`"
    m = re.match(rf"^bấm {CHUOI}(?: \({CHUOI}\))?$", s)
    if m:
        return f"bấm `{_chuoi(m.group(2)) if m.group(2) else _chuoi(m.group(1)).replace('css=', '').replace('link=', '')}`"
    m = re.match(r"^nhấn phím (.+)$", s)
    if m:
        return f"nhấn phím `{m.group(1)}`"
    m = re.match(rf"^chọn {CHUOI} ở {CHUOI}$", s)
    if m:
        return f"chọn `{_chuoi(m.group(1))}` ở `{_chuoi(m.group(2))}`"
    m = re.match(rf"^(tick|bỏ tick) {CHUOI}$", s)
    if m:
        return f"{'đánh dấu' if m.group(1) == 'tick' else 'bỏ đánh dấu'} `{_chuoi(m.group(2))}`"
    return f"`{s}`"


def _hoa_dau(s):
    return s[:1].upper() + s[1:]


def chu_phai_ghi(dl):
    """Dòng chữ SRS phải ghi (hoặc nêu lý do bỏ) cho một ảnh; None = ảnh cũ chưa có dữ liệu này.
    Ảnh chụp ngay sau khi mở trang (bước cuối là "mở …"): MỌI chữ đang hiện đều mới với người dùng. Máy chụp so trang với
    chính nó nên chu_moi rỗng; trước đây SRS không phải ghi gì và AI đã bỏ sót nút "Show" (Sunny chốt 2026-12-17).
    Ảnh sau thao tác: chữ mới hiện so với mốc trước (chu_moi)."""
    buoc = dl.get("cac_buoc_truoc_do", [])
    if buoc and buoc[-1].startswith("mở "):
        return list(dict.fromkeys(chuan(x) for x in dl.get("chu_hien", "").splitlines() if x.strip()))
    return dl.get("chu_moi")


def sinh_o(muc, thu_muc_anh):
    """Từ một mục su-that.json → (ô Người dùng làm, ô Hệ thống phản hồi, đường dẫn ảnh, [lỗi])."""
    anh = Path(thu_muc_anh) / muc.get("anh", "")
    dl, ld = doc_chup(anh)
    if dl is None:
        return None, None, anh, [ld]
    loi = []
    buoc = dl.get("cac_buoc_truoc_do", [])
    cuoi_mo = max((i for i, b in enumerate(buoc) if b.startswith("mở ")), default=-1)
    sau = buoc[cuoi_mo + 1:] if cuoi_mo + 1 < len(buoc) else buoc[cuoi_mo:] if cuoi_mo >= 0 else []
    lam = _hoa_dau(", ".join(dich_buoc(b) for b in sau)) if sau else "—"
    chu_hien = chuan(dl.get("chu_hien", ""))
    thoang = chuan("\n".join(dl.get("chu_thoang_qua", [])))
    phan = []
    hien = [chuan(x) for x in muc.get("hien", [])]
    for x in hien:
        if x not in chu_hien:
            goi_y = gan_nhat(x, dl.get("chu_hien", ""))
            loi.append(f"\"{x}\" không có trong chữ đang hiện của {anh.name}" + (f" (gần nhất: \"{goi_y}\")" if goi_y else "")
                       + (" — câu này chỉ hiện thoáng qua, đưa vào \"thoang_qua\"" if x in thoang else ""))
    if hien:
        phan.append("hiện " + ", ".join(f"`{x}`" for x in hien))
    tq = [chuan(x) for x in muc.get("thoang_qua", [])]
    for x in tq:
        if x not in thoang:
            loi.append(f"\"{x}\" không có trong chữ thoáng qua của {anh.name}")
    if tq:
        phan.append("hiện thoáng qua rồi tắt " + ", ".join(f"`{x}`" for x in tq))
    # đủ: mọi dòng chữ MỚI hiện sau thao tác phải được ghi, hoặc nêu lý do không ghi (lý do hiện ngay trong ô)
    moi = chu_phai_ghi(dl)
    if moi is not None:
        bo = muc.get("bo_qua", {})
        thieu = [x for x in moi if not any(h in chuan(x) or chuan(x) in h for h in hien) and x not in bo]
        if thieu and "con_lai" not in bo:
            loi.append(f"chưa ghi {len(thieu)} dòng chữ mới hiện ở {anh.name}"
                       + (" (ảnh vừa mở trang: mọi chữ đang hiện đều tính là mới)" if dl.get("cac_buoc_truoc_do", [""])[-1:][0].startswith("mở ") else "")
                       + ": " + "; ".join(f'"{x}"' for x in thieu[:8])
                       + (" …" if len(thieu) > 8 else "") + ". Thêm vào \"hien\", hoặc ghi lý do trong \"bo_qua\" "
                       "({\"<dòng>\": \"<lý do>\"} hoặc {\"con_lai\": \"<lý do>\"}).")
        for x in [k for k in bo if k != "con_lai"]:
            if x not in moi:
                loi.append(f"bo_qua: \"{x}\" không phải dòng chữ mới hiện ở {anh.name}")
        ly_do = {}
        for x in thieu:
            ly_do.setdefault(bo.get(x, bo.get("con_lai", "")), []).append(x)
        for ld_, ds in ly_do.items():
            phan.append(f"không ghi {len(ds)} dòng chữ mới khác ({ld_})")
    mat = [chuan(x) for x in muc.get("mat", [])]
    for x in mat:
        if x not in [chuan(y) for y in dl.get("chu_mat", [])]:
            loi.append(f"\"{x}\" không phải chữ đã mất đi ở {anh.name}")
    if mat:
        phan.append("mất chữ " + ", ".join(f"`{x}`" for x in mat))
    for tt in muc.get("trang_thai", []):
        o = [v for v in dl.get("vi_tri", []) if v.get("trang_thai") and chuan(v.get("ten", "")) == chuan(tt.get("o", ""))]
        if not o:
            loi.append(f"trang_thai: không có ô/nút tên \"{tt.get('o')}\" ở {anh.name}")
            continue
        phan.append(f"`{tt['o']}`: " + ", ".join(doc_trang_thai(o[0]["trang_thai"], k) for k in tt.get("xem", [])))
    if muc.get("bong_bong"):
        bb = [chuan(b.get("cau", "")) for b in dl.get("bong_bong", []) if b.get("cau")]
        phan.append(("trình duyệt bật bong bóng " + ", ".join(f"`{x}`" for x in bb)) if bb else "trình duyệt không bật bong bóng báo lỗi nào")
    if muc.get("dia_chi"):
        phan.append(f"địa chỉ là `{_duong(dl.get('dia_chi_trang', ''))}`")
    if muc.get("yeu_cau"):
        yc = dl.get("yeu_cau_gui", [])
        phan.append(("gửi lên máy chủ " + ", ".join(f"`{y.split(' ', 1)[0]} {_duong(y.split(' ', 1)[-1])}`" for y in yc)) if yc
                    else "không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước")
    if not phan:
        loi.append("chưa chọn điều gì làm phản hồi (\"hien\", \"thoang_qua\", \"bong_bong\", \"dia_chi\" hoặc \"yeu_cau\")")
    return lam, _hoa_dau("; ".join(phan)), anh.resolve(), loi


def ten_mau(rgb):
    m = re.findall(r"[\d.]+", rgb or "")
    if len(m) < 3:
        return rgb or "?"
    r, g, b = (float(x) for x in m[:3])
    if len(m) > 3 and float(m[3]) == 0:
        return "trong suốt"
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if sat < 0.15 or l < 0.08 or l > 0.95:
        return "đen" if l < 0.2 else "trắng" if l > 0.92 else "xám"
    h *= 360
    ten = ("đỏ" if h < 15 or h >= 345 else "cam" if h < 40 else "vàng" if h < 65 else "xanh lá" if h < 165
           else "xanh dương" if h < 255 else "tím" if h < 290 else "hồng")
    return f"{ten} ({rgb})"


def doc_trang_thai(tt, k):
    if k in ("vien", "chu", "nen"):
        return {"vien": "viền", "chu": "chữ", "nen": "nền"}[k] + " " + ten_mau(tt.get(k))
    if k not in tt:
        return f"{k}: không áp dụng"
    nhan = {"vo_hieu": ("bị khoá", "bấm được"), "bao_loi": ("đánh dấu lỗi (aria-invalid)", "không đánh dấu lỗi"),
            "dang_chon": ("đang được chọn (con trỏ ở đây)", "không được chọn"), "rong": ("đang trống", "có chữ"),
            "danh_dau": ("đã đánh dấu", "chưa đánh dấu")}
    return nhan.get(k, (k, "không " + k))[0 if tt[k] else 1]


def gia_tri_go(lam):
    return re.findall(r"điền `[^`]*`: `([^`]*)`", lam, re.I)   # re.I: bước đầu tiên máy ghi viết hoa "Điền"


# tên tình huống / bối cảnh nói một đằng, các bước máy ghi làm một nẻo → lỗi
TU_KHOA = [
    (r"để trống|bỏ trống|\btrống\b", lambda lam: "để trống" in lam.lower() or "điền" not in lam.lower(), "có bước để trống ô (hoặc không điền ô nào)"),
    (r"sai mật khẩu|mật khẩu sai", lambda lam: re.search(r"điền `[^`]*(?:password|mật khẩu)[^`]*`: `", lam, re.I) is not None,
     "có bước điền ô mật khẩu bằng một giá trị gõ tay (không lấy mật khẩu thật từ .env)"),
    (r"đúng mật khẩu|mật khẩu đúng", lambda lam: "mật khẩu của tài khoản" in lam, "có bước điền mật khẩu thật của tài khoản (từ .env)"),
    (r"viết hoa|chữ hoa", lambda lam: any(re.search(r"[A-ZÀ-Ỹ]", v) for v in gia_tri_go(lam)), "có giá trị gõ chứa chữ hoa"),
    (r"khoảng trắng|dấu cách", lambda lam: any(" " in v for v in gia_tri_go(lam)), "có giá trị gõ chứa khoảng trắng"),
]


def sinh_chu(muc, thu_muc_anh):
    dl, _ = doc_chup(Path(thu_muc_anh) / muc.get("anh", ""))
    return dl["chu"] if dl else ""


def dau_vet(muc, dl):
    """Mã của (mục su-that + ảnh gốc): đổi lựa chọn hay đổi ảnh thì phải chạy lại."""
    return hashlib.sha256((json.dumps(muc, ensure_ascii=False, sort_keys=True) + dl.get("sha256_anh", "")).encode()).hexdigest()


def so_lai(muc, dl, dl2):
    """So điều đã chọn với lần chạy lại. Trả danh sách điểm khác (rỗng = khớp)."""
    khac = []
    chu2 = chuan("\n".join([dl2.get("chu_hien", "")] + dl2.get("chu_thoang_qua", [])))
    for x in muc.get("hien", []) + muc.get("thoang_qua", []):
        if chuan(x) not in chu2:
            khac.append(f"lần chạy lại không thấy \"{chuan(x)}\"")
    for x in muc.get("mat", []):
        if chuan(x) not in [chuan(y) for y in dl2.get("chu_mat", [])]:
            khac.append(f"lần chạy lại \"{chuan(x)}\" không mất đi")
    if muc.get("bong_bong"):
        a, b = sorted(x.get("cau") for x in dl.get("bong_bong", [])), sorted(x.get("cau") for x in dl2.get("bong_bong", []))
        if a != b:
            khac.append(f"bong bóng khác: lần đầu {a}, lần này {b}")
    if muc.get("dia_chi") and _duong(dl.get("dia_chi_trang", "")) != _duong(dl2.get("dia_chi_trang", "")):
        khac.append(f"địa chỉ khác: {_duong(dl.get('dia_chi_trang', ''))} / {_duong(dl2.get('dia_chi_trang', ''))}")
    if muc.get("yeu_cau"):
        f = lambda d: sorted(y.split(" ", 1)[0] + " " + _duong(y.split(" ", 1)[-1]) for y in d.get("yeu_cau_gui", []))
        if f(dl) != f(dl2):
            khac.append(f"yêu cầu gửi khác: lần đầu {f(dl)}, lần này {f(dl2)}")
    for tt in muc.get("trang_thai", []):
        lay = lambda d: next((v["trang_thai"] for v in d.get("vi_tri", []) if v.get("trang_thai") and chuan(v.get("ten", "")) == chuan(tt.get("o", ""))), {})
        t1, t2 = lay(dl), lay(dl2)
        for k in tt.get("xem", []):
            if t1.get(k) != t2.get(k):
                khac.append(f"`{tt.get('o')}` {k} khác: {t1.get(k)} / {t2.get(k)}")
    return khac


def doc_su_that(thu_muc):
    f = thu_muc / "su-that.json"
    if not f.exists():
        return {}
    return json.loads(f.read_text(encoding="utf-8"))


# ---- "đã xác nhận": phải khớp một câu trả lời TL đã ghi bằng ghi-tl.py, áp dụng cho đúng mã này ----
def doc_tl(bang_soat):
    """{TL-xx: (dòng, ô Nguồn, ô Áp dụng cho)} từ mục "Câu trả lời đã nhận" của bảng soát."""
    kq = {}
    if not bang_soat.exists():
        return kq
    for d in bang_soat.read_text(encoding="utf-8").splitlines():
        if not d.lstrip().startswith("|"):
            continue
        o = cac_o(d)
        m = re.search(r"\bTL-\d+\b", o[0]) if o else None
        if m and len(o) >= 4:
            kq[m.group(0)] = (d, o[2], o[3])
    return kq


def doc_cau_hoi(f):
    """{mã câu hỏi (A1, B4…): tập mã requirement/SRS nhắc trong câu hỏi ĐÃ GỬI BA} từ cau-hoi-cho-ba.md."""
    kq, cur = {}, None
    f = Path(f)
    if not f.exists():
        return kq
    for d in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#{2,4}\s+([ABC]\d+)\.", d)
        if m:
            cur = m.group(1)
            kq.setdefault(cur, set())
            continue
        if cur:
            kq[cur] |= set(re.findall(r"\b[A-Z][A-Z0-9]*-[A-Z0-9-]*\d\b", d))
    return kq


def ma_ngoai_cau_hoi(ap_dung_text, cau_hoi):
    """Mã trong "Áp dụng cho" không được nhắc ở câu hỏi nào mà câu trả lời này trả lời. → (câu hỏi, mã lạc)."""
    qs = re.findall(r"\b([ABC]\d+)\b", ap_dung_text)
    ma = re.findall(r"\b[A-Z][A-Z0-9]*-(?:S\d+-)?(?:AC|R|M|Q)\d+\b", ap_dung_text)
    duoc = set().union(*[cau_hoi.get(q, set()) for q in qs]) if qs else set()
    return qs, [x for x in ma if x not in duoc]


def tim_bang_soat(dong, srs):
    for t in re.findall(r"\]\(([^)#]*bang-soat[^)#]*\.md)", dong):
        p = (srs.parent / t.replace("%20", " ")).resolve()
        if p.exists():
            return p
    return goc_repo(srs) / "testing" / srs.parent.name / srs.stem / "bang-soat-requirement.md"


def kiem_xac_nhan(dong, ma, srs):
    sau = dong[dong.lower().index("đã xác nhận"):]
    tls = re.findall(r"\bTL-\d+\b", sau)
    huong_dan = (f" Chỉ ghi nhãn này bằng: python -X utf8 scripts/su-that-srs.py xac-nhan {srs.parent.name}/{srs.name} "
                 f"--ma {ma} --tl TL-xx, sau khi câu trả lời đã được ghi bằng ghi-tl.py.")
    if not tls:
        return [f"{ma}: nhãn \"đã xác nhận\" không trỏ tới câu trả lời TL nào.{huong_dan}"]
    bs = tim_bang_soat(dong, srs)
    tl = doc_tl(bs)
    loi = []
    for t in tls:
        if t not in tl:
            loi.append(f"{ma}: {t} không có trong mục \"Câu trả lời đã nhận\" của {bs.name}.{huong_dan}")
            continue
        _, nguon, ap_dung = tl[t]
        if ma not in ap_dung:
            loi.append(f"{ma}: {t} không áp dụng cho {ma} (cột \"Áp dụng cho\": {ap_dung}).{huong_dan}")
        else:
            qs, lac = ma_ngoai_cau_hoi(ap_dung, doc_cau_hoi(bs.parent / "cau-hoi-cho-ba.md"))
            if not qs:
                loi.append(f"{ma}: {t} không nêu nó trả lời câu hỏi nào (A1, B4…): không biết BA đã thấy câu hỏi về {ma} chưa.")
            elif ma in lac:
                loi.append(f"{ma}: {t} trả lời câu {', '.join(qs)}, nhưng câu hỏi đã gửi BA không nhắc {ma} "
                           f"(dòng \"Mã cũ\" trong cau-hoi-cho-ba.md). BA chưa trả lời về {ma}: hỏi thêm, không ghi \"đã xác nhận\".")
        ngay_tl = set(re.findall(r"\d{4}-\d{2}-\d{2}", nguon))
        ngay_nhan = set(re.findall(r"\d{4}-\d{2}-\d{2}", sau))
        if ngay_tl and not (ngay_tl & ngay_nhan):
            loi.append(f"{ma}: ngày ghi ở nhãn khác ngày của {t} ({', '.join(sorted(ngay_tl))}).{huong_dan}")
    return loi


def gan_nhat(cau, chu):
    dong = [chuan(x) for x in chu.splitlines() if x.strip()]
    g = difflib.get_close_matches(cau, dong, n=1, cutoff=0.3)
    return g[0] if g else None


def la_ban_cu(srs):
    """SRS khám phá trước NGAY_AP_DUNG, ảnh chưa có .chup.json → chỉ cảnh báo."""
    thu_muc = thu_muc_tinh_nang(srs)
    if any(thu_muc.glob("screenshots/*.chup.json")):
        return False
    nk = thu_muc / "bao-cao.md"
    nguon = nk.read_text(encoding="utf-8").splitlines()[:8] if nk.exists() else []
    m = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", "\n".join(nguon))
    if not m:  # không có nhật ký: lấy ngày sớm nhất ghi trong chính SRS (mục Lịch sử thay đổi)
        ngay = re.findall(r"\b(20\d{2}-\d{2}-\d{2})\b", srs.read_text(encoding="utf-8"))
        return bool(ngay) and min(ngay) < NGAY_AP_DUNG
    return m.group(1) < NGAY_AP_DUNG


def cac_chup_cua_tinh_nang(thu_muc):
    kq = []
    for kem in sorted((thu_muc / "screenshots").glob("*.chup.json")):
        dl, _ = doc_chup(Path(str(kem)[:-len(".chup.json")]))
        if dl:
            kq.append(dl)
    return kq


LOADING_LINE = re.compile(r"^\s*(?:loading|đang tải|please wait|vui lòng chờ)\b.*$", re.I | re.M)


def evidence_image_names(thu_muc):
    """Names of the screenshots this feature actually uses as evidence: su-that.json, diagram JSON, report source."""
    thu_muc = Path(thu_muc)
    shots = {p.name for p in (thu_muc / "screenshots").glob("*.jpg")} | {p.name for p in (thu_muc / "screenshots").glob("*.png")}
    by_number = {}
    for name in shots:
        by_number.setdefault(name.split("-", 1)[0], name)
    used = set()
    st = thu_muc / "su-that.json"
    if st.exists():
        for v in json.loads(st.read_text(encoding="utf-8")).values():
            if isinstance(v, dict) and v.get("anh") in shots:
                used.add(v["anh"])

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "anh" and isinstance(v, list):
                    used.update(by_number[str(n)] for n in v if str(n) in by_number)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in sorted((thu_muc / "_src" / "so-do").glob("*.json")):
        try:
            walk(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            pass
    for f in sorted((thu_muc / "_src").glob("*.src.html")):
        used.update(n for n in re.findall(r"screenshots/([^\"'\s)]+)", f.read_text(encoding="utf-8")) if n in shots)
    return sorted(used)


def loading_screenshot_errors(thu_muc):
    """Evidence must show the finished page: a used screenshot whose visible text still has a loading line is an error
    (người dùng chốt 2026-12-17: chụp lúc "Loading your store…" thì kết quả sai). Unused old screenshots are ignored."""
    loi = []
    for name in evidence_image_names(thu_muc):
        dl, _ = doc_chup(Path(thu_muc) / "screenshots" / name)
        if not dl:
            continue
        m = LOADING_LINE.search(dl.get("chu_hien", ""))
        if m:
            loi.append(f"ảnh {name} chụp lúc trang còn đang tải (màn hình còn \"{m.group(0).strip()}\"): kết quả chưa phải "
                       f"trạng thái cuối. Chụp lại, chờ chữ CHỈ có khi trang đã xong (cho_chu), không chờ chữ có sẵn ở khung trang.")
    return loi


def kiem_ngoai_srs(thu_muc, check_built_page=True):
    """Nhật ký + nguồn báo cáo khám phá: câu dạng thông báo phải có trên màn hình ở một ảnh của tính năng.
    check_built_page=False: bỏ phần kiểm "trang HTML đã dựng khớp nguồn" — build-embed.py dùng khi kiểm TRƯỚC lúc dựng,
    vì chính lần dựng đó làm trang khớp nguồn (để True thì sửa nguồn xong không bao giờ dựng lại được)."""
    chup = cac_chup_cua_tinh_nang(thu_muc)
    if not chup:
        if any((Path(thu_muc) / "_src").glob("*.src.html")) or any((Path(thu_muc) / "_src" / "so-do").glob("*.json")):
            return [f"báo cáo khám phá / sơ đồ của {Path(thu_muc).name} không có ảnh nào chụp bằng scripts/chup-thao-tac.py "
                    f"(tệp .chup.json): không ý nào kiểm được. Chụp lại bằng chup-thao-tac.py rồi vẽ lại sơ đồ."]
        return []
    tat_ca = chuan("\n".join(d["chu"] for d in chup))
    loi = loading_screenshot_errors(thu_muc)
    loi += kiem_so_do_bat_buoc(thu_muc, check_built_page)
    tep = [thu_muc / "bao-cao.md"] + sorted((thu_muc / "_src").glob("*.src.html"))
    for f in tep:
        if not f.exists():
            continue
        la_html = f.suffix == ".html"
        noi_dung = f.read_text(encoding="utf-8")
        if la_html:
            noi_dung = re.sub(r"<(style|script)\b.*?</\1>", lambda m: "\n" * m.group(0).count("\n"), noi_dung, flags=re.S)
        for n, d in enumerate(noi_dung.splitlines(), 1):
            if MIEN_NGOAI.search(d):
                continue
            if la_html:
                cau = re.findall(r"“([^”]{2,300})”", d) + [html_mod.unescape(x) for x in re.findall(r"<code>([^<]{2,300})</code>", d)]
            else:
                cau = re.findall(r"`([^`]+)`", d) + re.findall(r"“([^”]{2,300})”", d)
            for c in cau:
                c = chuan(c)
                if dang_thong_bao(c) and c not in tat_ca:
                    goi_y = gan_nhat(c, "\n".join(d2["chu"] for d2 in chup))
                    loi.append(f"{f.relative_to(thu_muc).as_posix()} dòng {n}: \"{c}\" không có trên màn hình ở ảnh nào "
                               f"chụp bằng scripts/chup-thao-tac.py." + (f" Chữ gần nhất thật sự hiện: \"{goi_y}\"" if goi_y else ""))
    return loi


# ---- sơ đồ khám phá: từng ý phải trỏ ảnh chụp máy và khớp điều máy ghi ở ảnh đó ----
PHAN_TU = {"tong-quan": ("vai-tro", "buoc"), "tuan-tu": ("buoc",), "trang-thai": ("trang-thai", "chuyen")}
KHOA_BO = {"loai", "id", "mau", "kieu", "tu", "den", "anh", "chieu", "so", "cot", "hang", "net-dut", "chua-thu", "so-tra-ve"}
HTTP = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[^\s,;)]*)")
DUONG = re.compile(r"(?<![\w/])(/api(?:/[\w\-/.]*)?)(?![\w])")
COOKIE = re.compile(r"\bcookie\s+([A-Za-z0-9_.\-]+)", re.I)
BAM = re.compile(r"\b(?:bấm|nhấn|click)\s+([^,\n→/]+)", re.I)
TRICH = re.compile(r"“([^”]{2,300})”|`([^`]{2,300})`|\*\*([^*]{2,300})\*\*")


PHU_DINH = re.compile(r"không\s+(?:hiện|có|thấy)(?:\s+(?:câu|chữ|nút|ô|thông báo))?\s*$", re.I)
TU_SO_DO = re.compile(r"[\w@][\w@.'’\-]*", re.U)


def _ng(x):
    """Chuẩn hoá để so cụm chữ: chữ thường, bỏ dấu ngoặc kép/nhấn, gộp khoảng trắng, bỏ dấu câu hai đầu."""
    x = re.sub(r"[“”\"'`*]", "", chuan(x).lower())
    return re.sub(r"\s+", " ", re.sub(r"^[\W_]+|[\W_]+$", "", x)).strip()


_TU_NOI = {}


def tu_noi(goc=None):
    f = Path(goc or ROOT) / "scripts" / "tu-noi-so-do.txt"
    if f not in _TU_NOI:
        _TU_NOI[f] = {_ng(d) for d in f.read_text(encoding="utf-8").splitlines() if d.strip() and not d.startswith("#")} \
            if f.exists() else set()
    return _TU_NOI[f]


def _cum_man_hinh(chup):
    """Cụm chữ được dùng trong sơ đồ: NGUYÊN một dòng chữ trên màn hình, tên phần tử, tên nút đã bấm ở các ảnh."""
    cum = set()
    for d in chup:
        if _ng(d.get("tieu_de_trang", "")):   # tiêu đề tab trình duyệt (tên hệ thống thường nằm ở đây)
            cum.add(_ng(d["tieu_de_trang"]))
        for dong in d.get("chu", "").splitlines():
            if _ng(dong):
                cum.add(_ng(dong))
        for v in d.get("vi_tri", []):
            if _ng(v.get("ten", "")):
                cum.add(_ng(v["ten"]))
            tt = v.get("trang_thai") or {}
            cac_mo_ta = [doc_trang_thai(tt, k) for k in tt] if isinstance(tt, dict) else [str(tt)]
            for mo_ta in cac_mo_ta:   # nguyên cụm máy đo được ("viền đỏ", "đang trống"), không tách từng chữ lẻ
                if _ng(mo_ta):
                    cum.add(_ng(mo_ta))
        for x in d.get("cac_buoc_truoc_do", []):
            if x.startswith("bấm"):
                cum |= {_ng(t) for t in re.findall(r"'([^']+)'", x)}
    return cum


def ma_co_nghia(chu, m):
    """Mã máy chủ ở vị trí m trong chu có lời giải thích đi kèm: "200: đã đăng xuất", "đồng ý (200)", hoặc từ chỉ nghĩa."""
    sau = chu[m.end():]
    truoc = chu[:m.start()]
    if re.match(r"\s*:\s*\w", sau):
        return True
    if re.search(r"\w[^()\n]*\(\s*$", truoc) and re.match(r"\s*\)", sau):
        return True
    return bool(Y_NGHIA_MA.search(chu))


def goi_y_nghia(ma):
    return {"404": "không tìm thấy", "401": "từ chối", "403": "từ chối"}.get(ma) or (
        "đồng ý" if ma.startswith("2") else "chuyển trang" if ma.startswith("3") else "từ chối" if ma.startswith("4") else "lỗi máy chủ")


Y_NGHIA_MA = re.compile(r"đồng ý|từ chối|không tìm thấy|lỗi|thành công|chấp nhận|cấm|không có quyền|cần đăng nhập|chuyển|"
                        r"chưa đăng nhập|hết phiên|không hợp lệ|quá nhiều|trả trang|trả về trang", re.I)


def kiem_tu_so_do(chu_sd, chup, ph, ten, co_ma, them=()):
    """Sơ đồ viết bằng lời thường cho người đọc hiểu (người dùng chốt 2026-12-17: quay về cách viết 20/11).
    Mỗi ý trỏ ảnh phải có ít nhất một chỗ đối chiếu được với điều máy ghi ở ảnh đó: chữ trên màn hình (nguyên dòng,
    tên nút, ô), lệnh / mã máy chủ trả, hoặc thao tác máy ghi (bấm, điền...). Câu trích “…” phải đúng chữ trên màn hình
    (kiểm ở _kiem_chu). Lời giải thích xung quanh không bị bắt phải là chữ màn hình. Vẫn cấm ghi điều KHÔNG hiện."""
    vocab = tu_noi()
    if not vocab:
        return [f"{ten}: thiếu scripts/tu-noi-so-do.txt (danh sách từ nối), không kiểm được chữ của sơ đồ."]
    vocab = vocab | {_ng(x) for x in them}
    cum = _cum_man_hinh(chup)
    ma = {x.rsplit(" ", 1)[-1] for x in ph}
    t = TRICH.sub(" | ", chu_sd)                          # câu trích đã kiểm riêng
    t = HTTP.sub(" | ", t)
    t = DUONG.sub(" | ", t)
    t = COOKIE.sub(lambda m: " cookie | ", t)
    t = t.replace("❓", " ")
    loi, la = [], []
    neo_dong = False
    for c in sorted((c for c in cum if re.search(r"[|→←↔,;:()\[\]+/]", c) and len(c) > 3), key=len, reverse=True):
        mau = r"(?<!\w)" + r"\s+".join(re.escape(w) for w in c.split()) + r"(?!\w)"   # dòng màn hình có dấu phẩy: giữ nguyên cụm
        t2 = re.sub(mau, " | ", chuan(t), flags=re.I)
        if t2 != chuan(t):
            t, neo_dong = t2, True
    for m in PHU_DINH_SD.finditer(t):   # người dùng chốt 2026-12-17: chỉ ghi điều CÓ trên màn hình
        loi.append(f"{ten}: ghi điều KHÔNG có (\"{m.group(0)}\"): sơ đồ chỉ ghi điều CÓ hiện trên màn hình ở ảnh đã trỏ "
                   f"(ví dụ thay \"không vào cửa hàng\" bằng chữ của màn hình đang hiện).")
    # Sunny duyệt 2026-12-17 (tiêu chí E1): mã máy chủ máy đã ghi ở ảnh mà đứng một mình ("Bấm Sign in → 200", "401")
    # thì tester không hiểu. Có nghĩa khi viết "200: đã đăng xuất", "đồng ý (200)", hoặc có từ chỉ nghĩa.
    for m in re.finditer(r"(?<![\d.,:/])([1-5]\d\d)(?![\d.,%])", chu_sd):
        if m.group(1) in ma and not ma_co_nghia(chu_sd, m):
            loi.append(f"{ten}: mã máy chủ {m.group(1)} đứng một mình, người đọc không hiểu: ghi kèm nghĩa, ví dụ "
                       f"\"máy chủ {goi_y_nghia(m.group(1))} ({m.group(1)})\" hoặc \"{m.group(1)}: <điều xảy ra>\".")
    neo = bool(TRICH.search(chu_sd) or HTTP.search(chu_sd) or DUONG.search(chu_sd))   # chữ đối chiếu được với máy ghi
    if co_ma:   # thao tác máy ghi ngay trước ảnh (mở / bấm / điền / nhấn / chọn) có trong ý này
        vua_lam = {d["cac_buoc_truoc_do"][-1].split(" ", 1)[0].lower() for d in chup if d.get("cac_buoc_truoc_do")}
        dong_tu = {"mở": "mở", "bấm": "bấm", "nhấn": "nhấn", "điền": "điền", "chọn": "chọn"}
        if any(re.search(rf"(?<!\w){dong_tu[v]}(?!\w)", chu_sd.lower()) for v in vua_lam if v in dong_tu):
            neo = True
    for doan in re.split(r"[|→←↔,;:()\[\]+/\n]", t):   # mỗi đoạn giữa dấu nối được ghép riêng
        tu = [w.rstrip(".'’-").lower() for w in TU_SO_DO.findall(chuan(doan))]
        tu = [w for w in tu if w]
        i = 0
        while i < len(tu):
            j = next((j for j in range(len(tu), i, -1) if " ".join(tu[i:j]) in cum or " ".join(tu[i:j]) in vocab), None)
            if j is None:
                w = tu[i]
                if w.isdigit() and (w in ma or any(w in c.split() for c in cum)):
                    neo = True
                else:
                    la.append(w)
                i += 1
                continue
            cum_j = " ".join(tu[i:j])
            if cum_j in cum and cum_j not in vocab:
                neo = True
            if co_ma and i >= 2 and tu[i - 2] == "không" and tu[i - 1] in ("hiện", "có", "thấy") and " ".join(tu[i:j]) in cum:
                loi.append(f"{ten}: ghi không hiện \"{' '.join(tu[i:j])}\" nhưng ảnh đã trỏ có chữ này trên màn hình.")
            i = j
    neo = neo or neo_dong
    if co_ma and not neo:
        loi.append(f"{ten}: không có chữ nào đối chiếu được với điều máy ghi ở ảnh đã trỏ. Ghi kèm chữ trên màn hình "
                   f"(“…”), tên nút, ô, hoặc lệnh/mã máy chủ trả để người đọc kiểm được ý này.")
    return loi


def _chu_cua(x, bo=KHOA_BO):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in bo and not str(k).startswith("_"):
                yield from _chu_cua(v, bo)
    elif isinstance(x, list):
        for v in x:
            yield from _chu_cua(v, bo)


def _su_that_cua(chup):
    """Gộp điều máy ghi ở các ảnh: chữ trên màn hình, đường dẫn + mã máy chủ trả, cookie, nút đã bấm."""
    chu = chuan("\n".join(d["chu"] for d in chup))
    ph = [x for d in chup for x in d.get("phan_hoi", [])] + [
        re.sub(r"^(\S+)\s+https?://[^/]+", r"\1 ", x) for d in chup for x in d.get("yeu_cau_gui", [])]
    cookie = {x for d in chup for x in d.get("cookie_dat", [])}
    bam = {chuan(t).lower() for d in chup for x in d.get("cac_buoc_truoc_do", []) if x.startswith("bấm")
           for t in re.findall(r"'([^']+)'", x)}
    return chu, ph, cookie, bam, all("phan_hoi" in d for d in chup)


def _kiem_chu(chu_sd, su_that, ten, co_ma):
    chu, ph, cookie, bam, du_ph = su_that
    loi = []
    for mt in TRICH.finditer(chu_sd):
        t = chuan(mt.group(1) or mt.group(2) or mt.group(3))
        if HTTP.search(t) or DUONG.search(t):
            continue
        if PHU_DINH.search(chu_sd[max(0, mt.start() - 30):mt.start()]):   # "không hiện “X”": X phải KHÔNG có ở ảnh đã trỏ
            if co_ma and t in chu:
                loi.append(f"{ten}: ghi không hiện \"{t}\" nhưng ảnh đã trỏ có câu này trên màn hình.")
            continue
        if t not in chu:
            goi_y = gan_nhat(t, chu)
            loi.append(f"{ten}: \"{t}\" không có trên màn hình ở {('ảnh đã trỏ' if co_ma else 'ảnh nào')}."
                       + (f" Chữ gần nhất thật sự hiện: \"{goi_y}\"" if goi_y else ""))
    for m, d in HTTP.findall(chu_sd):
        if not any(x.startswith(f"{m} {d}") for x in ph):
            loi.append(f"{ten}: \"{m} {d}\" không có trong lệnh máy ghi được ở {('ảnh đã trỏ' if co_ma else 'ảnh nào')}"
                       + ("" if du_ph else " (ảnh chụp bằng bản cũ chưa ghi phản hồi máy chủ: chụp lại)") + ".")
    for d in DUONG.findall(chu_sd):
        if not any(f" {d}" in x for x in ph) and not HTTP.search(chu_sd):
            loi.append(f"{ten}: đường dẫn {d} không có trong lệnh máy ghi được.")
    for c in COOKIE.findall(chu_sd):
        if c not in cookie:
            loi.append(f"{ten}: cookie {c} không có trong cookie máy chủ đặt mà máy ghi được"
                       + ("" if du_ph else " (ảnh chụp bằng bản cũ: chụp lại)") + ".")
    return loi


def da_thay_o(chu_sd, chup):
    """Ý ghi "chưa thử" mà có câu trích / nguyên dòng chữ màn hình đã có ở một ảnh: trả mô tả, rỗng nếu không."""
    cau = [_ng(m.group(1) or m.group(2) or m.group(3)) for m in TRICH.finditer(chu_sd)]
    vocab = tu_noi()
    for doan in re.split(r"[|→←↔,;:()\[\]+/\n❓]", TRICH.sub("|", chu_sd)):
        if _ng(doan) and _ng(doan) not in vocab:
            cau.append(_ng(doan))
    for d in chup:
        cum = _cum_man_hinh([d])
        for c in cau:
            if c and (c in cum or (len(c) > 12 and c in _ng(d.get("chu", "")))):
                return f"\"{c}\" đã có trên màn hình ở ảnh {d.get('anh', '')}"
    return ""


def chua_chung_minh(thu_muc):
    """Đếm phần sơ đồ CHƯA được chứng minh để người đọc thấy: ý ghi ❓ chưa thử, loại sơ đồ bị bỏ (kèm lý do)."""
    thu_muc = Path(thu_muc)
    kq = {"chua_thu": [], "bo_so_do": []}
    for src in sorted((thu_muc / "_src").glob("*.src.html")):
        nd = src.read_text(encoding="utf-8")
        for duong in re.findall(r'data-so-do="([^"]+)"', nd):
            try:
                dl = json.loads((src.parent / duong).read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            for k in PHAN_TU.get(dl.get("loai"), ()):
                for pt in dl.get(k, []) or []:
                    if isinstance(pt, dict) and pt.get("chua-thu"):
                        kq["chua_thu"].append(re.sub(r"\s+", " ", chuan(" ".join(_chu_cua(pt))).replace("❓", "")).strip())
        for m in re.finditer(r'<p class="khong-so-do" data-loai="([^"]+)">(.*?)</p>', nd, flags=re.S):
            kq["bo_so_do"].append((LOAI_SO_DO.get(m.group(1), m.group(1)), chuan(re.sub(r"<[^>]+>", "", m.group(2)))))
    return kq


def cau_chua_chung_minh(thu_muc):
    """Một câu cho người đọc (trang tổng, đầu báo cáo); rỗng khi mọi ý đều đã trỏ ảnh."""
    kq = chua_chung_minh(thu_muc)
    phan = []
    if kq["chua_thu"]:
        phan.append(f"{len(kq['chua_thu'])} ý trong sơ đồ chưa thử thật (❓): " + "; ".join(kq["chua_thu"][:6])
                    + (" …" if len(kq["chua_thu"]) > 6 else ""))
    for ten, ly_do in kq["bo_so_do"]:
        phan.append(f"không có {ten} (lý do: {ly_do})")
    return ("Chưa chứng minh bằng ảnh chụp: " + ". ".join(phan) + ".") if phan else ""


def dau_hieu_loi(chup):
    """Dấu hiệu lỗi máy ghi ở các ảnh (để kiểm ô tô đỏ "loi" / xanh "ok"): mã máy chủ trả ≥ 400, ô đánh dấu lỗi, viền đỏ."""
    kq = []
    for d in chup:
        for x in d.get("phan_hoi", []):
            ma = x.rsplit(" ", 1)[-1]
            if ma.isdigit() and int(ma) >= 400:
                kq.append(f"ảnh {d.get('anh', '')}: máy chủ trả {x}")
        for v in d.get("vi_tri", []):
            tt = v.get("trang_thai") or {}
            if isinstance(tt, dict) and (tt.get("bao_loi") or ten_mau(tt.get("vien")).startswith("đỏ")):
                kq.append(f"ảnh {d.get('anh', '')}: ô \"{v.get('ten', '')}\" báo lỗi")
    return kq


PHU_DINH_SD = re.compile(r"(?<!\w)(?:không|chưa)\s+(?:hiện|có|thấy|còn)(?!\w)", re.I)


def kiem_so_do_that(thu_muc, dl):
    """Mỗi ý (vai trò, bước, trạng thái, chuyển) phải có "anh": ["03", ...] trỏ ảnh chụp bằng chup-thao-tac.py, hoặc
    "chua-thu": true kèm dấu ❓ cho người đọc thấy. Ý có ảnh: câu trích, lệnh, mã máy chủ trả, cookie, nút bấm phải đúng
    điều máy ghi ở CHÍNH các ảnh đó. Chữ ngoài các ý (tiêu đề, ghi chú chung): câu trích, lệnh, cookie phải có ở ảnh nào đó."""
    chup = cac_chup_cua_tinh_nang(thu_muc)
    theo_so = {}
    loi = []
    for d in chup:
        m = re.match(r"(\d+)", d.get("anh", ""))
        if m:
            if int(m.group(1)) in theo_so:
                loi.append(f"hai ảnh cùng số {m.group(1)} ({theo_so[int(m.group(1))].get('anh')}, {d.get('anh')}): sơ đồ trỏ số "
                           f"không biết là ảnh nào; mỗi ảnh một số riêng.")
            theo_so[int(m.group(1))] = d
    anh_trang_thai = {}
    nhom = PHAN_TU.get(dl.get("loai"), ())
    for k in nhom:
        for i, pt in enumerate(dl.get(k, []) or []):
            if not isinstance(pt, dict):
                continue
            chu_sd = "\n".join(_chu_cua(pt))
            ten = f'{k}[{i + 1}] "{chuan(chu_sd)[:50]}"'
            if pt.get("chua-thu"):
                if "❓" not in chu_sd and "chưa thử" not in chu_sd.lower():
                    loi.append(f"{ten}: ghi \"chua-thu\" thì chữ phải có ❓ hoặc \"chưa thử\" để người đọc biết chưa thấy thật.")
                da_thay = da_thay_o(chu_sd, chup)
                if da_thay:
                    loi.append(f"{ten}: ghi chưa thử nhưng {da_thay}: đã thấy thật thì trỏ ảnh (\"anh\"), không ghi ❓.")
                continue
            so = pt.get("anh") or []
            if not so:
                loi.append(f"{ten}: chưa trỏ ảnh chụp chứng minh (\"anh\": [\"03\"]). Chưa thử thì ghi \"chua-thu\": true và ❓.")
                continue
            cua = []
            for x in so:
                try:
                    cua.append(theo_so[int(str(x).lstrip("e").lstrip("0") or 0)])
                except (KeyError, ValueError):
                    loi.append(f"{ten}: ảnh {x} không có, hoặc không chụp bằng scripts/chup-thao-tac.py.")
            if not cua:
                continue
            st = _su_that_cua(cua)
            if k == "trang-thai":
                anh_trang_thai[pt.get("id")] = {str(x).lstrip("e").lstrip("0") for x in so}
                loi_thay = dau_hieu_loi(cua)
                if pt.get("kieu") == "loi" and not loi_thay:
                    loi.append(f"{ten}: tô đỏ (kieu \"loi\") nhưng ảnh đã trỏ không có dấu hiệu lỗi máy ghi (mã máy chủ trả ≥ 400, "
                               f"ô báo lỗi, viền đỏ). Trỏ ảnh có dấu hiệu đó, hoặc đổi màu.")
                if pt.get("kieu") == "ok" and loi_thay:
                    loi.append(f"{ten}: tô xanh thành công (kieu \"ok\") nhưng ảnh đã trỏ có dấu hiệu lỗi: {'; '.join(loi_thay[:3])}.")
            if k == "chuyen" and pt.get("den") in anh_trang_thai:
                if not anh_trang_thai[pt["den"]] & {str(x).lstrip("e").lstrip("0") for x in so}:
                    loi.append(f"{ten}: mũi tên tới \"{pt['den']}\" nhưng ảnh của mũi tên ({', '.join(map(str, so))}) không phải ảnh "
                               f"của trạng thái \"{pt['den']}\": trỏ thêm ảnh chụp ngay sau thao tác, lúc đã ở trạng thái đích.")
            loi += _kiem_chu(chu_sd, st, ten, True)
            loi += kiem_tu_so_do(chu_sd, cua, st[1], ten, True)
            if pt.get("tra-ve") or re.search(r"\bmã\b|HTTP|/api|\b(GET|POST|PUT|PATCH|DELETE)\b", chu_sd):
                ma_co = {x.rsplit(" ", 1)[-1] for x in st[1]}
                for ma in re.findall(r"(?<![\d~.,])\b([1-5]\d\d)\b(?![\d.,])", chu_sd):
                    if ma not in ma_co:
                        loi.append(f"{ten}: mã {ma} không có trong mã máy chủ trả ở ảnh đã trỏ"
                                   + (f" (máy ghi: {', '.join(sorted(ma_co))})" if ma_co else "")
                                   + ("" if st[4] else " (ảnh chụp bằng bản cũ: chụp lại)") + ".")
            for t in BAM.findall(chu_sd):
                t = chuan(t).lower()
                if st[3] and not any(n in t or t in n for n in st[3]):
                    loi.append(f"{ten}: \"bấm {t}\" nhưng ở ảnh đã trỏ máy ghi đã bấm: {', '.join(sorted(st[3]))}.")
                elif not st[3]:
                    loi.append(f"{ten}: \"bấm {t}\" nhưng các bước dẫn tới ảnh đã trỏ không có lần bấm nào.")
    ngoai = dict(dl)
    for k in nhom:
        ngoai.pop(k, None)
    if chup:
        chung = "\n".join(_chu_cua(ngoai))
        st = _su_that_cua(chup)
        loi += _kiem_chu(chung, st, "chữ chung của sơ đồ", False)
        # tiêu đề, ghi chú chung được gọi tên tính năng / dự án như người test đặt (testing/<dự-án>/ten-tinh-nang.json)
        du_an = Path(thu_muc).parent.parent.name
        goc = next((g for g in Path(thu_muc).parents if (g / "testing").is_dir()), ROOT)
        try:
            ten_tn = list(json.loads((goc / "testing" / du_an / "ten-tinh-nang.json").read_text(encoding="utf-8")).values())
        except Exception:  # noqa: BLE001
            ten_tn = []
        loi += kiem_tu_so_do(chung, chup, st[1], "chữ chung của sơ đồ", False, ten_tn + [Path(thu_muc).name.replace("-", " ")])
    return loi


def dau_nguon(src):
    """Dấu (sha256) của nguồn báo cáo + các sơ đồ JSON nó dùng. build-embed.py ghi dấu vào trang dựng ra."""
    src = Path(src)
    h = hashlib.sha256(src.read_bytes())
    for duong in sorted(set(re.findall(r'data-so-do="([^"]+)"', src.read_text(encoding="utf-8")))):
        f = src.parent / duong
        h.update(duong.encode() + (f.read_bytes() if f.exists() else b""))
    return h.hexdigest()


DAU_TRANG = re.compile(r"\n<!-- nguon-sha256:([0-9a-f]{64}) trang-sha256:([0-9a-f]{64}) \(build-embed\.py ghi, không sửa tay\) -->\n")


def dau_trang(html, nguon):
    """Trang dựng ra + dấu: nguồn dựng từ đâu, và nội dung trang lúc dựng (sửa tay sau đó là lộ)."""
    return html + f"\n<!-- nguon-sha256:{nguon} trang-sha256:{hashlib.sha256(html.encode('utf-8')).hexdigest()} (build-embed.py ghi, không sửa tay) -->\n"


def trang_khop(ra, src):
    """Trang đã dựng còn đúng: dựng từ nguồn hiện tại và không bị sửa sau khi dựng."""
    if not Path(ra).exists():
        return False
    nd = Path(ra).read_bytes().decode("utf-8", errors="replace")   # đọc đúng từng byte (không đổi xuống dòng)
    m = DAU_TRANG.search(nd)
    if not m or m.group(1) != dau_nguon(src):
        return False
    return hashlib.sha256(nd.replace(m.group(0), "", 1).encode("utf-8")).hexdigest() == m.group(2)


def dung_lai_bao_cao(thu_muc):
    """Dựng lại báo cáo khám phá nào không còn khớp nguồn (máy làm, không phải AI nhớ). Trả tên đã dựng, hoặc "LỖI ..." khi dựng hỏng."""
    thu_muc = Path(thu_muc)
    goc = next((g for g in thu_muc.parents if (g / "scripts" / "kiem-bang-chung-srs.py").exists()), ROOT)
    be = next(goc.glob(".*/skills/feature-exploration-report/scripts/build-embed.py"), None)
    da = []
    if not be or not any((thu_muc / "screenshots").glob("*.chup.json")):   # báo cáo kiểu cũ (chưa có ảnh chụp máy): để nguyên
        return da
    import subprocess
    for src in sorted((thu_muc / "_src").glob("*.src.html")):
        ra = thu_muc / (src.name[:-len(".src.html")] + ".html")
        if trang_khop(ra, src):
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(be), "--src", str(src), "--out", str(ra),
                            "--shots", str(thu_muc / "screenshots")], capture_output=True, text=True, encoding="utf-8", timeout=300)
        if trang_khop(ra, src):
            da.append(ra.name)
        else:
            cuoi = [x for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()][-3:]
            da.append(f"LỖI dựng lại {ra.name} không được: " + " | ".join(cuoi))
    return da


LOAI_SO_DO = {"tong-quan": "sơ đồ tổng quan", "tuan-tu": "sơ đồ tuần tự luồng chính", "trang-thai": "sơ đồ trạng thái"}


def kiem_so_do_bat_buoc(thu_muc, check_built_page=True):
    """Đã khám phá thật (có ảnh .chup.json) thì phải có báo cáo khám phá đã dựng, đủ 3 sơ đồ vẽ bằng ve-so-do.py từ JSON
    điền chữ thật (không phải JSON mẫu). Bỏ một loại sơ đồ chỉ khi ghi lý do hiện trong báo cáo:
    <p class="khong-so-do" data-loai="trang-thai">lý do</p>."""
    thu_muc = Path(thu_muc)
    if not any((thu_muc / "screenshots").glob("*.chup.json")):
        return []
    srcs = sorted((thu_muc / "_src").glob("*.src.html"))
    if not srcs:
        return [f"chưa có báo cáo khám phá (sơ đồ, ảnh khoanh nút) cho {thu_muc.name}: khám phá xong phải dựng bằng skill "
                f"feature-exploration-report (nguồn _src/<tên>.src.html, 3 sơ đồ JSON trong _src/so-do/, build-embed.py)."]
    goc = next((g for g in thu_muc.parents if (g / "scripts" / "kiem-bang-chung-srs.py").exists()), ROOT)
    mau = {f.stem: f.read_text(encoding="utf-8") for f in goc.glob(".*/skills/feature-exploration-report/assets/so-do-mau/*.json")}
    loi = []
    for src in srcs:
        nd = src.read_text(encoding="utf-8")
        ten = src.name[:-len(".src.html")]
        co = {}
        for duong in re.findall(r'data-so-do="([^"]+)"', nd):
            f = src.parent / duong
            if not f.exists():
                loi.append(f"báo cáo {src.name}: sơ đồ {duong} không có tệp.")
                continue
            try:
                dl = json.loads(f.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                loi.append(f"báo cáo {src.name}: sơ đồ {duong} không đọc được JSON ({e}).")
                continue
            if "_huong-dan" in dl or any(f.read_text(encoding="utf-8").strip() == m.strip() for m in mau.values()):
                loi.append(f"báo cáo {src.name}: sơ đồ {duong} vẫn là JSON MẪU, chưa điền điều đã thấy thật trên hệ thống.")
                continue
            loi_that = kiem_so_do_that(thu_muc, dl)
            loi += [f"sơ đồ {duong}: {x}" for x in loi_that]
            co[dl.get("loai", "")] = duong
        bo = {m.group(1): m.group(2).strip() for m in re.finditer(
            r'<p class="khong-so-do" data-loai="([^"]+)">(.*?)</p>', nd, flags=re.S)}
        for loai, ten_sd in LOAI_SO_DO.items():
            if loai in co:
                continue
            if len(re.sub(r"<[^>]+>", "", bo.get(loai, ""))) >= 15:
                continue
            loi.append(f"báo cáo {src.name}: thiếu {ten_sd} (JSON \"loai\": \"{loai}\" trong _src/so-do/, gắn bằng "
                       f"<div class=\"diag\" data-so-do=\"so-do/{loai}.json\"></div>; không vẽ SVG tay). Tính năng thật sự "
                       f"không có thì ghi lý do cho người đọc: <p class=\"khong-so-do\" data-loai=\"{loai}\">lý do</p>.")
        ra = thu_muc / f"{ten}.html"
        if not check_built_page:
            continue
        if not ra.exists():
            loi.append(f"báo cáo {src.name} chưa dựng ra {ra.name}: chạy build-embed.py.")
        else:
            so_ve = ra.read_text(encoding="utf-8", errors="ignore").count('data-ve-boi="ve-so-do.py"')
            if so_ve < len(co):
                loi.append(f"{ra.name} có {so_ve} sơ đồ vẽ bằng ve-so-do.py, nguồn có {len(co)}: dựng lại bằng build-embed.py.")
            if not trang_khop(ra, src):
                loi.append(f"{ra.name} không dựng từ đúng nguồn hiện tại (nguồn hoặc sơ đồ đã đổi sau khi dựng, hoặc trang bị "
                           f"sửa tay): hook và build_docs.py tự dựng lại; chạy tay: build-embed.py.")
    return loi


def trung(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    giao = max(0, x2 - x1) * max(0, y2 - y1)
    hop = a[2] * a[3] + b[2] * b[3] - giao
    return giao / hop if hop else 0


def kiem_bao_cao(src, thu_muc_anh, bat_buoc=True):
    """Khung khoanh nút trong nguồn báo cáo phải trùng vị trí phần tử thật đã ghi lúc chụp."""
    loi = []
    noi_dung = Path(src).read_text(encoding="utf-8")
    for hinh in re.findall(r'<figure class="shot".*?</figure>', noi_dung, flags=re.S):
        m = re.search(r'<img src="[^"]*?([^"/]+\.(?:jpe?g|png|webp))"', hinh, flags=re.I)
        khung = [tuple(map(int, k)) for k in re.findall(
            r'<i class="mk[^"]*" data-n="\d+" style="--x:(\d+);--y:(\d+);--w:(\d+);--h:(\d+)"', hinh)]
        if not m or not khung:
            continue
        dl, ld = doc_chup(Path(thu_muc_anh) / m.group(1))
        if dl is None:
            if bat_buoc:
                loi.append(f"báo cáo: {ld}; khung khoanh nút chưa kiểm được")
            continue
        o_that = [(v["x"], v["y"], v["w"], v["h"], v.get("ten", "")) for v in dl.get("vi_tri", [])]
        for k in khung:
            tot = max(o_that, key=lambda v: trung(k, v[:4]), default=None)
            if tot is None or trung(k, tot[:4]) < 0.4:
                goi_y = f" Gần nhất: \"{tot[4]}\" ở x={tot[0]}, y={tot[1]}, w={tot[2]}, h={tot[3]}" if tot else ""
                loi.append(f"báo cáo, ảnh {m.group(1)}: khung x={k[0]}, y={k[1]}, w={k[2]}, h={k[3]} không trùng phần tử nào "
                           f"trên ảnh (lấy toạ độ từ \"vi_tri\" trong {m.group(1)}.chup.json, không đo tay).{goi_y}")
    return loi


BO_KIEM = ["scripts/kiem-bang-chung-srs.py", "scripts/tu-noi-so-do.txt", "scripts/su-that-srs.py", "scripts/chup-thao-tac.py", "scripts/check-ready.py",
           "scripts/kit_source.py", "scripts/test_automation/results.py", "scripts/test_automation/runner.py", "scripts/test_automation/report.py",
           "scripts/test_automation/docs_pages.py"]


def kiem_toan_ven():
    """Bộ kiểm có bị sửa so với bản đã tải không. Trả (lỗi, nhắc): sửa chưa commit → lỗi; khác bản trên GitHub → nhắc."""
    kq = _toan_ven_cache(str(ROOT))
    return [x for x in kq if x.startswith("BỘ KIỂM")], [x for x in kq if not x.startswith("BỘ KIỂM")]   # khác GitHub cũng là lỗi


def _git(*a):
    import subprocess
    r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout.strip()


_TV = {}


# Phần khóa: không nhận bản sửa riêng, chỉ đổi qua cập nhật bộ kit (cùng danh sách LOCKED của scripts/repair-kit.py).
KHONG_NHAN_BAN_SUA = {"scripts/hook-kiem.py", "scripts/hook-kiem.sh", "scripts/repair-kit.py", "scripts/kit_source.py",
                      ".claude/settings.json", ".agents/hooks.json", ".githooks/pre-commit"}


def approved_repairs():
    """Các tệp đang đúng y nội dung người dùng đã duyệt trên máy này (.kit-repairs.json do scripts/repair-kit.py ghi).
    Tự đọc sổ, không chạy repair-kit.py: script đó bị sửa thì không được tự nói mình ổn."""
    try:
        so = json.loads((ROOT / ".kit-repairs.json").read_text(encoding="utf-8"))["repairs"]
        return {t for r in so.values() for t, h in r["files"].items() if t not in KHONG_NHAN_BAN_SUA and (ROOT / t).exists()
                and hashlib.sha256((ROOT / t).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return set()


def danh_sach_bo_kiem(goc=None):
    """Mọi tệp làm nên bộ kiểm: học viên và AI không được sửa (hook chặn; bản khác GitHub → lỗi)."""
    goc = Path(goc or ROOT)
    tep = set(BO_KIEM) | {".claude/settings.json", ".agents/hooks.json", "scripts/hook-kiem.py", "scripts/hook-kiem.sh", "scripts/kiem-su-that.py",
                          ".githooks/pre-commit", "scripts/repair-kit.py"}
    for mau in ("scripts/kiem-*.py", "scripts/truy-vet*.py", "scripts/test_automation/*.py", ".*/skills/*/scripts/kiem*.py",
                ".*/skills/*/scripts/check-*.py", ".*/skills/*/scripts/validate-*.py", ".*/skills/*/scripts/ghi-tl.py", ".*/skills/*/scripts/build-embed.py"):
        tep |= {p.relative_to(goc).as_posix() for p in goc.glob(mau)}
    return sorted(x for x in tep if (goc / x).exists())


def _toan_ven_cache(goc):
    if goc in _TV:
        return _TV[goc]
    tep = danh_sach_bo_kiem()
    ma, _ = _git("rev-parse", "--is-inside-work-tree")
    if ma != 0 and os.environ.get("KIEM_BAN_SAO_HEAD"):   # bản sao HEAD do kiem-truoc-khi-push tạo (GitHub cũng chạy lệnh đó):
        _TV[goc] = []                                      # chính là bản đã commit, không có gì để so. Bản clone thật luôn là git.
        return _TV[goc]
    if ma != 0:
        _TV[goc] = ["không kiểm được bộ kiểm có bị sửa không (thư mục toolkit không phải bản git): tải toolkit bằng git clone."]
        return _TV[goc]
    kq = []
    duyet = approved_repairs()   # đúng nội dung người dùng đã duyệt: không phải "bị sửa", chỉ nhắc cho rõ
    if duyet:
        kq.append("Bộ kit trên máy này đang dùng bản sửa riêng người dùng đã duyệt (" + ", ".join(sorted(duyet)) + "). "
                  "Xem hoặc bỏ: scripts/repair-kit.py status / undo.")
    _, sua = _git("status", "--porcelain", "--", *tep)
    ten = [t for t in (x.split(maxsplit=1)[-1] for x in sua.splitlines()) if t not in duyet]
    if ten:
        kq.append("BỘ KIỂM ĐÃ BỊ SỬA so với bản đã tải (" + ", ".join(ten) + "): kết quả kiểm không còn tin được. "
                  "Trả lại bản gốc: git checkout -- " + " ".join(ten))
    remote, new = kit_source.find(_git)
    followed_code, followed = _git("rev-parse", "--abbrev-ref", "@{u}")
    if not remote or followed_code != 0:
        kq.append("không so được bộ kiểm với bản trên GitHub (nhánh chưa nối với GitHub).")
    else:
        import subprocess
        import time
        _, fh = _git("rev-parse", "--git-path", "FETCH_HEAD")
        fh = Path(fh) if Path(fh).is_absolute() else ROOT / fh
        if not fh.exists() or time.time() - fh.stat().st_mtime > 600:   # tải lại tối đa 10 phút một lần (hook gọi nhiều)
            try:   # lấy bản mới nhất trên GitHub; học viên không có quyền đẩy nên bản đó là chuẩn
                subprocess.run(["git", "-C", str(ROOT), "fetch", "--quiet", remote], capture_output=True, timeout=25)
            except Exception:
                pass
        # sửa trên máy rồi commit (có trên máy, không có trên GitHub): lỗi. GitHub có bản mới hơn: chỉ nhắc cập nhật.
        # Nhánh nối với repo riêng của người test (new khác followed): vừa cập nhật thì tệp mới của bộ kit chưa có ở repo riêng,
        # đó không phải bị sửa. Chỉ tính tệp khác cả repo riêng lẫn bản bộ kit đã lấy về.
        if _git("rev-parse", "-q", "--verify", new)[0] != 0:
            new = followed
        _, sua_rieng = _git("diff", "--name-only", f"{followed}...HEAD", "--", *tep)
        sua_rieng = [t for t in sua_rieng.splitlines() if t not in duyet]
        if new != followed:
            changed = set(_git("diff", "--name-only", f"{new}...HEAD", "--", *tep)[1].splitlines())
            sua_rieng = [t for t in sua_rieng if t in changed]
        if sua_rieng:
            kq.append("BỘ KIỂM ĐÃ BỊ SỬA RỒI COMMIT trên máy này (" + ", ".join(sua_rieng) + "): khác bản gốc trên "
                      "GitHub, kết quả kiểm không còn tin được. Trả lại bản gốc: git checkout " + new + " -- "
                      + " ".join(sua_rieng))
        _, moi_hon = _git("diff", "--name-only", f"HEAD...{new}", "--", *tep)
        if moi_hon:
            kq.append("Toolkit trên GitHub đã có bản bộ kiểm mới hơn (" + ", ".join(moi_hon.splitlines()) + "). Nhờ AI: "
                      "\"Cập nhật toolkit lên bản mới nhất bằng scripts/repair-kit.py update.\"")
    _TV[goc] = kq
    return kq


def kiem(srs):
    """Trả dict: loi (list), canh_bao (list), so_cau, so_dong, ban_cu."""
    srs = Path(srs).resolve()
    dong_srs = srs.read_text(encoding="utf-8").splitlines()
    bc = doc_bang_chung(dong_srs, srs)
    gia_tri_env = doc_env_gia_tri(goc_repo(srs))
    thu_muc = thu_muc_tinh_nang(srs)
    su_that = doc_su_that(thu_muc)
    f_cl = thu_muc / "chay-lai.json"
    chay_lai = json.loads(f_cl.read_text(encoding="utf-8")) if f_cl.exists() else {}
    van_de, nhac, so_dong, so_cau = [], [], 0, 0

    for n, d in enumerate(dong_srs, 1):
        if not d.lstrip().startswith("|"):
            continue
        o = cac_o(d)
        if not o or not ID_DONG.search(o[0]):
            continue
        ma = ID_DONG.search(o[0]).group(0)
        thap = d.lower()
        if "đã xác nhận" in thap:
            van_de += [f"dòng {n} " + x for x in kiem_xac_nhan(d, ma, srs)]
        if re.search(r"-R\d+$", ma) and "đã thấy" in " ".join(o[3:]).lower():
            van_de.append(f"dòng {n} {ma}: quy tắc là điều AI SUY RA từ những lần đã thấy, không phải điều thấy trực tiếp: "
                          f"ghi nhãn `suy ra` (chưa xác nhận), trỏ bằng chứng các lần thấy. Chỉ BA xác nhận mới thành \"đã xác nhận\".")
        if any(x in thap for x in BO_QUA):
            continue
        e_so = sorted({int(x) for x in ID_E.findall(" ".join(o[1:]))})
        e_co = [bc[x] for x in e_so if x in bc]
        if e_co and all("tài liệu" in e["loai"] for e in e_co):
            continue

        la_ac = bool(re.search(r"-AC\d+$", ma)) and len(o) >= 6
        if la_ac and "đã thấy" in o[-1].lower():   # ô sự thật của AC phải đúng bản máy điền từ su-that.json
            muc = su_that.get(ma)
            if muc is None:
                van_de.append(f"dòng {n} {ma}: ghi \"đã thấy\" nhưng chưa có trong evidence/.../su-that.json. Ô \"Người dùng làm\" "
                              f"và \"Hệ thống phản hồi\" do máy điền: thêm mục {ma} (ảnh + câu chọn) rồi chạy "
                              f"python -X utf8 scripts/su-that-srs.py dien {srs.parent.name}/{srs.name}")
            else:
                lam, phan_hoi, anh_may, loi_may = sinh_o(muc, thu_muc / "screenshots")
                van_de += [f"dòng {n} {ma}: su-that.json: {x}" for x in loi_may]
                if not loi_may and (chuan(o[3]) != chuan(lam) or chuan(o[4]) != chuan(phan_hoi)):
                    van_de.append(f"dòng {n} {ma}: ô \"Người dùng làm\" / \"Hệ thống phản hồi\" khác bản máy điền (không viết tay ô này). "
                                  f"Chạy: python -X utf8 scripts/su-that-srs.py dien {srs.parent.name}/{srs.name}")
                if not loi_may:
                    ten_th = (o[1] + " " + o[2]).lower()
                    for mau, dung, can in TU_KHOA:
                        if re.search(mau, ten_th) and not dung(lam):
                            van_de.append(f"dòng {n} {ma}: tên tình huống/bối cảnh nói \"{re.search(mau, ten_th).group(0)}\" nhưng các bước "
                                          f"máy ghi ({lam}) không {can}. Sửa tên cho đúng việc đã làm, hoặc trỏ đúng ảnh.")
                    buoc_tu = chuan(lam + " " + phan_hoi).lower()
                    for x in re.findall(r"`([^`]+)`", o[1] + " " + o[2]):
                        if not la_chu_hien(x) and x.strip() and not ID_MA.match(x.strip()) and x.strip().lower() not in buoc_tu \
                                and x.strip().lower() not in chuan(sinh_chu(muc, thu_muc / "screenshots")).lower():
                            van_de.append(f"dòng {n} {ma}: `{x}` ở tên tình huống/bối cảnh không có trong các bước máy ghi hay trên màn hình.")
                if not loi_may:
                    if muc.get("khong_chay_lai"):
                        if len(str(muc["khong_chay_lai"]).strip()) < 10:
                            van_de.append(f"dòng {n} {ma}: \"khong_chay_lai\" phải ghi lý do cụ thể.")
                        nhac.append(f"dòng {n} {ma}: chưa chạy lại để đối chứng ({muc['khong_chay_lai']}): người test cần tự xem lại ảnh.")
                    else:
                        ban = chay_lai.get(ma)
                        dl_goc, _ = doc_chup(anh_may)
                        if not ban or ban.get("dau_vet") != dau_vet(muc, dl_goc):
                            van_de.append(f"dòng {n} {ma}: chưa chạy lại trên trang thật để đối chứng (hoặc đã đổi lựa chọn sau lần chạy lại). "
                                          f"Chạy: python -X utf8 scripts/su-that-srs.py chay-lai {srs.parent.name}/{srs.name} --ma {ma}")
                        elif not ban.get("khop"):
                            van_de.append(f"dòng {n} {ma}: chạy lại ra KHÁC lần đầu ({'; '.join(ban.get('khac', []))}): hành vi không ổn định "
                                          f"hoặc bằng chứng không thật. Không ghi \"đã thấy\"; ghi \"chưa rõ\" + câu hỏi, hoặc khám phá lại.")
                anh_trich = {a.resolve() for x in e_so if x in bc for a in bc[x]["anh"]}
                if not loi_may and anh_may not in anh_trich:
                    van_de.append(f"dòng {n} {ma}: ảnh máy dùng ({anh_may.name}) không nằm trong bằng chứng dòng này trỏ tới.")
        cau = [chuan(x) for x in re.findall(r"`([^`]+)`", " ".join(o[1:3] + o[4:] if la_ac else o[1:])) if la_chu_hien(x)]
        if re.search(r"-M\d+", ma):  # bảng thông báo: ô Tiếng Việt / English là chữ hiển thị
            for x in o[2:4]:
                x = chuan(bo_dinh_dang(x))
                if x and x not in ("—", "-") and la_chu_hien(x) and x not in cau:
                    cau.append(x)
        thao_tac = []
        if re.search(r"-AC\d+", ma) and len(o) >= 6:   # cột "Người dùng làm" của bảng AC
            thao_tac = [chuan(x) for x in re.findall(r"`([^`]+)`", o[3])
                        if x.strip() and not ID_MA.match(x.strip()) and "…" not in x and "..." not in x]
        if not cau and not thao_tac:
            continue
        so_dong += 1
        so_cau += len(cau)

        chup, ly_do = [], []
        for x in e_so:
            if x not in bc:
                ly_do.append(f"E{x:02d} không có trong bảng bằng chứng")
                continue
            for anh in bc[x]["anh"]:
                dl, ld = doc_chup(anh)
                (chup.append(dl) if dl is not None else ly_do.append(ld))
        if not chup:
            if cau:
                them = ("; " + "; ".join(ly_do)) if ly_do else ""
                van_de.append(f"dòng {n} {ma}: ghi chữ hiển thị nhưng không trỏ tới ảnh nào chụp bằng "
                              f"scripts/chup-thao-tac.py{them}. Chữ cần chứng minh: {cau}")
            continue
        for c in cau:
            if any(c in chuan(dl["chu"]) for dl in chup):
                continue
            goi_y = [f"{dl['anh']}: \"{g}\"" for dl in chup if (g := gan_nhat(c, dl["chu"]))]
            van_de.append(f"dòng {n} {ma}: \"{c}\" KHÔNG có trên màn hình ở ảnh "
                          f"{', '.join(dl['anh'] for dl in chup)}."
                          + (f" Chữ gần nhất thật sự hiện: {'; '.join(goi_y)}" if goi_y else ""))
        for t in thao_tac:
            tt = t.lower().strip()
            if tt in gia_tri_env or any(tt in dl["buoc"] for dl in chup):
                continue
            van_de.append(f"dòng {n} {ma}: thao tác `{t}` ở cột \"Người dùng làm\" không có trong các bước đã chạy của ảnh "
                          f"{', '.join(dl['anh'] for dl in chup)}: ảnh có thể thuộc tình huống khác. Trỏ đúng ảnh của tình huống "
                          f"này, hoặc chụp lại bằng scripts/chup-thao-tac.py với đúng các bước đó.")

    cu = la_ban_cu(srs)
    # Báo cáo khám phá và sơ đồ: luôn kiểm chặt, kể cả SRS cũ (người dùng chốt 2026-12-17: sơ đồ phải có bằng chứng)
    loi_sd = kiem_ngoai_srs(thu_muc)
    for src in sorted((thu_muc / "_src").glob("*.src.html")):
        loi_sd += kiem_bao_cao(src, thu_muc / "screenshots", bat_buoc=True)
    tv_loi, tv_nhac = kiem_toan_ven()
    f_hook = goc_repo(srs) / "scripts" / "hook-kiem.py"
    if f_hook.exists():   # hook có chạy trên máy này không (Antigravity trên Windows có lúc không chạy Stop/PostToolUse)
        try:
            sp = importlib.util.spec_from_file_location("hook_kiem", f_hook)
            hk = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(hk)
            tv_nhac += hk.trang_thai_hook()
        except Exception:  # noqa: BLE001
            pass
    return {"loi": ([] if cu else van_de) + loi_sd + tv_loi, "canh_bao": (van_de if cu else []) + nhac + tv_nhac,
            "so_cau": so_cau, "so_dong": so_dong, "ban_cu": cu}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    srs = Path(sys.argv[1])
    kq = kiem(srs)
    print(f"Kiểm bằng chứng chữ trên màn hình: {kq['so_cau']} câu ở {kq['so_dong']} dòng của {srs.name}")
    if kq["ban_cu"] and kq["canh_bao"]:
        print(f"(SRS khám phá trước {NGAY_AP_DUNG}, ảnh chụp kiểu cũ: chỉ cảnh báo. Khám phá lại thì kiểm đầy đủ.)")
    for x in kq["loi"]:
        print("LỖI  " + x)
    for x in kq["canh_bao"]:
        print("CẢNH BÁO  " + x)
    print(f"Kết quả kiểm bằng chứng: {len(kq['loi'])} lỗi, {len(kq['canh_bao'])} cảnh báo")
    sys.exit(1 if kq["loi"] else 0)


if __name__ == "__main__":
    main()
