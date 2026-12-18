# Nhiều dự án: chọn, tạo mới, không lẫn kiến thức
Cách bắt lẫn (2026-11-19): `scripts/kiem-tra-lan-du-an.py` (chạy trong `kiem-tra-bo-nho.py`) dò dấu hiệu từng dự án trong skill dùng chung và trong thư mục của dự án khác; skill không được chứa tên dự án, tài khoản, địa chỉ hay con số của dự án nào. Từ ngữ BA riêng: `modules/<slug>/tu-ngu-cau-hoi-ba.md` (tạo sẵn rỗng khi tạo dự án).
Đọc khi: máy mới, đổi dự án, tạo dự án. Người dùng chọn (2026-11-18): hỏi **một lần mỗi máy**; thư mục **theo cấu trúc hiện có**.

## Dự án hiện tại
- File `.du-an-hien-tai` ở gốc repo: một dòng slug (không commit, mỗi máy một file).
- Chưa có file → **hỏi riêng câu này trước mọi việc**: liệt kê bảng dự án ở `project/overview.md` + lựa chọn "dự án mới"; không gộp câu hỏi khác, không đưa feature/tài liệu của dự án nào làm lựa chọn khi chưa chọn dự án. Trả lời xong ghi slug.
- Có file → dùng luôn. Người dùng nhắc dự án khác → hỏi xác nhận đổi rồi ghi lại.

## Dự án mới
1. Hỏi tên, URL (nếu có), slug (kebab-case, tiếng Anh không dấu); không tự đặt.
2. `python -X utf8 scripts/tao-du-an.py <slug> "<Tên>" [<URL>]` → tạo `memories/modules/<slug>/overview.md`, `srs/ testing/ evidence/<slug>/` (`.gitkeep`), thêm dòng bảng dự án, ghi `.du-an-hien-tai`.
3. Thêm mục dự án vào `memories/MEMORY.md`. Không tự commit; báo file đã tạo.
4. Tài khoản test: mục "Tài khoản test" bên dưới.

## Tài khoản test (người dùng dặn 2026-11-20)
- **Khi hỏi:** (a) chọn/tạo dự án xong; (b) chạy test tự động mà `nhap-tai-khoan.py --trang-thai` báo thiếu tài khoản cần cho ca (kể cả lần trước nói "để sau"). Mỗi lần một câu, cho bỏ qua "để sau". Riêng khám phá tính năng: chưa có tài khoản thì chưa khám phá gì, không đề nghị "khám phá phần không cần đăng nhập trước" (Sunny chốt 2026-12-17).
- **Trước khi hỏi, tự tìm (Sunny dặn 2026-12-18, khách bị kẹt vì AI hỏi "mã tài khoản"):** địa chỉ đã có trong `.env`/memory dự án thì dùng luôn, không hỏi lại. Trang đăng nhập, SRS hoặc tài liệu dự án có ghi sẵn tài khoản thử công khai (trang demo hay ghi) → đề nghị dùng luôn bằng một câu có/không, chỉ nêu tên đăng nhập, không nhắc lại mật khẩu: "Trang đăng nhập có sẵn tài khoản thử `<tên>`, mình dùng tài khoản này nhé?".
- **Hỏi gì (một tin nhắn, chỉ khi không tự tìm được):** tên đăng nhập và **mật khẩu** (địa chỉ môi trường thử chỉ hỏi khi chưa có); kèm câu cho người dùng chọn cách đưa mật khẩu, nói rõ ưu nhược (Sunny chốt 2026-12-18: khách không biết để tự xin gõ ẩn, nên luôn đưa sẵn hai cách):
  > Bạn chọn một trong hai cách đưa mật khẩu tài khoản test (trả lời 1 hoặc 2):
  > 1. **Gõ thẳng vào chat (dễ nhất, nên chọn):** gửi tên đăng nhập và mật khẩu ngay ở đây, mình tự lưu. Nhược: mật khẩu nằm lại trong lịch sử chat, nên chỉ dùng tài khoản test, không dùng tài khoản thật.
  > 2. **Gõ ẩn ở terminal:** mật khẩu không hiện trong chat, AI không thấy. Nhược: phải mở cửa sổ terminal, dán một lệnh mình đưa rồi gõ mật khẩu (lúc gõ không hiện chữ, gõ xong nhấn Enter).
  Chọn 2: đưa từng bước (mở terminal ở đâu, dán lệnh nào, gõ xong báo "xong") rồi chạy lại bước kiểm.
- **Mã tài khoản là nhãn nội bộ, AI tự đặt, KHÔNG hỏi, không bắt người dùng hiểu:** dự án đã có test case/script gọi ID nào (ví dụ `SHOPPER`) thì dùng đúng ID đó; dự án mới thì theo vai trò, chữ và số: `KH01` khách mua hàng/người dùng thường, `NV01` nhân viên, `AD01` quản trị; thêm tài khoản cùng vai thì tăng số. Không rõ vai thì hỏi bằng lời thường ("tài khoản này là khách hay quản trị?"), không hỏi "mã". Ghi xong chỉ cần báo "đã lưu tài khoản `<tên đăng nhập>`".
- **Ghi** (heredoc có nháy quanh `EOF` để `'`, `$`, `` ` `` giữ nguyên; KHÔNG dùng `printf '…'` — dấu `'` trong mật khẩu làm lưu sai mà không báo):
  ```
  python -X utf8 scripts/nhap-tai-khoan.py --url <địa chỉ> --ma <MÃ> --user <tên> --mat-khau-tu-stdin <<'EOF'
  <mật khẩu>
  EOF
  ```
  Script tự tạo `.env`, giữ dòng khác, không in giá trị; từ chối giá trị có khoảng trắng hoặc dấu nháy ở hai đầu (bộ đọc `.env` cắt mất) → báo người dùng.
- Người dùng chọn cách 2 (gõ ẩn) → `run_in_terminal`: `python -X utf8 scripts/nhap-tai-khoan.py --ma <MÃ> --go-mat-khau` (Claude không tự chạy cờ này: getpass treo trên Windows).
- Không nhắc lại mật khẩu trong câu trả lời, không ghi vào file nào khác.

## Không lẫn kiến thức
- **Phần dùng chung = bộ lõi đem đi** (`scripts/xuat-bo-loi.py`, chốt 2026-11-20): mọi file ngoài thư mục dự án (skill, script, `docs/`, khuôn, memory chung trừ `modules/`) phải viết trung tính. Bài học mới rút ra từ một dự án: ghi quy tắc chung bằng ví dụ trung tính (`CART`, `cua-hang-mau`, `NV01`, "dự án đầu"), còn số liệu/mã/trạng thái của dự án ghi ở `modules/<slug>/`. `kiem-tra-lan-du-an.py` soát toàn bộ phần chung; file cố ý liệt kê dự án và file không xuất khai ở `scripts/bo-loi.json`.
- Chỉ đọc memory/SRS/bảng soát/bằng chứng của dự án hiện tại; không mở thư mục dự án khác, kể cả "xem mẫu".
- Khuôn chung (`srs/_template.md`, `srs/id-and-source-rules.md`, `assets/` của skill) dùng được; ví dụ trong đó (mã tính năng như `CART`, tên trường…) chỉ minh họa cách làm, không phải luật nghiệp vụ.
- Không mang sang: quy tắc nghiệp vụ, tài khoản, dữ liệu test, tên màn hình, thông báo, từ đã chốt với BA (`modules/<slug>/tu-ngu-cau-hoi-ba.md`), giới hạn khóa/chặn đã đo. Được mang: `memories/user/`, `memories/conventions/`, quy trình/bài học trong skill.
- Chưa biết gì về dự án mới thì ghi chưa biết và hỏi.
