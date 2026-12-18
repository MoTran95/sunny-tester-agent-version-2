# Tài liệu tiếng Anh: xuất bản (hướng 1) và dự án viết tiếng Anh (hướng 2)
Đọc khi: dự án có `testing/<slug>/ngon-ngu.json` = `{"tai_lieu": "en"}`; người dùng nhờ "xuất bản tiếng Anh", "bản English", "dịch sang tiếng Anh" cho bug, test case hoặc báo cáo tổng kết; tạo Jira mà team dùng tiếng Anh. Script `scripts/so-ban-tieng-anh.py` đọc các bảng thuật ngữ ở file này: sửa bảng là đổi luôn chỗ script kiểm, giữ đúng dạng `| Bản gốc | Bản tiếng Anh |`.

Người dùng chốt 2026-12-10 (hướng 1): **trò chuyện và bản gốc vẫn tiếng Việt**; bản tiếng Anh là **bản xuất** từ bản gốc đã duyệt, để gửi đi (Jira, mail, sếp, khách). Bug làm trước (đã thử trên bug thật), test case và báo cáo tổng kết làm cùng ngày sau khi người dùng duyệt mẫu bug.

## Dự án viết tài liệu tiếng Anh (hướng 2, người dùng chốt 2026-12-10)
Dành cho team làm toàn bộ bằng tiếng Anh. Bật khi tạo dự án (`scripts/tao-du-an.py <slug> "<Tên>" [<URL>] --tieng-anh`) hoặc tạo tay `testing/<slug>/ngon-ngu.json` với `{"tai_lieu": "en"}` (hỏi người dùng trước; dự án đã có tài liệu tiếng Việt thì không đổi giữa chừng, dùng hướng 1).
- **Trò chuyện vẫn tiếng Việt**; tài liệu viết thẳng tiếng Anh, không qua bản tiếng Việt, không có `xuat-ban-en/`.
- **Nhãn cấu trúc theo đúng bảng thuật ngữ dưới**: tên mục, tên cột, giá trị (Severity `**Major.**`, Priority `**High**`, Status `**Closed.**`, Frequency `Always (3/3 attempts).`), `[Assumption: …]`, các dòng `Build:`, `Run N: … at …: FAILED, suggest Reopen.` *Vì: script đổi các nhãn này về tiếng Việt rồi kiểm như bản tiếng Việt (`scripts/test_automation/ngon_ngu.py`); viết từ khác là script không nhận ra.*
- Quy tắc 4, 7, 8, 9 ở dưới vẫn áp dụng (chữ giao diện trong ngoặc kép giữ nguyên văn, không thêm bớt ý, tiếng Anh đơn giản, không mật khẩu).
- Khuôn bug tiếng Anh: `.claude/skills/tao-bug-report/assets/mau-bug-report.en.md` (bỏ dòng `source` và đoạn `>` khi viết thẳng).
- **Test case tiếng Anh** (2026-12-11): JSON cho `sinh-bang.py gop` viết thẳng tiếng Anh; script ghi tên cột, `High`/`Not run`/`None`, tên mục, bảng đầu file bằng tiếng Anh. Trong ô dùng đúng: cột Source bắt đầu `In the documents:` hoặc `Inferred:`, dòng phụ `See also:`; cột Automation `None` / `Yes: <file>` / `Cannot be automated: <lý do>`; kết quả mong đợi ghi `Step N:`; chỗ chưa chắc ghi `TO BE CONFIRMED` (và nhắc mã TC ở mục Questions for BA). Khối `## Change history` do `truy-vet.py chot` ghi bằng tiếng Anh; `truy-vet.md` vẫn tiếng Việt (file làm việc).
- **Đã làm cho bug và test case** (bug: viết, `kiem-tra-bug.py`, trang HTML, re-test: kế hoạch, lịch sử, trạng thái, tổng hợp; test case: `sinh-bang.py gop`, `kiem-tra-tc.py`, `liet-ke-tc.py`, truy vết, trang HTML, trang kết quả chạy, báo cáo tổng kết đếm trạng thái). **Chưa làm**: SRS, phân tích requirement, smoke, regression, test plan, báo cáo tổng kết vẫn tiếng Việt; cần bản tiếng Anh thì xuất theo hướng 1. **Khung trang cũng tiếng Anh** (người dùng chốt 2026-12-15: "đổi qua tiếng Anh thì tên khung nên ghi tiếng Anh luôn"): nút, chip, tên cột và câu tự sinh của trang bug, trang tài liệu, trang kết quả chạy, báo cáo tổng kết, trang tổng, `truy-vet.md`. Bảng dịch khung: `scripts/test_automation/khung_en.py`. Lời script in ra màn hình (trò chuyện với tester) vẫn tiếng Việt. Từ ngắn trong bảng dịch chỉ đổi khi đứng riêng làm nhãn, nên tên mã lấy từ SRS tiếng Việt (nội dung) giữ nguyên. Thêm câu tự sinh mới vào script thì thêm bản dịch vào `khung_en.py`; soát chữ sót bằng `khung_en.leftover`.
- `kiem-tra-bug.py` và `kiem-tra-tc.py` báo lỗi khi ngôn ngữ của file lệch ngôn ngữ dự án.

## Loại tài liệu và chỗ lưu (hướng 1: xuất bản)
| Bản gốc | Bản tiếng Anh | Kiểm bản gốc trước |
|---|---|---|
| `testing/<slug>/<tính-năng>/bug/BUG-nnn.md` | `testing/<slug>/xuat-ban-en/<tính-năng>/BUG-nnn.en.md` (bug không thuộc tính năng: `xuat-ban-en/chung/`) | `kiem-tra-bug.py` 0 lỗi, người dùng đã xem phần Giả định |
| `testing/<slug>/<tính-năng>/test-case.md` | `testing/<slug>/xuat-ban-en/<tính-năng>/test-case.en.md` | `kiem-tra-tc.py` 0 lỗi, người dùng đã duyệt danh sách tình huống |
| `testing/<slug>/test-summary-report.md` | `testing/<slug>/xuat-ban-en/chung/test-summary-report.en.md` | `build_docs.py --all` vừa chạy (file tự sinh); người test và người duyệt đã điền ở mục 2 và 9 nếu cần gửi kèm quyết định |

Lấy đúng đường dẫn và dòng nguồn: `python -X utf8 scripts/so-ban-tieng-anh.py <bản gốc> --duong-dan`.

## Quy tắc (và vì sao)
1. **Chỉ xuất từ bản tiếng Việt đã duyệt** (cột cuối bảng trên). *Vì: dịch bản chưa duyệt thì phải sửa hai nơi, dễ lệch.*
2. **Sửa ở bản gốc rồi xuất lại**, không sửa tay bản tiếng Anh. *Vì: script kiểm, truy vết và trang HTML chỉ đọc bản gốc.* Dòng nguồn có mã sha256 của bản gốc; bản gốc đổi sau lần xuất thì script báo lỗi.
3. **Lưu riêng trong `xuat-ban-en/`**, không đặt cạnh bản gốc. *Vì: script đếm bug, test case, trang tổng tìm theo tên file và thư mục; đặt cạnh sẽ bị đếm hai lần hoặc dựng HTML thiếu link.* Không có trang HTML cho bản Anh; người dùng mở file md để sao chép.
4. **Không dịch**: mã (`TC-014`, `BUG-002`, `S01-AC04`, `TL-02`…), đường dẫn, URL, nội dung trong `` ` ``, con số, ngày giờ, phần trăm (giữ đúng cách viết; "1 lần" thành "1 time", không đổi thành chữ "once" vì script so chữ số), **chữ trên giao diện và câu báo lỗi trong ngoặc kép**. Giao diện tiếng Việt thì giữ chữ Việt trong ngoặc kép, thêm nghĩa ngay sau: `"Xác nhận" (Confirm)`. *Vì: Dev và tester tìm đúng chữ đó trên màn hình hoặc trong code.*
5. **Link trỏ về cùng tài liệu như bản gốc**: sửa đường dẫn tương đối cho đúng từ thư mục `xuat-ban-en/...` (thường thêm `../../`), hoặc trỏ sang bản `.en.md` của tài liệu đó nếu đã có. Giữ nguyên thẻ neo `<a id="tc-001"></a>`. Bỏ các chú thích `<!-- ... -->` của bản gốc (dấu bảng, dấu lịch sử), chỉ giữ dòng nguồn.
6. **Dùng đúng bảng thuật ngữ dưới** cho tên mục, tên cột, giá trị đứng riêng (mức độ, ưu tiên, trạng thái, kết quả). *Vì: người đọc tiếng Anh và Jira cần một bộ từ cố định; mỗi lần AI tự chọn từ có thể khác nhau.* Thuật ngữ testing theo ISTQB Glossary (https://glossary.istqb.org). Gặp tên mục hoặc cột chưa có trong bảng: thêm một dòng vào bảng (hỏi người dùng nếu không chắc từ), rồi mới xuất.
7. **Không thêm, không bớt ý, không đổi mức chắc chắn.** `[Giả định: …]` thành `[Assumption: …]`; bảng giữ đủ số dòng; "Chưa xác định" vẫn là `Not determined`.
8. **Tiếng Anh đơn giản**: câu ngắn, mệnh lệnh cho bước ("Click …"), thì hiện tại cho kết quả ("The button is enabled").
9. **Không mật khẩu, dữ liệu cá nhân thật** (như bản gốc).
10. **Tốn token**: bảng test case dài, báo cáo tổng kết có nhiều bảng. Xuất **một tài liệu mỗi lượt**, nên dùng phiên mới hoặc giao cho subagent model nhẹ, đưa nó file này + đường dẫn bản gốc.

## Quy trình
1. Kiểm bản gốc (bảng "Loại tài liệu").
2. `so-ban-tieng-anh.py <bản gốc> --duong-dan` → đường dẫn bản Anh + dòng nguồn đặt ngay dưới tiêu đề `# …`.
3. Viết bản Anh theo đúng thứ tự mục và dòng của bản gốc. Bỏ đoạn `>` hướng dẫn của khuôn nếu bản gốc còn sót (đoạn `>` là nội dung thật, như "Nghi lỗi, chờ xác nhận", thì dịch).
4. `python -X utf8 scripts/so-ban-tieng-anh.py <bản gốc>`: sửa tới 0 lỗi.
5. Trả lời: link file `.en.md` + nhắc chỗ cần đọc lại: bug thì Kết quả mong đợi, Kết quả thực tế, Mức độ nghiêm trọng; test case thì cột Các bước và Kết quả mong đợi; báo cáo thì mục 2 Kết luận và 7 Rủi ro còn lại.
6. Jira tiếng Anh (bug): tạo issue từ `.en.md` theo mục "Tạo trên Jira" của skill `tao-bug-report`; mã Jira ghi vào **bản gốc** rồi xuất lại.

Team có thang mức độ riêng (`testing/<slug>/thang-muc-do-bug.json`): thêm khóa `"tieng_anh": {"<mức tiếng Việt>": "<tên trên Jira>"}` (hỏi người dùng một lần); script ưu tiên khóa này. Từ riêng của dự án (tên màn hình đã có bản tiếng Anh chính thức) ghi ở `memories/modules/<slug>/thuat-ngu-tieng-anh.md`.

## Bảng thuật ngữ

### Tên mục
| Bản gốc | Bản tiếng Anh |
|---|---|
| Test case liên quan | Related test case |
| Phát hiện | Detected |
| Môi trường | Environment |
| Điều kiện trước | Preconditions |
| Các bước tái hiện | Steps to reproduce |
| Kết quả mong đợi | Expected result |
| Kết quả thực tế | Actual result |
| Phạm vi ảnh hưởng | Affected areas |
| Ảnh hưởng nghiệp vụ | Business impact |
| Mức độ nghiêm trọng | Severity |
| Mức độ ưu tiên đề xuất | Suggested priority |
| Tần suất | Frequency |
| Đính kèm cần có | Attachments |
| Câu hỏi còn mở | Open questions |
| Thông tin đã gắn nhãn Giả định (cần kiểm lại) | Assumptions to verify |
| Trạng thái | Status |
| Lịch sử re-test | Re-test history |
| Câu hỏi cho BA | Questions for BA |
| Chưa đưa vào (phần chưa chốt, không viết theo yêu cầu) | Not included (not confirmed yet, not written as requested) |
| Ghi nhận riêng (không tự gộp, xóa hay thêm test case) | Separate notes (test cases are not merged, deleted or added on our own) |
| Tự kiểm | Self-check |
| Lịch sử thay đổi | Change history |
| Thông tin chung | General information |
| Kết luận | Conclusion |
| Kết quả theo tính năng | Results by feature |
| Kết quả theo bộ test | Results by test suite |
| Bug | Bugs |
| Độ phủ requirement | Requirement coverage |
| Rủi ro còn lại | Remaining risks |
| Đề xuất bước tiếp theo | Recommended next steps |
| Duyệt build | Build approval |
| Phụ lục: trang kết quả từng lượt | Appendix: result page of each run |

Mục đánh số (`## 1. Thông tin chung`) giữ số: `## 1. General information`.

### Tên cột bảng
| Bản gốc | Bản tiếng Anh |
|---|---|
| Mã | ID |
| Tình huống | Scenario |
| Ưu tiên | Priority |
| Kỹ thuật | Technique |
| Điều kiện trước | Preconditions |
| Các bước | Steps |
| Dữ liệu test | Test data |
| Kết quả mong đợi | Expected result |
| Nguồn | Source |
| Kết quả thực tế | Actual result |
| Trạng thái | Status |
| Người viết | Author |
| Tự động hóa | Automation |
| Thời điểm chốt (giờ máy) | Committed at (local time) |
| Commit gốc | Base commit |
| Nội dung | Content |
| Test case mới / sửa / bỏ | Test cases added / changed / removed |
| Mục | Item |
| Bug | Bug |
| Tiêu đề | Title |
| Mức độ nghiêm trọng | Severity |
| Case thấy lỗi ở build này | Cases failing in this build |
| Bộ test | Test suite |
| Case | Case |
| Lý do | Reason |
| Lượt | Run |
| Thời điểm | Time |
| Kết quả | Result |
| Kết luận | Conclusion |
| Trang kết quả | Result page |
| Tính năng | Feature |
| Mã requirement | Requirement IDs |
| Mã chưa có test case | IDs without a test case |
| Trạng thái test case | Test case status |
| Truy vết | Traceability |
| Tổng | Total |
| Đạt | Passed |
| Đạt kèm lỗi | Passed with known issue |
| Không đạt | Failed |
| Bị chặn / Không kết luận | Blocked / Inconclusive |
| Bỏ qua | Skipped |
| Chưa chạy | Not run |
| Đã chạy | Executed |
| Tỉ lệ đạt | Pass rate |
| Mã bug | Bug ID |
| Bước tái hiện cần làm lại | Reproduction steps to redo |
| Biến thể nên thử | Variants to try |
| Bằng chứng cần lưu | Evidence to keep |
| Đạt thì / Không đạt thì | If passed / If failed |

### Giá trị
Script kiểm khi giá trị đứng riêng một ô bảng, là chữ đậm đầu mục (`**Lớn.**`), hoặc đứng đầu mục Tần suất.

| Bản gốc | Bản tiếng Anh |
|---|---|
| Nghiêm trọng | Critical |
| Lớn | Major |
| Nặng | Major |
| Nhỏ | Minor |
| Rất nhỏ | Trivial |
| Cao | High |
| Trung bình | Medium |
| Thấp | Low |
| Mở | Open |
| Chờ re-test | Ready for re-test |
| Mở lại | Reopened |
| Đóng | Closed |
| Hoãn | Deferred |
| Từ chối | Rejected |
| Trùng | Duplicate |
| Đạt | Passed |
| Đạt kèm lỗi | Passed with known issue |
| Không đạt | Failed |
| Bị chặn | Blocked |
| Không kết luận | Inconclusive |
| Bỏ qua | Skipped |
| Chưa chạy | Not run |
| Chưa chạy hết | Not fully run |
| Đạt toàn bộ | All passed |
| Nhận build | Accept build |
| Không nhận build | Reject build |
| Trả build | Reject build |
| Chưa đủ kết luận | Not enough to conclude |
| Nhận có điều kiện | Accept with conditions |
| Chưa có | None |
| Chưa ghi | Not recorded |
| (chưa điền) | (not filled in) |
| Luôn xảy ra | Always |
| Thỉnh thoảng | Intermittent |
| Một lần | Once |
| Chưa rõ | Unknown |
| Chưa xác định | Not determined |
| Cần bổ sung | Needed |
| Bảng quyết định | Decision table |
| Chuyển trạng thái | State transition |
| Đoán lỗi | Error guessing |
| Còn đúng | Still valid |
| Cần xem lại | Needs review |
| Mới, chưa chốt | New, not committed |
| Đã sửa, chưa chốt | Changed, not committed |
| Dòng thêm sau khi requirement đổi | Rows added after the requirement changed |

### Cụm hay gặp (script không kiểm, dùng cho thống nhất)
| Bản gốc | Bản tiếng Anh |
|---|---|
| Hệ thống / Trình duyệt / Số build / Tài khoản | System / Browser / Build / Account |
| Cho BA / Cho Dev / Mã Jira | For BA / For Dev / Jira key |
| `[Giả định: …]` | `[Assumption: …]` |
| CẦN BỔ SUNG: … | TO BE ADDED: … |
| Nghi lỗi, chờ xác nhận | Suspected defect, pending confirmation |
| (Đề xuất; team hoặc PO sẽ chốt.) | (Suggestion; the team or PO decides.) |
| Không có: chỉ một chỗ. | None: only one place. |
| Lỗi ở bước N / Bước N: | Error at step N / Step N: |
| Luôn xảy ra (3/3 lần thử) | Always (3/3 attempts) |
| Lần N: … KHÔNG ĐẠT, đề nghị Mở lại | Run N: … FAILED, suggest Reopen |
| Biến thể / ý phụ | Variant / side check |
| Có trong tài liệu: … / Tra thêm: … | In the documents: … / See also: … |
| Lượt N (cột Kết quả thực tế) | Run N |
| Có: `<file>` (cột Tự động hóa) | Yes: `<file>` |
| Suy luận: … (cột Nguồn) / Không tự động được: … (cột Tự động hóa) | Inferred: … / Cannot be automated: … |
| CẦN XÁC NHẬN | TO BE CONFIRMED |
| Bước N / Bước 2 đến bước 4 (trong ô Kết quả mong đợi) | Step N / Steps 2 to 4 |
| Tình trạng theo số liệu / Đề xuất của người test | Status by the numbers / Tester's recommendation |
| người test / người duyệt | tester / approver |
| mở (chữ của link) | open |
| Build có bản sửa: / [chưa có số build] (kế hoạch re-test) | Build with the fix: / [no build number yet] |
| Dự án / Thời gian test / Người viết báo cáo / Người test / Phạm vi | Project / Test period / Report author / Tester / Scope |
| Đề xuất / Lý do / Ngày | Recommendation / Reason / Date |
| Người duyệt / Chức danh / Quyết định / Điều kiện kèm theo / Ghi chú / Ngày duyệt | Approver / Job title / Decision / Conditions / Notes / Approval date |
| Tự động (Playwright) / Chạy tay | Automated (Playwright) / Manual |
| Regression Tầng N / Test case <Tính năng> (tên bộ test) | Regression Tier N / <Feature> test cases |
| Ngày lập / Tình trạng (bảng đầu test case) | Created on / Status |

Giá trị nằm giữa câu (như "Tầng 1 đạt toàn bộ") thì viết câu tiếng Anh tự nhiên ("Tier 1 passed in full"), không cần đúng chữ trong bảng Giá trị; bảng chỉ bắt buộc khi giá trị đứng riêng.
