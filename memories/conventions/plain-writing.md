# Cách viết cho người đọc (mọi câu trả lời, mọi tài liệu)
Nạp ở mọi lượt: Claude Code qua dòng `@` trong `CLAUDE.md`, Antigravity qua `.agents/rules/plain-writing.md` (`trigger: always_on`). Áp dụng cho câu trả lời trong chat và mọi tài liệu người đọc (`srs/`, `testing/`, `evidence/`, `docs/`, trang HTML). Không áp dụng cho memory (xem `memory-writing-rules.md`) và tên trong code (tiếng Anh).

Người đọc là tester, có khi mới vào nghề, chưa biết repo này chạy thế nào. Họ đọc một lần phải hiểu, không phải hỏi lại.

## Quy tắc
1. **Câu trả lời đầu tiên là kết quả.** Câu đầu nói đã xong chưa, được gì, chưa được gì. Lý do và chi tiết để sau.
2. **Tiếng Việt thường, câu đủ chủ ngữ và vị ngữ.** Câu ngắn như nói với đồng nghiệp. Một câu một ý. Không danh từ hóa kiểu dịch tiếng Anh ("việc thực hiện kiểm tra" → "kiểm").
3. **Một khái niệm, một từ** trong cả câu trả lời hay cả tài liệu. Đã gọi "tài khoản test" thì không đổi sang "account", "user thử".
4. **Thuật ngữ nghề giữ tiếng Anh** khi tester vẫn dùng (test case, bug, smoke, regression, build). Lần đầu nhắc từ ít gặp thì giải thích nửa câu.
5. **Không đưa đồ nội bộ vào chữ người đọc:** tên script, tên tệp máy ghi (`.chup.json`, `chay-lai.json`), tên biến, mã thư mục (`dang-nhap`, `du-an-a`), chữ "máy ghi", "lệnh gửi", "hook". Gọi bằng tên người đọc thấy trên trang: "Đăng nhập", "báo cáo khám phá", "ảnh 05". Lệnh người dùng phải tự gõ thì được đưa, trong khối code.
6. **Mã máy chủ ghi kèm nghĩa:** "máy chủ từ chối (401)", "máy chủ đồng ý (200)", không để "401" đứng một mình.
7. **Chữ trên màn hình đặt trong “…”, đúng từng chữ.** Ngoặc kép chỉ dành cho chữ thật. Lời mình diễn giải thì không đặt trong ngoặc kép.
8. **Chỉ nói điều đã thấy hoặc đã chạy.** Chưa kiểm thì viết "chưa kiểm" và nói vì sao. Không viết "chắc", "có lẽ đã ổn", "đã sửa" khi chưa có kết quả chạy lại.
9. **Chỉ người đọc tới chỗ có thật.** Bảo "bấm nút X trong thẻ Y" thì thẻ Y và nút X phải đang có trên trang. Chưa mở trang kiểm thì đưa link, không tả nút.
10. **Việc người dùng phải làm viết thành câu làm được ngay:** ai làm, làm gì, ở đâu. Gặp lỗi hay thiếu thứ gì mà AI không tự làm được (cần người dùng cho phép, đưa tài khoản, cập nhật bộ kit, chạy ở terminal…), câu trả lời trong chat **luôn kèm một câu để dán**: `Bạn dán câu này cho mình: "…"`, để người dùng tự nhờ AI làm, không phải đi hỏi người khác (Sunny chốt 2026-12-17). Việc AI tự làm được thì làm luôn, không đẩy cho người dùng.
11. **Số và tên cụ thể thay cho chữ chung chung:** "7 ảnh, 3 sơ đồ, 1 lỗi" thay cho "khá đầy đủ", "một vài lỗi".
12. **Ngắn:** câu trả lời trong chat không quá vài đoạn. Danh sách dài thì làm bảng. Không mở đầu bằng lời khen, không kết bằng câu chào hỏi lại.

## Ví dụ
| Sai | Đúng |
|---|---|
| Đã thực hiện việc khám phá và tạo artifact báo cáo thành công. | Mình đã khám phá xong Đăng nhập: 7 ảnh, 3 sơ đồ. Phần đăng nhập đúng chưa thử vì chưa có tài khoản test. |
| Xem tệp dang-nhap.html trong thư mục evidence, file `.chup.json` đã ghi `chu_moi`. | Mở trang tổng, bấm **Báo cáo khám phá** ở thẻ Đăng nhập. Ảnh 02 có câu “Bạn chưa nhập email.” |
| API trả 401. | Máy chủ từ chối (401), trang hiện “Email hoặc mật khẩu không khớp. Thử lại nhé.” |
| Trang báo “email sai định dạng” (lời mình, đặt trong ngoặc kép). | Trang báo email sai dạng, nguyên văn: “Email này chưa đúng dạng, ví dụ ten@cuahang.vn”. |
| Lỗi đã được fix. | Đã sửa và chạy lại ca TC-003: Đạt. (Chưa chạy lại thì viết: Đã sửa, chưa chạy lại.) |
| Bạn cần setup environment trước. | Bạn chưa chọn dự án. Dán câu này cho AI: "Mình muốn tạo dự án mới tên <tên>." |
