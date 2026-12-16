"""Ecommerce Lite · Đăng nhập · TC-016: Hệ thống trả đúng thông tin người đang đăng nhập khi xem /api/me sau đăng nhập.

Ngày viết: 2026-11-20; viết lại bằng hàm dùng chung 2026-12-16. Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Chỉ đọc (GET).
"""
from login_common import EMAIL, vao_cua_hang

CASE_INFO = {"code": "TC-016", "title": "Hệ thống trả đúng thông tin người đang đăng nhập khi xem /api/me sau đăng nhập", "accounts": []}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1
    me = ctx.api_get("/api/me")                             # Bước 2 và 3: gọi bằng phiên đăng nhập của trang
    ctx.screenshot("cua-hang-truoc-khi-goi-api")
    ctx.check_status("Bước 4: mã trạng thái 200", me, 200)
    ctx.check_json("Bước 4: user có email shopper@sunny.test, name Sunny Shopper, role Customer", me,
                   {"user.email": EMAIL, "user.name": "Sunny Shopper", "user.role": "Customer"})
    ctx.check_minor("Bước 4: user có id và workspaceId", bool(me.get("user.id")) and bool(me.get("user.workspaceId")))
