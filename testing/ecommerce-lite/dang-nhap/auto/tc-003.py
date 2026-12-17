"""Ecommerce Lite · Đăng nhập · TC-003: Hiện "Email or password is incorrect." khi nhập email không tồn tại.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Cố ý sai 1 lần (email không có thật, mật khẩu mẫu do thư viện đọc từ .env). Không chứa mật khẩu.
"""
from login_common import DANG_NHAP_API, LOI_SAI, kiem_o_form, mo_form

CASE_INFO = {"code": "TC-003", "title": "Hiện thông báo lỗi khi nhập email không tồn tại",
             "accounts": [], "ready_account": "SHOPPER", "wrong_attempts": 1}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2
    # Bước 3 và 4: email không tồn tại (mật khẩu mẫu đúng), nhấn Enter; thư viện gửi đúng một lần
    ctx.submit_login("khongtontai@sunny.test", password_of="SHOPPER", expect_success=False, via="enter_in_password")
    ctx.check_text(LOI_SAI, "Bước 5")                       # Bước 5: nhìn màn hình và tab Network
    ctx.screenshot("email-khong-ton-tai")
    ctx.check_equal("Bước 5: Network có POST /api/auth/login trả 401", ds.statuses, [401])
    kiem_o_form(ctx, "Bước 5")
    ctx.check_equal("Bước 5: ô email giữ chữ vừa nhập", ctx.field_value("Login email"), "khongtontai@sunny.test")
    con = ctx.field_length("Login password")
    ctx.check_main("Bước 5: ô mật khẩu vẫn còn nội dung", con > 0,
                   expected="ô mật khẩu còn nội dung", seen=f"ô mật khẩu có {con} ký tự")
