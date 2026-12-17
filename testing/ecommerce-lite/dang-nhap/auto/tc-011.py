"""Ecommerce Lite · Đăng nhập · TC-011: Không đăng nhập được khi mật khẩu đúng nhưng thêm một khoảng trắng ở cuối.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Cố ý sai 1 lần; mật khẩu do thư viện đọc từ .env. Không chứa mật khẩu.
"""
from login_common import DANG_NHAP_API, EMAIL, LOI_SAI, kiem_o_form, mo_form

CASE_INFO = {"code": "TC-011", "title": "Không đăng nhập được khi mật khẩu đúng nhưng thêm một khoảng trắng ở cuối",
             "accounts": [], "ready_account": "SHOPPER", "wrong_attempts": 1}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2
    # Bước 3 và 4: mật khẩu đúng thêm một dấu cách cuối, nhấn Enter
    ctx.submit_login(EMAIL, password_of="SHOPPER", variant="trailing_space", expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 5")                       # Bước 5
    ctx.screenshot("mat-khau-them-dau-cach")
    ctx.check_equal("Bước 5: Network có POST /api/auth/login trả 401", ds.statuses, [401])
    kiem_o_form(ctx, "Bước 5")
