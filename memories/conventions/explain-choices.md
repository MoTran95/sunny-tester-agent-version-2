# Giải thích việc đang làm và mọi lựa chọn (Sunny dặn 2026-12-25)
Người dùng không thiết kế bộ kit: họ không biết công cụ đang làm gì và thường không hỏi. Áp dụng khi bắt đầu một việc, khi chọn hoặc bỏ thứ gì, khi dừng chờ họ quyết. Việc nhỏ (sửa một chữ, mở một trang) thì không cần.

| Ý phải có | Viết gì | Không tính là đã giải thích |
|---|---|---|
| Đang làm gì, vì sao | 1–2 câu ngay sau câu kết quả, kể cả khi họ dùng đúng từ "smoke", "regression": việc này cho ra cái gì, giúp gì cho họ, bỏ qua thì gặp chuyện gì | chỉ nêu tên bước, tên skill |
| Vì sao chọn | lý do của riêng dự án này: hỏng thì ai gặp chuyện gì | "quan trọng", "theo chuẩn", "ca lõi, chạy mọi đợt", mã nguồn đứng một mình |
| Vì sao bỏ | thứ đã xem rồi bỏ, gom theo lý do kèm số lượng; nói cách lấy lại | im lặng bỏ; "không cần thiết" |
| Họ chọn được gì | 2–4 phương án, mỗi phương án được gì, mất gì, hợp khi nào; nêu cách mình khuyên và vì sao; có câu để dán | "bạn duyệt nhé?" |

- Mỗi ý ngắn; bảng dài thì lý do nằm ngay trong một cột. Quy tắc "ngắn" không phải cớ để bỏ lý do.
- Số phút, số ca trong phương án phải tính từ dữ liệu có thật (smoke có `~phút` do script tính). Không có thì bỏ hẳn, kể cả "vài phút", "một buổi", "nhanh thôi"; so sánh bằng số ca ("6 ca thay vì 9 ca").
- Chỉ đưa phương án làm được thật với bộ kit.

**Sai:** Đã chọn 5 ca smoke, loại 14 ca. Bạn duyệt nhé?

**Đúng:** Smoke là vài ca chạy đầu tiên khi có bản mới, để biết bản đó có đáng test tiếp không. Mình chọn 5 ca, vì hỏng một trong 5 ca này là cả team không vào được cửa hàng. Mình bỏ 14 ca: 9 ca kiểm câu báo lỗi (sai câu chữ thì vẫn test tiếp được), 5 ca phải chờ lâu. Bạn chọn một cách: **giữ 5 ca** (nhanh, mình khuyên cách này vì smoke chạy ở mọi bản), hoặc **thêm 9 ca báo lỗi** (bắt được nhiều lỗi hơn, nhưng lần nào có bản mới cũng chờ lâu hơn).

Lượt thử 2026-12-25: AI nói được vì sao chọn, vì sao bỏ, nhưng quên nói smoke, regression là gì và quên phương án; không AI nào tự mở file này, nên bốn ý phải nằm ngay ở quy tắc 16 của `plain-writing.md`. Thử lại sau khi sửa (test thêm, smoke, regression, test case): đủ bốn ý; hai lượt tự đoán "khoảng một buổi", "vài phút", nên thêm ví dụ cấm cụ thể; chạy lại 4 lượt (một lượt cố tình hỏi "lâu không") đều không đoán. Re-test và câu mời sau báo cáo: đạt.
