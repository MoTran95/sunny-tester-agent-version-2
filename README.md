# Chỗ làm việc của tester với Claude

Repo này giúp tester làm trọn một vòng kiểm thử cùng Claude: phân tích requirement, hỏi BA, lập test plan, viết test case, chọn bộ smoke và regression, chạy test tự động bằng Playwright, viết bug, re-test, và làm báo cáo tổng kết để duyệt build. Mỗi việc là một **skill** (12 skill trong `.claude/skills/`). Bạn chỉ cần nói việc muốn làm bằng tiếng Việt, Claude tự chọn skill.

Một repo chứa **nhiều dự án** (mỗi dự án là một hệ thống đang test). Thông tin của dự án này không dùng cho dự án khác.

## Chưa học khóa? Dán prompt này là chạy

Khóa học đi kèm bộ kit dẫn từng bước kèm prompt cho từng bài. Chưa xem khóa mà muốn dùng thử ngay thì làm theo mục này: chỉ cần dán prompt vào chat, AI tự làm và hỏi bạn khi cần.

**1. Cài máy** (một lần). Tự cài app Claude (tab Code), tạo một thư mục trống có đường dẫn ngắn (ví dụ `D:\AI`), mở thư mục đó trong app Claude (tab Code), rồi dán:

```text
Giúp mình cài bộ Sunny Testing Toolkit trên máy này. Lấy repo bằng lệnh:
git clone https://github.com/sunny-nhan-ra/sunny-testing-toolkit.git sunny-testing-toolkit
Lấy xong thì đọc file sunny-testing-toolkit/docs/cai-dat-may-moi.md, làm đúng mục "Việc của AI khi cài qua chat", đến khi kiểm tra máy báo 0 mục THIẾU. Lệnh nào cài phần mềm thì hỏi mình trước.
```

Xong thì mở thư mục `sunny-testing-toolkit` (thư mục có file `CLAUDE.md`) trong app Claude (tab Code) và làm tiếp trong thư mục đó.

**2. Thử một vòng với ví dụ màn Đăng nhập tự viết.** Dán lần lượt, đợi AI làm xong câu trước rồi mới dán câu sau:

```text
Bắt đầu. Mình muốn tạo dự án mới tên "Thử Đăng nhập" để tập dùng bộ kit, chưa có địa chỉ web. Tên mình là <tên của bạn>.
```
→ AI tạo thư mục dự án và gửi link **trang tổng**. Từ giờ mọi kết quả đều xem ở trang này.

```text
Lưu requirement dưới đây thành file requirement của tính năng Đăng nhập trong dự án này, rồi phân tích requirement đó:
Màn Đăng nhập có ô Tên đăng nhập, ô Mật khẩu và nút Đăng nhập. Nhập đúng tên và mật khẩu thì vào Trang chủ. Nhập sai thì báo lỗi dưới ô Mật khẩu. Nhập sai nhiều lần thì tài khoản bị khóa tạm thời.
```
→ Bảng phân tích requirement và danh sách câu hỏi cho BA (ví dụ: sai mấy lần thì khóa, khóa bao lâu). Tự trả lời thay BA cũng được: "BA trả lời: sai 5 lần thì khóa 15 phút".

```text
Viết test case cho tính năng Đăng nhập
```
→ AI đưa danh sách tình huống để bạn duyệt, rồi viết test case chi tiết.

```text
Đề xuất bộ smoke test cho tính năng Đăng nhập
```

```text
Test case đăng nhập thành công không đạt: nhập đúng tên và mật khẩu nhưng màn hình báo "Sai mật khẩu". Tạo bug.
```
→ Bug report có các bước tái hiện; thiếu thông tin thì AI hỏi tối đa 3 câu.

Prompt mẫu giúp chạy được ngay nhưng không thay bài học: vì sao làm theo thứ tự này, khi nào dùng skill nào, đọc kết quả thế nào thì xem các bài trong khóa. Dùng cho dự án thật thì đưa tài liệu thật của dự án và chạy test trên môi trường thử (xem mục Quy tắc an toàn).

## Bắt đầu trong 3 bước

1. **Cài máy** theo [docs/cai-dat-may-moi.md](docs/cai-dat-may-moi.md) (Windows hoặc Mac, khoảng 15 phút), rồi kiểm:
   ```powershell
   python -X utf8 scripts/kiem-tra-may-moi.py
   ```
2. **Ghi tên của bạn** vào file `.nguoi-test` ở gốc repo (một dòng; chỉ nằm trên máy bạn, không đưa lên Git). Tên này ghi vào cột Người viết và người chạy test.
   Tài khoản test (file `.env`) **chỉ cần khi chạy test tự động**: lần đầu vào dự án Claude hỏi địa chỉ, tên đăng nhập, mật khẩu trong chat rồi tự tạo `.env` (hoặc nói "để sau"); Claude cho bạn chọn gõ mật khẩu thẳng vào chat (dễ nhất) hoặc gõ ẩn ở terminal. Chỉ dùng tài khoản test, vì chat được lưu trong lịch sử phiên. Phân tích requirement, viết test case, bug, test plan không cần.
3. **Mở repo trong app Claude** (desktop, tab Code) và gõ việc cần làm. Lần đầu Claude hỏi bạn đang làm dự án nào, hoặc tạo dự án mới.

## Dùng thế nào

Người mới đọc [docs/bat-dau.md](docs/bat-dau.md) (cũng có trên trang tổng của dự án, mục Hướng dẫn và quy ước chung): thứ tự công việc, câu nói mẫu, việc bạn tự làm, chỗ xem kết quả. Vài câu mẫu:

| Muốn | Nói với Claude |
|---|---|
| Phân tích requirement, soạn câu hỏi BA | "Phân tích requirement file <đường dẫn>" |
| Viết test case | "Viết test case cho tính năng X" |
| Bộ smoke | "Đề xuất bộ smoke test" |
| Chạy test | "Chạy smoke trên <địa chỉ staging>, build 1.2.3" |
| Viết bug | "TC-005 tính năng X không đạt, tạo bug" |
| Gợi ý test thêm (tùy chọn, khi chức năng đã ổn) | "Gợi ý ca ad-hoc cho tính năng X" |
| Báo cáo tổng kết | "Tạo test summary report cho build 1.2.3" |

## Thư mục

| Thư mục | Chứa |
|---|---|
| `srs/<dự-án>/` | SRS: tài liệu ghi hệ thống phải làm gì, mỗi tình huống một mã cố định, để test case có căn cứ và biết test case nào phải sửa khi requirement đổi (giải thích ở `docs/bat-dau.md` mục 2) |
| `testing/<dự-án>/` | Bảng phân tích requirement, câu hỏi BA, test case, smoke, regression, test plan, kết quả, bug, báo cáo tổng kết. Trang tổng: `testing/<dự-án>/index.html` |
| `evidence/<dự-án>/` | Nhật ký khám phá, ảnh, video |
| `docs/` | Hướng dẫn cho người dùng |
| `scripts/` | Công cụ dùng chung (chạy test, sinh trang HTML, truy vết, kiểm tra) |
| `.claude/skills/` | 12 skill |
| `memories/` | Ghi chú cho Claude (người không cần đọc) |

Trang HTML đều sinh tự động từ file `.md`; muốn sửa thì sửa file `.md` (hoặc nhờ Claude), không sửa trang HTML.

## Đem bộ này sang dự án khác hoặc đưa người khác

Repo này có dữ liệu dự án trong lịch sử Git, nên đừng đưa thẳng repo. Xuất **bộ lõi** (quy trình, quy tắc, skill, script, khuôn, hướng dẫn; không có dữ liệu dự án nào và không có thông tin cá nhân) ra một thư mục riêng:

```powershell
python -X utf8 scripts/xuat-bo-loi.py D:/AI/sunny-tester-kit
```

Script tự soát và báo nếu còn sót thông tin dự án hoặc cá nhân. Thư mục đích thành một repo Git mới (chưa commit). Sau khi cải tiến skill ở repo này, chạy lại lệnh trên để cập nhật bộ lõi; dự án mà người dùng bộ lõi tự tạo trong đó được giữ nguyên.

## Quy tắc an toàn

- Claude chỉ chạy test trên địa chỉ bạn nêu và có nhãn môi trường thử (staging, test…).
- Mật khẩu chỉ nằm trong `.env` (Claude tạo file từ thông tin bạn đưa); Claude tự nhập vào form đăng nhập của tài khoản test (mật khẩu thật và mật khẩu sai) nhưng không in ra, không ghi vào tài liệu.
- Không làm khóa tài khoản, không đổi dữ liệu người khác; số lần nhập sai cho phép lấy từ requirement hoặc do bạn cung cấp.
- Claude không bịa: điều requirement không nói thì thành câu hỏi, chỗ tự thêm có nhãn "Giả định".
- Commit và push chỉ khi bạn nhờ.
