"""Ecommerce Lite · Đăng nhập · TC-019: Hiện thông báo khôi phục mật khẩu bị tắt khi bấm Forgot password?.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Không chứa mật khẩu.
"""
from login_common import TIEU_DE_FORM, mo_form

CASE_INFO = {"code": "TC-019", "title": "Hiện thông báo khôi phục mật khẩu bị tắt khi bấm Forgot password?", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    truoc = ctx.current_url()
    ctx.click("Forgot password?")                           # Bước 2
    # Bước 3: thông báo ở góc dưới bên phải là toast tự ẩn sau vài giây (brief=True)
    ctx.check_text("Password recovery is disabled in the training environment.", "Bước 3", brief=True)
    ctx.screenshot("quen-mat-khau")
    ctx.check_equal("Bước 3: không chuyển trang (địa chỉ giữ nguyên)", ctx.current_url(), truoc)
    ctx.check_text(TIEU_DE_FORM, "Bước 3", title="Bước 3: vẫn ở form đăng nhập")
