"""Ecommerce Lite · Đăng nhập · TC-015: Đăng nhập thành công khi nhập đúng sau 3 lần đăng nhập sai liên tiếp.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Cố ý sai đúng 3 lần (trần của dự án là 10, cộng dồn). Mật khẩu do thư viện đọc từ .env. Không chứa mật khẩu.
"""
from login_common import DANG_NHAP_API, EMAIL, LOI_SAI, kiem_vao_cua_hang, mo_form

CASE_INFO = {"code": "TC-015", "title": "Đăng nhập thành công khi nhập đúng sau 3 lần đăng nhập sai liên tiếp",
             "accounts": [], "ready_account": "SHOPPER", "wrong_attempts": 3}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2: lần sai thứ 1, email không tồn tại
    ctx.submit_login("khongtontai@sunny.test", password_of="SHOPPER", expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 2", title="Bước 2: lần sai thứ 1 hiện Email or password is incorrect.")
    ctx.check_equal("Bước 2: lần sai thứ 1, POST /api/auth/login trả 401", ds.statuses, [401])
    ctx.reload()                                            # Bước 3: tải lại trang, lần sai thứ 2 (mật khẩu sai)
    ctx.submit_login(EMAIL, "Sai@Matkhau1", expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 3", title="Bước 3: lần sai thứ 2 hiện Email or password is incorrect.")
    ctx.check_equal("Bước 3: lần sai thứ 2, POST /api/auth/login trả 401", ds.statuses, [401, 401])
    ctx.click("Use customer")                               # Bước 4: lần sai thứ 3, mật khẩu đúng thêm dấu cách cuối
    ctx.submit_login(EMAIL, password_of="SHOPPER", variant="trailing_space", expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 4", title="Bước 4: lần sai thứ 3 hiện Email or password is incorrect.")
    ctx.check_equal("Bước 4: lần sai thứ 3, POST /api/auth/login trả 401", ds.statuses, [401, 401, 401])
    ctx.screenshot("lan-sai-thu-3")
    ctx.click("Use customer")                               # Bước 5: Use customer trả về email và mật khẩu đúng, bấm Sign in
    ctx.click("Sign in")
    kiem_vao_cua_hang(ctx, "Bước 6")                        # Bước 6: không bị khóa
    ctx.screenshot("dang-nhap-dung-sau-3-lan-sai")
    ctx.check_equal("Bước 6: lần đăng nhập đúng, POST /api/auth/login trả 200", ds.statuses, [401, 401, 401, 200])
