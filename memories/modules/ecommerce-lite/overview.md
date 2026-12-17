# Ecommerce Lite — tổng quan
Đọc khi: đầu tiên khi làm Ecommerce Lite (`.du-an-hien-tai` = ecommerce-lite). Ngày tạo: 2026-11-20.

## Hệ thống
- URL: https://staging-ecommerce-lite.vercel.app/
- Tài khoản test: `SHOPPER` (vai Customer, người dùng đưa 2026-11-20; mật khẩu trong `.env`, khóa `ECOMMERCE_LITE_`). Chưa có tài khoản quản trị (Admin) — không dùng tài khoản lộ trong mã giao diện khi người dùng chưa đưa.
- Là sân luyện test ("Sunny Commerce · Training environment"), SPA đổi trang bằng `#hash`, API `/api/...`. Hai cổng: cửa hàng (Customer: Shop/My orders/Profile) và quản trị (Dashboard/Products/Orders/Customers/API Lab/Challenges).
- Trang đăng nhập hiện sẵn email + mật khẩu mẫu Customer và nút "Use customer" (tự điền): dùng nút này thay vì gõ mật khẩu; ảnh phải che mật khẩu mẫu.

## Bối cảnh
_Chưa có. Chỉ ghi điều người dùng nói hoặc đã thấy trên hệ thống này; không suy từ dự án khác._

## Thư mục của dự án
| Loại | Đường dẫn |
|---|---|
| Bộ nhớ | `memories/modules/ecommerce-lite/` |
| SRS | `srs/ecommerce-lite/` (`dang-nhap.md` = `LOGIN`, `quen-mat-khau.md` = `FORGOT`) |
| Phân tích requirement | `testing/ecommerce-lite/` |
| Bằng chứng, báo cáo HTML | `evidence/ecommerce-lite/` |

## Việc cần làm tiếp
- Đăng nhập: đã khám phá, có SRS (`LOGIN`) + bảng phân tích requirement (0 câu hỏi BA) 2026-11-20; đã có test case (19 TC, chưa chạy); xem `feature-dang-nhap.md`.
- Quên mật khẩu: có SRS (`FORGOT`) + bảng phân tích + câu hỏi BA (chưa gửi) + test case 14 TC (phần đã rõ, chưa chạy); xem `feature-quen-mat-khau.md`.
- Chốt với người dùng: số lần sai tối đa, thời gian chặn (chưa có), tài khoản Admin.
- Cửa hàng (vai Customer): báo cáo khám phá 2026-11-23 (trình duyệt tích hợp, không có ảnh máy chụp nên bộ kiểm không kiểm được) đã gỡ khỏi dự án 2026-12-17 theo Sunny ("tạm cất, push trước"); bản cũ còn trong git ở commit 694429e (thư mục cua-hang của features); cần khám phá lại bằng chup-thao-tac.py. Điều đã ghi lần đó: Shop 5 sản phẩm, tìm kiếm, lọc, giỏ (lưu ở máy chủ, giới hạn tồn kho 409), checkout (kiểm ở máy chủ, địa chỉ 5 ký tự bị từ chối, 8 được nhận), My orders, Profile (tên tối thiểu 2 ký tự). Người dùng cho phép tạo dữ liệu thử trên `SHOPPER`: còn lại đơn `SUN-1049` (Yoga Mat, tồn SYM-001 24→23); họ tên đã trả `Sunny Shopper`. Chưa làm: Create account (chưa được phép), cổng quản trị (chưa có Admin). Báo cáo HTML đã dựng 2026-11-23 (đã gỡ cùng thư mục) (nguồn `_src/`, khung ảnh `_src/khung-anh.json`; script chụp không lưu trong repo). Tồn kho Yoga Mat ban đầu 24 → 23.
