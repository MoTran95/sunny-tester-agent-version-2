"""Ecommerce Lite · Đăng nhập · TC-013: Đăng nhập thành công khi email có khoảng trắng ở đầu và cuối.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Mật khẩu do thư viện đọc từ .env. Không chứa mật khẩu.
"""
from login_common import DANG_NHAP_API, EMAIL, kiem_vao_cua_hang, mo_form

CASE_INFO = {"code": "TC-013", "title": "Đăng nhập thành công khi email có khoảng trắng ở đầu và cuối", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2
    # Bước 3 và 4: một dấu cách, email, một dấu cách; nhấn Enter
    ctx.submit_login(" " + EMAIL + " ", password_of="SHOPPER", expect_success=True, via="enter_in_password")
    kiem_vao_cua_hang(ctx, "Bước 5")                        # Bước 5
    ctx.screenshot("email-co-khoang-trang")
    ctx.check_equal("Bước 5: Network có POST /api/auth/login trả 200", ds.statuses, [200])
