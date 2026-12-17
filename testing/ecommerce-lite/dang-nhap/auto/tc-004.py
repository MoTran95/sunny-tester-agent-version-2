"""Ecommerce Lite · Đăng nhập · TC-004: Hiện "Email or password is incorrect." khi email đúng nhưng mật khẩu sai.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Cố ý nhập sai ĐÚNG 1 lần bằng chuỗi giả của test case; thư viện đếm vào bộ đếm sai. Không chứa mật khẩu thật.
"""
from login_common import DANG_NHAP_API, EMAIL, LOI_SAI, kiem_o_form, mo_form

MAT_KHAU_GIA = "Sai@Matkhau1"   # chuỗi giả ghi trong test case, không phải mật khẩu thật

CASE_INFO = {
    "code": "TC-004",
    "title": "Hiện thông báo lỗi khi email đúng nhưng mật khẩu sai",
    "accounts": [],
    "ready_account": "SHOPPER",
    "wrong_attempts": 1,
}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    # Bước 2 đến 4: email đúng, mật khẩu sai (chuỗi giả), nhấn Enter; thư viện gửi đúng một lần
    ctx.submit_login(EMAIL, MAT_KHAU_GIA, expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 5")                       # Bước 5
    ctx.screenshot("sai-mat-khau")
    ctx.check_equal("Bước 5: Network có POST /api/auth/login trả 401", ds.statuses, [401])
    kiem_o_form(ctx, "Bước 5")
    ctx.check_equal("Bước 5: ô mật khẩu giữ nguyên nội dung (số ký tự)", ctx.field_length("Login password"), len(MAT_KHAU_GIA))
