#!/usr/bin/env python3
"""Ghi NGUYÊN VĂN lời người test báo trong chat (kết quả chạy tay, ghi chú lỗi thô) làm nguồn cho bug và test case.

Vì sao có script: bug do người test tự tìm, hay test case chạy tay, không có kết quả máy ghi. Nguồn duy nhất là lời người
test. Script ghi lời đó vào testing/<dự-án>/<tính-năng>/loi-nguoi-test.json (kèm giờ) để bộ kiểm (scripts/kiem-su-that.py)
biết câu trong bug / ô Trạng thái đến từ đâu, và trang bug / test case ghi rõ "theo lời người test". AI không sửa tay tệp này
(hook chặn). Chỉ chép đúng chữ người test gõ, không tóm, không thêm.

  python -X utf8 scripts/loi-nguoi-test.py ghi <dự-án> <tính-năng> --ve BUG-003 --noi-dung "<nguyên văn người test gõ>"
  python -X utf8 scripts/loi-nguoi-test.py ghi <dự-án> <tính-năng> --ve TC-005 --trang-thai "Không đạt" --noi-dung "<nguyên văn>"
  python -X utf8 scripts/loi-nguoi-test.py xem <dự-án> <tính-năng>
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANG_THAI_TAY = ("Đạt", "Đạt kèm ý phụ sai", "Đạt kèm lỗi đã biết", "Không đạt", "Không kết luận", "Bị chặn")


def tep(du_an, tinh_nang):
    return ROOT / "testing" / du_an / tinh_nang / "loi-nguoi-test.json"


def read_file(du_an, tinh_nang):
    f = tep(du_an, tinh_nang)
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    except ValueError:
        return []


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["ghi", "xem"])
    ap.add_argument("du_an")
    ap.add_argument("tinh_nang")
    ap.add_argument("--ve", default="", help="BUG-xxx hoặc TC-xxx mà lời này nói tới (để trống nếu chưa có mã)")
    ap.add_argument("--trang-thai", default="", help="kết quả người test báo cho TC: " + ", ".join(TRANG_THAI_TAY))
    ap.add_argument("--noi-dung", default="", help="nguyên văn lời người test")
    a = ap.parse_args()
    if not (ROOT / "testing" / a.du_an / a.tinh_nang).is_dir():
        sys.exit(f"Không có thư mục testing/{a.du_an}/{a.tinh_nang}")
    ds = read_file(a.du_an, a.tinh_nang)
    if a.lenh == "xem":
        for x in ds:
            print(f"{x['thoi_gian']}  {x.get('ve') or '-'}  {x.get('trang_thai') or ''}  “{x['noi_dung']}”")
        print(f"{len(ds)} lời người test")
        return
    if not a.noi_dung.strip():
        sys.exit("Cần --noi-dung: chép nguyên văn lời người test trong chat.")
    if a.trang_thai and a.trang_thai not in TRANG_THAI_TAY:
        sys.exit(f"--trang-thai phải là một trong: {', '.join(TRANG_THAI_TAY)}")
    if a.trang_thai and not a.ve.upper().startswith("TC-"):
        sys.exit("--trang-thai đi kèm --ve TC-xxx (kết quả của một test case).")
    ds.append({"thoi_gian": datetime.now().astimezone().isoformat(timespec="seconds"), "ve": a.ve.upper().strip(),
               "trang_thai": a.trang_thai, "noi_dung": a.noi_dung.strip(), "ghi_boi": "loi-nguoi-test.py"})
    tep(a.du_an, a.tinh_nang).write_text(json.dumps(ds, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi lời người test ({a.ve or 'chưa có mã'}): “{a.noi_dung.strip()}”")


if __name__ == "__main__":
    main()
