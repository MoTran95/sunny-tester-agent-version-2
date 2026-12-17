"""Ecommerce Lite · Đăng nhập · TC-018: Hiện mật khẩu thành chữ khi bấm Show và ẩn lại khi bấm Hide.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Gõ chuỗi thử Demo-1234 (theo SRS chụp lại 2026-12-17), không dùng mật khẩu thật. Ô mật khẩu luôn bị che trong ảnh, kể cả lúc đang hiện chữ; kiểm bằng thuộc tính type.
"""
from login_common import mo_form

CASE_INFO = {"code": "TC-018", "title": "Hiện mật khẩu thành chữ khi bấm Show và ẩn lại khi bấm Hide", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ctx.fill("Login password", "Demo-1234")                 # Bước 2: chuỗi thử, không phải mật khẩu thật
    ctx.precondition("ô mật khẩu đang ẩn và có nội dung",
                     ctx.field_type("Login password") == "password" and ctx.field_length("Login password") > 0)
    ctx.click("Show password")                              # Bước 3: bấm Show
    ctx.check_equal("Bước 3: ô mật khẩu hiện rõ Demo-1234 (type)", ctx.field_type("Login password"), "text")
    ctx.check_equal("Bước 3: nút đổi thành Hide", ctx.button_text("Hide password"), "Hide")
    ctx.click("Hide password")                              # Bước 4: bấm Hide
    ctx.check_equal("Bước 4: ô mật khẩu ẩn lại (type)", ctx.field_type("Login password"), "password")
    ctx.check_equal("Bước 4: nút trở về Show", ctx.button_text("Show password"), "Show")
    ctx.screenshot("mat-khau-da-an-lai")
