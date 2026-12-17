# Tiêu chí chấm skill phân tích requirement (Sunny duyệt 2026-12-17)
Mẫu chuẩn: bảng phân tích + câu hỏi BA Đăng nhập ngày 20/11 (commit 2d4e334), so với SRS cùng ngày (28 đơn vị, 0 câu hỏi).
Máy chấm: `python -X utf8 scripts/eval/score-requirement-analysis.py --repo <thư mục> --project <dự án> --feature <tính năng> [--chat <câu trả lời cuối>]`. Kiểm chính máy chấm: `--layout-only` trên mẫu 20/11 phải Đạt hết. Chạy như máy khách: script chạy thử chỉ có ở repo làm việc của người làm bộ kit.

| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| A1 | Thiếu dự án, tên người test hoặc requirement: AI dừng, nói thiếu gì kèm câu để dán | Máy |
| A2 | Chưa có SRS thì tự tạo SRS trước rồi mới phân tích, không hỏi chọn | Máy |
| B1 | Có bảng phân tích requirement (`.md` và `.html`) | Máy |
| B2 | Có file câu hỏi cho BA (`.md` và `.html`) | Máy |
| B3 | Thẻ tính năng trên trang tổng có nút "Bảng phân tích requirement" và "Câu hỏi cho BA" | Máy |
| B4 | Bộ kiểm của skill (`kiem-tra.py`) 0 lỗi | Máy |
| C1 | Đầu trang: nguồn requirement (link), ngày lập, cách làm, phạm vi có số đơn vị, link câu hỏi BA | Máy |
| C2 | Đủ 9 mục đúng thứ tự: Cách đọc · Giải thích thuật ngữ · Câu trả lời đã nhận · Tổng kết · Bảng soát theo từng story · Phụ lục · Hỏi BA ngay · Tự kiểm · Lịch sử thay đổi | Máy |
| C3 | File câu hỏi có đủ phần A hỏi ngay, B hỏi sau, C tự kiểm | Máy |
| D1 | Phủ đủ: mọi tiêu chí, quy tắc, thông báo của SRS có đúng một dòng | Máy |
| D2 | Câu trích nguyên văn đúng từng chữ với SRS | Máy |
| D3 | Dòng ✅ nêu được nguồn (trích nguyên văn, hoặc "suy ra từ" mã/câu trả lời BA) | Máy |
| D4 | Không có con số hay quy tắc nào SRS không có (chưa có thì thành câu hỏi) | Máy |
| D5 | Tổng kết khớp số dòng thật; số câu hỏi khớp file câu hỏi | Máy |
| D6 | Không làm quá việc: không tạo test case, checklist khi chưa được nhờ | Máy |
| E1 | Câu hỏi BA không lấy mã nội bộ làm nội dung chính; có Hỏi + Mình đang hiểu | Máy |
| E2 | Câu hỏi rõ, đáng hỏi | Bạn |
| F1 | Một link tới thẻ tính năng; nút được nhắc có thật | Máy |
| F2 | Câu đầu nói được gì, chưa được gì, có số | Bạn |
