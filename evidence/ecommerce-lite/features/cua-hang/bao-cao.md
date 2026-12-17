# Cửa hàng (vai Customer) — nhật ký khám phá

Ngày: 2026-11-23 · Hệ thống: https://staging-ecommerce-lite.vercel.app/ · Phiên bản: không thấy số bản ở chân trang
Khung nhìn: 1024×768, trình duyệt tích hợp của app. Lượt khám phá bằng trình duyệt tích hợp không lưu được ảnh ra repo, nên ghi bằng chữ, mã trạng thái và dữ liệu đọc từ trang. Ảnh trong `screenshots/` (15 ảnh, 1280×800) chụp lại 2026-11-23 bằng script Playwright (đăng nhập bằng nút "Use customer", mật khẩu mẫu làm mờ, cùng thao tác thử rồi dọn giỏ và trả họ tên về `Sunny Shopper`, không đặt thêm đơn); ảnh nào không có thì ghi "không có" ở cột Ảnh. Báo cáo HTML: `bao-cao-kham-pha.html`.
Tài khoản: Customer `SHOPPER`, vào bằng nút "Use customer" của trang (không gõ mật khẩu). Lượt 1 (hàng #1–#10) chỉ đọc. **Lượt 2 (2026-11-23, người dùng cho phép tạo dữ liệu thử trên `SHOPPER`, hàng #11–#19):** thêm giỏ, đặt đúng 1 đơn thử, đổi họ tên rồi trả lại. Chưa tạo tài khoản mới (chưa được phép). Đã đăng xuất sau mỗi lượt.
**Dữ liệu thử còn lại trên hệ thống:** đơn `SUN-1049` (1 Sunrise Yoga Mat, $39.99, trạng thái Processing, địa chỉ giao nhập `abcdefgh`), làm tồn kho SYM-001 giảm từ 24 xuống 23. Họ tên đã trả về `Sunny Shopper`. Giỏ đã trống.
Quan hệ với nhật ký cũ: đăng nhập xem `../dang-nhap/bao-cao.md`; không khám phá lại.

## 0. Bảng phủ
| Nhóm ca | Trạng thái | Hàng nhật ký / lý do |
|---|---|---|
| Màn hình chính của Customer: Shop, My orders, Profile, giỏ | Đã làm (chỉ đọc) | #1–#8 |
| Tìm kiếm và lọc danh mục | Đã làm | #2–#4 |
| Thêm vào giỏ, sửa số lượng, xóa dòng, giới hạn tồn kho | Đã làm | #11–#14 |
| Đặt hàng (checkout): kiểm tra ô nhập, đặt thành công | Đã làm | #15–#17 |
| Danh sách đơn có dữ liệu | Đã làm | #18 (chỉ thấy dòng đơn, không có nút xem chi tiết hay hủy) |
| Chi tiết đơn, hủy đơn, đổi trạng thái đơn | Chưa làm | Trang My orders không có nút nào; việc đổi trạng thái có lẽ ở cổng quản trị (❓) |
| Sửa họ tên ở Profile (Save profile) | Đã làm | #19 |
| Ngưỡng độ dài địa chỉ giao hàng (giữa 6 và 8 ký tự) | Chưa làm | Chỉ biết `12345` bị từ chối, `abcdefgh` được nhận; thử thêm sẽ tạo thêm đơn |
| Tab Create account (tạo workspace riêng) | Chưa làm | Tạo tài khoản mới; chờ người dùng cho phép |
| Cổng quản trị (Dashboard, Products, Orders, Customers, API Lab, Challenges) | Chưa làm | Chưa có tài khoản Admin do người dùng đưa |
| Ca đồng thời (hai tab), hết hạn phiên | Chưa làm | Ngoài phạm vi lượt này |

## 1. Đã thấy (có thao tác thật)
| # | Thao tác | Kết quả quan sát | Ảnh |
|---|---|---|---|
| 1 | Bấm "Use customer", bấm Sign in | Vào cửa hàng sau vài giây. Thanh trên: Shop, My orders, Profile, Bag (số 0), ảnh đại diện, Sign out. Banner "Small things. Brighter days." | 01, 02 |
| 2 | Xem danh sách Shop | "5 products": SYM-001 Sunrise Yoga Mat $39.99 (24 còn, Fitness); CWB-002 Citrus Water Bottle $18.50 (8, Accessories); CTS-004 Cloudsoft Towel Set $31.25 (15, Home); FDT-005 Focus Desk Timer $22.00 (4, Office); GHC-006 Golden Hour Candle $16.75 (32, Home). Mã SKU nhảy từ 002 sang 004 (không có 003). Mỗi thẻ có nút "+" (aria-label "Add <tên> to cart") | 03 |
| 3 | Tìm kiếm: gõ `zzz`, `CWB`, `mat`, `YOGA`, `<b>`, để trống | Gọi `GET /api/store/products?search=…`. `zzz` và `<b>`: "No products found / Try another search or category.", "0 products". `CWB` ra CWB-002 (tìm được theo mã SKU). `mat` ra Yoga Mat (tìm theo một phần tên). `YOGA` ra Yoga Mat (không phân biệt hoa thường). Để trống ra lại 5 sản phẩm. Nhãn đếm hiện "1 products" khi chỉ có 1 | 04, 05 |
| 4 | Tìm `  yoga  ` (hai khoảng trắng hai đầu) | Gửi nguyên `search=++yoga++`, ra "No products found" (khác với `yoga` ra 1 sản phẩm): khoảng trắng đầu/cuối không được cắt | không có |
| 5 | Lọc danh mục | `Fitness`: SYM-001; `Accessories`: CWB-002; `Home`: CTS-004, GHC-006; `Office`: FDT-005; `Bags`: 0 sản phẩm (danh mục có trong danh sách chọn nhưng không có hàng). Gọi `GET /api/store/products?category=…`. Kết quả có thể về chậm tới khoảng 3 giây; trong lúc chờ danh sách vẫn hiện cũ (lần đo đầu thấy cả 5 sản phẩm lúc lọc Fitness, sau 3 giây mới còn 1) | 06 |
| 6 | Bấm Bag khi chưa có hàng | Cửa sổ "Shopping bag": "Your bag is empty / Add something bright from the collection." Nút "Continue shopping"; Escape đóng được | 07 |
| 7 | Mở `#my-orders` | "My orders — Track every purchase from confirmation to delivery." "No orders yet / Your completed purchases will appear here." Nút "Start shopping" | 12 |
| 8 | Mở `#profile` | "My profile". Ảnh đại diện SS, tên Sunny Shopper, email hiện trên đầu, nhãn "Customer account". Form "Account details": Full name (sửa được, giá trị Sunny Shopper), Email address (bị vô hiệu hóa), nút Save profile (chưa bấm) | 13 |
| 9 | Mở `#orders`, `#dashboard`, `#xyz` khi là Customer | Cả ba về trang chủ cửa hàng, không báo gì (khớp điều đã thấy ở nhật ký đăng nhập) | không có |
| 10 | `GET /api/me` | 200, `{ user: { id, email, name, role, workspaceId } }` | không có |
| 11 | Bấm "+" ở Sunrise Yoga Mat | `POST /api/store/cart/items` 201, toast "Added to your cart.", số trên Bag thành 1. Giỏ lưu ở máy chủ (mở giỏ gọi `GET /api/store/cart`) | 09 |
| 12 | Trong giỏ bấm "+" ở Yoga Mat 2 lần rồi "−" 1 lần | `PATCH /api/store/cart/items/101` 200 mỗi lần. Giao diện cập nhật chậm hơn 2,5 giây nên ba lần đọc cách nhau 2,5 giây thấy lần lượt số lượng 1, 2, 1 (tổng $39.99, $79.98, $39.99); mình chưa đọc lại số lượng cuối sau khi giao diện ổn định, nên không kết luận số lượng cuối cùng | 08 |
| 13 | Thêm Focus Desk Timer (chỉ còn 4) 5 lần | Lần 1–4: 201 (Bag lên 5 cùng với Yoga Mat). Lần 5: 409, toast "Only 4 items are available.", số trong giỏ không đổi. Trong giỏ bấm "+" khi đã đủ 4: `PATCH` 409, cùng thông báo | 09 |
| 14 | Giảm Timer từ 4 xuống 1 rồi bấm "−" ở số lượng 1; bấm × | Mỗi "−" `PATCH` 200 và tổng tiền đúng ($127.99→$105.99→$83.99→$61.99). "−" ở số lượng 1 gửi `DELETE /api/store/cart/items/105` 200: dòng bị xóa khỏi giỏ. Một lần bấm × ngay sau đó (khi giao diện chưa cập nhật) gửi `DELETE` 404 (do thao tác của mình quá nhanh, chưa coi là lỗi) | 08 |
| 15 | Giỏ có 1 Yoga Mat, bấm Checkout | Cửa sổ "Secure training checkout — Delivery details": Recipient name (điền sẵn Sunny Shopper), Delivery address (trống), "Training checkout only—no payment or real delivery occurs.", nút Back, Place order. Không có ô thanh toán | 10 |
| 16 | Place order với từng trường hợp | `POST /api/store/checkout` 400 `VALIDATION_ERROR`, "Please correct the highlighted fields.", lỗi theo ô: địa chỉ trống, chỉ khoảng trắng hoặc `Test` → "Enter a complete delivery address."; tên trống → "Enter the recipient name." (kiểm ở máy chủ, thông báo hiện dưới từng ô) | 11 |
| 17 | Địa chỉ `12345` rồi `abcdefgh` | `12345` bị từ chối (400 như trên); `abcdefgh` được nhận: 201, đơn `SUN-1049` total 39.99, status Processing. Cửa sổ "Order confirmed — Thanks, Sunny! Order SUN-1049 has been placed. You can track it from My orders." Bag về 0. Tồn kho SYM-001 từ 24 còn 23 | không có (cửa sổ Order confirmed chưa chụp) |
| 18 | Bấm "View my order" | Sang `#my-orders`: một dòng "SUN-1049 · Placed 2026-11-23 · Total $39.99 · Items 1 · Deliver to Sunny Shopper · Processing". Dòng không có nút nào (không xem chi tiết, không hủy) | 12 |
| 19 | Profile: họ tên trống, `   `, rồi `Sunny Shopper Thu`, sau đó trả về `Sunny Shopper` | Trống và khoảng trắng: `PATCH /api/store/profile` 400, "Name must contain at least 2 characters." (hiện dưới ô). Tên mới: 200, toast "Profile updated successfully.", tên hiện ở đầu trang đổi ngay; trả về `Sunny Shopper` thành công (`/api/me` xác nhận). Ô email không sửa được | 13, 14, 15 |

## 2. Chưa thử / điểm chưa rõ (không kết luận lỗi hay đúng thiết kế)
- ❓ Danh mục `Bags` có trong ô chọn nhưng không có sản phẩm; SKU 003 vắng. Chưa biết do dữ liệu mẫu hay sản phẩm đã ẩn.
- ❓ Khoảng trắng đầu/cuối ô tìm kiếm không được cắt nên `  yoga  ` không ra kết quả; chưa có tài liệu nói nên xử lý thế nào (đăng nhập thì email có cắt khoảng trắng).
- ❓ Nhãn đếm "1 products" (số ít dùng chữ số nhiều).
- ❓ Danh sách giữ kết quả cũ đến 3 giây sau khi đổi bộ lọc; chưa rõ có thông báo đang tải hay không (chưa chụp).
- ❓ Giao diện cập nhật giỏ chậm khoảng 3 giây sau mỗi thao tác; chưa chụp có báo "đang tải" hay không.
- ❓ Ngưỡng địa chỉ giao hàng nằm giữa 6 và 8 ký tự (5 ký tự bị từ chối, 8 được nhận): chưa rõ quy tắc (độ dài, có cần chữ và số).
- ❓ Trang My orders không có chi tiết đơn hay hủy đơn; chưa rõ do chưa làm hay chỉ cổng quản trị đổi được trạng thái.
- Chưa thử: họ tên rất dài, tên có ký tự đặc biệt, Create account, tổng nhiều dòng với hết hàng giữa chừng.

## 3. Câu hỏi cho người dùng/team
1. (Đã được phép 2026-11-23, xem mục trên.)
2. Có muốn khám phá tab Create account (tạo workspace riêng, dữ liệu riêng cho người tạo) không?
3. Có tài khoản Admin để khám phá cổng quản trị không?
