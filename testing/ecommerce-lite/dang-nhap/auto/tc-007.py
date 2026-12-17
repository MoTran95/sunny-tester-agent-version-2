"""Ecommerce Lite · Đăng nhập · TC-007: Vẫn đăng nhập và vào lại cửa hàng khi tải lại trang sau khi đã đăng nhập.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Dùng phiên đã lưu của SHOPPER (auto_login.py). Không chứa mật khẩu.
"""
from login_common import CUA_HANG, kiem_vao_cua_hang

CASE_INFO = {
    "code": "TC-007",
    "title": "Vẫn đăng nhập và vào lại cửa hàng khi tải lại trang sau khi đã đăng nhập",
    "accounts": ["SHOPPER"],
}


def run(ctx):
    ctx.goto("/")                                           # Bước 1: đã đăng nhập sẵn bằng phiên đã lưu
    ctx.wait_text(CUA_HANG)
    tw = ctx.watch_texts(["Loading your store…", "Sign in to your workspace"])
    ctx.reload()                                            # Bước 2: tải lại trang (F5)
    kiem_vao_cua_hang(ctx, "Bước 3")                        # Bước 3: nhìn màn hình
    ctx.screenshot("cua-hang-sau-tai-lai")
    thu_tu = " → ".join(tw) or "(không có chữ nào trong hai chữ đang theo dõi)"
    ctx.check_main("Bước 3: trong lúc tải lại không lúc nào hiện form đăng nhập", "Sign in to your workspace" not in tw,
                   expected="không lúc nào hiện form đăng nhập; hiện Loading your store… rồi vào cửa hàng",
                   seen=f"thứ tự chữ hiện ra sau khi tải lại: {thu_tu}, rồi vào cửa hàng")
    ctx.check_seen("Loading your store…", tw, "Bước 3", main=False, title="Bước 3: hiện Loading your store… rồi mới vào cửa hàng")
    ctx.check_status("Bước 3: /api/me trả 200 (vẫn đăng nhập)", ctx.api_get("/api/me"), 200, main=False)
