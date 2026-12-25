"""Khung trang tiếng Anh cho dự án viết tài liệu tiếng Anh (hướng 2; người dùng chốt 2026-12-15).

Các trang (trang bug, trang tài liệu, trang kết quả chạy, báo cáo tổng kết, trang tổng, truy-vet.md) vẫn sinh bằng
khung tiếng Việt như cũ; ngay trước khi ghi ra file, `translate(path, text)` đổi chữ của khung sang tiếng Anh nếu file
thuộc dự án có `testing/<slug>/ngon-ngu.json` = {"tai_lieu": "en"}. Dự án tiếng Việt đi qua không đổi.

Thứ tự đổi: REGEX (câu có số) → PHRASES (dài trước, ngắn sau) → bảng thuật ngữ memories/conventions/xuat-ban-tieng-anh.md
(tên mục, tên cột, giá trị). Nội dung do người dùng viết đã là tiếng Anh nên không bị ảnh hưởng. Chữ lấy từ SRS tiếng Việt
(tên ngắn của mã trong truy-vet.md) là nội dung, giữ nguyên.
Thêm chữ mới vào khung thì thêm bản dịch ở đây; selftest báo chữ tiếng Việt còn sót trên trang của dự án tiếng Anh.
"""
import re

from . import ngon_ngu

REGEX = [
    # bảng đối chiếu test plan trong báo cáo tổng kết (thêm 18/12)
    (r"(\d+(?:,\d)?%|—) \((\d+)/(\d+) ca đã có kết luận\)", r"\1 (\2/\3 cases with a verdict)"),
    (r"(\d+)/(\d+) test case đã có kết luận", r"\1/\2 test cases with a verdict"),
    (r"lượt chạy cuối ngày (\d{4}-\d{2}-\d{2})", r"last run on \1"),
    # bộ smoke/regression: tiêu đề trang kết quả, thẻ điều hướng, trang tổng (thêm 15/12 khi chạy demo bản tiếng Anh)
    (r"Regression Tầng (\d+)", r"Regression Tier \1"), (r"regression tầng (\d+)", r"regression tier \1"), (r"Tầng (\d+)", r"Tier \1"),
    (r"Kết quả chạy (smoke test|regression tier \d+)", r"Run results: \1"),
    (r"Kết quả (Smoke test|Regression Tier \d+) ", r"\1 results: "), (r"Kết quả (Test case) ", r"Results of \1: "),
    (r"Kết quả regression tier (\d+)", r"Regression tier \1 results"), (r"Kết quả Tier (\d+)", r"Tier \1 results"),
    (r"(\d+) case chọn từ các test case", r"\1 cases chosen from the test cases"),
    (r"Chưa có lượt nào ở build này: ", "No runs in this build yet: "),
    (r"Số liệu lượt này: (\d+) trên (\d+) case đã có kết quả \((\d+%)\)", r"This run: \1 of \2 cases have a result (\3)"),
    (r"(\d+) / (\d+) \(lượt mới nhất\)", r"\1 / \2 (latest run)"),
    (r"(\d+) / (\d+) \(mới nhất\)", r"\1 / \2 (latest)"),
    (r"Lượt (\d+) \(([\d-]+), bản ([^)]+)\)", r"Run \1 (\2, build \3)"),
    (r"Lượt (\d+) \(", r"Run \1 ("),
    (r"\(lượt (\d+)\)", r"(run \1)"),
    (r"\bLượt (\d+)\b", r"Run \1"),
    (r"Bug đã ghi \((\d+)\)", r"Bugs recorded (\1)"),
    (r"Gợi ý test thêm \((\d+) ca, tùy chọn\)", r"Suggested extra tests (\1, optional)"),
    (r"; (\d+) ca còn câu hỏi chờ trả lời", r"; \1 waiting for an answer"),
    (r"(\d+) test case · (\d+) có script tự động", r"\1 test cases · \2 with automated scripts"),
    (r"(\d+) trong SRS, (\d+) câu trả lời \(TL\)\. Test case: (\d+)", r"\1 in the SRS, \2 BA answers (TL). Test cases: \3"),
    (r"Tổng (\d+) test case của (\d+) tính năng: (\d+) đã có kết luận \((\d+%)\), trong đó (\d+) Đạt, (\d+) Đạt kèm lỗi, (\d+) Không đạt;",
     r"In total \1 test cases in \2 feature(s): \3 have a verdict (\4), of which \5 Passed, \6 Passed with known issue, \7 Failed;"),
    (r"đã có kết luận \(", "have a verdict ("),
    (r"(\d+) bị chặn hoặc chưa kết luận được, (\d+) bỏ qua, (\d+) chưa chạy\.", r"\1 blocked or inconclusive, \2 skipped, \3 not run."),
    (r"(\d+) bug được ghi nhận trong các lượt của build này \(tổng (\d+) bug đã ghi\)", r"\1 bug(s) found in the runs of this build (\2 bug(s) recorded in total)"),
    (r"(\d+) chưa chạy hoặc bỏ qua", r"\1 not run or skipped"),
    (r"([\d:-]+ [\d:]+) đến ([\d:-]+ [\d:]+)", r"\1 to \2"),
    (r"\(([+-]\d\d:\d\d)\) \(chốt mốc mới\)", r"(\1) (new baseline committed)"),
    (r"\(cập nhật ([^)]+)\)", r"(updated \1)"),
    (r"dang-nhap\.md dòng (\d+)", r"dang-nhap.md line \1"),
    (r"\.md dòng (\d+)", r".md line \1"),
    (r"\bmới (\d+); sửa ([^;|]+); bỏ ([^|]+?) \|", r"added \1; changed \2; removed \3 |"),
    (r"([A-Z0-9-]+) \(mới\)", r"\1 (new)"),
    (r"Còn đúng (\d+)", r"Still valid \1"),
    (r"Hệ thống (\d[\w.-]*) hiện tại", r"System \1 (current)"),
    (r"câu trả lời đến (TL-\d+)", r"BA answers up to \1"), (r"TL đến (TL-\d+)", r"TL up to \1"),
    (r"Kết quả Test case ", "Results: test cases "),
    (r"\bbảng soát(?= [(?;])", "requirement analysis table"),
    (r"Ưu tiên (Cao|Trung bình|Thấp)\b", lambda m: "Priority " + {"Cao": "High", "Trung bình": "Medium", "Thấp": "Low"}[m.group(1)]),
    (r"\(chỉ kiểm, chưa đổi mốc\)", "(check only, baseline unchanged)"),
    (r"^(\d+)\. Chạy `", r"\1. Run `"),
    (r"Cần xem lại (\d+)", r"Needs review \1"),
]

PHRASES = [
    # khung cảnh báo hook trên trang tổng (docs_pages._canh_bao_hook, câu từ hook-kiem.trang_thai_hook); thiếu thì trang tiếng Anh
    # còn chữ Việt (lệnh kiểm trước khi push báo, 2026-12-17). Câu đổi ở hook-kiem.py thì sửa cả ở đây (selftest test_khung_en_hook.py bắt).
    ("Bộ kiểm tự động chưa chạy đủ trên máy này.", "The automatic checks have not fully run on this machine."),
    ("HOOK CHƯA CHẠY LẦN NÀO trên máy này: AI đã làm việc trong thư mục nhưng ",
     "THE HOOK HAS NEVER RUN on this machine: the AI has worked in this folder but "),
    (" chưa gọi bộ kiểm tự động, nên AI có thể ghi sai mà không bị chặn. Cách sửa: ",
     " has not called the automatic checks, so the AI can write wrong things without being stopped. How to fix: "),
    ("mở lại thư mục toolkit trong Claude Code và đồng ý khi được hỏi có tin thư mục này không",
     "reopen the toolkit folder in Claude Code and agree when asked whether you trust this folder"),
    ("cập nhật Antigravity lên bản mới nhất (trang chính thức antigravity.google), đóng hẳn rồi mở lại thư mục toolkit",
     "update Antigravity to the latest version (official site antigravity.google), close it fully and reopen the toolkit folder"),
    ("Trong lúc chưa sửa được, cuối mỗi việc nhờ AI: ", "Until it is fixed, at the end of each task ask the AI: "),
    ("Chạy python -X utf8 scripts/hook-kiem.py --kiem-tat-ca, sửa hết lỗi rồi mới báo xong, chép dòng kết quả cuối cho mình xem.",
     "Run python -X utf8 scripts/hook-kiem.py --kiem-tat-ca, fix every error before saying it is done, and show me the last result line."),
    ("Hook PostToolUse của ", "The PostToolUse hook of "), ("Hook Stop của ", "The Stop hook of "),
    (" không chạy trên máy này: AI không được báo lỗi ngay sau khi sửa tệp (bộ kiểm báo thay ở thao tác kế tiếp). Cách sửa: ",
     " does not run on this machine: the AI is not told about errors right after editing a file (the checks report them at the next action instead). How to fix: "),
    (" không chạy trên máy này: AI có thể báo xong khi bộ kiểm còn lỗi. Cách sửa: ",
     " does not run on this machine: the AI may say it is done while the checks still report errors. How to fix: "),
    ("Bộ smoke test", "Smoke suite"), ("Bộ regression test", "Regression suite"), ("Kết quả smoke", "Smoke results"),
    ("Chưa có lượt chạy ghi lại", "No recorded run yet"), ("Chưa có lượt chạy nào để tổng hợp.", "No runs to summarise yet."),
    ("Chưa có lượt chạy nào.", "No runs yet."), ("Chưa có bug nào được ghi.", "No bugs recorded."), ("Chưa có bug", "No bugs yet"),
    # khung chung (theme, điều hướng)
    ("Chế độ sáng", "Light mode"), ("Chế độ tối", "Dark mode"), ("↑ Lên đầu", "↑ Back to top"),
    ("← Trang tổng", "← Overview"), ("Trang tổng ·", "Overview ·"), ("Trang tổng", "Overview"),
    ("Từng tính năng", "Features"), ("Tổng kết", "Summary"), ("Hướng dẫn", "Guides"),
    ("Bảng phân tích requirement", "Requirement analysis"), ("Kết quả chạy", "Run results"),
    ("Lọc dòng trong các bảng (gõ chữ hoặc mã)…", "Filter table rows (type text or an ID)…"),
    ("Trang tự sinh từ file markdown bằng", "Page generated from the markdown file by"),
    ("; không sửa tay, hãy sửa file md rồi chạy lại.", "; do not edit by hand, edit the md file and run it again."),
    ("Trang tự sinh từ file dữ liệu bằng", "Page generated from the data file by"), ("; không sửa tay.", "; do not edit by hand."),
    ("Mục lục", "Contents"),
    # trang bug
    ("Đã sao chép", "Copied"), ("Sao chép tiêu đề", "Copy title"), ("Sao chép cả bug (md)", "Copy the whole bug (md)"),
    ("Sao chép", "Copy"), ("Tô đỏ chỗ lỗi", "Error marked in red"), ("Mức độ nghiêm trọng:", "Severity:"),
    ("Mức độ ưu tiên:", "Priority:"), ("Tần suất:", "Frequency:"), ("Trạng thái:", "Status:"),
    # trang tổng
    ("Tổng quan", "Overview"), ("Hệ thống:", "System:"),
    (". Mọi số liệu đọc từ file có sẵn; sau khi sửa tài liệu hoặc chạy test, chạy lại", ". All figures are read from existing files; after editing documents or running tests, run"),
    ("để cập nhật.", "again to update."), ("tính năng có test case", "features with test cases"),
    ("Mới là gợi ý, chưa chạy, không tính vào số liệu test case", "Suggestions only, not run, not counted in the test case figures"),
    ("Gợi ý test thêm", "Suggested extra tests"),
    ("đã chạy có kết luận", "run with a verdict"), ("Tiến độ test case", "Test case progress"),
    ("Lượt chạy gần nhất", "Latest run"), ("Kế hoạch, bộ smoke, regression và tài liệu chung", "Plan, smoke and regression suites, shared documents"),
    ("Tổng hợp mọi lượt chạy của build mới nhất; có form người test và người duyệt build, nút in PDF",
     "All runs of the latest build; includes the tester and build approver form and a Print to PDF button"),
    ("Khám phá hệ thống và hướng dẫn", "System exploration and guides"), ("Báo cáo khám phá", "Exploration report"),
    ("Hướng dẫn và quy ước chung", "Guides and shared conventions"),
    ("Hướng dẫn cho người mới: test một dự án cùng Claude", "Guide for newcomers: test a project with Claude (Vietnamese)"),
    ("Cài đặt repo trên máy mới (Windows hoặc Mac)", "Set up the repo on a new machine (Windows or Mac, Vietnamese)"),
    ("Chạy test case tự động bằng Playwright", "Run automated test cases with Playwright (Vietnamese)"),
    ("Tài liệu", "Documents"), ("bug đã ghi", "bugs recorded"), ("không đạt", "failed"),
    # trang kết quả chạy
    ("Kết quả chạy test case", "Test case run results:"), ("Kết quả Test case", "Results: test cases"), ("Lượt chạy của", "Runs of"),
    ("File tự sinh từ", "Generated from"), ("— đừng sửa tay, chạy lại là ghi đè. Bản dễ xem:", "— do not edit by hand, running again overwrites it. Easier to read:"),
    ("(lượt mới nhất)", "(latest run)"), ("Người chạy", "Run by"), ("Cách chạy", "Run method"), ("Tự động (Playwright)", "Automated (Playwright)"),
    ("Chạy tay", "Manual"), ("Có case không đạt", "Some cases failed"), ("Kết luận và rủi ro", "Conclusion and risks"),
    ("Đã kiểm và đạt", "Checked and passed"), ("Rủi ro để người kiểm thử đánh giá", "Risks for the tester to assess"),
    ("Đề xuất (người kiểm thử hoặc PO quyết định)", "Recommendation (the tester or PO decides)"),
    ("Kết quả lượt mới nhất", "Results of the latest run"),
    ("Trang rộng gần hết màn hình, bảng tự co theo bề rộng. Nếu màn hình hẹp vẫn phải kéo ngang: dùng thanh cuộn luôn hiện ở cuối màn hình, "
     "hoặc giữ chuột trái kéo trên bảng, hoặc giữ Shift và lăn chuột. Hai cột ID và",
     "The page uses almost the full screen width and tables shrink to fit. On a narrow screen, scroll sideways with the scroll bar "
     "at the bottom of the screen, drag the table with the left mouse button, or hold Shift and use the mouse wheel. The ID column and the"),
    ("được giữ cố định bên trái.", "column stay fixed on the left."),
    ("Các bước và Kết quả mong đợi lấy từ test case gốc.", "Steps and Expected result come from the original test case."),
    ("Bị chặn: chưa test được vì bug khác (xem cột Bug).", "Blocked: not tested because of another bug (see the Bug column)."),
    ("Số lần chạy: số lượt có kết luận Đạt,", "Times run: number of runs with a verdict of Passed,"),
    ("Đạt kèm ý phụ sai hoặc Không đạt.", "Passed with a failed side check or Failed."),
    ("Lượt Không kết luận (script lỗi, phiên hết hạn, thiếu dữ liệu) và Chưa chạy không tính.",
     "Inconclusive runs (script error, session expired, missing data) and Not run do not count."),
    ("Số lần chạy", "Times run"), ("Ảnh kiểm tra", "Check screenshots"), ("Khung xanh: đã kiểm và đạt. Khung đỏ: sai.", "Green box: checked and passed. Red box: wrong."),
    ("Ảnh tô đỏ chỗ lỗi", "Screenshot with the error marked in red"), ("Video quay lại ca", "Video of the case"), ("Bug đã mở", "Open bugs"),
    ("Case bị chặn vì bug này", "Cases blocked by this bug"), ("Case thấy lỗi ở build này", "Cases failing in this build"), ("Case thấy lỗi", "Cases failing"),
    ("Lịch sử các lượt", "Run history"), ("Từng case qua các lượt", "Each case across runs"), ("(tối đa 8 lượt gần nhất)", "(up to the 8 latest runs)"),
    ("Đạt kèm ý phụ sai", "Passed with a failed side check"), ("Đạt kèm lỗi đã biết", "Passed with known issue"), ("Ưu tiên", "Priority"),
    ("Test case tính năng", "Feature test cases"),
    # báo cáo tổng kết
    ("Báo cáo tổng kết kiểm thử", "Test summary report"), ("In / Lưu PDF", "Print / Save as PDF"),
    ("Đối chiếu tiêu chí kết thúc trong test plan", "Exit criteria check against the test plan"), ("(test plan chưa ghi)", "(not set in the test plan)"),
    ("Tỉ lệ test case Đạt tối thiểu", "Minimum pass rate"), ("Bug mức Nghiêm trọng còn mở tối đa", "Max open Critical bugs"),
    ("Bug mức Lớn còn mở tối đa", "Max open Major bugs"), ("Test case bắt buộc chạy", "Test cases that must run"),
    ("Regression chạy đến tầng", "Regression tiers to run"), ("Hạn nộp", "Due date"), ("Test plan ghi", "Test plan says"),
    ("Build này", "This build"), ("Người duyệt đánh giá", "Approver judges"), ("Chưa đạt", "Not met"), ("Đúng hạn", "On time"),
    ("Trễ hạn", "Late"), ("chưa có lượt regression ở build này", "no regression run on this build"), ("Tiêu chí", "Criterion"),
    ("Máy chỉ so số liệu với điều test plan ghi; bug chưa ghi trạng thái hoặc đang Hoãn được tính là còn mở. Nhận hay trả build vẫn do người duyệt quyết ở mục 9.",
     "The figures are only compared with what the test plan says; bugs with no status or Deferred count as open. Accepting or returning the build is still the approver's call in section 9."),
    ("(chưa ghi)", "(not recorded)"),
    ("File tự sinh bằng", "Generated by"), ("từ các lượt chạy, bug và truy vết; đừng sửa tay. Quyết định của người test và người duyệt nằm ở",
     "from the runs, bugs and traceability; do not edit by hand. The tester's and approver's decisions are in"),
    ("Người viết báo cáo", "Report author"), ("Người test", "Tester"), ("Thời gian test", "Test period"), ("Dự án", "Project"),
    ("Smoke, regression và test case theo từng tính năng:", "Smoke, regression and test cases by feature:"),
    ("Đạt (cả kèm lỗi)", "Passed (incl. with known issue)"), ("bị chặn / chưa kết luận", "blocked / inconclusive"),
    ("chưa chạy / bỏ qua", "not run / skipped"), ("đã có kết luận", "have a verdict"),
    ("Tình trạng theo số liệu.", "Status by the numbers."), ("Đề xuất của người test", "Tester's recommendation"),
    ("(nhận build / không nhận / nhận có điều kiện)", "(accept build / reject / accept with conditions)"),
    ("Đề xuất dựa trên số liệu; quyết định cuối cùng ở mục 9.", "The recommendation is based on the numbers; the final decision is in section 9."),
    ("Người đề xuất", "Recommended by"), ("Mở trang kết quả", "Open result page"), ("Mở truy vết", "Open traceability"), ("Chi tiết", "Details"),
    ("Mỗi test case lấy kết quả mới nhất trong các lượt của build này (smoke, regression, test case tính năng). Tỉ lệ đạt tính trên số đã có kết luận.",
     "Each test case takes its latest result among the runs of this build (smoke, regression, feature test cases). The pass rate is computed over cases with a verdict."),
    ("Trạng thái bug đọc từ mục Trạng thái trong file bug, do người test chốt sau khi re-test (skill lap-ke-hoach-retest).",
     "The bug status is read from the Status section of the bug file, set by the tester after re-test (skill lap-ke-hoach-retest)."),
    ("là chưa ai chốt trong kho; trạng thái chính thức nằm ở công cụ của team.", "means nobody has set it in the repo; the official status lives in the team's tool."),
    ("Bug ghi", "Bugs showing"), ("Trạng thái bug:", "Bug status:"),
    ("Người duyệt điền trên trang HTML (mục 9), tải file", "The approver fills in the HTML page (section 9), downloads"),
    (", đặt vào", ", puts it in"), ("rồi chạy lại", "and runs again"),
    ("Người duyệt điền, chọn quyết định rồi bấm Tải file duyệt.", "The approver fills in the form, chooses a decision and clicks Download approval file."),
    ("Trang này ghi nhận quyết định, không thay chữ ký hay quy trình duyệt của công ty.", "This page records the decision; it does not replace a signature or the company's approval process."),
    ("Tải file duyệt", "Download approval file"), ("Bỏ bản nháp", "Discard draft"), ("Các lần duyệt khác", "Other approvals"),
    ("Chưa có kết quả và vì sao", "No result yet and why"),
    ("Đang hiện bản nháp lưu trong trình duyệt này, chưa tải về file.", "Showing the draft saved in this browser; not downloaded to a file yet."),
    ("Đã lưu nháp trong trình duyệt. Bấm Tải file duyệt để đưa vào repo.", "Draft saved in the browser. Click Download approval file to put it in the repo."),
    ("Chưa chọn quyết định nào để lưu.", "No decision chosen to save."), ("Cần điền tên người duyệt.", "Enter the approver's name."),
    ("Chọn \"Nhận có điều kiện\" thì cần ghi điều kiện kèm theo.", "\"Accept with conditions\" needs the conditions filled in."),
    ("Đã tải duyet-build.json. Đặt file vào ", "Downloaded duyet-build.json. Put the file in "),
    (" (ghi đè file cũ), rồi chạy lại build_docs.py. Nếu trình duyệt đổi tên thành duyet-build (1).json thì đổi lại cho đúng.",
     " (overwrite the old file), then run build_docs.py again. If the browser renamed it to duyet-build (1).json, rename it back."),
    ("Đã bỏ bản nháp, trở về nội dung trong file.", "Draft discarded, back to the content of the file."),
    # truy vết
    ("Truy vết —", "Traceability —"), ("Truy vết", "Traceability"),
    ("Khi requirement đổi, làm gì", "What to do when the requirement changes"), ("Bảng tra mã", "Code lookup table"),
    ("Yêu cầu theo BA của từng mã SRS", "Requirement per SRS code according to the BA"), ("Từ requirement tới test case", "From requirement to test case"),
    ("Từ test case tới requirement", "From test case to requirement"), ("Tóm tắt", "Summary"),
    ("File này do", "This file is generated by"), ("tự sinh, đừng sửa tay. Muốn đổi thì sửa nguồn rồi chạy lại script.", "; do not edit by hand. To change it, edit the sources and run the script again."),
    ("Lần chạy gần nhất", "Last run"), ("Test case (đã gồm checklist)", "Test cases (with checklist)"), ("Mốc đã chốt", "Committed baseline"),
    ("(khi đó: SRS", "(at that time: SRS"), ("bảng soát", "requirement analysis table"), ("câu trả lời đến", "BA answers up to"), ("TL đến", "TL up to"),
    ("Mã requirement:", "Requirement IDs:"), ("Trạng thái test case:", "Test case status:"),
    ("Mã requirement đã đổi so với mốc đã chốt: không có; mã mới: không có.", "Requirement IDs changed since the baseline: none; new IDs: none."),
    ("Mã requirement đã đổi so với mốc đã chốt:", "Requirement IDs changed since the baseline:"), ("mã mới:", "new IDs:"),
    ("Mã SRS chưa có test case nào:", "SRS IDs without any test case:"), ("Test case đã bỏ khỏi file: không có.", "Test cases removed from the file: none."),
    ("Test case đã bỏ khỏi file:", "Test cases removed from the file:"), ("Vấn đề khác: không có", "Other issues: none"), ("Vấn đề khác:", "Other issues:"),
    ("Sửa SRS hoặc ghi câu trả lời mới của BA vào bảng soát (như mọi lần).", "Update the SRS or record the BA's new answer in the requirement analysis table (as usual)."),
    (". Script liệt kê mã đã đổi và các test case chuyển sang", ". The script lists the changed IDs and the test cases that move to"),
    ("Mở từng test case đó (bảng 6 dưới đây), sửa test case cho khớp (checklist nằm chung bảng).", "Open each of those test cases (table 6 below) and update it to match (the checklist is in the same table)."),
    ("\"đã làm gì, vì sao\"", "\"what was done, why\""), (". Script ghi một dòng lịch sử và chốt mốc mới.", ". The script writes a history row and commits a new baseline."),
    ("Muốn xem từng chữ đã đổi, dùng lịch sử git (commit sau mỗi lần chốt).", "To see every word that changed, use the git history (commit after each baseline)."),
    ("Mã trong cột Nguồn của checklist và test case bỏ tiền tố", "IDs in the Source column of the checklist and test cases drop the prefix"),
    ("là story 1, tình huống 2;", "is story 1, scenario 2;"), ("là quy tắc;", "is a rule;"), ("là thông báo;", "is a message;"), ("là câu trả lời của BA.", "is a BA answer."),
    ("Tên ngắn", "Short name"), ("Nguyên văn (rút gọn)", "Original text (shortened)"), ("Mở ở đâu", "Where to open"),
    ("Theo BA (hoặc suy ra)", "According to the BA (or inferred)"), ("Còn mở", "Still open"),
    ("Chưa có câu trả lời riêng của BA; theo SRS", "No separate BA answer; follows the SRS"), ("Không có điểm khác đã biết", "No known difference"),
    ("Trạng thái requirement", "Requirement status"), ("Không đổi", "Unchanged"), ("⚠️ chưa có test case", "⚠️ no test case yet"),
    ("Mã requirement dùng", "Requirement IDs used"), ("Sửa lần cuối", "Last changed"), ("Tạo", "Created"),
    ("Ghi mỗi lần chạy", "Written on every run of"),
    ("là giờ máy lúc bấm chốt (kèm múi giờ), không phải giờ BA trả lời hay giờ requirement đổi; mốc cũ chỉ có ngày thì ghi \"không rõ giờ\".",
     "is the machine time when the baseline was committed (with time zone), not when the BA answered or the requirement changed; old baselines with only a date show \"time unknown\"."),
    ("là commit đang đứng lúc chốt (\"+ sửa chưa commit\" nghĩa là còn thay đổi chưa commit); muốn xem từng chữ đã đổi, dùng git.",
     "is the commit checked out at that time (\"+ uncommitted changes\" means there were uncommitted changes); use git to see every word that changed."),
    ("chỉ ghi khi biết.", "is only filled in when known."), ("Ngày BA trả lời", "BA answer date"), ("Đối tượng", "Object"), ("Dựa trên", "Based on"),
    ("Mã requirement đổi", "Requirement IDs changed"), ("+ sửa chưa commit", "+ uncommitted changes"), ("Thời điểm chốt", "Committed at"),
    ("không rõ giờ", "time unknown"),
    ("Gom từ bảng soát (mục 5, 6) để mỗi mã SRS có chỗ ghi điều BA trả lời, kể cả khi SRS", "Gathered from the requirement analysis table (sections 5, 6) so each SRS ID has a place for the BA's answer, even when the SRS"),
    ("(bản quan sát hệ thống", "(observed from system version"), ("ghi khác.", "says otherwise."),
    ("Test case viết theo cột \"Theo BA\"", "Test cases follow the \"According to the BA\" column"),
    ("Hệ thống", "System"), ("hiện tại", "current"),
    ("; chỗ có ⚠️ là nghi lỗi của hệ thống, chưa phải lỗi đã xác nhận.", "; ⚠️ marks a suspected system defect, not a confirmed one."),
    ("SRS không bị sửa.", "The SRS is not changed."),
    ("File tự sinh từ `", "Generated from `"), ("File tự sinh bằng `", "Generated by `"), ("File này do `", "This file is generated by `"),
    ("Ghi mỗi lần chạy `", "Written on every run of `"), (" rồi chạy lại `", " and run again `"), ("Bug ghi \"", "Bugs showing \""),
    ("Bug ghi &quot;", "Bugs showing &quot;"), ("Trang tổng · ", "Overview · "), ("Trang tổng ", "Overview "),
    ("Truy vết — ", "Traceability — "),
    (" bằng `scripts/", " by `scripts/"), ("(tô đỏ chỗ lỗi)", "(error marked in red)"), ("(video quay lại ca)", "(video of the case)"),
    ("Đạt kèm ý phụ sai hoặc Không đạt; lượt Không kết luận và Chưa chạy không tính.", "Passed with a failed side check or Failed; Inconclusive and Not run runs do not count."),
    ("(điền trên trang HTML rồi tải file về). Bản dễ xem và có nút in PDF:", "(fill in on the HTML page, then download the file). Easier to read, with a Print to PDF button:"), ("Phạm vi", "Scope"), ("Ghi chú", "Notes"), ("Ngày duyệt", "Approval date"), ("Ngày", "Date"),
    ("Người duyệt", "Approver"), ("Chức danh", "Job title"), ("Điều kiện kèm theo", "Conditions"), ("Quyết định", "Decision"),
    ("Đề xuất", "Recommendation"), ("[mở]", "[open]"), (">mở<", ">open<"), ("' dòng'", "' line'"),
    ("chưa có", "none yet"), ("không có", "none"), ("(chưa có)", "(none yet)"), ("Chưa có", "None yet"),
]

_VN = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐÀ-Ỹ]")


def _glossary_pairs():
    g = ngon_ngu.glossary()
    pairs = {}
    for name in ("Giá trị", "Tên cột bảng", "Tên mục"):
        for vi, en in g.get(name, {}).items():
            if (_VN.search(vi) or vi == "Cao") and vi not in pairs:  # "Cao" (High) là từ Việt không dấu
                pairs[vi] = en
    return pairs


# Từ ngắn chỉ đổi khi đứng riêng làm nhãn: đầu dòng, đầu ô bảng, sau thẻ, tiêu đề (kể cả "1. "), chữ đậm/nghiêng, trong nháy, sau con số.
_BEFORE = r"(^(?:\d+\. )?|&quot;|[|>(\[\'\"]\s*(?:\d+\. )?|#+ (?:\d+\. )?|\*\*?|\d )"
_AFTER = r"(?=\s*(?:$|&quot;|[|<:.,;()\]\'\"]|\*))"


def _is_short(vi):
    """Cụm ngắn toàn chữ (dễ trùng chữ trong nội dung, ví dụ tên mã lấy từ SRS tiếng Việt) chỉ đổi khi đứng riêng làm nhãn.
    Cụm dài, hoặc có dấu câu, dấu nháy, ký hiệu, hoặc kết thúc bằng dấu cách thì đổi ở mọi chỗ."""
    return len(vi) < 18 and re.fullmatch(r"[\wÀ-ỹ ]+", vi) is not None and not vi.endswith(" ")


def _compiled():
    """Câu dài (đổi ở mọi chỗ) chạy trước, rồi câu có số (REGEX), cuối cùng từ ngắn (chỉ khi đứng riêng làm nhãn)."""
    words = {**_glossary_pairs(), **dict(PHRASES)}
    longs, shorts = [], []
    for vi in sorted(words, key=len, reverse=True):
        en = words[vi].replace("\\", "\\\\")
        if _is_short(vi):
            shorts.append((re.compile(_BEFORE + re.escape(vi) + _AFTER, re.M), r"\g<1>" + en))
            continue
        before = r"(?<![\wÀ-ỹ])" if re.match(r"[\wÀ-ỹ]", vi) else ""   # chỉ chặn ranh giới khi cụm bắt đầu/kết thúc bằng chữ
        after = r"(?![\wÀ-ỹ])" if re.search(r"[\wÀ-ỹ]$", vi) else ""
        longs.append((re.compile(before + re.escape(vi) + after), en))
    return longs + [(re.compile(p, re.M), r) for p, r in REGEX] + shorts


_CACHE = []


def english_text(text):
    """Đổi chữ khung tiếng Việt trong text sang tiếng Anh (không xét dự án)."""
    if not _CACHE:
        _CACHE.extend(_compiled())
    text = text.replace('<html lang="vi">', '<html lang="en">')
    for pat, rep in _CACHE:
        text = pat.sub(rep, text)
    return text


def translate(path, text):
    """Khung tiếng Anh nếu `path` thuộc dự án viết tài liệu tiếng Anh; dự án khác trả nguyên văn."""
    return english_text(text) if ngon_ngu.path_english(path) else text


def translate_pages(pages):
    """{đường dẫn: nội dung} → cùng dạng, đã đổi khung cho trang của dự án tiếng Anh."""
    return {p: translate(p, t) for p, t in pages.items()}


def leftover(text):
    """Đoạn chữ tiếng Việt còn sót (để selftest báo)."""
    t = re.sub(r"<style.*?</style>|url\([^)]*\)", " ", text, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    return sorted({s.strip()[:120] for s in t.split("\n") if _VN.search(s)})
