"""Ecommerce Lite · Đăng nhập · TC-002: Đăng nhập thành công và vào cửa hàng khi nhập đúng email và mật khẩu.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Bấm Use customer để trang tự điền, rồi bấm Sign in đúng một lần như test case. Không chứa mật khẩu.
"""
from login_common import CUA_HANG, DANG_NHAP_API, kiem_vao_cua_hang, mo_form

CASE_INFO = {
    "code": "TC-002",
    "title": "Đăng nhập thành công và vào cửa hàng khi nhập đúng email và mật khẩu",
    "accounts": [],
    "invalidates_sessions": [],
}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2: trang tự điền email và mật khẩu
    nut = ctx.watch_button("Sign in")
    ctx.click("Sign in")                                    # Bước 3: bấm Sign in một lần
    ctx.check_seen("Signing in…", [s["text"] for s in nut], "Bước 3", title="Bước 3: nút đổi thành Signing in…")
    kiem_vao_cua_hang(ctx, "Bước 4")                        # Bước 4: chờ vài giây, nhìn màn hình
    ctx.screenshot("cua-hang-sau-dang-nhap")
    ctx.check_texts(["Shop", "My orders", "Profile", "Bag"], "Bước 4: có các mục Shop, My orders, Profile, Bag")
    ctx.check_equal("Bước 4: Network có đúng một POST /api/auth/login trả 200", ds.statuses, [200])
