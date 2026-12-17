"""Ecommerce Lite · Đăng nhập · TC-014: Chỉ gửi một yêu cầu đăng nhập khi bấm Sign in nhiều lần liên tiếp rất nhanh.

Ngày viết: 2026-11-20; viết lại 2026-12-17 chỉ bằng hàm của thư viện (đợi trang như người thật, không chờ theo số giây,
mỗi ý ghi mong đợi và điều thấy). Nguồn: testing/ecommerce-lite/dang-nhap/test-case.md. Mật khẩu do nút Use customer của trang điền. Không chứa mật khẩu.
"""
from login_common import DANG_NHAP_API, kiem_vao_cua_hang, mo_form

CASE_INFO = {"code": "TC-014", "title": "Chỉ gửi một yêu cầu đăng nhập khi bấm Sign in nhiều lần liên tiếp rất nhanh", "accounts": []}


def run(ctx):
    mo_form(ctx)                                            # Bước 1
    ds = ctx.watch_api("POST", DANG_NHAP_API)
    ctx.click("Use customer")                               # Bước 2
    nut = ctx.watch_button("Sign in")
    ctx.click("Sign in", count=3)                           # Bước 3: ba lần bấm liên tiếp rất nhanh
    ctx.check_seen("Signing in…", [s["text"] for s in nut], "Bước 3", title="Bước 3: nút hiện Signing in…")
    trang_thai = "; ".join(f"{s['text']} ({'vô hiệu' if s['disabled'] else 'bấm được'})" for s in nut)
    ctx.check_main("Bước 3: nút bị vô hiệu hóa sau lần bấm đầu", any(s["disabled"] for s in nut[1:]),
                   expected="nút Sign in bị vô hiệu hóa sau khi bấm", seen=f"các trạng thái của nút: {trang_thai}")
    kiem_vao_cua_hang(ctx, "Bước 4")                        # Bước 4: chờ vài giây, đếm yêu cầu login
    ctx.screenshot("sau-khi-bam-nhieu-lan")
    ctx.check_equal("Bước 4: chỉ có 1 yêu cầu POST /api/auth/login", len(ds.statuses), 1)
