#!/usr/bin/env python3
"""Ghi (hoặc sửa) mục `## Trạng thái` trong file bug theo điều người dùng chốt; báo cáo tổng kết đọc mục này.

Mặc định chỉ in bản xem trước; thêm --ghi mới sửa file. Không tự suy ra trạng thái: người dùng nói Đóng / Mở lại thì mới ghi.
Công cụ của team vẫn là bản chính thức; mục này là bản ghi lại trong kho để báo cáo tổng kết và tong-hop-retest.py đọc.

Ví dụ (từ gốc repo):
    python -X utf8 .claude/skills/lap-ke-hoach-retest/scripts/dat-trang-thai-bug.py testing/<slug>/<tính-năng>/bug/BUG-001.md --trang-thai "Mở lại" --build 1.3.1
    ... --trang-thai Đóng --build 1.3.2 --ghi-chu "đã re-test đủ 3 tài khoản" --ghi

Trạng thái hợp lệ: Mở (bug mới), Chờ re-test (Dev báo đã sửa), Mở lại, Đóng (đã sửa, re-test đạt), Hoãn (để bản sau, cần --ghi-chu),
Từ chối (không phải lỗi: BA/PO xác nhận hệ thống làm đúng hoặc test case sai, cần --ghi-chu), Trùng (cần --trung BUG-nnn).
Mục được đặt ngay trước `## Lịch sử re-test` nếu có, không thì cuối file; đã có mục `## Trạng thái` thì thay tại chỗ.
Sau khi ghi: chạy `python -X utf8 scripts/build_docs.py --all` (sinh lại trang bug và test summary).
"""
import argparse
import datetime
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from test_automation import ngon_ngu  # noqa: E402  bug viết tiếng Anh (hướng 2)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STATUSES = ("Mở", "Chờ re-test", "Mở lại", "Đóng", "Hoãn", "Từ chối", "Trùng")


def build_section(status, day, build, note, english=False):
    if english:  # bug viết tiếng Anh (hướng 2): ghi nhãn tiếng Anh; --ghi-chu nên viết tiếng Anh
        detail = f"Date {day}" + (f", build {build}" if build else ", no build number yet") + (f". {note.strip().rstrip('.')}" if note else "") + "."
        return f"## Status\n**{ngon_ngu.label(status, True)}.** {detail}\n"
    detail = f"Ngày {day}" + (f", build {build}" if build else ", chưa có số build") + (f". {note.strip().rstrip('.')}" if note else "") + "."
    return f"## Trạng thái\n**{status}.** {detail}\n"


def apply(text, section):
    """Thay mục `## Trạng thái` có sẵn, hoặc chèn trước `## Lịch sử re-test`, hoặc thêm cuối file."""
    lines = text.rstrip("\n").split("\n")
    start = next((i for i, l in enumerate(lines) if l.strip() in ("## Trạng thái", "## Status")), None)
    new = section.rstrip("\n").split("\n")
    if start is not None:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        tail = lines[end:]
        return "\n".join(lines[:start] + new + ([""] + tail if tail else [])) + "\n"
    at = next((i for i, l in enumerate(lines) if l.strip() in ("## Lịch sử re-test", "## Re-test history")), None)
    if at is not None:
        return "\n".join(lines[:at] + new + [""] + lines[at:]) + "\n"
    return "\n".join(lines + [""] + new) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Ghi trạng thái bug do người dùng chốt")
    ap.add_argument("bug", help="file BUG-nnn.md")
    ap.add_argument("--trang-thai", required=True, choices=STATUSES)
    ap.add_argument("--build", help="số build lúc chốt (bỏ trống nếu chưa có)")
    ap.add_argument("--ngay", default=datetime.date.today().isoformat(), help="YYYY-MM-DD (mặc định hôm nay)")
    ap.add_argument("--ghi-chu", help="một câu ngắn, ví dụ lý do mở lại; bắt buộc với Hoãn và Từ chối (lý do, ai chốt)")
    ap.add_argument("--trung", help="với Trùng: mã bug gốc, ví dụ BUG-002")
    ap.add_argument("--ghi", action="store_true", help="ghi vào file (không có thì chỉ xem trước)")
    args = ap.parse_args()

    path = Path(args.bug)
    if not path.exists() or not re.fullmatch(r"BUG-\d+\.md", path.name):
        print(f"Cần đường dẫn file bug dạng BUG-nnn.md, không tìm thấy: {path}")
        return 1
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.ngay):
        print("--ngay phải dạng YYYY-MM-DD")
        return 1
    if args.trang_thai == "Trùng":
        if not args.trung or not re.fullmatch(r"BUG-\d+", args.trung):
            print("Trùng cần --trung BUG-nnn (mã bug gốc).")
            return 1
        args.ghi_chu = f"Trùng với {args.trung}" + (f"; {args.ghi_chu.strip()}" if args.ghi_chu else "")
    if args.trang_thai in ("Từ chối", "Hoãn") and not (args.ghi_chu and len(args.ghi_chu.strip()) >= 15):
        print(f"{args.trang_thai} cần --ghi-chu nêu lý do và ai chốt (ví dụ: BA xác nhận form được hiện khi tải lại; để sửa ở bản 2.0).")
        return 1
    old = path.read_text(encoding="utf-8")
    section = build_section(args.trang_thai, args.ngay, args.build, args.ghi_chu, ngon_ngu.is_english(old))
    new = apply(old, section)
    print(f"{path.name}: mục sẽ ghi:\n\n{section}")
    if new == old:
        print("(Không đổi gì: mục đã đúng như vậy.)")
        return 0
    if not args.ghi:
        print("Chỉ xem trước. Đúng rồi thì chạy lại thêm --ghi, rồi build_docs.py --all.")
        return 0
    path.write_text(new, encoding="utf-8")
    print(f"Đã ghi vào {path}. Chạy tiếp: python -X utf8 scripts/build_docs.py --all")
    return 0


if __name__ == "__main__":
    sys.exit(main())
