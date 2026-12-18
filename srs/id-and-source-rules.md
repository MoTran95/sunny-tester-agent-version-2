# Quy tắc đặt ID và ghi nguồn cho SRS
Cập nhật: 2026-11-17 · Trạng thái: **bản nháp đã thống nhất hướng với người dùng** (Story + AC, mã feature tiếng Anh ngắn) · Khuôn: [_template.md](_template.md)

Mục tiêu: mọi yêu cầu **tra cứu được**, **truy được về bằng chứng**, và sau này test case **gắn thẳng vào ID** mà không phải đoán.

## 1. Cấu trúc ID
Dạng chung: `<FEATURE>-<LOẠI><số>`; riêng tiêu chí chấp nhận nằm dưới story: `<FEATURE>-S<nn>-AC<nn>`.

| Loại | ID mẫu | Là gì |
|---|---|---|
| Feature | `CART` | 2–8 chữ HOA tiếng Anh, không dấu, mỗi feature một mã (mỗi dự án tự giữ danh sách mã, xem mục 5) |
| Story | `CART-S01` | Một mục đích của người dùng ("Là …, tôi muốn … để …") kèm luồng |
| **Tiêu chí chấp nhận (AC)** | `CART-S01-AC01` | **Đơn vị yêu cầu nhỏ nhất kiểm chứng được.** Test case gắn vào AC |
| Quy tắc dữ liệu | `CART-R01` | Quy tắc cho một trường/dữ liệu (độ dài, định dạng, bắt buộc…) |
| Thông báo | `CART-M01` | Một thông báo hệ thống, chép nguyên văn cả hai ngôn ngữ |
| Câu hỏi | `CART-Q01` | Điểm chưa rõ cần team trả lời |
| Bằng chứng | `CART-E01` | Một ảnh / một lần quan sát, có tệp và cách kiểm lại |

## 2. Quy tắc bất biến
1. ID **không bao giờ đổi số, không dùng lại**, không đánh số lại khi xóa/chèn. Mục mới lấy số tiếp theo.
2. Một AC = **một** điều kiểm chứng được. Có chữ "và" nối hai hành vi khác nhau → tách thành hai AC.
3. Bỏ một mục: giữ dòng, đổi nhãn `đã bỏ`, ghi "thay bằng `<ID>`" nếu có. Đổi **ý nghĩa** (không chỉ câu chữ) → tạo ID mới, mục cũ `đã bỏ`. Chỉ sửa câu chữ/ví dụ → giữ ID, ghi dòng ở "Lịch sử thay đổi".
4. Số hai chữ số (`01`…`99`); quá 99 thì dùng ba chữ số cho các mục mới, giữ nguyên mục cũ.
5. Nhãn của story/AC/quy tắc: `đã thấy` (có bằng chứng quan sát) · `theo tài liệu` (lấy từ tài liệu yêu cầu/ticket, chưa đối chiếu hệ thống; bằng chứng là chính tài liệu, xem mục 2e) · `suy ra` (quy tắc mình rút ra từ nhiều lần thấy, chưa ai xác nhận) · `chưa rõ` (thấy một phần hoặc mâu thuẫn, có Q) · `đã bỏ`. Sau này team xác nhận → nhãn `đã xác nhận`, chỉ ghi bằng `scripts/su-that-srs.py xac-nhan` từ một TL đã có.
6. Không ghi AC nào không có bằng chứng. Điều chưa thử → mục "Chưa khám phá", không phải AC.

### 2b. Khi BA xác nhận yêu cầu thay cho bản quan sát (thêm 2026-11-18)
SRS ghi hành vi quan sát có thể được thay bằng yêu cầu BA đã xác nhận. Cách làm: **giữ ID** (tình huống vẫn là tình huống đó, chỉ kết quả mong đợi đổi), cột phản hồi đổi thành **"Yêu cầu"**, thêm cột **"Hệ thống <phiên bản> hiện tại"** giữ nguyên chữ quan sát cũ (ghi `Khớp yêu cầu` hoặc `⚠️ Khác yêu cầu`); nhãn `đã xác nhận` kèm ngày, người, mã câu trả lời. Mục BA bỏ: giữ dòng, nhãn `đã bỏ`, ghi "thay bằng `<ID>`". Chỗ khác yêu cầu là nghi lỗi cho tới khi dev xác nhận. Lý do giữ ID dù ý nghĩa kết quả đổi: test case và truy vết gắn vào ID, đổi ID sẽ làm đứt (xem mục 4); script `scripts/truy-vet.py` báo test case cần xem lại khi nội dung mã đổi.

### 2c. Ghi thời điểm trong lịch sử thay đổi (thêm 2026-11-18)
Dòng lịch sử mới ghi `YYYY-MM-DD HH:MM:SS (+07:00)` theo đồng hồ máy lúc ghi, kèm mã commit gốc nếu có. Dòng cũ chỉ có ngày thì ghi "không rõ giờ", không bịa giờ. Giờ ghi khác giờ BA trả lời; ngày BA trả lời ghi riêng khi biết. Lịch sử truy vết của test case do `scripts/truy-vet.py chot` tự ghi giờ, commit gốc và cờ "sửa chưa commit".

### 2d. Tham chiếu câu trả lời và câu hỏi của BA (thêm 2026-11-18)
Mã câu trả lời (`TL-xx`) và câu hỏi (`B4`…) viết trong SRS phải là link bấm được tới điểm nhảy `<a id="tl-xx">` / `<a id="b4">` đặt ở file bảng soát và file câu hỏi BA. Thêm mã mới thì thêm điểm nhảy trước khi dùng.

### 2e. SRS viết từ tài liệu yêu cầu (không khám phá hệ thống; thêm 2026-11-19)
Khi chỉ có tài liệu yêu cầu dạng văn bản (Word, PDF, ticket, đoạn dán vào chat) mà chưa có mã, chuyển nó thành SRS theo khuôn này để các bước sau (bảng soát, test case, truy vết) có mã cố định:
- Lưu bản gốc ở `evidence/<hệ thống>/tai-lieu/<tên file>` (dán trong chat thì lưu thành `.md`), không sửa bản gốc.
- Nguồn là ticket Jira, issue/wiki GitLab, trang Confluence, khung Figma (thêm 2026-12-18): bản gốc là **bản lưu nguồn** `evidence/<hệ thống>/tai-lieu/<nguồn>-<mã>/<ngày-giờ>/` (`scripts/lay-nguon.py` hoặc MCP, xem `phan-tich-requirement/references/doc-nguon-requirement.md`). Dòng E: cột Tệp link tới `noi-dung.md` của bản lưu; "Cách kiểm lại" ghi link nguồn và chỗ trong đó (mục Mô tả, bình luận của <người> ngày <ngày>, khung <tên>). Điều lấy từ bình luận ghi rõ người và ngày. Thiết kế và ticket nói khác nhau → `chưa rõ` + Q. Lấy lại thấy nguồn đổi → bản lưu mới, mã E mới, sửa SRS theo mục 6 của hướng dẫn viết SRS.
- Tài liệu là Excel có ảnh, text box, hình flow: đọc bằng `doi-sang-markdown.py` **và** `scripts/tach-excel.py` (xem `CLAUDE.md` mục MarkItDown). Flow (vẽ bằng hình hoặc trong ảnh) viết thành các bước có mã, nhánh rẽ ghi rõ điều kiện; chữ trong text box, ghi chú ô là một phần requirement như chữ trong ô. Cột "Cách kiểm lại" của dòng E ghi **sheet + ô neo** (ví dụ `sheet Đăng nhập, B11`) hoặc tên ảnh. Chỗ ảnh và chữ nói khác nhau → `chưa rõ` + Q; flow đọc từ ảnh (không phải hình vẽ có mũi tên gắn sẵn) ghi rõ "đọc từ ảnh" để người dùng soát lại với file gốc.
- SRS ở `srs/<hệ thống>/<feature>.md` như thường. AC, quy tắc, thông báo chép **đúng câu chữ** tài liệu, nhãn `theo tài liệu`; chỗ tài liệu không nói rõ → nhãn `chưa rõ` + câu hỏi Q (không tự điền).
- Bằng chứng: mỗi tài liệu (hoặc mỗi phiên bản tài liệu) một dòng E, loại `tài liệu yêu cầu`, cột Tệp link tới bản gốc, "Cách kiểm lại" ghi mục/trang trong tài liệu. Cột "Phiên bản hệ thống đã quan sát" ghi `chưa đối chiếu hệ thống`.
- Sau này khám phá hệ thống thì thêm bằng chứng quan sát, đổi nhãn theo điều đã thấy; hệ thống khác tài liệu → ghi `⚠️ Khác tài liệu`, không tự kết luận lỗi.

## 3. Ghi nguồn (truy vết và kiểm chứng)
- Mỗi AC/quy tắc/thông báo có cột **Bằng chứng** chứa ID `…-Exx`.
- Mỗi bằng chứng nằm trong bảng **Bằng chứng** của SRS với đủ các cột: ID · Loại · Ngày/phiên bản/tài khoản · Thao tác đã làm · **Tệp (liên kết bấm được)** · **Cách kiểm lại**.
- Loại bằng chứng: `ảnh` (có tệp ảnh) · `tài liệu yêu cầu` (SRS viết từ tài liệu, mục 2e) · `quan sát công cụ nhà phát triển` (Network, giá trị lưu trong trình duyệt…; **không có ảnh**, ghi rõ cách mở lại) · `báo cáo cũ` (lượt khám phá trước; ghi tệp nguồn).
- "Cách kiểm lại" viết sao cho người khác làm theo là thấy lại đúng kết quả (URL, tài khoản, dữ liệu nhập, nơi nhìn).
- Nhật ký khám phá gốc (`evidence/<hệ thống>/features/<feature>/bao-cao.md`) là nơi ghi thao tác theo thứ tự thời gian; SRS chỉ dẫn tới nó, không chép lại.
- Ảnh/nhật ký là **ảnh chụp tại một thời điểm** — khám phá lại thì lưu bộ mới, không ghi đè; bằng chứng mới nhận ID `E` mới.

## 4. Nối với bước sau (dự kiến, chưa làm)
- Test case sẽ có trường "Covers: `CART-S01-AC01, CART-R02`". Một AC có thể có nhiều test case; một test case có thể phủ nhiều AC.
- AC đổi hoặc `đã bỏ` → các test case trỏ tới nó bị đánh dấu cần xem lại. Đây là lý do SRS **sửa tại chỗ**, giữ ID.

## 5. Mã feature của từng dự án
Mỗi dự án tự giữ danh sách mã feature (không đổi mã đã dùng, không trùng trong cùng dự án): dòng "SRS" của `memories/modules/<hệ thống>/overview.md` ghi `<file SRS> = <MÃ>`, và mỗi SRS ghi mã ở bảng đầu file. Tài liệu dùng chung này không chứa mã của dự án nào.
