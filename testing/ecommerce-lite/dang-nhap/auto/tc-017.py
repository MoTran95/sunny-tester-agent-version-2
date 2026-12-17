"""Ecommerce Lite · Đăng nhập · TC-017: Hiện form đăng nhập ở tab 1 khi chuyển trang sau khi đã đăng xuất ở tab 2.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Hai tab cùng một phiên trình duyệt (cùng cookie).
"""
from login_common import CUA_HANG, TIEU_DE_FORM, kiem_o_form, vao_cua_hang

CASE_INFO = {"code": "TC-017", "title": "Hiện form đăng nhập ở tab 1 khi chuyển trang sau khi đã đăng xuất ở tab 2",
             "accounts": [], "invalidates_sessions": ["SHOPPER"]}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1: tab 1 đã đăng nhập
    tab2 = ctx.new_tab("/")                                 # Bước 2: tab 2 cùng địa chỉ, vẫn đăng nhập
    try:
        ctx.precondition("tab 2 vẫn đăng nhập", ctx.has_text(CUA_HANG, 20, match="loose", account=tab2))
        ctx.click("Sign out", account=tab2)                 # Bước 3: đăng xuất ở tab 2
        ctx.precondition("tab 2 đã về form đăng nhập", ctx.has_text(TIEU_DE_FORM, account=tab2))
    finally:
        tab2.close()
    ctx.page.bring_to_front()                               # Bước 4: về tab 1, sửa địa chỉ thành #my-orders
    ctx.open_route("#my-orders")
    kiem_o_form(ctx, "Bước 5")                              # Bước 5: nhìn màn hình tab 1
    ctx.screenshot("tab-1-sau-khi-chuyen-trang")
