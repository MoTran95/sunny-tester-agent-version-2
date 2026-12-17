"""Ecommerce Lite · Đăng nhập · TC-016: Hệ thống trả đúng thông tin người đang đăng nhập khi xem /api/me sau đăng nhập.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Chỉ đọc (GET) bằng phiên đăng nhập của trang.
"""
from login_common import EMAIL, vao_cua_hang

CASE_INFO = {"code": "TC-016", "title": "Hệ thống trả đúng thông tin người đang đăng nhập khi xem /api/me sau đăng nhập", "accounts": []}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1
    me = ctx.api_get("/api/me")                             # Bước 2 và 3: gọi bằng phiên đăng nhập của trang
    ctx.check_status("Bước 4: mã trạng thái 200", me, 200)  # Bước 4: đọc kết quả
    ctx.check_json("Bước 4: user có email shopper@sunny.test, name Sunny Shopper, role Customer", me,
                   {"user.email": EMAIL, "user.name": "Sunny Shopper", "user.role": "Customer"})
    ctx.check_types("Bước 4: user có id và workspaceId", me, {"user.id": "non-empty", "user.workspaceId": "non-empty"})
