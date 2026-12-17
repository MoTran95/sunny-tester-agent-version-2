"""Hàm dùng chung cho các ca tự động của tính năng Đăng nhập (Ecommerce Lite). Không chứa mật khẩu.

Viết lại 2026-12-17: chỉ dùng hàm của thư viện, nên mọi thao tác đều đợi trang xử lý xong như người thật, không chờ theo số giây.
- Trang kiểm phiên (GET /api/me) rồi vẽ lại form; thư viện đợi việc đó xong rồi mới gõ.
- Khung "Customer training login" hiện mật khẩu mẫu: mọi ảnh tự che khung này (`screenshot_hide` trong auto-config.json),
  ô mật khẩu luôn được che kể cả khi bấm Show.
"""
EMAIL = "shopper@sunny.test"
TIEU_DE_FORM = "Sign in to your workspace"
CUA_HANG = "WELCOME, SUNNY"
LOI_SAI = "Email or password is incorrect."
DANG_NHAP_API = "/api/auth/login"


def mo_form(ctx):
    """Mở trang chủ khi chưa đăng nhập và đợi form đăng nhập hiện, trang xử lý xong."""
    ctx.goto("/")
    ctx.wait_text(TIEU_DE_FORM)
    ctx.wait_settled()


def vao_cua_hang(ctx):
    """Điều kiện trước: đăng nhập đúng bằng SHOPPER (mật khẩu do thư viện đọc từ .env) và đợi vào cửa hàng."""
    mo_form(ctx)
    ctx.sign_in("SHOPPER")
    ctx.wait_text(CUA_HANG)
    ctx.wait_settled()


def kiem_o_form(ctx, buoc, account=None):
    """Đang ở form đăng nhập (chỉ kiểm điều CÓ hiện): tiêu đề form và nút Sign in."""
    ctx.check_text(TIEU_DE_FORM, buoc, title=f"{buoc}: hiện form đăng nhập", seconds=10, account=account)
    ctx.check_visible("button", "Sign in", f"{buoc}: có nút Sign in (đang ở form, chưa vào cửa hàng)", account=account)


def kiem_vao_cua_hang(ctx, buoc, account=None):
    """Đã vào cửa hàng (chỉ kiểm điều CÓ hiện): lời chào của cửa hàng và nút Sign out."""
    ctx.check_text(CUA_HANG, buoc, match="loose", seconds=15, title=f"{buoc}: vào cửa hàng, hiện {CUA_HANG}", account=account)
    ctx.check_visible("button", "Sign out", f"{buoc}: có nút Sign out (đã đăng nhập, rời form)", account=account)


def vien_o(ctx, nhan):
    """Màu viền của ô `nhan` lúc này (đọc sau khi trang xử lý xong). `red`: viền có sắc đỏ rõ (đỏ hơn hẳn xanh lá, xanh dương)."""
    color = ctx.field_style(nhan, "border-top-color")
    so = [int(x) for x in color[color.find("(") + 1:color.find(")")].split(",")[:3]]
    return {"color": color, "red": so[0] >= 150 and so[0] - max(so[1], so[2]) >= 80}
