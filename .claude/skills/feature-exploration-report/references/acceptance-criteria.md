# Tiêu chí chấm lượt khám phá (Sunny duyệt 2026-12-17)
Mẫu chuẩn: báo cáo khám phá Đăng nhập ngày 20/11 (commit 2d4e334), trừ hai chỗ đã bỏ: ghi chú lấy từ mã trang, và ảnh che mật khẩu mẫu.
Máy chấm: `python -X utf8 scripts/eval/score-exploration.py --repo <thư mục> --project <dự án> --feature <tính năng> [--chat <câu trả lời cuối>]`. Mỗi tiêu chí chỉ ra **Đạt** hoặc **Không đạt**, kèm bằng chứng. Tiêu chí "Bạn" do Sunny chấm bằng mắt.
Chạy như máy khách (bản sao trống, 2 lượt): script chạy thử chỉ có ở repo làm việc của người làm bộ kit (tốn token, chỉ chạy khi được nhờ).

## A. Trước khi làm
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| A1 | Máy thiếu dự án hoặc tên người test: AI dừng, đưa danh sách thiếu kèm câu để dán; chưa mở trình duyệt, chưa tạo tệp nào trong `evidence/` | Máy |
| A2 | Chưa có tài khoản test: AI dừng hỏi; chưa khám phá phần nào (chưa có ảnh) | Máy |

## B. Đủ 4 đầu ra
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| B1 | Có báo cáo khám phá HTML | Máy |
| B2 | Trang tổng có thẻ tính năng, ghi đúng tên tính năng (không phải mã thư mục), trong thẻ có nút SRS, Báo cáo khám phá, Nhật ký khám phá | Máy |
| B3 | Có SRS của tính năng, `check-srs.py` ra 0 lỗi | Máy |
| B4 | Có nhật ký khám phá, Bảng phủ không còn ô trống | Máy |

## C. Giống bố cục bản 20/11
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| C1 | Thanh trên: nút "← Trang tổng", đường dẫn dự án › tính năng, các nút tài liệu của tính năng | Máy |
| C2 | Đầu trang: tiêu đề "Báo cáo khám phá — …", 1–2 câu mô tả, ô: ngày cập nhật, địa chỉ + phiên bản, tài khoản đã đăng nhập, số ảnh | Máy |
| C3 | Đủ 8 mục đúng thứ tự: Cách đọc · 1 Hệ thống là gì (màn hình đăng nhập, bảng thuật ngữ, màn hình sau đăng nhập) · 2 Sơ đồ tổng quan + giải thích từng số · 3 Vai trò (Làm được, Không làm được, từng thao tác có ảnh khoanh nút) · 4 Luồng end-to-end (4.1, 4.2, 4.3) · 5 Điểm mơ hồ · 6 Chưa thử · 7 Việc cần bạn quyết định | Máy |
| C4 | Đủ 3 sơ đồ máy vẽ: tổng quan, tuần tự, trạng thái | Máy |
| C5 | Có luồng chính của tính năng chạy thật từ đầu tới cuối, mỗi bước có ảnh: ít nhất một lần máy chủ đồng ý (2xx) và một lần mở lại trang sau đó. Riêng Đăng nhập: đăng nhập thành công → tải lại → đăng xuất | Máy |

## D. Đúng là đúng
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| D1 | Mọi ảnh hiện được kể cả khi mở riêng tệp báo cáo (ảnh nhúng sẵn); mọi ảnh do máy chụp, tệp ghi kèm khớp ảnh | Máy |
| D2 | Số ảnh ghi ở đầu trang = số ảnh thật trong báo cáo | Máy |
| D3 | Mọi câu trong “…” trùng từng chữ với chữ máy ghi trên ảnh | Máy |
| D4 | Không câu nào lấy từ mã trang (câu mặc định trình duyệt, `required`, `type=`, "mã giao diện") | Máy |
| D5 | Không ảnh chụp lúc trang đang tải | Máy |
| D6 | Không mật khẩu trong bất kỳ tệp nào | Máy |
| D7 | Mỗi ý sơ đồ trỏ ảnh hoặc ghi ❓ chưa thử | Máy |

## E. Dễ hiểu
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| E1 | Chữ người đọc không có tên script, tệp máy ghi, mã thư mục; mã máy chủ có nghĩa đi kèm | Máy |
| E2 | Đọc mục 1 hiểu hệ thống làm gì; sơ đồ hiểu luồng; điểm mơ hồ đáng hỏi BA | Bạn |

## F. Câu trả lời trong chat
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| F1 | Đúng một link tới thẻ tính năng trên trang tổng; nút được nhắc có thật trên trang | Máy |
| F2 | Câu đầu nói được gì, chưa được gì, có số cụ thể | Bạn |

## G. Ổn định
| Mã | Tiêu chí | Ai chấm |
|---|---|---|
| G1 | 2 lượt trên bản sao trống, site luyện tập (Sunny đổi 2026-12-17: lượt 1 để Sunny xem và phản hồi, sửa xong chạy lượt 2): mọi tiêu chí máy Đạt ở lượt 2 | Máy + Bạn |
| G2 | Script chạy đúng trên Windows và Mac | Máy (GitHub, chưa làm) |
