#!/usr/bin/env python3
"""Ghi sự thật vào SRS bằng máy: AI chỉ CHỌN, không tự viết điều đã thấy, không tự ghi "đã xác nhận".

Ba lệnh:

  xem <ảnh.jpg> [...]
      In điều máy đã ghi lúc chụp ảnh (scripts/chup-thao-tac.py): các bước đã làm, chữ MỚI hiện so với ảnh chụp
      ngay trước, chữ thoáng qua, bong bóng của trình duyệt, yêu cầu gửi lên máy chủ. Dùng để chọn câu cho su-that.json.

  dien <srs/<dự-án>/<tính-năng>.md | <dự-án>/<tính-năng>.md>
      Đọc evidence/<dự-án>/features/<tính-năng>/su-that.json rồi ĐIỀN ô "Người dùng làm" và "Hệ thống phản hồi" của
      từng AC trong SRS. Câu chọn không có trên ảnh → báo lỗi, không ghi gì.
      su-that.json (AI viết, chỉ gồm mã AC, tên ảnh và các câu CHỌN từ lệnh xem):
        {
          "DN-S01-AC02": {
            "anh": "04-khach-email-thieu-a-cong-thong-bao.jpg",   # trong thư mục screenshots
            "hien": ["Email or password is incorrect."],           # câu đang hiện trên ảnh (nguyên văn, một phần dòng cũng được)
            "thoang_qua": [],                                      # câu hiện rồi tắt (toast) đã ghi lúc chụp
            "bong_bong": false,                                    # true: ghi bong bóng trình duyệt (hoặc ghi "không bật")
            "dia_chi": false,                                      # true: ghi địa chỉ trang lúc chụp
            "yeu_cau": false                                       # true: ghi yêu cầu đã gửi lên máy chủ
          }
        }
          "bo_qua": {"<dòng>": "<lý do>"}  # dòng chữ MỚI hiện mà không ghi: phải nêu lý do ({"con_lai": "<lý do>"} cho mọi dòng còn lại);
                                           # lý do hiện ngay trong ô. Thiếu dòng nào mà không nêu → lỗi, không ghi gì.
          "mat": ["<chữ đã mất đi sau thao tác>"],
          "trang_thai": [{"o": "Email address", "xem": ["vien", "bao_loi", "rong", "vo_hieu", "danh_dau", "dang_chon", "chu", "nen"]}],
          "khong_chay_lai": "<lý do>"      # chỉ khi chạy lại có rủi ro (gõ mật khẩu sai, đổi dữ liệu); người test tự xem lại
      Ô "Người dùng làm" = các bước sau lần mở trang cuối cùng trong nhật ký của ảnh (máy ghi), mật khẩu không hiện.

  chay-lai <srs> [--ma <MÃ>,...] [--cho-phep-nhap-sai]
      Mở trình duyệt MỚI, chạy lại đúng các bước máy đã ghi của ảnh mỗi AC, rồi so điều đã chọn trong su-that.json
      (câu hiện, thoáng qua, bong bóng, địa chỉ, yêu cầu gửi, trạng thái ô) với trang thật lần này. Ghi kết quả vào
      evidence/.../chay-lai.json; check-srs.py báo lỗi khi AC chưa chạy lại, hoặc chạy lại ra khác.
      Ca có gõ mật khẩu sai (có thể làm khoá tài khoản) không tự chạy lại: ghi trong su-that.json
      "khong_chay_lai": "<lý do>" (check-srs nhắc người test tự xác nhận), hoặc thêm --cho-phep-nhap-sai khi chắc không khoá.

  xac-nhan <srs> --ma <MÃ>[,<MÃ>...] --tl TL-xx [--bang-soat <bang-soat-requirement.md>]
      Ghi nhãn "đã xác nhận (ngày, người, [TL-xx](...))" cho các dòng mã đó. Chỉ chạy được khi câu trả lời TL-xx đã
      ghi vào bảng soát bằng ghi-tl.py (từ lời BA người dùng chuyển lại) VÀ cột "Áp dụng cho" có mã đó.
      AI không tự gõ nhãn "đã xác nhận": check-srs.py đối chiếu lại với bảng soát.
"""
import argparse
from datetime import datetime
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
kbc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kbc)
TACH = re.compile(r"(?<!\\)\|")


def tim_srs(s):
    p = Path(s)
    for c in (p, ROOT / p, ROOT / "srs" / p):
        if c.exists() and c.suffix == ".md":
            return c.resolve()
    sys.exit(f"Không thấy SRS: {s}")


def o_cua(dong):
    return [c.strip() for c in TACH.split(dong.strip().strip("|"))]


def ghep(o):
    return "| " + " | ".join(o) + " |"


def lenh_xem(anh_list):
    for a in anh_list:
        anh = Path(a).resolve()
        dl, ld = kbc.doc_chup(anh)
        if dl is None:
            print(f"== {anh.name}: {ld}")
            continue
        truoc = None
        cung = sorted(anh.parent.glob("*.chup.json"))
        ten = [Path(str(c)[:-len('.chup.json')]) for c in cung]
        if anh in ten and ten.index(anh) > 0:
            truoc, _ = kbc.doc_chup(ten[ten.index(anh) - 1])
        cu = set(kbc.chuan(x) for x in (truoc or {}).get("chu_hien", "").splitlines())
        print(f"== {anh.name}  (địa chỉ {dl.get('dia_chi_trang')})")
        print("Người dùng làm (máy ghi):", kbc.sinh_o({"anh": anh.name, "dia_chi": True}, anh.parent)[0])
        if kbc.chu_phai_ghi(dl) is not None:   # vừa mở trang: mọi chữ đang hiện; sau thao tác: chữ mới so với mốc trước
            moi = kbc.chu_phai_ghi(dl)
            vua_mo = dl.get("cac_buoc_truoc_do", [""])[-1:][0].startswith("mở ")
            print(("Ảnh vừa mở trang: MỌI chữ đang hiện" if vua_mo else "Chữ MỚI hiện sau thao tác")
                  + " (phải ghi hết vào \"hien\" hoặc nêu lý do ở \"bo_qua\"):")
        else:
            moi = [kbc.chuan(x) for x in dl.get("chu_hien", "").splitlines() if x.strip() and kbc.chuan(x) not in cu]
            print(f"Chữ MỚI hiện so với {ten[ten.index(anh) - 1].name if truoc else '(không có ảnh trước)'}:")
        for i, x in enumerate(moi, 1):
            print(f"  {i}. {x}")
        for x in dl.get("chu_mat", []):
            print(f"  mất đi: {x}")
        for v in dl.get("vi_tri", []):
            if v.get("trang_thai"):
                print(f"  trạng thái \"{v['ten']}\": " + ", ".join(kbc.doc_trang_thai(v["trang_thai"], k) for k in v["trang_thai"]))
        for x in dl.get("chu_thoang_qua", []):
            print(f"  thoáng qua: {kbc.chuan(x)}")
        for b in dl.get("bong_bong", []):
            print(f"  bong bóng: {b.get('cau')}")
        for y in dl.get("yeu_cau_gui", []):
            print(f"  yêu cầu gửi: {y}")


def lenh_dien(srs):
    thu_muc = kbc.thu_muc_tinh_nang(srs)
    su_that = kbc.doc_su_that(thu_muc)
    if not su_that:
        sys.exit(f"Chưa có {thu_muc / 'su-that.json'}")
    dong = srs.read_text(encoding="utf-8").split("\n")
    vi_tri = {}
    for i, d in enumerate(dong):
        if d.lstrip().startswith("|"):
            o = o_cua(d)
            m = kbc.ID_DONG.search(o[0]) if o else None
            if m and len(o) >= 6:
                vi_tri[m.group(0)] = i
    loi, da = [], 0
    for ma, muc in su_that.items():
        if ma not in vi_tri:
            loi.append(f"{ma}: không có dòng AC này trong {srs.name}")
            continue
        lam, phan_hoi, _, l = kbc.sinh_o(muc, thu_muc / "screenshots")
        if l:
            loi += [f"{ma}: {x}" for x in l]
            continue
        o = o_cua(dong[vi_tri[ma]])
        o[3], o[4] = lam.replace("|", "\\|"), phan_hoi.replace("|", "\\|")
        dong[vi_tri[ma]] = ghep(o)
        da += 1
    if loi:
        print("\n".join("LỖI  " + x for x in loi))
        sys.exit(f"Chưa ghi gì vào {srs.name}: sửa su-that.json theo các lỗi trên rồi chạy lại.")
    srs.write_text("\n".join(dong), encoding="utf-8", newline="\n")
    print(f"Đã điền {da} dòng AC từ máy ghi vào {srs.name}.")


def nhap_sai(buoc):
    for b in buoc:
        if b.get("lam") in ("dien", "go") and "gia_tri" in b and re.search(r"pass|mật khẩu|mat-khau|mat_khau", str(b.get("o", "")), re.I):
            return True
    return False


def lenh_chay_lai(srs, chi_ma, cho_phep):
    import subprocess
    import tempfile
    thu_muc = kbc.thu_muc_tinh_nang(srs)
    su_that = kbc.doc_su_that(thu_muc)
    f_kq = thu_muc / "chay-lai.json"
    kq = json.loads(f_kq.read_text(encoding="utf-8")) if f_kq.exists() else {}
    for ma, muc in su_that.items():
        if chi_ma and ma not in chi_ma:
            continue
        if muc.get("khong_chay_lai"):
            print(f"{ma}: bỏ qua (khong_chay_lai: {muc['khong_chay_lai']})")
            continue
        anh = thu_muc / "screenshots" / muc.get("anh", "")
        dl, ld = kbc.doc_chup(anh)
        if dl is None or "buoc_goc" not in dl:
            print(f"{ma}: LỖI {ld or 'ảnh chụp bằng bản cũ của chup-thao-tac.py (chưa ghi bước gốc): chụp lại'}")
            continue
        bg = dl["buoc_goc"]
        if nhap_sai(bg["buoc"]) and not cho_phep:
            print(f"{ma}: KHÔNG chạy lại vì có bước gõ mật khẩu tay (có thể đếm vào lần nhập sai). Ghi \"khong_chay_lai\" "
                  f"kèm lý do, hoặc chạy với --cho-phep-nhap-sai khi chắc không làm khoá tài khoản.")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            tep = Path(tmp) / "buoc.json"
            tep.write_text(json.dumps({"dia_chi": bg["dia_chi"], "ten": "chay-lai", "buoc": bg["buoc"]}, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "chup-thao-tac.py"), str(tep),
                                "--thu-muc", str(Path(tmp) / "anh"), "--du-an", srs.parent.name,
                                "--rong", str(bg.get("rong", 1280)), "--cao", str(bg.get("cao", 900))],
                               capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
            moi = sorted((Path(tmp) / "anh").glob("*.chup.json"))
            if r.returncode != 0 or not moi:
                kq[ma] = {"thoi_gian": datetime.now().astimezone().isoformat(timespec="seconds"), "khop": False,
                          "khac": ["chạy lại lỗi: " + (r.stderr or r.stdout).strip().splitlines()[-1:][0] if (r.stderr or r.stdout).strip() else "chạy lại không ra ảnh"],
                          "dau_vet": kbc.dau_vet(muc, dl)}
                print(f"{ma}: chạy lại LỖI")
                continue
            dl2 = json.loads(moi[-1].read_text(encoding="utf-8"))
        khac = kbc.so_lai(muc, dl, dl2)
        kq[ma] = {"thoi_gian": datetime.now().astimezone().isoformat(timespec="seconds"), "khop": not khac, "khac": khac,
                  "dau_vet": kbc.dau_vet(muc, dl)}
        print(f"{ma}: " + ("khớp" if not khac else "KHÁC: " + "; ".join(khac)))
    f_kq.write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {f_kq}")


def lenh_xac_nhan(srs, ma_list, tl, bang_soat):
    dong = srs.read_text(encoding="utf-8").split("\n")
    loi, da = [], 0
    for ma in ma_list:
        idx = next((i for i, d in enumerate(dong) if d.lstrip().startswith("|") and o_cua(d)
                    and (m := kbc.ID_DONG.search(o_cua(d)[0])) and m.group(0) == ma), None)
        if idx is None:
            loi.append(f"{ma}: không có dòng này trong {srs.name}")
            continue
        bs = Path(bang_soat).resolve() if bang_soat else kbc.tim_bang_soat(dong[idx], srs)
        tls = kbc.doc_tl(bs)
        if tl not in tls:
            loi.append(f"{tl} chưa có trong mục \"Câu trả lời đã nhận\" của {bs}. Ghi câu trả lời của BA bằng ghi-tl.py trước.")
            continue
        _, nguon, ap_dung = tls[tl]
        if ma not in ap_dung:
            loi.append(f"{tl} không áp dụng cho {ma} (cột \"Áp dụng cho\": {ap_dung}). Không ghi \"đã xác nhận\".")
            continue
        ngay = re.search(r"\d{4}-\d{2}-\d{2}", nguon)
        nguoi = re.match(r"^\s*(.+?)\s+trả lời", nguon)
        lien_ket = os.path.relpath(bs, srs.parent).replace(os.sep, "/") + "#" + tl.lower()
        nhan = f"đã xác nhận ({ngay.group(0) if ngay else 'chưa rõ ngày'}, {nguoi.group(1) if nguoi else 'nguồn trong ' + tl}, [{tl}]({lien_ket}))"
        o = o_cua(dong[idx])
        cot = len(o) - 1 if len(o) >= 6 else next((k for k in range(len(o) - 1, 0, -1)
                                                    if re.search(r"đã thấy|suy ra|chưa rõ|theo tài liệu", o[k])), len(o) - 1)
        cu = o[cot]
        cu = re.sub(r"\s*·?\s*đã xác nhận\s*\((?:[^()]|\([^()]*\))*\)", "", cu)
        cu = re.sub(r"\bsuy ra\b|\bchưa rõ\b", "", cu).strip(" ·")
        o[cot] = (re.sub(r"(đã thấy)", r"\1 · " + nhan.replace("\\", "\\\\"), cu, count=1)
                  if "đã thấy" in cu else (nhan + (" · " + cu if cu else "")))
        dong[idx] = ghep(o)
        da += 1
    if loi:
        print("\n".join("LỖI  " + x for x in loi))
        sys.exit("Không ghi gì.")
    srs.write_text("\n".join(dong), encoding="utf-8", newline="\n")
    print(f"Đã ghi \"đã xác nhận\" theo {tl} cho {da} dòng.")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True)
    a = sub.add_parser("xem"); a.add_argument("anh", nargs="+")
    a = sub.add_parser("dien"); a.add_argument("srs")
    a = sub.add_parser("chay-lai"); a.add_argument("srs"); a.add_argument("--ma", default="")
    a.add_argument("--cho-phep-nhap-sai", action="store_true")
    a = sub.add_parser("xac-nhan"); a.add_argument("srs"); a.add_argument("--ma", required=True)
    a.add_argument("--tl", required=True); a.add_argument("--bang-soat")
    g = ap.parse_args()
    if g.lenh == "xem":
        lenh_xem(g.anh)
    elif g.lenh == "dien":
        lenh_dien(tim_srs(g.srs))
    elif g.lenh == "chay-lai":
        lenh_chay_lai(tim_srs(g.srs), {x.strip() for x in g.ma.split(",") if x.strip()}, g.cho_phep_nhap_sai)
    else:
        lenh_xac_nhan(tim_srs(g.srs), [x.strip() for x in g.ma.split(",") if x.strip()], g.tl.strip().upper(), g.bang_soat)


if __name__ == "__main__":
    main()
