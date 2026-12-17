"""Ecommerce Lite · Đăng nhập · TC-016: Lời chào hiện đúng tên của người vừa đăng nhập.

Ngày viết: 2026-11-20; viết lại 2026-12-17 theo SRS chụp lại (LOGIN-S01-AC11): kiểm điều người dùng nhìn thấy (lời chào),
không đọc nội dung /api/me. Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Không chứa mật khẩu.
"""
from login_common import CUA_HANG, vao_cua_hang

CASE_INFO = {"code": "TC-016", "title": "Lời chào hiện đúng tên của người vừa đăng nhập", "accounts": []}


def run(ctx):
    vao_cua_hang(ctx)                                       # Bước 1 và 2: mở trang, đăng nhập SHOPPER, chờ vào cửa hàng
    ctx.screenshot("loi-chao-sau-dang-nhap")                # Bước 3: nhìn lời chào
    ctx.check_text(CUA_HANG, "Bước 3", match="loose", title="Bước 3: lời chào là WELCOME, SUNNY (tên của tài khoản vừa đăng nhập)")
