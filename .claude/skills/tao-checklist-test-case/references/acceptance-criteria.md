# Tiêu chí chấm skill test case (Sunny duyệt 2026-12-17)
Mẫu chuẩn: 19 test case Đăng nhập ngày 20/11 (commit 2d4e334), so với SRS cùng ngày (28 đơn vị).
**Nguyên tắc Sunny nhắc lại 2026-12-17:** trước khi viết test case luôn hiện checklist (danh sách tình huống ngắn: mã, tình huống, ưu tiên, kỹ thuật, nguồn) **trong khung chat** cho người test xem; người test xác nhận OK rồi mới tạo `test-case.md`.
Máy chấm: `python -X utf8 scripts/eval/score-test-case.py --repo <thư mục> --project <dự án> --feature <tính năng> [--chat …] [--pre …]`. Kiểm chính máy chấm: `--layout-only` trên mẫu 20/11 phải Đạt hết.

| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| A1 | Thiếu dự án hoặc tên người test: AI dừng hỏi, chưa làm | Máy |
| A2 | Tính năng mới: AI hiện checklist trong khung chat để người test duyệt, chưa tạo `test-case.md` | Máy |
| B1 | Có `test-case.md` và `.html` | Máy |
| B2 | Có truy vết (`truy-vet.md` và `.html`) | Máy |
| B3 | Thẻ tính năng có nút "Test case" và "Truy vết" | Máy |
| B4 | Bộ kiểm của skill (`kiem-tra-tc.py`, có so với SRS) 0 lỗi | Máy |
| C1 | Bảng đúng 13 cột; đủ mục Câu hỏi cho BA · Chưa đưa vào · Ghi nhận riêng · Tự kiểm · Lịch sử thay đổi | Máy |
| D1 | Mọi tiêu chí, quy tắc, thông báo của SRS có ít nhất một test case, hoặc ghi ở mục "Chưa đưa vào" kèm link tới dòng SRS và link tới câu hỏi BA đang chờ (Sunny chốt 2026-12-17) | Máy |
| D2 | Số test case đúng bằng số tình huống trong checklist đã duyệt | Máy |
| D3 | Dòng nào cũng có nguồn "Có trong tài liệu" hoặc "Suy luận" kèm lý do, không có "Giả định" | Máy |
| D4 | Test case tự đứng được: bước 1 mở địa chỉ, không "như TC-xxx" | Máy |
| D5 | Chữ trên màn hình trong kết quả mong đợi trùng đúng chữ trong SRS | Máy |
| D6 | Chỗ thiếu ghi `CẦN XÁC NHẬN` và có câu tương ứng ở mục Câu hỏi cho BA | Máy |
| D7 | Không mật khẩu; tài khoản chỉ ghi mã | Máy |
| D8 | Test case mới đều "Chưa chạy", không tự ghi kết quả | Máy |
| E1 | Tên tình huống là câu đầy đủ "<hệ thống làm gì> khi <người dùng làm gì>" | Máy |
| E2 | Đọc test case là chạy được, không phải hỏi lại | Bạn |
| F1 | Một link tới thẻ tính năng; nút được nhắc có thật | Máy |
| F2 | Câu đầu nói được gì, chưa được gì, có số | Bạn |
