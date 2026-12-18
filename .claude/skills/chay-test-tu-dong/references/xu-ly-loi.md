# Xử lý lỗi khi chạy ca (cho người dùng chỉ chat, không đọc code)

Mỗi ca `Không kết luận` có dòng `Chẩn đoán [mã]` (sinh bởi `scripts/test_automation/diagnose.py`), cuối lượt chạy có mục "Việc làm tiếp theo loại lỗi". Kết quả JSON có trường `diagnosis` cho từng ca.

## Nguyên tắc
1. **Chẩn đoán không đổi kết luận.** Ca lỗi vẫn là `Không kết luận` cho tới khi chạy lại mà script chạy trọn. Không bao giờ tự ghi Đạt.
2. **Quyền theo cột cuối:** `AI tự làm` thì làm luôn rồi báo; `Hỏi người dùng trước` thì giải thích bằng lời thường và hỏi một câu; `Dừng, không chạy lại` thì không chạy lại, chỉ báo.
3. **Chạy lại tối đa một lần** cho lỗi môi trường (`page_changed`, `browser_closed`, `site_unreachable`). Lỗi lặp lại thì báo, không thử tiếp.
4. **Ca có nhập sai** (`wrong_attempts`): mọi việc chạy lại đều phải hỏi trước (chẩn đoán tự đổi quyền thành Hỏi), vì mỗi lần chạy cộng vào bộ đếm khóa tài khoản.
5. **Nói với người dùng bằng lời thường:** chuyện gì xảy ra, lỗi ở đâu (script, trang, môi trường), đã làm gì, cần họ quyết gì. Không dán traceback; tên lỗi tiếng Anh chỉ để trong ngoặc nếu cần.
6. **Sửa script** luôn hỏi trước, cho xem câu sẽ đổi (bằng lời: "đổi tên nút cần bấm từ X sang Y"), chạy thử lại và cho xem ảnh trước khi tin kết luận.

## Bảng theo mã
| Mã | Thường gặp khi | AI làm | Quyền |
|---|---|---|---|
| `session_expired` | Phiên đăng nhập đã lưu hết hạn | `auto_login.py <MÃ> --headless` rồi chạy lại ca (dự án đăng nhập tay: nhờ người dùng chạy `--manual`) | Tự làm |
| `login_failed` | Tài khoản trong `.env` không đăng nhập được | Không thử lại; nhờ người dùng kiểm tài khoản | Dừng |
| `failure_cap` | Ca nhập sai chạm trần hoặc dự án chưa khai trần | Không chạy lại; chờ hết thời gian chặn, hoặc hỏi con số trần lấy từ requirement | Dừng |
| `not_found` | Không thấy ô/nút/chữ trong thời gian chờ | Xem ảnh lúc lỗi, chạy `explore_page.py` trang đó. Tên đổi → đề xuất sửa script. Thứ đó biến mất → có thể là bug, báo kèm ảnh | Tự làm (xem); sửa thì hỏi |
| `ambiguous` | Một tên khớp nhiều ô/nút | `explore_page.py` (mục Tên trùng), đề xuất ghi rõ vùng (`ctx.row`, `ctx.region`, `ctx.dialog`) | Hỏi |
| `covered` | Có nút nhưng không bấm được: bị che, ẩn, vô hiệu | Xem ảnh: có popup/banner che → đề xuất thêm bước đóng; nút vô hiệu khi lẽ ra bấm được → có thể là bug | Tự làm (xem); sửa thì hỏi |
| `page_changed` | Trang vẽ lại giữa lúc bấm/đọc | Chạy lại một lần; lặp lại → đề xuất `ctx.wait_settled()` trước bước đó | Tự làm |
| `browser_missing` | Máy chưa có trình duyệt cho Playwright | `python -m playwright install chromium` rồi chạy lại | Tự làm |
| `browser_closed` | Trình duyệt/trang bị đóng, treo | Chạy lại một lần; lặp lại → nhờ đóng bớt chương trình nặng | Tự làm |
| `site_unreachable` | Không mở được địa chỉ test | Kiểm địa chỉ trong `.env`, mở thử trang; chạy lại một lần sau ít phút; vẫn lỗi → báo hệ thống test đang không vào được | Tự làm |
| `write_not_allowed` | Script gọi API tạo/sửa/xóa mà chưa được phép | Hỏi người dùng có cho tạo/sửa dữ liệu không; đồng ý mới thêm `allow_write=True` | Hỏi |
| `download_not_allowed` | Script tải tệp mà chưa được phép | Hỏi; đồng ý mới thêm `allow_download=True` | Hỏi |
| `outside_project` | Script gọi địa chỉ ngoài dự án | Sửa script dùng đường dẫn của dự án | Hỏi |
| `test_data_missing` | Thiếu giá trị trong `auto-data.json` | Hỏi giá trị (không tự bịa), ghi vào file, chạy lại | Hỏi |
| `precondition` | Điều kiện trước chưa đúng, danh sách rỗng, không chắc | Đọc lý do; thiếu dữ liệu thì hỏi; script kiểm chưa chắc thì đề xuất sửa | Hỏi |
| `selector_invalid` | Script sai cú pháp | Sửa script (ưu tiên hàm `ctx` theo tên trên trang), chạy thử, cho xem ảnh | Hỏi |
| `script_bug` | Lỗi lập trình trong script (NameError, AttributeError…) | Đọc dòng lỗi trong log, sửa, chạy lại, cho xem ảnh | Hỏi |
| `unknown` | Lỗi chưa có trong bảng | Không đoán: gửi người dùng dòng lỗi, ảnh, log bằng lời thường. Playwright vừa đổi bản thì chạy bài tự kiểm | Hỏi |

## Kết quả không ổn định (chạy `--repeat N`)
Lý do ca ghi "Kết quả không ổn định qua N lần chạy liền": script hoặc trang chập chờn. AI tự xem ảnh của lần lệch (không mở trace), tìm chỗ khác nhau: chờ chưa đủ (đổi sang hàm chờ điều kiện như `wait_text_gone`, `wait_settled`), dữ liệu dùng chung bị ca khác đổi (dùng `ctx.unique_value`), trang tự đổi theo lần tải. Sửa script thì hỏi trước như mục 6. Trang thật sự lúc đúng lúc sai sau khi script đã ổn: báo người dùng, đó có thể là bug.

## Lỗi trước khi chạy ca
- **Dòng "LƯU Ý: Playwright X chưa qua bài tự kiểm"**: chạy `python -X utf8 scripts/selftest/run_selftest.py`. `ALL OK` thì dùng tiếp (bài tự kiểm tự ghi bản đã kiểm vào `.playwright-da-kiem`); có FAIL thì báo người dùng trước khi tin kết quả.
- **Mã thoát 3 (phiên)**: như `session_expired` cho các tài khoản được liệt kê.
- **Mã thoát 2 (cấu hình)**: đọc dòng báo, sửa `auto-config.json`/`.env` theo `references/them-du-an-moi.md`; giá trị nào phải hỏi thì hỏi.

## Gặp lỗi mới
Lỗi lặp lại mà ra `unknown`: thêm một dòng vào `_RULES` trong `diagnose.py` (mẫu nhận dạng, nguyên nhân, lỗi ở đâu, việc tiếp, quyền), thêm một mẫu vào mục 2c của bài tự kiểm, rồi thêm dòng vào bảng trên.
