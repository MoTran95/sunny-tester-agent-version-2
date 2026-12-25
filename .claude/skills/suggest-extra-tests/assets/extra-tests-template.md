# Gợi ý test thêm: Đặt hàng (ví dụ mẫu)

| | |
|---|---|
| Ngày lập | YYYY-MM-DD |
| Tính năng | Đặt hàng (ví dụ trung lập, không phải requirement thật) |
| Loại đã chọn | Ad-hoc, Security, Performance |
| Tình trạng test chức năng | 12 test case: 12 Đạt |
| Tình trạng | Chỉ là gợi ý, chưa ca nào được chạy |

**Cách đọc.** Đây là phần tùy chọn, không tính vào tỉ lệ đạt của test chức năng. Cột **Căn cứ** cho biết ca này dựa vào hướng dẫn nào của ngành và requirement nào. Cột **Rủi ro** nói vì sao đáng thử. Chỗ ghi `CẦN XÁC NHẬN` là requirement chưa nói, có câu hỏi ở dưới. Đọc cột **Trước khi thử** rồi mới làm.

| Mã | Loại | Ca gợi ý | Rủi ro | Ưu tiên | Cách thử | Kết quả mong đợi | Căn cứ | Trước khi thử |
|---|---|---|---|---|---|---|---|---|
| EX-01 | Ad-hoc | Bấm Đặt hàng nhiều lần liên tiếp thật nhanh | Người mua hay bấm lại khi trang chậm. Hỏng thì khách bị đặt trùng đơn | Cao | 1. Thêm một món vào giỏ.<br>2. Bấm `Đặt hàng` ba lần thật nhanh.<br>3. Mở danh sách đơn hàng. | Chỉ có một đơn hàng mới. | ISTQB CTFL 4.4.1 (logic)<br>[SRS, S01-AC01](../../srs/du-an-mau/dat-hang.md#order-s01-ac01): mỗi lần đặt tạo một đơn | Dùng tài khoản test |
| EX-02 | Security | Mở đơn hàng của tài khoản khác bằng cách đổi mã trên địa chỉ | Mã đơn nằm ngay trên địa chỉ nên ai cũng đổi được. Hỏng thì lộ thông tin khách khác | Cao | 1. Đăng nhập tài khoản test A, mở một đơn hàng.<br>2. Đổi mã đơn trên địa chỉ thành mã đơn của tài khoản test B. | Không xem được đơn của B. Câu thông báo: CẦN XÁC NHẬN. | WSTG-ATHZ-04<br>[SRS, S02-AC01](../../srs/du-an-mau/dat-hang.md#order-s02-ac01): khách chỉ xem đơn của mình | Team cho phép; chỉ dùng hai tài khoản test của mình |
| EX-03 | Performance | Nhiều người đặt hàng cùng lúc | Có đợt khuyến mãi thì nhiều người đặt cùng lúc. Hỏng thì mất đơn đúng lúc đông khách | Trung bình | 1. Hỏi team số người dùng dự kiến.<br>2. Dùng công cụ tạo tải cho số người đó cùng đặt hàng.<br>3. Ghi thời gian chờ và số đơn lỗi. | Thời gian chờ và số người: CẦN XÁC NHẬN. | ISTQB CT-PT 1.2 (concurrency)<br>[SRS, S01-AC01](../../srs/du-an-mau/dat-hang.md#order-s01-ac01) | Team cho phép; cần công cụ tạo tải và người có kinh nghiệm |

## Câu hỏi cần trả lời trước khi thử
1. **EX-02:** Khách mở đơn hàng không phải của mình thì trang nên hiện câu gì? Requirement mới nói khách chỉ xem được đơn của mình.
2. **EX-03:** Lúc đông nhất dự kiến có bao nhiêu người đặt hàng cùng lúc, và chờ tối đa bao lâu là chấp nhận được?

## Đã có trong test case chức năng
- Không có.

## Không gợi ý
- Không có.
