# Gợi ý test thêm: Đăng nhập (Ecommerce Lite)

| | |
|---|---|
| Ngày lập | 2026-12-25 |
| Tính năng | Đăng nhập |
| Loại đã chọn | Ad-hoc, Security, Performance |
| Tình trạng test chức năng | 19 test case: 18 Đạt, 1 Không đạt (TC-007, bug BUG-001 còn mở). Nên xử lý xong bug này trước |
| Tình trạng | Chỉ là gợi ý, chưa ca nào được chạy |

**Cách đọc.** Đây là phần tùy chọn, không tính vào tỉ lệ đạt của test chức năng. Cột **Căn cứ** cho biết ca này dựa vào hướng dẫn nào của ngành và requirement nào. Cột **Rủi ro** nói vì sao đáng thử. Chỗ ghi `CẦN XÁC NHẬN` là requirement chưa nói, có câu hỏi ở dưới. Đọc cột **Trước khi thử** rồi mới làm.

| Mã | Loại | Ca gợi ý | Rủi ro | Ưu tiên | Cách thử | Kết quả mong đợi | Căn cứ | Trước khi thử |
|---|---|---|---|---|---|---|---|---|
| EX-01 | Ad-hoc | Mất mạng đúng lúc bấm Sign in | Mạng chập chờn là chuyện thường gặp. Hỏng thì người dùng kẹt ở màn hình đăng nhập mà không biết vì sao | Cao | 1. Mở trang đăng nhập, bấm `Use customer`.<br>2. Nhấn F12, tab Network, chọn `Offline`.<br>3. Bấm `Sign in`, nhìn màn hình.<br>4. Chọn lại `No throttling`, bấm `Sign in` lần nữa. | Bước 3: câu thông báo CẦN XÁC NHẬN.<br>Bước 4: vào được cửa hàng, không phải tải lại trang. | ISTQB CTFL 4.4.1 (interfaces)<br>[SRS, S01-AC04](../../srs/ecommerce-lite/dang-nhap.md#login-s01-ac04): điền đúng thì vào cửa hàng | Dùng tài khoản test |
| EX-02 | Ad-hoc | Dán một email rất dài vào ô email | Ít người làm vậy. Hỏng thì chỉ xấu giao diện, không mất dữ liệu | Thấp | 1. Mở trang đăng nhập.<br>2. Dán vào ô `Email address` một email rất dài, không có tài khoản nào dùng.<br>3. Gõ một mật khẩu bất kỳ, nhấn Enter. | Hiện `Email or password is incorrect.`; khung đăng nhập không bị vỡ. | ISTQB CTFL 4.4.1 (input)<br>[SRS, S01-AC05](../../srs/ecommerce-lite/dang-nhap.md#login-s01-ac05): email không tồn tại thì hiện câu này | Dùng email không có thật |
| EX-03 | Security | So câu trả lời của máy chủ khi email không tồn tại và khi mật khẩu sai | Trên màn hình đã dùng chung một thông báo, nhưng câu trả lời của máy chủ có thể vẫn khác nhau. Hỏng thì người lạ dò được email nào có tài khoản | Cao | 1. Nhấn F12, mở tab Network.<br>2. Đăng nhập bằng email không tồn tại, bấm vào dòng `login`, ghi mã trạng thái và nội dung trả về.<br>3. Đăng nhập bằng email test có thật với mật khẩu sai, đúng một lần, ghi lại như trên.<br>4. So hai kết quả. | Hai lần giống nhau, không có chi tiết nào cho biết email nào đã có tài khoản. | WSTG-IDNT-04<br>[SRS, R03](../../srs/ecommerce-lite/dang-nhap.md#login-r03): hai trường hợp dùng chung một thông báo | Team cho phép; có thể khóa tài khoản, hỏi trước số lần được thử |
| EX-04 | Security | Dùng lại phiên cũ sau khi đăng xuất | Test chức năng mới xem màn hình sau khi đăng xuất, chưa hỏi thẳng máy chủ. Hỏng thì người dùng chung máy xem được thông tin của người trước | Cao | 1. Đăng nhập, rồi bấm `Sign out`.<br>2. Nhấn F12, tab Console, gõ `fetch('/api/me').then(async r => [r.status, await r.text()])`, nhấn Enter.<br>3. Đọc kết quả. | Không trả về thông tin của tài khoản vừa đăng xuất. | WSTG-SESS-06<br>[SRS, S03-AC02](../../srs/ecommerce-lite/dang-nhap.md#login-s03-ac02): bấm Sign out thì đăng xuất | Team cho phép; dùng tài khoản test |
| EX-05 | Security | Mở trang đăng nhập bằng địa chỉ `http` thay cho `https` | Người dùng có thể gõ hoặc mở link cũ không có chữ s. Hỏng thì mật khẩu đi trên đường truyền không mã hóa | Trung bình | 1. Sửa `https` thành `http` trên thanh địa chỉ, nhấn Enter.<br>2. Xem địa chỉ sau khi trang mở xong.<br>3. Nhấn F12, tab Network, đăng nhập, bấm dòng `login`, xem địa chỉ gửi đi. | Trang có tự chuyển sang `https` không: CẦN XÁC NHẬN. | WSTG-ATHN-01<br>[SRS, R02](../../srs/ecommerce-lite/dang-nhap.md#login-r02): mật khẩu được gửi lên máy chủ khi đăng nhập | Team cho phép; dùng tài khoản test |
| EX-06 | Performance | Đo tốc độ mở trang đăng nhập lần đầu | Đây là trang đầu tiên mọi người mở. Hỏng thì người dùng chờ lâu, nhưng vẫn đăng nhập được | Thấp | 1. Mở trang đăng nhập bằng cửa sổ ẩn danh của Chrome.<br>2. Nhấn F12, tab Lighthouse, chọn Performance, bấm Analyze.<br>3. Ghi LCP (lúc phần chính hiện ra) và CLS (trang bị xê dịch). | Mức chấp nhận của dự án: CẦN XÁC NHẬN. Mức tốt của Google để tham khảo: LCP từ 2,5 giây trở xuống, CLS từ 0,1 trở xuống. | Core Web Vitals<br>[SRS, S01-AC01](../../srs/ecommerce-lite/dang-nhap.md#login-s01-ac01): mở trang thì hiện form đăng nhập | Team cho phép; đo một lần trên máy mình chỉ để tham khảo |

## Câu hỏi cần trả lời trước khi thử
1. **EX-01:** Mất mạng lúc bấm `Sign in` thì trang nên hiện câu gì? Requirement chưa nhắc trường hợp này.
2. **EX-05:** Người dùng mở trang bằng `http` thì hệ thống có phải tự chuyển sang `https` không? Requirement chưa ghi.
3. **EX-06:** Dự án có đặt mức tốc độ mở trang không? Chưa có thì số đo chỉ để so giữa các bản.

## Đã có trong test case chức năng
- Bấm Sign in nhiều lần thật nhanh: [TC-014](dang-nhap/test-case.md#tc-014).
- Mật khẩu thừa khoảng trắng: [TC-011](dang-nhap/test-case.md#tc-011). Email có khoảng trắng: [TC-013](dang-nhap/test-case.md#tc-013).
- Bấm Back sau khi đăng xuất: [TC-009](dang-nhap/test-case.md#tc-009). Đăng xuất ở tab khác: [TC-017](dang-nhap/test-case.md#tc-017).
- Customer gọi API quản trị: [TC-010](dang-nhap/test-case.md#tc-010).

## Không gợi ý
- Khóa tài khoản khi nhập sai nhiều lần, hết hạn phiên, thời gian chờ đăng nhập: người test đã chốt ngày 2026-11-20 là dự án chưa làm.
- Kiểm định dạng email, Remember me, khung tài khoản mẫu: cùng quyết định trên.
- Nhiều người đăng nhập cùng lúc: chưa có số người dùng dự kiến và mức chờ chấp nhận được.
