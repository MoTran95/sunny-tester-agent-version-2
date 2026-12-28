# Bộ kit bị lỗi: AI tự sửa trên máy người dùng
Đọc khi: script của bộ kit báo sai, ghi thiếu, sập; có dòng "CẢNH BÁO … chữ ghi thiếu"; dự án dùng framework lạ làm công cụ chụp/kiểm không hợp.

**Nguyên tắc (Sunny chốt 2026-12-23):** không bảo người dùng "gửi lỗi cho người làm bộ kit", không dừng ở "chờ bản vá". AI tìm gốc, sửa, chứng minh; người dùng chỉ đồng ý bằng một lệnh.

## Trước khi sửa: có đúng là lỗi bộ kit không?
| Dấu hiệu | Là lỗi của | Làm |
|---|---|---|
| Ảnh có chữ, `.chup.json` không có | bộ kit | theo các bước dưới |
| SRS/bug/test case có chữ mà ảnh không có | nội dung AI viết | sửa nội dung, **không** đụng bộ kit |
| Bộ kiểm chặn vì thiếu bằng chứng, thiếu xác nhận | nội dung | bổ sung bằng chứng |
| Thiếu Python, Playwright, Chrome, `.env` | máy | `check-ready.py`, `docs/cai-dat-may-moi.md` |
| Không dựng được trang/tệp nhỏ cho thấy lỗi | chưa chứng minh | tìm tiếp, chưa sửa |

## Các bước (Mac: `python3`)
1. `python -X utf8 scripts/repair-kit.py update`: bản mới có thể đã sửa. Chạy lại việc đang làm; hết lỗi thì xong.
2. `… start <tệp> --reason "<người dùng thấy gì sai>"`. Câu này hiện ra cho người dùng đọc lúc đồng ý: lời thường, không tên hàm, tên tệp (lệnh từ chối nếu có). Không dùng dấu `>` hay tên lệnh như `rm`, `copy` (hook tưởng là lệnh ghi tệp).
3. Viết `.kit-repair/<mã>/test.py`: trang/tệp nhỏ **trung lập** (không tên, địa chỉ, dữ liệu dự án) làm lộ lỗi; mẫu: `scripts/selftest/test_visible_text_frameworks.py`. Thoát mã 1 khi còn lỗi, 0 khi hết.
4. Sửa `.kit-repair/<mã>/new/<tệp>` bằng công cụ sửa tệp. Sửa gốc lỗi, ít dòng nhất; thử cả ca ngược lại (chữ thật sự ẩn vẫn phải bị bỏ).
5. `… check <mã>`: phải ra ĐẠT (vài phút). Chưa đạt thì sửa tiếp; quá 3 lần thì nói rõ đang vướng gì và hỏi người dùng.
6. Báo người dùng theo quy tắc 13, 14 của `plain-writing.md` (họ chưa biết code): không tên tệp, không tên hàm. Rồi mời họ đồng ý. `check` đạt thì máy tạo sẵn tệp để **bấm đúp** (`check` in đường dẫn). AI mở thư mục đó cho họ (Windows `explorer .kit-repair\\<mã>`, Mac `open .kit-repair/<mã>`), **không** chạy tệp thay họ (hook chặn). Mẫu:
   > Mình đã sửa thử trên một bản sao và kiểm kỹ: bản cũ vẫn lỗi, bản sửa hết lỗi, các phần khác vẫn chạy. Bộ kit đang dùng chưa đổi gì, cần bạn đồng ý:
   > 1. Trong thư mục mình vừa mở, bấm đúp tệp tên **approve-repair** (nghĩa là "đồng ý sửa"). Không thấy thư mục nào mở ra thì nhắn "Mình không thấy thư mục", mình mở lại.
   > 2. Một cửa sổ hiện ra, đọc phần tóm tắt. Đồng ý thì gõ `dong y` rồi nhấn Enter. Không muốn thì đóng cửa sổ.
   > 3. Thấy chữ “Đã áp dụng” thì quay lại đây nhắn: "Mình đã đồng ý, bạn làm tiếp đi." Thấy chữ khác thì chụp màn hình gửi mình.
   >
   > Thay đổi này chỉ có trên máy bạn. Muốn bỏ lúc nào thì nhắn: "Bỏ bản sửa, trả lại như cũ."
7. Người dùng báo đã áp dụng → `… status`, chạy lại việc đang dở (lỗi chụp thì **chụp lại**, không sửa `.chup.json`).

## Không được
- Nới, bỏ một luật kiểm để nội dung qua được. Bản sửa chỉ làm bộ kit đọc/kiểm **đúng hơn**.
- Sửa thẳng tệp bộ kiểm, `.kit-repairs.json`, `result.json`.
- Sửa phần khóa (hook, tệp khai hook, `pre-commit`, `repair-kit.py`, `kit_source.py`): chỉ đổi qua `update`.

## Tệp ngoài bộ kiểm
Script không nằm trong danh sách bộ kiểm (`danh_sach_bo_kiem`), skill, khuôn, tài liệu: sửa thẳng, chạy selftest liên quan, báo người dùng.

## Sau khi sửa
- `check-srs` hiện nhắc "đang dùng bản sửa riêng": bình thường. Cập nhật bộ kit luôn bằng `update` (không `git pull` trần: sẽ vướng tệp đã sửa, và báo "mới nhất" nhầm khi nhánh nối repo riêng của người dùng; `update` tự tìm repo bộ kit theo địa chỉ, `scripts/kit_source.py`); lệnh tự bỏ bản sửa khi bản mới đã hết lỗi, và gộp lại phần dự án mà `tao-du-an.py` đã thêm vào `MEMORY.md`, `overview.md`. Lệnh báo hai bên cùng sửa một chỗ: chưa có gì đổi, hỏi người dùng rồi mới dùng `--take-new` (bản của họ cất ở `.kit-repair/update-backup/`).
- Bản sửa, bản nháp không commit, chỉ ở máy này.
