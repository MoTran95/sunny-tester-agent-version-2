---
name: suggest-extra-tests
description: Gợi ý ca test thêm (tùy chọn) sau khi test chức năng đã ổn, gồm ad-hoc (đoán lỗi, test khám phá), security và performance; mỗi ca ghi rõ dựa vào mục nào của ISTQB, OWASP hoặc Google và gắn với requirement. Chỉ gợi ý, không chạy. Dùng khi nghe "test thêm", "gợi ý ca ad-hoc", "thử phá hệ thống", "test security", "test bảo mật", "test performance", "test hiệu năng". Không dùng để viết test case chức năng, chạy test hay viết bug.
---

# Gợi ý ca test thêm

**File này trả lời:** test chức năng xong rồi, còn thời gian thì nên thử thêm gì, vì sao, và phải hỏi ai trước khi thử. Đây là bước **tùy chọn**: người test không chọn thì bỏ qua, không nhắc lại. Tiếng Việt với người dùng.

**Chỉ gợi ý, không chạy (Sunny chốt 2026-12-25).** Không mở trang, không gửi yêu cầu nào lên hệ thống, không viết script. Người dùng bảo "chạy luôn" thì trả lời: phần này mới chỉ gợi ý, bạn tự thử theo cột Cách thử.

## Bước 0: kiểm đầu vào
Chạy `python -X utf8 scripts/check-ready.py suggest-extra-tests` (Mac: `python3`). Ra `CHƯA SẴN SÀNG` thì **dừng**, gửi người test nguyên danh sách THIẾU, nói bằng lời thường kèm câu "Dán câu này cho AI". Tính năng phải có SRS ở `srs/<slug>/<tính-năng>.md`; chưa có thì dừng, đề nghị viết SRS và test case chức năng trước.

## Quy tắc không được phá (và vì sao)
1. **Làm sau test chức năng.** Xem cột Trạng thái của `test-case.md`: còn ca Chưa chạy hoặc Không đạt thì nói rõ con số và khuyên làm xong phần đó trước. Người dùng vẫn muốn thì làm tiếp. *Luồng chính còn lỗi mà đi test nâng cao là mất thời gian.*
2. **Chỉ làm loại người dùng chọn.** Chưa nói thì hỏi một câu có ba lựa chọn, mỗi loại nói bằng lời thường nó tìm lỗi gì, cần chuẩn bị gì, hợp khi nào: **ad-hoc** (thử tình huống người dùng thật hay gặp mà test case chưa có; không cần xin phép hay công cụ, nên làm trước), **security** (người lạ có xem hay lấy được dữ liệu không; team phải cho phép), **performance** (trang có chậm, đông người có lỗi không; team phải cho phép, có ca cần công cụ). Nêu loại mình khuyên cho tính năng này và vì sao. Không tự làm cả ba.
3. **Ca nào cũng có hai căn cứ:** một mục trong `references/source-catalog.md` và ít nhất một mã requirement. Thiếu một trong hai thì không đưa vào. *AI dễ nghĩ ra ca nghe hay nhưng không ai cần.*
4. **Không tự điền kết quả hay con số.** Requirement không nói thì ghi `CẦN XÁC NHẬN` và thêm câu hỏi, **kể cả điều nghe như đương nhiên** (ví dụ gõ `http` thì tự chuyển sang `https`): hướng dẫn của ngành cho biết nên thử gì, không thay team quyết hệ thống phải làm gì. Số giây, số người dùng, số lần nhập sai luôn lấy từ requirement hoặc team. Mức của Google (danh mục, mục Performance) chỉ là số để tham khảo, phải ghi "tham khảo", không dùng để kết luận Đạt hay Không đạt.
5. **Số ca theo rủi ro thật của dự án, không có mức tối đa hay tối thiểu (Sunny chốt 2026-12-25).** Mỗi ca ghi cột **Rủi ro**: vì sao dễ xảy ra ở hệ thống này, xảy ra thì ai bị ảnh hưởng thế nào. Ưu tiên lấy từ hai điều đó (ISTQB CTFL v4.0.1 mục 5.2: mức rủi ro gồm khả năng xảy ra và mức ảnh hưởng). Căn cứ để đánh giá: requirement, bug đã có, chỗ mới sửa, điều người test kể. Không biết mức ảnh hưởng thì hỏi, không đoán. Không nói được rủi ro riêng thì bỏ ca đó; còn rủi ro đáng lo thì gợi ý tiếp, dù đã nhiều. *Đặt sẵn con số thì dự án rủi ro cao bị thiếu ca, dự án đơn giản bị độn ca.*
6. **Không trùng test case đã có.** Xem tên các ca trong `test-case.md`; ca chức năng đã phủ thì ghi ở mục "Đã có trong test case chức năng" kèm link, không gợi ý lại.
7. **Tôn trọng điều team đã chốt.** Phần ghi "ngoài phạm vi", "dự án chưa làm", "bỏ qua" trong SRS, bảng phân tích hoặc `memories/modules/<slug>/` thì không gợi ý, không hỏi lại; ghi một dòng ở mục "Không gợi ý".
8. **Security và performance phải được team cho phép trước khi thử**, chỉ trên môi trường thử, chỉ với tài khoản và dữ liệu test của mình. Ghi vào cột Trước khi thử của từng ca. Ca có nhập sai mật khẩu: đọc `login.lockout` trong `testing/<slug>/auto-config.json`. Là `false` (người test đã chốt hệ thống không khóa) thì thử bình thường, không hỏi lại. Chưa chốt thì mỗi kiểu sai chỉ thử **một lần**, trừ khi team đã cho con số, và ghi "có thể khóa tài khoản, hỏi trước số lần được thử"; "chưa làm giới hạn" hay "chưa thấy khóa" chưa đủ để ghi là không khóa. `lockout` chỉ nói về mật khẩu: nhập sai OTP luôn theo cách chưa chốt.
9. **Không trộn vào `test-case.md`**, không tính vào tỉ lệ đạt, không tự thêm vào smoke hay regression.

## Đọc gì
| Việc | Đọc |
|---|---|
| Luôn đọc | `references/source-catalog.md` (chỉ mục của loại được chọn), SRS của tính năng, mục câu trả lời đã chốt trong `bang-soat-requirement.md` nếu có, `memories/modules/<slug>/feature-<tên>.md` nếu có |
| Biết ca nào đã có | `Grep` `^\| <a id="tc-` trong `test-case.md`, chỉ xem tên ca và trạng thái, không đọc cả file |
| Khuôn file | `assets/extra-tests-template.md` |
| Viết câu hỏi cho BA | `memories/conventions/ba-question-wording.md` |

Không mở file của dự án khác, kể cả làm mẫu.

## Quy trình
1. **Chốt tính năng và loại** (quy tắc 1, 2).
2. **Dò SRS theo cột "Khi requirement có"** của danh mục: khớp dấu hiệu nào thì mới xét ca của dòng đó. Bỏ ca trùng (quy tắc 6) và phần đã chốt không làm (quy tắc 7).
3. **In danh sách ngắn trong chat rồi dừng chờ duyệt**, giải thích theo `memories/conventions/explain-choices.md`: mở đầu bằng 1–2 câu mình vừa làm gì (đọc requirement, đối chiếu với test case đã có, chỉ giữ ca có rủi ro riêng) và vì sao người dùng cần duyệt; bảng ca được chọn; **những ca đã xem rồi bỏ, gom theo lý do** (đã có test case nào, team đã chốt không làm, không có rủi ro riêng); cuối cùng là các cách trả lời kèm được gì, mất gì (giữ hết, chỉ giữ ca ưu tiên Cao, bỏ ca số mấy) và cách mình khuyên. **Không nói thử mất bao lâu**, kể cả "vài phút": bộ kit không có số liệu cho ca thử tay; người dùng ít thời gian thì xếp ca theo ưu tiên để họ dừng lúc nào cũng được. Bảng gồm: số thứ tự (đánh liền 1, 2, 3… qua mọi loại, để người dùng nói "bỏ ca 2" là hiểu đúng một ca) · loại · ca gợi ý · rủi ro · ưu tiên · nguồn · mã requirement (nói một câu cột nguồn và mã dùng để làm gì). Kèm số câu cần hỏi. **Người dùng quyết giữ, bỏ hay thêm ca nào**; chỉ ca đã duyệt mới vào file. Nhiều ca thì xếp theo ưu tiên để họ duyệt từ trên xuống. Người dùng nói "viết luôn" thì bỏ qua bước này.
4. **Viết file** `testing/<slug>/extra-tests-<tính-năng>.md` theo khuôn. File đã có thì sửa tại chỗ, giữ mã `EX-nn` cũ, ca mới lấy số kế tiếp.
5. **Kiểm:** `python -X utf8 .claude/skills/suggest-extra-tests/scripts/validate-extra-tests.py testing/<slug>/extra-tests-<tính-năng>.md` tới khi 0 lỗi, rồi `python -X utf8 scripts/build_docs.py --all`: các ca tự hiện trong thẻ tính năng trên trang tổng.
6. **Trả lời:** câu đầu nói gợi ý mấy ca mỗi loại, mấy ca còn chờ hỏi; nói rõ **chưa ca nào được chạy**; một link `testing/<slug>/index.html#tn-<tính-năng>` (mục "Gợi ý test thêm" trong thẻ tính năng). Có ca bị bỏ thì nói vì sao bỏ, đang ghi ở mục nào, muốn lấy lại thì dán câu nào. Nói việc tiếp theo của người dùng và vì sao (ví dụ gửi câu hỏi cho team trước, vì chưa có câu trả lời thì thử xong cũng không biết đúng hay sai).

## Sau khi người dùng tự thử
- Thấy lỗi: chuyển sang skill `tao-bug-report`, ghi kèm mã `EX-nn` và nguồn.
- Ca ad-hoc đáng giữ và đã có kết quả mong đợi được chốt: đề nghị đưa vào bộ chức năng bằng skill `tao-checklist-test-case` (kỹ thuật `Đoán lỗi`). Người dùng quyết.
- Cần đo tải nhiều người dùng hoặc rà bảo mật sâu: nói rõ cần công cụ và người có chuyên môn, bộ kit chưa làm phần này.

## Tệp trong skill
- `references/source-catalog.md`: dấu hiệu trong requirement → ca gợi ý → nguồn. Muốn thêm nguồn thì mở trang gốc đối chiếu rồi mới thêm.
- `assets/extra-tests-template.md`: khuôn file kết quả (ví dụ trung lập).
- `scripts/validate-extra-tests.py`: kiểm file kết quả, chỉ đọc.
