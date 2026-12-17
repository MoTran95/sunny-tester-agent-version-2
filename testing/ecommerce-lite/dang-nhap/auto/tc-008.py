"""Ecommerce Lite · Đăng nhập · TC-008: Về form đăng nhập và báo đã đăng xuất khi bấm Sign out.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Dùng phiên đã lưu của SHOPPER; đăng xuất làm mất phiên máy chủ nên runner xóa phiên đã lưu sau ca. Không chứa mật khẩu.
"""
from login_common import CUA_HANG, kiem_o_form

CASE_INFO = {
    "code": "TC-008",
    "title": "Về form đăng nhập và báo đã đăng xuất khi bấm Sign out",
    "accounts": ["SHOPPER"],
    "invalidates_sessions": ["SHOPPER"],
}


def run(ctx):
    ctx.goto("/")                                           # Bước 1 và 2: đã đăng nhập sẵn bằng phiên đã lưu
    ctx.wait_text(CUA_HANG)
    tb = ctx.watch_texts(["You have been signed out."])
    kq = ctx.expect_api("POST", "/api/auth/logout", lambda: ctx.click("Sign out"))   # Bước 3
    ctx.check_seen("You have been signed out.", tb, "Bước 3", title="Bước 3: hiện thông báo You have been signed out.")
    kiem_o_form(ctx, "Bước 4")                              # Bước 4: nhìn màn hình và tab Network
    ctx.screenshot("sau-dang-xuat")
    ctx.check_equal("Bước 4: ô email trống", ctx.field_value("Login email"), "")
    ctx.check_equal("Bước 4: ô mật khẩu trống (số ký tự)", ctx.field_length("Login password"), 0)
    ctx.check_status("Bước 4: Network có POST /api/auth/logout trả 200", kq, 200)
    ctx.check_status("Bước 4: sau đăng xuất /api/me trả 401", ctx.api_get("/api/me"), 401, main=False)
