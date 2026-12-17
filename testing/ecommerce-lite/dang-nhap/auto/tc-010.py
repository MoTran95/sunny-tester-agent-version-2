"""Ecommerce Lite · Đăng nhập · TC-010: Trả lỗi 403 khi Customer gọi API quản trị /api/dashboard.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Chỉ đọc (GET) bằng phiên đăng nhập của trang, như gõ fetch trong Console; không đổi dữ liệu.
"""
from login_common import vao_cua_hang

CASE_INFO = {"code": "TC-010", "title": "Trả lỗi 403 khi Customer gọi API quản trị /api/dashboard", "accounts": []}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1
    kq = ctx.api_get("/api/dashboard")                      # Bước 2 và 3: gọi bằng phiên đăng nhập của trang
    ctx.check_status("Bước 4: mã trạng thái 403", kq, 403)  # Bước 4: đọc kết quả
    ctx.check_json("Bước 4: nội dung có error FORBIDDEN và message Operations portal access is required.", kq,
                   {"error": "FORBIDDEN", "message": "Operations portal access is required."})
