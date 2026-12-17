"""Ecommerce Lite · Đăng nhập · TC-005: Báo lỗi ở cả hai ô và không gửi yêu cầu khi bỏ trống email và mật khẩu.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Không gửi yêu cầu nên không tính vào bộ đếm sai.
"""
from login_common import DANG_NHAP_API, mo_form, vien_o

CASE_INFO = {"code": "TC-005", "title": "Báo lỗi ở cả hai ô và không gửi yêu cầu khi bỏ trống email và mật khẩu", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Sign in")                                    # Bước 2 và 3: để trống hai ô, bấm Sign in
    ctx.check_field_error("Login email", "Enter your email address.", "Bước 3")
    ctx.check_field_error("Login password", "Enter your password.", "Bước 3")
    for o in ("Login email", "Login password"):
        mau = vien_o(ctx, o)
        ctx.check_main(f"Bước 3: ô {o} viền đỏ", mau["red"], expected="viền ô màu đỏ",
                       seen=f"màu viền {mau['color']}")
    ctx.screenshot("bo-trong-hai-o")                        # Bước 4
    ctx.check_manual("Bước 4: Network không có yêu cầu POST /api/auth/login", "xem tab Network trong video lúc nhấn gửi",
                     seen_wrong=bool(ds.statuses), seen=f"trang đã gửi {len(ds.statuses)} yêu cầu POST /api/auth/login: {ds.statuses}")
