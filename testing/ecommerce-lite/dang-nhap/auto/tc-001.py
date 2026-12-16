"""Ecommerce Lite · Đăng nhập · TC-001: Hiện form đăng nhập khi mở trang chủ lúc chưa đăng nhập.

Ngày viết: 2026-11-20; viết lại bằng hàm dùng chung 2026-12-16. Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md.
Không chứa mật khẩu. Khung "Customer training login" hiện mật khẩu mẫu trên trang nên được làm mờ trước khi chụp ảnh.
"""
from login_common import che, mo_form

CASE_INFO = {
    "code": "TC-001",
    "title": "Hiện form đăng nhập khi mở trang chủ lúc chưa đăng nhập",
    "accounts": [],
}


def run(ctx):
    mo_form(ctx)                                            # Bước 1: mở trang khi chưa đăng nhập
    che(ctx)
    ctx.screenshot("form-dang-nhap")                        # Bước 2: nhìn màn hình hiện ra
    ctx.check_visible("field", "Login email", "Bước 2: có ô email")
    ctx.check_visible("field", "Login password", "Bước 2: có ô mật khẩu")
    ctx.check_visible("button", "Sign in", "Bước 2: có nút Sign in")
    ctx.check_text("WELCOME, SUNNY", "Bước 2", absent=True, seconds=1, title="Bước 2: không vào thẳng cửa hàng")
    for kind, name in (("button", "Create account"), ("button", "Remember me on this device"), ("button", "Show password"), ("button", "Forgot password?")):
        ctx.check_visible(kind, name, f"Bước 2: có {name}", main=False)
