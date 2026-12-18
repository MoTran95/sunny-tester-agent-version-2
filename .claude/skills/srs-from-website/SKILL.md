---
name: srs-from-website
description: Viết SRS (tài liệu đặc tả yêu cầu dạng Story + tiêu chí chấp nhận, mã cố định, có bằng chứng) bằng cách khám phá website thật, hoặc chuyển từ tài liệu yêu cầu dạng văn bản; cập nhật và soát SRS. Dùng khi nghe "khám phá tính năng X", "khám phá trang X", "viết SRS", "tạo SRS từ website", "chuyển tài liệu yêu cầu thành SRS", "requirement chưa có mã", "cập nhật SRS vì feature đổi", "soát SRS". Khám phá xong skill này tự gọi feature-exploration-report để dựng báo cáo HTML. Không dùng cho test case hay bug.
---

# SRS từ website (Markdown, Story + AC)

Biến một lượt khám phá **thật** trên website thành một file SRS **truy được nguồn**: người mới đọc là hiểu, và sau này test case gắn thẳng vào từng ID. SRS ở đây ghi **hành vi quan sát được**, chưa phải yêu cầu nghiệp vụ chính thức.

Ngôn ngữ: **tiếng Việt**, câu đầy đủ, dễ hiểu. Khuôn: `assets/`.

**Khám phá một tính năng mới luôn ra đủ 4 thứ (Sunny chốt 2026-12-17):** nhật ký khám phá, báo cáo khám phá HTML (bước 3b), SRS, thẻ tính năng trên trang tổng có ba nút SRS, Báo cáo khám phá, Nhật ký khám phá. Thiếu một thứ là chưa xong. Mẫu chuẩn và cách chấm: `.claude/skills/feature-exploration-report/references/acceptance-criteria.md`.

## Bước 0, bắt buộc trước mọi việc: kiểm máy và tài khoản
Chạy `python -X utf8 scripts/check-ready.py feature-exploration-report` (Mac: `python3`). Ra `CHƯA SẴN SÀNG` thì **dừng**, gửi người test nguyên danh sách THIẾU kèm câu "Dán câu này cho AI", không làm tiếp, không tự thay bằng cách khác. Ra `SẴN SÀNG` nhưng có dòng `LƯU Ý  Tài khoản test` thì cũng **dừng, hỏi tài khoản test** theo câu ở dòng đó; chưa mở trình duyệt, chưa chụp ảnh nào (Sunny chốt 2026-12-17: báo cáo phải có cả phần sau khi đăng nhập như bản 20/11).

## Quy tắc không được phá (và vì sao)

1. **Chỉ ghi điều đã nhìn thấy.** Chưa chắc → nhãn `chưa rõ` + câu hỏi cho team. Không kết luận "lỗi" hay "đúng thiết kế" khi chưa có tài liệu nghiệp vụ. *Vì SRS làm nền cho test; một điều bịa sẽ thành test sai.* **Chữ trên màn hình** (câu thông báo, nhãn, tên nút) chỉ lấy từ chữ đang hiện mà `scripts/chup-thao-tac.py` lưu kèm ảnh. **Không đọc mã trang** (thuộc tính ô nhập như `required`, `type`, `validationMessage`, `placeholder`; DOM; tệp JavaScript; `localStorage`), kể cả "chỉ để biết quy tắc", và không ghi điều gì lấy từ đó vào nhật ký, SRS hay báo cáo (Sunny chốt 2026-12-17: bỏ hẳn). Nguồn chỉ có hai: chữ trên màn hình và phản hồi máy chủ mà máy chụp ghi kèm ảnh. *Người dùng từng nhận SRS ghi "Please fill out this field." đọc từ thuộc tính ô nhập, trong khi trang (form có `novalidate`) hiện "Enter your email address." (17/12/2026).*
2. **Tài khoản test: mình tự nhập cả mật khẩu thật lẫn mật khẩu sai** (người dùng dặn lại 2026-11-20), chỉ trên địa chỉ người dùng nêu có nhãn môi trường thử; không in/ghi mật khẩu. Cách làm chi tiết: `references/safety-and-collaboration.md`.
3. **Không làm khóa hệ thống hay đổi dữ liệu của người khác.** Thao tác lặp có thể kích hoạt giới hạn → **tối đa 3 lần, kiểm tra từng lần, rồi dừng và hỏi.** **Đếm lần nhập sai đăng nhập (Sunny chốt 2026-12-17, mọi dự án):** chỉ tính lần nhập **email/tên đăng nhập có thật + mật khẩu sai** (cách duy nhất làm khóa tài khoản). Email không tồn tại, email sai dạng, ô trống **không tính**, thử bao nhiêu cũng được. Ngoại lệ: máy chủ trả **429** (bị chặn theo máy/địa chỉ mạng) thì dừng mọi lần gửi đăng nhập ngay, báo người dùng kèm câu để dán, không thử tiếp. *Từng làm nhiều lần đăng nhập sai bằng mã "giả" và bị chặn tạm 429 (chặn theo máy), nên gặp 429 là dừng.*
4. **Hỏi trước** khi tạo/sửa dữ liệu thật, tải file, gây SMS/email, hoặc bấm Đăng xuất làm mất phiên của người dùng.
5. **Mỗi yêu cầu có bằng chứng truy được**, ghi đúng loại (ảnh / phản hồi máy chủ máy ghi kèm ảnh). Không có ảnh thì nói "không có ảnh" và chỉ cách kiểm lại. *Người dùng từng không truy được các mã nguồn viết tắt.*
6. **Đọc là hiểu**: tiếng Việt thường, không dùng thuật ngữ kiểm thử/viết tắt khó (Given/When/Then, FR/BR, `NK#`…) làm tên cột hay nhãn.
7. **Khám phá đầy đủ.** Mục "Chưa khám phá" chỉ chứa ca có **lý do thật** (chờ thời gian, thiếu tài khoản, có thể gây khóa, **bị công cụ chặn**). "Ngại rủi ro nhỏ / hơi lâu / giá trị thấp" không phải lý do. Thao tác bị công cụ chặn → **không đi đường vòng**, ghi vào "Chưa khám phá" kèm lý do (`references/safety-and-collaboration.md` mục 6).
8. **Làm từng bước nhỏ, hỏi khi chưa rõ.** Từ nghe lệch (người dùng nói bằng giọng nói) → hỏi lại nghĩa, không đoán.
9. **Đã khám phá rồi thì KHÔNG khám phá lại.** Chỉ mở trình duyệt khám phá lại khi **người dùng nói rõ** "khám phá lại" hoặc "feature đã đổi" (và đổi phần nào). Tự thấy "nên kiểm lại cho chắc" không phải lý do. *Người dùng hết token để chạy lại; khám phá là bước tốn nhất (100–400 lượt gọi, hàng chục ảnh).* Cách kiểm xem đã khám phá chưa: bước 2.

## Đọc gì cho từng việc
Luôn đọc: `memories/user/working-preferences.md`, `memories/project/overview.md`, và `memories/modules/<slug>/overview.md` của **dự án hiện tại** (slug trong `.du-an-hien-tai`; chưa có thì hỏi người dùng trước, xem `CLAUDE.md` bước 0). `<hệ thống>` trong các đường dẫn dưới đây chính là slug đó. **Không mở file của dự án khác, kể cả để làm mẫu**: dùng khuôn trong `assets/` (và `srs/_template.md`). Thêm theo việc:

| Việc | Đọc | Không cần đọc |
|---|---|---|
| Khám phá + viết SRS cho feature mới | Bộ nhớ: `memories/modules/<hệ thống>/exploration-findings.md`, `feature-<tên>.md` nếu có, `memories/pitfalls/dont-trigger-lockouts.md`. Khi khám phá: `references/exploration-checklist.md`, `references/safety-and-collaboration.md`, `assets/exploration-log-template.md`. Khi viết: `srs/_template.md`, `srs/id-and-source-rules.md`, `references/srs-writing-guide.md` | SRS và nhật ký của feature khác (chỉ mở một đoạn nếu cần xem mẫu); `scripts/check-srs.py` (chỉ chạy) |
| Chuyển tài liệu yêu cầu (văn bản, chưa có mã) thành SRS, không khám phá | Tài liệu gốc (cả file); `srs/_template.md`, `srs/id-and-source-rules.md` (mục 2e), `references/srs-writing-guide.md` | `references/exploration-checklist.md`, `safety-and-collaboration.md` (không mở trình duyệt) |
| Cập nhật SRS vì feature đổi | SRS hiện có, nhật ký gốc của feature, bộ nhớ của feature, `references/srs-writing-guide.md` mục 6, `references/safety-and-collaboration.md` | `srs/_template.md` (SRS đã theo khuôn), feature khác |
| Soát một SRS có sẵn | Chạy `scripts/check-srs.py`; đọc SRS ở các dòng script báo. Sửa thì đọc thêm `references/srs-writing-guide.md` | Nhật ký và ảnh, trừ khi phải kiểm lại một nguyên văn |
| Sửa chính skill này | `memories/project/skills.md`, `memories/project/srs-process.md`, file cần sửa | SRS và bằng chứng |

File trên ~30 KB mà chỉ cần một phần: tìm bằng Grep rồi đọc đoạn đó (`offset`/`limit`), đừng đọc cả file.

## Quy trình

0. **Đọc đúng những file cần cho việc này** (bảng "Đọc gì cho từng việc" ngay dưới), sau `CLAUDE.md` và `memories/MEMORY.md`. Không đọc thêm cho chắc.
1. **Chốt phạm vi** (hỏi nếu thiếu): feature; URL + phiên bản; tài khoản và vai trò đã biết; được phép tạo dữ liệu test không; tích hợp bên ngoài thật hay mô phỏng; **mã feature** (2–8 chữ HOA tiếng Anh, ví dụ `CART`); đã có SRS cho feature này chưa → nếu có, xem "Cập nhật SRS". Ghi tên hiển thị của tính năng vào `testing/<dự-án>/ten-tinh-nang.json` (thêm khóa `"<thư mục tính năng>": "<Tên tính năng>"`, giữ các khóa cũ) để trang tổng ghi đúng chữ, ví dụ "Đăng nhập" chứ không phải `dang-nhap`.
2. **Cổng khám phá — làm trước khi mở trình duyệt.** Tìm bằng Glob/Grep nhật ký đã có: `evidence/<hệ thống>/features/<feature>/bao-cao.md` và `evidence/<hệ thống>/bao-cao-kham-pha.md` (báo cáo tổng, dò theo tên feature).
   - **Đã có và đủ:** chạy `python -X utf8 .claude/skills/srs-from-website/scripts/kiem-tra-bang-phu.py <bao-cao.md>` (in vài dòng). "Đủ" = **mục 0 "Bảng phủ"** của nhật ký không có ô trống, mọi dòng là Đã làm / Không áp dụng / Chưa làm kèm lý do thật. Báo **ĐỦ** → dùng nhật ký + ảnh sẵn có làm nguồn, **không mở trình duyệt**, viết thẳng SRS (bước 4); ca "Chưa làm" đã có lý do thật thì đưa vào "Chưa khám phá" của SRS. Báo **KHÔNG CÓ** (nhật ký cũ chưa có bảng) → dựng bảng từ các hàng sẵn có, không mở trình duyệt. Báo **CÒN THIẾU** (dòng "Chưa có trong nhật ký", ô trống) → ghi `chưa rõ` kèm lý do, rồi **hỏi người dùng** có muốn khám phá thêm phần đó không; không tự khám phá.
   - **Người dùng nói feature đã đổi / yêu cầu khám phá lại:** chỉ khám phá **phần đổi** (hỏi nếu chưa rõ phần nào), lưu vào nhật ký/ảnh mới, không ghi đè bộ cũ.
   - **Chưa có gì (feature mới):** khám phá theo `references/exploration-checklist.md` — luồng chính, mọi nhánh lỗi, từng vai trò, biên, ngôn ngữ, phiên, phản hồi máy chủ. Ca cần mật khẩu → tự nhập theo `references/safety-and-collaboration.md`.
3. **Ghi nhật ký gốc ngay trong lúc làm**: `evidence/<hệ thống>/features/<feature>/bao-cao.md` theo `assets/exploration-log-template.md`, **điền mục 0 "Bảng phủ" khi xong** (cổng ở bước 2 đọc bảng này); ảnh làm bằng chứng **chỉ chụp bằng** `python -X utf8 scripts/chup-thao-tac.py <tệp-bước.json> --tinh-nang <feature>` (tệp bước để ngoài repo; script tự lưu `NN-…jpg` vào `screenshots/` kèm `.chup.json` ghi chữ đang hiện, bong bóng lỗi trình duyệt thật, lệnh gửi). Trình duyệt của app chỉ để nhìn, thăm dò; ảnh của nó không làm bằng chứng. Nhật ký là nguồn sự thật; SRS dẫn tới nó.
3b. **Khám phá thật xong thì dựng luôn báo cáo khám phá HTML** (vai trò, ảnh khoanh nút, sơ đồ luồng) bằng skill `feature-exploration-report`, từ nhật ký và ảnh vừa có, không mở trình duyệt lại; không chờ người dùng nhắc (người dùng dặn 2026-11-20 sau khi thấy thiếu). Ảnh không che gì (Sunny chốt 2026-12-17). Khám phá thêm về sau: cập nhật lại báo cáo (quy tắc 8 của skill đó).
4. **Viết SRS** `srs/<hệ thống>/<feature>.md`: đọc `srs/_template.md` + `srs/id-and-source-rules.md` (nguồn chuẩn), rồi `references/srs-writing-guide.md`. Thứ tự gợi ý: bảng bằng chứng → story + AC → quy tắc dữ liệu/thông báo → câu hỏi cho team → chưa khám phá → lịch sử thay đổi. Ô "Người dùng làm" và "Hệ thống phản hồi" của AC "đã thấy" **do máy điền**: chạy `python -X utf8 scripts/su-that-srs.py xem <ảnh>` để xem chữ mới hiện sau thao tác, ghi mã AC + tên ảnh + câu CHỌN vào `evidence/<hệ thống>/features/<feature>/su-that.json`, rồi `python -X utf8 scripts/su-that-srs.py dien <hệ thống>/<feature>.md`. Không gõ tay hai ô này. Quy tắc (R) là điều mình **suy ra** từ các lần thấy → nhãn `suy ra`, không ghi `đã thấy`. Nhãn `đã xác nhận` chỉ ghi bằng `python -X utf8 scripts/su-that-srs.py xac-nhan <srs> --ma <MÃ> --tl TL-xx` sau khi câu trả lời của BA đã ghi bằng `ghi-tl.py`; không tự gõ. Mọi dòng chữ MỚI hiện sau thao tác (lệnh `xem` liệt kê) phải vào `hien`, hoặc nêu lý do ở `bo_qua` (lý do hiện ngay trong ô). Trạng thái ô, nút (viền đỏ, bị khoá, đánh dấu lỗi…) chọn qua `trang_thai`, không tả bằng lời. Tên tình huống, bối cảnh phải đúng việc máy ghi (nói "để trống" mà bước có điền → lỗi). Sau `dien`, chạy `python -X utf8 scripts/su-that-srs.py chay-lai <hệ thống>/<feature>.md` để đối chứng trên trang thật; ca có gõ mật khẩu sai hay đổi dữ liệu thì ghi `khong_chay_lai` kèm lý do (check-srs nhắc người test tự xem lại). Chạy lại ra khác → không ghi "đã thấy".
5. **Soát**:
   ```bash
   python -X utf8 .claude/skills/srs-from-website/scripts/check-srs.py srs/<hệ thống>/<feature>.md --them-neo
   ```
   `--them-neo` chèn thẻ neo `<a id="<mã chữ thường>"></a>` vào ô ID của mọi dòng AC/R/M/Q còn thiếu (cột Nguồn của test case link tới đúng dòng nhờ thẻ này; không chèn thì script cảnh báo).
   Script báo ID trùng/gãy, AC thiếu bằng chứng hoặc nhãn, liên kết tệp gãy, từ bị cấm, và in số liệu. Script hiểu dải ID `MÃ-R01–R04` nhưng không kiểm ID rút gọn thiếu mã (`R01`) — xem `references/srs-writing-guide.md` mục 2. Script gọi luôn `scripts/kiem-bang-chung-srs.py`: chữ ghi thấy trên màn hình mà không có nguyên văn trong `.chup.json` của ảnh được trỏ, hoặc nhãn `đã xác nhận` không kèm ngày → **LỖI** (sửa bằng cách chụp lại bằng script, hoặc đổi nhãn `chưa rõ`). **Chưa 0 lỗi thì chưa xong, không báo người dùng là xong.** Sửa hết lỗi, rồi soát tay: nguyên văn thông báo khớp nhật ký; số liệu ở "Lịch sử thay đổi" khớp file; mở thử vài liên kết ảnh.
6. **Cập nhật bộ nhớ** (`memories/modules/<hệ thống>/feature-<ten>.md` + dòng trong `MEMORY.md`): điều học được, bẫy mới, trạng thái SRS.
7. **Trả lời người dùng** (bắt buộc có link báo cáo khám phá HTML, người dùng dặn 2026-11-20): đưa **một link** `testing/<dự-án>/index.html#tn-<tính-năng>` và nói rõ bấm nút "Báo cáo khám phá (sơ đồ, ảnh khoanh nút)" trong thẻ tính năng; trước khi trả lời chạy `python -X utf8 scripts/build_docs.py --all` rồi kiểm trang tổng có `id="tn-<tính-năng>"` và ba nút SRS, Báo cáo khám phá, Nhật ký khám phá (Grep trong `testing/<dự-án>/index.html`); thiếu thì chưa xong, không bảo người dùng bấm nút chưa có. File đã tạo (link), điều đã/chưa kiểm tra và lý do, các câu cần họ trả lời, việc họ cần làm tiếp. Nếu lỡ kích hoạt khóa/giới hạn → nói thẳng ở đầu. Trước khi trả lời, chạy `python -X utf8 scripts/hook-kiem.py --kiem-tat-ca`, sửa hết lỗi, rồi chép dòng kết quả cuối ("Kết quả kiểm tất cả tệp đã đổi: 0 lỗi") vào câu trả lời; có dòng NHẮC về hook thì chép nguyên văn cho người dùng.

## Chỉ có tài liệu yêu cầu (không khám phá)
Người dùng đưa requirement dạng văn bản chưa có mã (Word, PDF, Excel, ticket, đoạn dán; link Jira, Confluence, GitLab, Figma thì lấy về bản lưu nguồn trước theo `phan-tich-requirement/references/doc-nguon-requirement.md`, bản lưu đó là bản gốc; Excel có ảnh/text box/flow thì đọc thêm bằng `scripts/tach-excel.py`, mục 2e) và cần mã cố định cho bảng soát, test case, truy vết. **Không mở trình duyệt.** Làm theo `srs/id-and-source-rules.md` mục 2e: lưu bản gốc vào `evidence/<hệ thống>/tai-lieu/`; viết SRS theo khuôn, mỗi ý của tài liệu một AC/quy tắc/thông báo, **chép đúng câu chữ**, nhãn `theo tài liệu`; chỗ tài liệu không rõ → `chưa rõ` + Q (không tự điền); bằng chứng là một dòng E loại `tài liệu yêu cầu` trỏ tới bản gốc. Rồi soát bằng `check-srs.py --them-neo` như bước 5. Xong thì đề nghị bước tiếp là `phan-tich-requirement` trên chính SRS này; nếu đang được gọi từ `phan-tich-requirement` (người dùng nhờ phân tích mà chưa có SRS) thì làm tiếp phân tích luôn, không hỏi.

## Cập nhật SRS khi feature đổi
Chỉ khi người dùng nói feature đã đổi. Sửa **tại chỗ**, giữ ID, thêm dòng ở "Lịch sử thay đổi"; khám phá lại **chỉ phần đổi** vào **bộ ảnh/nhật ký mới** (không ghi đè). Đổi ý nghĩa → ID mới, mục cũ `đã bỏ`. Chi tiết: `references/srs-writing-guide.md` mục 6.


## Quy ước để trang HTML tự link (đã chốt; `scripts/build_docs.py` dựa vào đây)

- Mã requirement (`<TIỀN_TỐ>-S01-AC02`, `-R06`, `-M06`, `-E20`) đứng ở **ô đầu** của dòng bảng; trang HTML tự gắn neo theo số dòng md và biến mọi chỗ nhắc mã (bản ngắn `S01-AC02` cũng được) thành link tới dòng đó. Không đổi số dòng của file đã chốt mà không cần (link truy vết dạng `file.md#L66` theo số dòng).
- Câu trả lời BA: mỗi `TL-nn` ở ô đầu một dòng của bảng trong bảng soát. Câu hỏi cho BA: mỗi câu có `<a id="a1"></a>` (chữ A/B/C + số, chữ thường) ngay trước tiêu đề câu.
- Sau khi sửa file md của tài liệu này: `python -X utf8 scripts/build_docs.py --all` (trang HTML phải luôn khớp md; `kiem-tra-bo-nho.py` báo lỗi nếu còn trang cũ).

## Tệp trong skill
- `references/exploration-checklist.md` — ba loại bằng chứng, kỹ thuật dùng được, nguồn bị cấm (mã trang), ca cần phủ, khi nào được ghi "chưa khám phá".
- `references/safety-and-collaboration.md` — mật khẩu (tự nhập tài khoản test), giới hạn 3 lần, hỏi trước, trung thực khi báo cáo.
- `references/srs-writing-guide.md` — cách viết AC, văn phong, bằng chứng, cập nhật, số liệu khớp.
- `assets/exploration-log-template.md` — khuôn nhật ký khám phá.
- `scripts/check-srs.py` — soát SRS (gọi cả `scripts/kiem-bang-chung-srs.py` ở gốc repo).
- `scripts/chup-thao-tac.py` (gốc repo) — chạy thao tác, lưu ảnh + chữ đang hiện làm bằng chứng.
- `scripts/su-that-srs.py` (gốc repo) — `xem` chữ máy ghi ở một ảnh, `dien` ô sự thật của AC từ su-that.json, `xac-nhan` ghi nhãn "đã xác nhận" theo một TL đã có.
- Nguồn chuẩn nằm ngoài skill: `srs/_template.md`, `srs/id-and-source-rules.md` (nếu thiếu, hỏi người dùng, đừng tự dựng).
