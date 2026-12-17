"""Ecommerce Lite · Đăng nhập · TC-006: Báo lỗi ở ô mật khẩu và không gửi yêu cầu khi bỏ trống mật khẩu.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Email `abc` chỉ để có chữ trong ô; ca không kiểm gì về ô email.
"""
from login_common import DANG_NHAP_API, mo_form

CASE_INFO = {"code": "TC-006", "title": "Báo lỗi ở ô mật khẩu và không gửi yêu cầu khi bỏ trống mật khẩu", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.fill("Login email", "abc")                          # Bước 2
    ctx.press("Login password", "Enter")                    # Bước 3 và 4: để trống mật khẩu, nhấn Enter
    ctx.check_field_error("Login password", "Enter your password.", "Bước 5")
    ctx.screenshot("bo-trong-mat-khau")
    ctx.check_manual("Bước 5: Network không có yêu cầu POST /api/auth/login", "xem tab Network trong video lúc nhấn gửi",
                     seen_wrong=bool(ds.statuses), seen=f"trang đã gửi {len(ds.statuses)} yêu cầu POST /api/auth/login: {ds.statuses}")
