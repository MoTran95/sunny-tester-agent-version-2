# SRS — Đăng nhập (Ecommerce Lite)

*SRS (tài liệu đặc tả yêu cầu) ghi hệ thống phải làm gì ở tính năng này: mỗi tình huống một dòng có mã cố định và bằng chứng. Test case dựa vào các mã này, nên khi requirement đổi sẽ biết ngay test case nào phải sửa.*

| | |
|---|---|
| Mã feature | `LOGIN` |
| Phiên bản hệ thống đã quan sát | Không thấy số bản ở chân trang (chỉ có chữ "Sunny Commerce · Training environment"), staging https://staging-ecommerce-lite.vercel.app/ |
| Cập nhật lần cuối | 2026-11-20 |
| Tình trạng | nháp (viết từ nhật ký khám phá, chưa có tài liệu nghiệp vụ hay BA xác nhận) |
| Nhật ký khám phá gốc | [bao-cao.md](../../evidence/ecommerce-lite/features/dang-nhap/bao-cao.md) |

## 1. Mục đích, phạm vi, vai trò
- **Mục đích:** cho người dùng nhập email và mật khẩu để vào cửa hàng Sunny Store; giữ phiên khi tải lại trang; cho đăng xuất; chặn truy cập khi chưa đăng nhập.
- **Ngoài phạm vi (dự án chưa làm, người dùng chốt 2026-11-20; không hỏi BA, không viết test case kỳ vọng, không báo bug; xem lại khi dự án làm):** kiểm định định dạng email (nhập `abc` không báo lỗi), tác dụng của ô "Remember me on this device", khung tài khoản mẫu trên màn hình đăng nhập, thông báo khi Customer mở địa chỉ quản trị (hiện trang chủ cửa hàng), tab đầu tự thoát khi đăng xuất ở tab khác, giới hạn số lần đăng nhập sai, thời gian sống/hết hạn phiên, yêu cầu thời gian chờ đăng nhập. Xem mục 5.
- **Chưa thấy trên màn hình:** tab "Create account" (thuộc tính năng đăng ký), vai Admin (mục 6.2).
- **Vai trò:**

| Tài khoản | Vai trò hiển thị | Đã thử với feature này |
|---|---|---|
| `SHOPPER` (shopper@sunny.test) | Customer ("Sunny Shopper") | Có |
| Tài khoản quản trị | Admin | Chưa có tài khoản |

## 2. Điều kiện tiên quyết
- Có địa chỉ staging và tài khoản Customer (mật khẩu lưu trong `.env`, không ghi vào tài liệu).
- Trang đăng nhập hiện nút "Use customer" tự điền email và mật khẩu mẫu của tài khoản Customer; dùng nút này khi cần mật khẩu đúng.
- Đăng nhập mất vài giây (nút hiện "Signing in…"): chờ trước khi kết luận.

## 3. User story và tiêu chí chấp nhận

### `LOGIN-S01` — Đăng nhập bằng email và mật khẩu
**Là** khách hàng (Customer), **tôi muốn** đăng nhập bằng email và mật khẩu **để** vào cửa hàng mua hàng.

**Luồng:** (1) mở trang chủ khi chưa đăng nhập → (2) hiện form đăng nhập → (3) nhập email và mật khẩu, bấm Sign in hoặc nhấn Enter → (4) vào cửa hàng; rẽ nhánh: bỏ trống ô (→ `LOGIN-S01-AC02`), nhập sai (→ `LOGIN-S01-AC05`, `LOGIN-S01-AC06`).

**Cách đọc:** mỗi dòng là một tình huống test. *Bối cảnh* = tình trạng trước khi làm; *Người dùng làm* = thao tác cụ thể; *Hệ thống phản hồi* = điều đã nhìn thấy (chữ trong `…` là nguyên văn). (Giới test gọi là Given – When – Then; mỗi dòng là một "tiêu chí chấp nhận", viết tắt AC.)

| ID | Tình huống | Bối cảnh | Người dùng làm | Hệ thống phản hồi | Nhãn · Bằng chứng · Liên quan |
|---|---|---|---|---|---|
| <a id="login-s01-ac01"></a>`LOGIN-S01-AC01` | Mở trang khi chưa đăng nhập | Chưa đăng nhập | Mở `/` | Hiện `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/` | đã thấy · [E01](#e01) · [Ảnh 34](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/34-form-man-hinh-dang-nhap.jpg) |
| <a id="login-s01-ac02"></a>`LOGIN-S01-AC02` | Bỏ trống cả hai ô | Đang ở form đăng nhập, hai ô trống | Bấm `Sign in →` | Hiện `Enter your email address.`, `Enter your password.`; `Email address`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | đã thấy · [E02](#e02) · `LOGIN-R04`, `LOGIN-M01`, `LOGIN-M02` · [Ảnh 35](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/35-form-bo-trong-hai-o.jpg) |
| <a id="login-s01-ac03"></a>`LOGIN-S01-AC03` | Chỉ điền ô email rồi nhấn Enter | Vừa mở trang đăng nhập, chưa điền ô nào | Điền `Email address`: `abc`, nhấn phím `Enter` | Hiện `Enter your password.`; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | đã thấy · [E03](#e03) · `LOGIN-R04`, `LOGIN-M02` · [Ảnh 36](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/36-form-email-abc-enter.jpg) |
| <a id="login-s01-ac04"></a>`LOGIN-S01-AC04` | Đăng nhập thành công | Chưa đăng nhập; điền email và mật khẩu của tài khoản `SHOPPER` (lấy từ `.env`); không đánh dấu Remember me | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), bấm `Sign in →` | Hiện `Shop`, `My orders`, `Profile`, `Bag`, `WELCOME, SUNNY`, `Shop the collection`, `5 products`; không ghi 42 dòng chữ mới khác (ký hiệu, số trên giỏ, chữ viết tắt tên, lời quảng cáo, tên và giá từng sản phẩm, dòng chân trang: nội dung của cửa hàng, không phải phản hồi của việc đăng nhập); mất chữ `Run the shop.` | đã thấy · [E06](#e06) · [Ảnh 32](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/32-phien-cua-hang-da-tai-xong.jpg) |
| <a id="login-s01-ac05"></a>`LOGIN-S01-AC05` | Email không tồn tại | Vừa mở trang đăng nhập; email `khongtontai@sunny.test` (không có tài khoản nào dùng), mật khẩu đúng của `SHOPPER` | Điền `Email address`: `khongtontai@sunny.test`, điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter` | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | đã thấy · [E12](#e12) · `LOGIN-R03`, `LOGIN-M03` · [Ảnh 49](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/49-email-khong-ton-tai-enter.jpg) |
| <a id="login-s01-ac06"></a>`LOGIN-S01-AC06` | Mật khẩu sai | Email của tài khoản `SHOPPER`, mật khẩu là một chuỗi tester tự đặt, khác mật khẩu thật | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: `SaiMatKhau-Thu-01`, nhấn phím `Enter` | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | đã thấy · [E17](#e17) · `LOGIN-R03`, `LOGIN-M03` · [Ảnh 48](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/48-sai-mat-khau-go-tay-mat-khau-sai-go-tay-enter.jpg) |
| <a id="login-s01-ac07"></a>`LOGIN-S01-AC07` | Mật khẩu thừa một dấu cách ở cuối | Vừa mở trang đăng nhập; email của `SHOPPER`, mật khẩu của `SHOPPER` (lấy từ `.env`) kèm một dấu cách ở cuối | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: `${ECOMMERCE_LITE_SHOPPER_PASSWORD} `, nhấn phím `Enter` | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | đã thấy · [E18](#e18) · `LOGIN-R02`, `LOGIN-M03` · [Ảnh 52](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/52-mat-khau-thua-dau-cach-enter.jpg) |
| <a id="login-s01-ac08"></a>`LOGIN-S01-AC08` | Email viết hoa vẫn đăng nhập được | Chưa đăng nhập | Điền `Email address`: `SHOPPER@SUNNY.TEST`, điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter` | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login` | đã thấy · [E13](#e13) · `LOGIN-R01` · [Ảnh 29](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/29-email-hoa-email-viet-hoa-enter.jpg) |
| <a id="login-s01-ac09"></a>`LOGIN-S01-AC09` | Nhấn Enter nhiều lần liên tiếp | Chưa đăng nhập; email và mật khẩu đúng của tài khoản `SHOPPER` đã điền | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`, nhấn phím `Enter`, nhấn phím `Enter` | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login` | đã thấy · [E20](#e20) · [Ảnh 30](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/30-enter-ba-lan-sau-ba-lan-enter.jpg) |
| <a id="login-s01-ac10"></a>`LOGIN-S01-AC10` | Đăng nhập đúng sau vài lần sai | Ngay trước đó bị từ chối 3 lần liên tiếp (máy chủ trả 401 cả 3 lần, các ca `LOGIN-S01-AC05`, `LOGIN-S01-AC06`, `LOGIN-S01-AC07`) | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter` | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login` | đã thấy · [E19](#e19) · `LOGIN-S01-AC05`–`AC07` · [Ảnh 53](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/53-dung-sau-3-lan-sai-vao-cua-hang.jpg) |
| <a id="login-s01-ac11"></a>`LOGIN-S01-AC11` | Hệ thống biết ai đang đăng nhập | Vừa đăng nhập thành công bằng `SHOPPER` | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), bấm `Sign in →` | Hiện `WELCOME, SUNNY`; không ghi 49 dòng chữ mới khác (các chữ khác của trang cửa hàng đã ghi ở LOGIN-S01-AC04) | đã thấy · [E07](#e07) · [Ảnh 32](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/32-phien-cua-hang-da-tai-xong.jpg) |

### `LOGIN-S02` — Hỗ trợ khi nhập mật khẩu
**Là** khách hàng, **tôi muốn** xem lại mật khẩu đang gõ và có lối "quên mật khẩu" **để** đăng nhập chính xác.

| ID | Tình huống | Bối cảnh | Người dùng làm | Hệ thống phản hồi | Nhãn · Bằng chứng · Liên quan |
|---|---|---|---|---|---|
| <a id="login-s02-ac01"></a>`LOGIN-S02-AC01` | Hiện mật khẩu đang gõ | Ở form đăng nhập, ô mật khẩu có chuỗi thử `Demo-1234` (không phải mật khẩu thật) | Điền `Password`: `Demo-1234`, bấm `Show password` | Hiện `Hide` | đã thấy · [E05](#e05) · [Ảnh 38](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/38-form-bam-show.jpg) |
| <a id="login-s02-ac02"></a>`LOGIN-S02-AC02` | Bấm "Forgot password?" | Ở form đăng nhập | Bấm `Forgot password?` | Hiện `Password recovery is disabled in the training environment.`; địa chỉ là `/`; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | đã thấy · [E04](#e04) · `LOGIN-M04` · [Ảnh 37](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/37-form-forgot-password.jpg) |

### `LOGIN-S03` — Giữ phiên và đăng xuất
**Là** khách hàng, **tôi muốn** vẫn đăng nhập khi tải lại trang và thoát được khi cần **để** dùng thuận tiện mà vẫn kiểm soát tài khoản.

| ID | Tình huống | Bối cảnh | Người dùng làm | Hệ thống phản hồi | Nhãn · Bằng chứng · Liên quan |
|---|---|---|---|---|---|
| <a id="login-s03-ac01"></a>`LOGIN-S03-AC01` | Tải lại trang khi đã đăng nhập | Đã đăng nhập, đang ở cửa hàng | Mở `/` | Hiện `WELCOME, SUNNY`, `My orders`; hiện thoáng qua rồi tắt `Sign in to your workspace`, `Email address`, `Sign in →`, `Loading your store…`; không ghi 40 dòng chữ mới khác (trạng thái các nút của trang cửa hàng, không thuộc việc giữ phiên) | đã thấy · [E08](#e08) · [Ảnh 16](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/16-phien-tai-lai-trang.jpg) |
| <a id="login-s03-ac02"></a>`LOGIN-S03-AC02` | Đăng xuất | Đã đăng nhập, đang ở cửa hàng | Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`, bấm `Sign out` | Hiện `You have been signed out.`, `Sign in to your workspace`, `Email address`, `Password`; không ghi 21 dòng chữ mới khác (chữ giới thiệu và các nhãn khác của màn hình đăng nhập, đã ghi ở LOGIN-S01-AC01); gửi lên máy chủ `POST /api/auth/logout` | đã thấy · [E11](#e11) · `LOGIN-M05` · [Ảnh 41](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/41-dang-xuat-bam-sign-out.jpg) |
| <a id="login-s03-ac03"></a>`LOGIN-S03-AC03` | Mở địa chỉ trong ứng dụng sau khi đăng xuất | Vừa đăng xuất | Mở `/#profile` | Hiện `You have been signed out.`, `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/#profile` | đã thấy · [E14](#e14) · [Ảnh 42](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/42-dang-xuat-mo-profile.jpg) |
| <a id="login-s03-ac04"></a>`LOGIN-S03-AC04` | Đăng xuất ở tab khác | Tab 1 và tab 2 cùng đăng nhập; đã đăng xuất ở tab 2 | Ở tab 1 chuyển trang (mở `#my-orders`) | Chưa chụp lại bằng máy: công cụ chụp (`scripts/chup-thao-tac.py`) chỉ điều khiển một tab. Lần khám phá 20/11 và lượt chạy TC-017 thấy tab 1 hiện form đăng nhập sau khi chuyển trang | chưa rõ · [E15](#e15) ·  |

### `LOGIN-S04` — Quyền của Customer với phần quản trị
**Là** hệ thống, **tôi muốn** không cho Customer dùng chức năng quản trị **để** tách cửa hàng và vận hành.

| ID | Tình huống | Bối cảnh | Người dùng làm | Hệ thống phản hồi | Nhãn · Bằng chứng · Liên quan |
|---|---|---|---|---|---|
| <a id="login-s04-ac01"></a>`LOGIN-S04-AC01` | Customer gọi API quản trị | Đăng nhập bằng `SHOPPER` (Customer) | Gọi `GET /api/dashboard`, `/api/products`, `/api/orders` (F12) | Chưa chụp lại bằng máy: lời từ chối nằm trong nội dung máy chủ trả về, không hiện trên màn hình. Mở `#dashboard` bằng tài khoản Customer thì màn hình hiện trang cửa hàng ([Ảnh 33](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/33-phien-customer-mo-dashboard.jpg)), không gọi API quản trị | chưa rõ · [E10](#e10) · `LOGIN-M06`  |

## 4. Bảng tra cứu
### 4.1 Quy tắc dữ liệu
| ID | Trường | Quy tắc quan sát được | Nhãn | Bằng chứng |
|---|---|---|---|---|
| <a id="login-r01"></a>`LOGIN-R01` | Email | Không phân biệt hoa thường; giao diện cắt khoảng trắng đầu/cuối (`trim`) trước khi gửi | suy ra | [E13](#e13), [E16](#e16)  |
| <a id="login-r02"></a>`LOGIN-R02` | Mật khẩu | Không bị cắt khoảng trắng: thêm dấu cách cuối thì không đăng nhập được; gửi lên máy chủ trong thân `{email, password}` | suy ra | [E16](#e16), [E18](#e18)  |
| <a id="login-r03"></a>`LOGIN-R03` | Email và mật khẩu | Lỗi đăng nhập dùng chung một thông báo cho "email không tồn tại" và "mật khẩu sai", không cho biết ô nào sai | suy ra | [E12](#e12), [E17](#e17)  |
| <a id="login-r04"></a>`LOGIN-R04` | Email và mật khẩu | Cả hai ô đều bắt buộc: bỏ trống thì báo ngay trên trang và không gửi yêu cầu lên máy chủ | suy ra | [E02](#e02), [E03](#e03)  |

### 4.2 Thông báo hệ thống (nguyên văn)
| ID | Khi nào | Tiếng Việt | English | Bằng chứng |
|---|---|---|---|---|
| <a id="login-m01"></a>`LOGIN-M01` | Bỏ trống ô email | (chưa có bản tiếng Việt, giao diện chỉ có tiếng Anh) | `Enter your email address.` | [E02](#e02) |
| <a id="login-m02"></a>`LOGIN-M02` | Bỏ trống ô mật khẩu | — | `Enter your password.` | [E02](#e02), [E03](#e03) |
| <a id="login-m03"></a>`LOGIN-M03` | Email hoặc mật khẩu sai | — | `Email or password is incorrect.` | [E12](#e12), [E17](#e17), [E18](#e18) |
| <a id="login-m04"></a>`LOGIN-M04` | Bấm "Forgot password?" | — | `Password recovery is disabled in the training environment.` | [E04](#e04) |
| <a id="login-m05"></a>`LOGIN-M05` | Đăng xuất | — | `You have been signed out.` | [E11](#e11) |
| <a id="login-m06"></a>`LOGIN-M06` | Customer gọi API quản trị (nội dung lỗi trả về) | — | (chưa chụp lại bằng máy: là nội dung máy chủ trả về, không hiện trên màn hình; xem `LOGIN-S04-AC01`) | [E10](#e10) |

## 5. Điểm chưa rõ và câu hỏi cho team
Người dùng chốt 2026-11-20: dự án chưa làm các điểm dưới đây nên **không hỏi BA, không viết test case kỳ vọng, không báo bug**; xem lại khi người dùng nói dự án đã làm.

| ID | Đã thấy | Vì sao chưa rõ | Câu hỏi | Liên quan | Trạng thái |
|---|---|---|---|---|---|
| <a id="login-q01"></a>`LOGIN-Q01` | Nhập `abc` ở ô email không báo lỗi định dạng ([E03](#e03)) | Chưa có yêu cầu về định dạng email | Có cần báo lỗi định dạng email không? | `LOGIN-S01-AC03` | bỏ qua, dự án chưa làm |
| <a id="login-q02"></a>`LOGIN-Q02` | "Remember me on this device" không có tác dụng thấy được; mã giao diện không dùng ([E16](#e16)) | Không rõ là thiết kế hay chưa làm | Remember me có tác dụng gì? | `LOGIN-S01-AC04` | bỏ qua, dự án chưa làm |
| <a id="login-q03"></a>`LOGIN-Q03` | Khung "Customer training login" hiện sẵn email và mật khẩu mẫu ([E01](#e01)) | Không rõ có giữ ở môi trường thật | Khung tài khoản mẫu có giữ không? | `LOGIN-S01-AC01` | bỏ qua, dự án chưa làm |
| <a id="login-q04"></a>`LOGIN-Q04` | Customer mở `#dashboard`, `#products`, `#api-lab` thì hiện trang chủ cửa hàng, không báo thiếu quyền ([E09](#e09)) | Không rõ có đúng ý | Có cần báo "không đủ quyền" không? | `LOGIN-S04-AC01` | bỏ qua, dự án chưa làm |
| <a id="login-q05"></a>`LOGIN-Q05` | Đăng xuất ở tab khác, tab đầu chỉ biết khi chuyển trang ([E15](#e15)) | Không rõ có cần tự thoát ngay | Có cần tự thoát ngay ở mọi tab không? | `LOGIN-S03-AC04` | bỏ qua, dự án chưa làm |
| <a id="login-q06"></a>`LOGIN-Q06` | Đã gửi 3 lần sai, chưa thấy khóa ([E19](#e19)); phiên đăng nhập mất vài giây ([E06](#e06)) | Chưa có số lần sai tối đa, thời gian sống phiên, thời gian chờ | Giới hạn lần sai, hạn phiên, thời gian phản hồi là bao nhiêu? | `LOGIN-S01-AC10` | bỏ qua, dự án chưa làm |

## 6. Bằng chứng và chưa khám phá
### 6.1 Bằng chứng
Mỗi bằng chứng là một hàng của [nhật ký khám phá](../../evidence/ecommerce-lite/features/dang-nhap/bao-cao.md) (mục 1, cột "#"). Ảnh chụp lại ngày 2026-12-17 bằng `scripts/chup-thao-tac.py` (mỗi ảnh có tệp `.chup.json` ghi chữ đang hiện, lệnh gửi, mã máy chủ trả), khung nhìn 1280×900, khung tài khoản mẫu bị che. Dòng ghi "chưa chụp lại bằng máy" là quan sát ngày 2026-11-20, không có ảnh máy chụp. "Quan sát công cụ" = F12, không có ảnh.

| ID | Loại | Ngày · phiên bản · tài khoản | Thao tác đã làm | Tệp | Cách kiểm lại |
|---|---|---|---|---|---|
| <a id="e01"></a>`LOGIN-E01` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · chưa đăng nhập | Mở `/` khi chưa đăng nhập | [Ảnh 34](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/34-form-man-hinh-dang-nhap.jpg) | Mở `/` ở cửa sổ ẩn danh |
| <a id="e02"></a>`LOGIN-E02` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · chưa đăng nhập | Bỏ trống hai ô, bấm Sign in | [Ảnh 35](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/35-form-bo-trong-hai-o.jpg) | Làm lại; F12 → Network không có `login` |
| <a id="e03"></a>`LOGIN-E03` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · chưa đăng nhập | Email `abc`, bỏ trống mật khẩu, Enter | [Ảnh 36](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/36-form-email-abc-enter.jpg) | Làm lại |
| <a id="e04"></a>`LOGIN-E04` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · chưa đăng nhập | Bấm "Forgot password?" | [Ảnh 37](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/37-form-forgot-password.jpg) | Làm lại |
| <a id="e05"></a>`LOGIN-E05` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · chưa đăng nhập | Gõ chuỗi thử `Demo-1234` vào ô mật khẩu, bấm "Show" rồi "Hide" | [Ảnh 38](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/38-form-bam-show.jpg), [Ảnh 39](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/39-form-bam-hide.jpg) | Làm lại với chuỗi thử, không dùng mật khẩu thật |
| <a id="e06"></a>`LOGIN-E06` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Điền email, mật khẩu từ `.env`, bấm Sign in | [Ảnh 45](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/45-phien-bam-sign-in.jpg), [Ảnh 32](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/32-phien-cua-hang-da-tai-xong.jpg) | Làm lại; F12 → Network |
| <a id="e07"></a>`LOGIN-E07` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Sau đăng nhập, trang cửa hàng chào theo tên tài khoản | [Ảnh 32](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/32-phien-cua-hang-da-tai-xong.jpg) | Làm lại; F12 → Network → `/api/me` |
| <a id="e08"></a>`LOGIN-E08` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Tải lại trang khi đã đăng nhập | [Ảnh 16](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/16-phien-tai-lai-trang.jpg) | Làm lại; quay video để thấy form hiện thoáng qua |
| <a id="e09"></a>`LOGIN-E09` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Mở `#dashboard` khi đã đăng nhập bằng Customer | [Ảnh 33](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/33-phien-customer-mo-dashboard.jpg) | Làm lại |
| <a id="e10"></a>`LOGIN-E10` | quan sát công cụ nhà phát triển, chưa chụp lại bằng máy (nội dung máy chủ trả, không hiện trên màn hình) | 2026-11-20 · không rõ số bản · `SHOPPER` | Gọi API quản trị khi là Customer | [Nhật ký hàng 10](../../evidence/ecommerce-lite/features/dang-nhap/bao-cao.md) | F12 → Network / Console gọi `fetch('/api/dashboard')` |
| <a id="e11"></a>`LOGIN-E11` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Bấm nút Sign out (ký hiệu ↪) | [Ảnh 41](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/41-dang-xuat-bam-sign-out.jpg) | Làm lại; F12 → Network → `logout` |
| <a id="e12"></a>`LOGIN-E12` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Email `khongtontai@sunny.test`, mật khẩu đúng, Enter | [Ảnh 49](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/49-email-khong-ton-tai-enter.jpg) | Làm lại |
| <a id="e13"></a>`LOGIN-E13` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Email `SHOPPER@SUNNY.TEST` + mật khẩu từ `.env`, Enter | [Ảnh 29](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/29-email-hoa-email-viet-hoa-enter.jpg) | Làm lại |
| <a id="e14"></a>`LOGIN-E14` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · vừa đăng xuất | Sau đăng xuất mở `#profile`, `#my-orders`, `#dashboard` | [Ảnh 42](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/42-dang-xuat-mo-profile.jpg), [Ảnh 43](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/43-dang-xuat-mo-my-orders.jpg), [Ảnh 44](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/44-dang-xuat-mo-dashboard.jpg) | Làm lại |
| <a id="e15"></a>`LOGIN-E15` | quan sát, chưa chụp lại bằng máy (công cụ chụp chỉ một tab) | 2026-11-20 · không rõ số bản · `SHOPPER` | Hai tab, đăng xuất ở tab 2, chuyển trang ở tab 1 | [Nhật ký hàng 15](../../evidence/ecommerce-lite/features/dang-nhap/bao-cao.md) | Làm lại với hai tab cùng trình duyệt |
| <a id="e16"></a>`LOGIN-E16` | tệp giao diện | cùng | Đọc `/app.js` (chỉ đọc) | [Nhật ký hàng 16](../../evidence/ecommerce-lite/features/dang-nhap/bao-cao.md) | Mở `/app.js`, tìm hàm gửi form đăng nhập |
| <a id="e17"></a>`LOGIN-E17` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Email đúng, gõ tay mật khẩu sai `SaiMatKhau-Thu-01`, Enter | [Ảnh 48](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/48-sai-mat-khau-go-tay-mat-khau-sai-go-tay-enter.jpg) | Làm lại (tính là một lần nhập sai) |
| <a id="e18"></a>`LOGIN-E18` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Mật khẩu của `SHOPPER` (lấy từ `.env`) thêm một dấu cách cuối, Enter | [Ảnh 52](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/52-mat-khau-thua-dau-cach-enter.jpg) | Làm lại |
| <a id="e19"></a>`LOGIN-E19` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Sai 3 lần liên tiếp rồi đăng nhập đúng | [Ảnh 53](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/53-dung-sau-3-lan-sai-vao-cua-hang.jpg) | Làm lại |
| <a id="e20"></a>`LOGIN-E20` | ảnh (máy chụp) | 2026-12-17 · không rõ số bản · `SHOPPER` | Điền đúng, nhấn Enter 3 lần liên tiếp | [Ảnh 30](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/30-enter-ba-lan-sau-ba-lan-enter.jpg) | F12 → Network, đếm `login` |

### 6.2 Chưa khám phá
- **Giới hạn số lần đăng nhập sai, hết hạn phiên:** dự án chưa làm (người dùng chốt 2026-11-20); đã gửi 3 lần sai, không thấy khóa.
- **Email/mật khẩu rất dài, ký tự đặc biệt:** gửi lên máy chủ tính là lần sai; không thử thêm khi chưa có ngưỡng.
- **Vai Admin (cổng quản trị):** thiếu tài khoản.
- **Tab "Create account":** thuộc tính năng đăng ký, cần tạo dữ liệu thật.
- **Cookie phiên có đổi theo "Remember me":** cookie không đọc được từ trang.

## 7. Lịch sử thay đổi
| Ngày | Phiên bản hệ thống | Thay đổi | Lý do |
|---|---|---|---|
| 2026-11-20 | không rõ số bản | Tạo mới từ nhật ký khám phá: 4 story, 18 tiêu chí chấp nhận (AC), 4 quy tắc, 6 thông báo, 6 câu hỏi (đều bỏ qua), 20 bằng chứng | Có mã cố định để phân tích requirement và viết test case |
| 2026-12-17 | không rõ số bản | Chụp lại bằng máy, ảnh không che (ảnh 16, 29–51): 16 AC do máy điền từ chữ trên màn hình và chạy lại trên trang thật đều khớp; AC05, AC07, AC10 có ảnh vì hệ thống không khóa khi nhập sai; 2 AC còn `chưa rõ` (đăng xuất ở tab khác, gọi thẳng chức năng quản trị); quy tắc R01–R04 chuyển `suy ra` | Mọi câu "đã thấy" phải do máy chụp và ghi, không lấy từ trí nhớ hay mã trang |
| 2026-12-17 | không rõ số bản | Chụp lại ca mật khẩu thừa dấu cách (ảnh 52, thay ảnh 50) và ca đăng nhập đúng sau 3 lần sai (ảnh 53, thay ảnh 51); bỏ mật khẩu gõ thẳng khỏi bối cảnh `LOGIN-S01-AC07` và bằng chứng `LOGIN-E18`; chạy lại AC07, AC10 trên trang thật: khớp | Bước ghi kèm ảnh 50, 51 và SRS chứa mật khẩu của tài khoản test |
| 2026-12-17 | không rõ số bản | `LOGIN-S01-AC01`, `LOGIN-S03-AC03`: ghi đủ chữ đang hiện lúc vừa mở trang (thêm nút `Show`, `Use customer`, `Customer training login`, `You have been signed out.`…; chữ không ghi có lý do); `LOGIN-S03-AC03` ghi đúng địa chỉ đã mở `/#profile` thay cho `/`; chạy lại trên trang thật: khớp | Bộ kiểm cũ không buộc ghi chữ của màn hình vừa mở trang và bỏ phần sau `#` của địa chỉ (bản vá 3 và 4, Sunny tự áp) |
