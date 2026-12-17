"""Ecommerce Lite · Đăng nhập · TC-009: Hiện form đăng nhập khi bấm Back hoặc mở lại địa chỉ trong ứng dụng sau khi đăng xuất.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Đăng nhập rồi đăng xuất nên khai invalidates_sessions.
"""
from login_common import TIEU_DE_FORM, kiem_o_form, vao_cua_hang

CASE_INFO = {"code": "TC-009", "title": "Hiện form đăng nhập khi bấm Back hoặc mở lại địa chỉ trong ứng dụng sau khi đăng xuất",
             "accounts": [], "invalidates_sessions": ["SHOPPER"]}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1
    ctx.click("Profile")                                    # Bước 2: mở #profile
    ctx.precondition("đã mở trang Profile", ctx.has_text("My profile") and ctx.current_url().endswith("#profile"))
    ctx.click("Sign out")                                   # Bước 3
    ctx.precondition("đã về form sau khi đăng xuất", ctx.has_text(TIEU_DE_FORM))
    ctx.go_back()                                           # Bước 4: nút Back
    dia_chi = ctx.current_url()
    ctx.check_main("Bước 4: địa chỉ về #profile", dia_chi.endswith("#profile"), expected="địa chỉ kết thúc bằng #profile",
                   seen=f"địa chỉ: {dia_chi}")
    kiem_o_form(ctx, "Bước 4")
    ctx.screenshot("sau-back")
    ctx.open_route("#my-orders")                            # Bước 5
    kiem_o_form(ctx, "Bước 5")
    ctx.open_route("#dashboard")                            # Bước 6
    kiem_o_form(ctx, "Bước 6")
    ctx.screenshot("mo-dashboard-sau-dang-xuat")
