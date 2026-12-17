"""Ecommerce Lite · Đăng nhập · TC-001: Hiện form đăng nhập khi mở trang chủ lúc chưa đăng nhập.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Không chứa mật khẩu.
"""
from login_common import TIEU_DE_FORM, mo_form

CASE_INFO = {
    "code": "TC-001",
    "title": "Hiện form đăng nhập khi mở trang chủ lúc chưa đăng nhập",
    "accounts": [],
}


def run(ctx):
    mo_form(ctx)                                            # Bước 1: mở trang khi chưa đăng nhập
    ctx.screenshot("form-dang-nhap")                        # Bước 2: nhìn màn hình hiện ra
    ctx.check_visible("field", "Login email", "Bước 2: có ô email")
    ctx.check_visible("field", "Login password", "Bước 2: có ô mật khẩu")
    ctx.check_visible("button", "Sign in", "Bước 2: có nút Sign in")
    ctx.check_text(TIEU_DE_FORM, "Bước 2", title="Bước 2: vẫn ở form đăng nhập (không vào thẳng cửa hàng)")
    for kind, name in (("button", "Create account"), ("button", "Remember me on this device"), ("button", "Show password"),
                       ("button", "Forgot password?")):
        ctx.check_visible(kind, name, f"Bước 2: có {name}")
    # SRS chụp lại 2026-12-17 (LOGIN-S01-AC01): ghi đủ chữ đang hiện lúc vừa mở trang
    ctx.check_text("WELCOME BACK", "Bước 2", match="loose", title="Bước 2: hiện WELCOME BACK")
    ctx.check_text("Customer training login", "Bước 2", title="Bước 2: có khung Customer training login")
    ctx.check_visible("button", "Use customer", "Bước 2: có nút Use customer")
    ctx.check_texts(["Email address", "Password"], "Bước 2: có nhãn ô Email address và Password")
