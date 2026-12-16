"""Ecommerce Lite · Đăng nhập · TC-005: Báo lỗi ở cả hai ô và không gửi yêu cầu khi bỏ trống email và mật khẩu.

Ngày viết: 2026-11-20; viết lại bằng hàm dùng chung 2026-12-16. Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md.
Không gửi yêu cầu nên không tính vào bộ đếm sai.
"""
from login_common import che, mo_form

CASE_INFO = {"code": "TC-005", "title": "Báo lỗi ở cả hai ô và không gửi yêu cầu khi bỏ trống email và mật khẩu", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", "/api/auth/login")
    ctx.click("Sign in")                                    # Bước 2 và 3: để trống hai ô, bấm Sign in
    ctx.has_text("Enter your email address.", seconds=8)
    ctx.check_field_error("Login email", "Enter your email address.", "Bước 3")
    ctx.check_field_error("Login password", "Enter your password.", "Bước 3")
    che(ctx)
    ctx.screenshot("bo-trong-hai-o")                        # Bước 4
    ctx.check_equal("Bước 4: Network không có yêu cầu POST /api/auth/login", ds.statuses, [])
