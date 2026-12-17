# Bảng phân tích requirement — Đăng nhập (Ecommerce Lite)

| | |
|---|---|
| Nguồn requirement | [dang-nhap.md](../../../srs/ecommerce-lite/dang-nhap.md) (mã `LOGIN`, tình trạng nháp viết từ nhật ký khám phá, chưa có tài liệu nghiệp vụ) |
| Ngày lập | 2026-11-20 |
| Cách làm | Tách, Xoay, Lọc (skill `phan-tich-requirement`) |
| Phạm vi | 28 đơn vị (18 tiêu chí chấp nhận, 4 quy tắc, 6 thông báo). Chỉ **functional**. Chưa viết checklist hay test case |
| Câu hỏi gửi BA | [cau-hoi-cho-ba.md](cau-hoi-cho-ba.md) |

## 1. Cách đọc
**Mỗi dòng trả lời ba câu:** (1) người dùng làm gì, (2) requirement cho biết gì hoặc chỗ nào chưa rõ, (3) cần hỏi BA câu gì.

**Cách đọc mã:** `LOGIN` là tên tính năng đăng nhập; `S01` là story số 1; `AC01` là tiêu chí số 1 của story đó; `R01` là quy tắc dữ liệu; `M01` là thông báo của hệ thống.

**Cột Trạng thái:**
- **✅ Đã rõ:** requirement trả lời đủ để biết thế nào là đúng. **Lưu ý:** SRS này viết từ việc quan sát hệ thống (chưa có tài liệu nghiệp vụ hay BA xác nhận), nên "đã rõ" nghĩa là rõ trong phạm vi hành vi đã quan sát, chưa phải xác nhận chính thức. Người dùng đã chốt (2026-11-20) hành vi đã quan sát là cơ sở để viết test case.
- **❓ + loại vấn đề:** Thiếu thông tin, Chưa rõ nghĩa, Hai chỗ nói khác nhau, Số liệu không chính xác, hoặc Trình bày không thống nhất.

**Cách xử lý câu hỏi:** có ba nhóm (🚨 Hỏi BA ngay, 📋 Hỏi BA sau, 🔍 Tự kiểm tra trên hệ thống trước). Lần phân tích này **không có câu hỏi nào** (xem mục 7).

## 2. Giải thích thuật ngữ (theo requirement)
| Thuật ngữ | Nghĩa |
|---|---|
| Customer | Vai khách hàng của cửa hàng; tài khoản `SHOPPER` là Customer |
| Use customer | Nút trên màn hình đăng nhập tự điền email và mật khẩu mẫu của tài khoản Customer |
| Sign in / Sign out | Đăng nhập / đăng xuất |
| `/api/me` | Địa chỉ hệ thống trả về người đang đăng nhập; 401 nghĩa là chưa đăng nhập |
| Cổng quản trị | Phần Dashboard, Products, Orders… dành cho Admin, Customer không được dùng |

## 3. Câu trả lời đã nhận
| Mã | Nội dung trả lời | Nguồn | Áp dụng cho | Còn lại |
|---|---|---|---|---|
| TL-01 | Dự án chưa làm kiểm định định dạng email, tác dụng của Remember me, khung tài khoản mẫu, thông báo khi Customer mở địa chỉ quản trị, tab đầu tự thoát khi đăng xuất ở tab khác: không hỏi BA, không viết test case kỳ vọng, không báo bug | Người dùng (tester) chốt, 2026-11-20, trong chat; chưa có xác nhận của BA | LOGIN-Q01 đến LOGIN-Q05 | Xem lại khi người dùng nói dự án đã làm |
| TL-02 | Dự án chưa làm giới hạn số lần đăng nhập sai, thời gian sống/hết hạn phiên, yêu cầu thời gian chờ đăng nhập: không hỏi, không test, không báo bug | Người dùng (tester) chốt, 2026-11-20, trong chat; chưa có xác nhận của BA | LOGIN-Q06 | Chưa có ngưỡng nào; không tự đặt con số |

## 4. Tổng kết
| Chỉ số | Số lượng |
|---|---|
| Đơn vị chỉ có phần ✅ | 27 |
| Đơn vị có cả ✅ và ❓ | 1 |
| Đơn vị chỉ có ❓ | 0 |
| Tổng | 28 |
| Câu hỏi: 🚨 / 📋 / 🔍 | 1 / 0 / 0 |

## 5. Bảng soát theo từng story

### Đăng nhập bằng email và mật khẩu (LOGIN-S01)

| Mã | Tình huống (người dùng làm gì) | Requirement cho biết gì, hoặc chỗ chưa rõ | Trạng thái | Câu hỏi gửi BA | Trích nguyên văn |
|---|---|---|---|---|---|
| LOGIN-S01-AC01 | Chưa đăng nhập. Mở `/`. | Hiện `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/`” |
| LOGIN-S01-AC02 | Đang ở form đăng nhập, hai ô trống. Bấm `Sign in →`. | Hiện `Enter your email address.`, `Enter your password.`; `Email address`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | ✅ Đã rõ (theo quan sát) | — | “Hiện `Enter your email address.`, `Enter your password.`; `Email address`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước” |
| LOGIN-S01-AC03 | Vừa mở trang đăng nhập, chưa điền ô nào. Điền `Email address`: `abc`, nhấn phím `Enter`. | Hiện `Enter your password.`; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | ✅ Đã rõ (theo quan sát) | — | “Hiện `Enter your password.`; `Password`: viền đỏ (rgb(200, 76, 76)), không đánh dấu lỗi; trình duyệt không bật bong bóng báo lỗi nào; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước” |
| LOGIN-S01-AC04 | Chưa đăng nhập; điền email và mật khẩu của tài khoản `SHOPPER` (lấy từ `.env`); không đánh dấu Remember me. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), bấm `Sign in →`. | Hiện `Shop`, `My orders`, `Profile`, `Bag`, `WELCOME, SUNNY`, `Shop the collection`, `5 products`; không ghi 42 dòng chữ mới khác (ký hiệu, số trên giỏ, chữ viết tắt tên, lời quảng cáo, tên và giá từng sản phẩm, dòng chân trang: nội dung của cửa hàng, không phải phản hồi của việc đăng nhập); mất chữ `Run the shop.` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Shop`, `My orders`, `Profile`, `Bag`, `WELCOME, SUNNY`, `Shop the collection`, `5 products`; không ghi 42 dòng chữ mới khác (ký hiệu, số trên giỏ, chữ viết tắt tên, lời quảng cáo, tên và giá từng sản phẩm, dòng chân trang: nội dung của cửa hàng, không phải phản hồi của việc đăng nhập); mất chữ `Run the shop.`” |
| LOGIN-S01-AC05 | Vừa mở trang đăng nhập; email `khongtontai@sunny.test` (không có tài khoản nào dùng), mật khẩu đúng của `SHOPPER`. Điền `Email address`: `khongtontai@sunny.test`, điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`. | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login`” |
| LOGIN-S01-AC06 | Email của tài khoản `SHOPPER`, mật khẩu là một chuỗi tester tự đặt, khác mật khẩu thật. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: `SaiMatKhau-Thu-01`, nhấn phím `Enter`. | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login`” |
| LOGIN-S01-AC07 | Vừa mở trang đăng nhập; email của `SHOPPER`, mật khẩu của `SHOPPER` (lấy từ `.env`) kèm một dấu cách ở cuối. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: `${ECOMMERCE_LITE_SHOPPER_PASSWORD} `, nhấn phím `Enter`. | Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Email or password is incorrect.`; hiện thoáng qua rồi tắt `Signing in…`; gửi lên máy chủ `POST /api/auth/login`” |
| LOGIN-S01-AC08 | Chưa đăng nhập. Điền `Email address`: `SHOPPER@SUNNY.TEST`, điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`. | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login`” |
| LOGIN-S01-AC09 | Chưa đăng nhập; email và mật khẩu đúng của tài khoản `SHOPPER` đã điền. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`, nhấn phím `Enter`, nhấn phím `Enter`. | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login`” |
| LOGIN-S01-AC10 | Ngay trước đó bị từ chối 3 lần liên tiếp (máy chủ trả 401 cả 3 lần, các ca `LOGIN-S01-AC05`, `LOGIN-S01-AC06`, `LOGIN-S01-AC07`). Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`. | Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login` | ✅ Đã rõ (theo quan sát) | — | “Hiện `WELCOME, SUNNY`, `My orders`; không ghi 48 dòng chữ mới khác (các chữ khác của trang cửa hàng giống hệt ca đăng nhập đúng LOGIN-S01-AC04); gửi lên máy chủ `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login`, `POST /api/auth/login`” |
| LOGIN-S01-AC11 | Vừa đăng nhập thành công bằng `SHOPPER`. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), bấm `Sign in →`. | Hiện `WELCOME, SUNNY`; không ghi 49 dòng chữ mới khác (các chữ khác của trang cửa hàng đã ghi ở LOGIN-S01-AC04) | ✅ Đã rõ (theo quan sát) | — | “Hiện `WELCOME, SUNNY`; không ghi 49 dòng chữ mới khác (các chữ khác của trang cửa hàng đã ghi ở LOGIN-S01-AC04)” |

### Hỗ trợ khi nhập mật khẩu (LOGIN-S02)

| Mã | Tình huống (người dùng làm gì) | Requirement cho biết gì, hoặc chỗ chưa rõ | Trạng thái | Câu hỏi gửi BA | Trích nguyên văn |
|---|---|---|---|---|---|
| LOGIN-S02-AC01 | Ở form đăng nhập, ô mật khẩu có chuỗi thử `Demo-1234` (không phải mật khẩu thật). Điền `Password`: `Demo-1234`, bấm `Show password`. | Hiện `Hide` | ✅ Đã rõ (theo quan sát) | — | “Hiện `Hide`” |
| LOGIN-S02-AC02 | Ở form đăng nhập. Bấm `Forgot password?`. | Hiện `Password recovery is disabled in the training environment.`; địa chỉ là `/`; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước | ✅ Đã rõ (theo quan sát) | — | “Hiện `Password recovery is disabled in the training environment.`; địa chỉ là `/`; không gửi yêu cầu nào lên máy chủ kể từ lần chụp trước” |

### Giữ phiên và đăng xuất (LOGIN-S03)

| Mã | Tình huống (người dùng làm gì) | Requirement cho biết gì, hoặc chỗ chưa rõ | Trạng thái | Câu hỏi gửi BA | Trích nguyên văn |
|---|---|---|---|---|---|
| LOGIN-S03-AC01 | Đã đăng nhập, đang ở cửa hàng. Tải lại trang. | Vào lại cửa hàng, vẫn đăng nhập (hiện “WELCOME, SUNNY”, “My orders”). | ✅ Đã rõ (theo quan sát) | — | “Hiện `WELCOME, SUNNY`, `My orders`” |
| LOGIN-S03-AC01 | **Phần còn chưa rõ** của dòng trên | SRS ghi lại điều đã thấy: trong lúc tải lại, form đăng nhập (“Sign in to your workspace”) hiện thoáng qua rồi tắt, trước “Loading your store…”. Test case TC-007 lại mong không hiện form. Chưa có tài liệu nào nói form có được hiện ra hay không. | ❓ Chưa rõ nghĩa | **A1. Đã đăng nhập mà tải lại trang thì form đăng nhập có được hiện ra không?** (🚨 Hỏi BA ngay) | — |
| LOGIN-S03-AC02 | Đã đăng nhập, đang ở cửa hàng. Điền `Email address`: tên đăng nhập của tài khoản SHOPPER (lấy từ .env), điền `Password`: mật khẩu của tài khoản SHOPPER (lấy từ .env), nhấn phím `Enter`, bấm `Sign out`. | Hiện `You have been signed out.`, `Sign in to your workspace`, `Email address`, `Password`; không ghi 21 dòng chữ mới khác (chữ giới thiệu và các nhãn khác của màn hình đăng nhập, đã ghi ở LOGIN-S01-AC01); gửi lên máy chủ `POST /api/auth/logout` | ✅ Đã rõ (theo quan sát) | — | “Hiện `You have been signed out.`, `Sign in to your workspace`, `Email address`, `Password`; không ghi 21 dòng chữ mới khác (chữ giới thiệu và các nhãn khác của màn hình đăng nhập, đã ghi ở LOGIN-S01-AC01); gửi lên máy chủ `POST /api/auth/logout`” |
| LOGIN-S03-AC03 | Vừa đăng xuất. Mở `/#profile`. | Hiện `You have been signed out.`, `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/#profile` | ✅ Đã rõ (theo quan sát) | — | “Hiện `You have been signed out.`, `Sign in`, `Create account`, `WELCOME BACK`, `Sign in to your workspace`, `Use the training account or your own learner account.`, `Customer training login`, `Use customer`, `Email address`, `Password`, `Forgot password?`, `Show`, `Remember me on this device`; không ghi 11 dòng chữ mới khác (logo, chữ viết tắt tên, lời giới thiệu và dòng chân trang: nội dung trình bày của trang, không phải phần đăng nhập); địa chỉ là `/#profile`” |
| LOGIN-S03-AC04 | Tab 1 và tab 2 cùng đăng nhập; đã đăng xuất ở tab 2. Ở tab 1 chuyển trang (mở `#my-orders`). | Chưa chụp lại bằng máy: công cụ chụp (`scripts/chup-thao-tac.py`) chỉ điều khiển một tab. Lần khám phá 20/11 và lượt chạy TC-017 thấy tab 1 hiện form đăng nhập sau khi chuyển trang | ✅ Đã rõ (theo quan sát) | — | “Chưa chụp lại bằng máy: công cụ chụp (`scripts/chup-thao-tac.py`) chỉ điều khiển một tab. Lần khám phá 20/11 và lượt chạy TC-017 thấy tab 1 hiện form đăng nhập sau khi chuyển trang” |

### Quyền của Customer với phần quản trị (LOGIN-S04)

| Mã | Tình huống (người dùng làm gì) | Requirement cho biết gì, hoặc chỗ chưa rõ | Trạng thái | Câu hỏi gửi BA | Trích nguyên văn |
|---|---|---|---|---|---|
| LOGIN-S04-AC01 | Đăng nhập bằng `SHOPPER` (Customer). Gọi `GET /api/dashboard`, `/api/products`, `/api/orders` (F12). | Chưa chụp lại bằng máy: lời từ chối nằm trong nội dung máy chủ trả về, không hiện trên màn hình. Mở `#dashboard` bằng tài khoản Customer thì màn hình hiện trang cửa hàng ([Ảnh 33](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/33-phien-customer-mo-dashboard.jpg)), không gọi API quản trị | ✅ Đã rõ (theo quan sát) | — | “Chưa chụp lại bằng máy: lời từ chối nằm trong nội dung máy chủ trả về, không hiện trên màn hình. Mở `#dashboard` bằng tài khoản Customer thì màn hình hiện trang cửa hàng ([Ảnh 33](../../evidence/ecommerce-lite/features/dang-nhap/screenshots/33-phien-customer-mo-dashboard.jpg)), không gọi API quản trị” |

## 6. Phụ lục: quy tắc và thông báo không gắn với một tiêu chí
| Mã | Tình huống (người dùng làm gì) | Requirement cho biết gì, hoặc chỗ chưa rõ | Trạng thái | Câu hỏi gửi BA | Trích nguyên văn |
|---|---|---|---|---|---|
| LOGIN-R01 | Quy tắc cho trường Email. | Không phân biệt hoa thường; giao diện cắt khoảng trắng đầu/cuối (`trim`) trước khi gửi | ✅ Đã rõ (theo quan sát) | — | “Không phân biệt hoa thường; giao diện cắt khoảng trắng đầu/cuối (`trim`) trước khi gửi” |
| LOGIN-R02 | Quy tắc cho trường Mật khẩu. | Không bị cắt khoảng trắng: thêm dấu cách cuối thì không đăng nhập được; gửi lên máy chủ trong thân `{email, password}` | ✅ Đã rõ (theo quan sát) | — | “Không bị cắt khoảng trắng: thêm dấu cách cuối thì không đăng nhập được; gửi lên máy chủ trong thân `{email, password}`” |
| LOGIN-R03 | Quy tắc cho trường Email và mật khẩu. | Lỗi đăng nhập dùng chung một thông báo cho "email không tồn tại" và "mật khẩu sai", không cho biết ô nào sai | ✅ Đã rõ (theo quan sát) | — | “Lỗi đăng nhập dùng chung một thông báo cho "email không tồn tại" và "mật khẩu sai", không cho biết ô nào sai” |
| LOGIN-R04 | Quy tắc cho trường Email và mật khẩu. | Cả hai ô đều bắt buộc: bỏ trống thì báo ngay trên trang và không gửi yêu cầu lên máy chủ | ✅ Đã rõ (theo quan sát) | — | “Cả hai ô đều bắt buộc: bỏ trống thì báo ngay trên trang và không gửi yêu cầu lên máy chủ” |
| LOGIN-M01 | Bỏ trống ô email. | Thông báo hiện đúng chữ `Enter your email address.` | ✅ Đã rõ (theo quan sát) | — | “`Enter your email address.`” |
| LOGIN-M02 | Bỏ trống ô mật khẩu. | Thông báo hiện đúng chữ `Enter your password.` | ✅ Đã rõ (theo quan sát) | — | “`Enter your password.`” |
| LOGIN-M03 | Email hoặc mật khẩu sai. | Thông báo hiện đúng chữ `Email or password is incorrect.` | ✅ Đã rõ (theo quan sát) | — | “`Email or password is incorrect.`” |
| LOGIN-M04 | Bấm "Forgot password?". | Thông báo hiện đúng chữ `Password recovery is disabled in the training environment.` | ✅ Đã rõ (theo quan sát) | — | “`Password recovery is disabled in the training environment.`” |
| LOGIN-M05 | Đăng xuất. | Thông báo hiện đúng chữ `You have been signed out.` | ✅ Đã rõ (theo quan sát) | — | “`You have been signed out.`” |
| LOGIN-M06 | Customer gọi API quản trị (nội dung lỗi trả về). | chưa chụp lại bằng máy: là nội dung máy chủ trả về, không hiện trên màn hình; xem `LOGIN-S04-AC01` | ✅ Đã rõ (theo quan sát) | — | “(chưa chụp lại bằng máy: là nội dung máy chủ trả về, không hiện trên màn hình; xem `LOGIN-S04-AC01`)” |

## 7. Nhóm 🚨 Hỏi BA ngay
- **A1. Đã đăng nhập mà tải lại trang thì form đăng nhập có được hiện ra không?** (LOGIN-S03-AC01; thêm 2026-12-17 sau lượt smoke có TC-007 Không đạt, bug [BUG-001](bug/BUG-001.md)). Hiểu sai thì TC-007 và bug đổi kết quả.

Ngoài A1 không có câu nào. Lý do:
- Mọi tiêu chí đều có bằng chứng quan sát và hành vi rõ; không có con số nào để tính lại (không có số liệu, công thức trong requirement).
- Sáu điểm chưa rõ trong SRS ([LOGIN-Q01 đến Q06](../../../srs/ecommerce-lite/dang-nhap.md#5-điểm-chưa-rõ-và-câu-hỏi-cho-team)) đều là phần dự án chưa làm theo quyết định của người dùng (TL-01, TL-02): không hỏi BA.
- Lý do "chỉ báo đúng hoặc sai" của màn hình đăng nhập đủ để suy ra không cần test độ dài, ký tự đặc biệt của mật khẩu ở đây (thuộc phần đăng ký).
- Hệ thống cho biết email không phân biệt hoa thường và mật khẩu không bị cắt khoảng trắng: SRS ghi rõ (quy tắc R01, R02), không phải điểm mơ hồ.

## 8. Tự kiểm
- Đủ 28 đơn vị: mọi mã xuất hiện ít nhất một dòng.
- Một câu hỏi (A1, thêm 2026-12-17).
- Trích dẫn đã so từng chuỗi với requirement bằng `kiem-tra.py` (lỗi: 0).

## 9. Lịch sử thay đổi
| Ngày | Thay đổi |
|---|---|
| 2026-11-20 | Tạo mới |
| 2026-12-17 | LOGIN-S03-AC01 tách hai dòng theo SRS chụp lại: phần vào lại cửa hàng ✅, phần form đăng nhập hiện thoáng qua ❓ (câu A1, bug BUG-001). Các dòng khác chưa cập nhật theo SRS chụp lại 17/12 (chờ tester duyệt) |
