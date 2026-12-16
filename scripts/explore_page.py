#!/usr/bin/env python3
"""Khám phá một trang (CHỈ ĐỌC) để viết test case và script ca: trang gọi API nào (kèm tên trường và kiểu dữ liệu),
có vùng, ô, nút, bảng nào, tên nào trùng, khổ điện thoại mất ô/nút nào, và gợi ý hàm ctx tương ứng.

Dùng phiên đã lưu bởi scripts/auto_login.py, không đọc mật khẩu, không bấm, không điền, không gửi yêu cầu nào ngoài những gì trang tự gửi.
Không in chữ trong ô, giá trị JSON hay đoạn văn trên trang; chuỗi giống mật khẩu, token, email được che.

    python -X utf8 scripts/explore_page.py / --account <MÃ>
    python -X utf8 scripts/explore_page.py / --no-login                  # trang công khai (form đăng nhập)
    python -X utf8 scripts/explore_page.py /orders --account <MÃ> --wait-text "Đơn hàng"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _venv  # noqa: E402

_venv.ensure_playwright()  # chưa có Playwright thì tự chạy lại bằng venv của repo
from test_automation import explore  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

if __name__ == "__main__":
    sys.exit(explore.main())
