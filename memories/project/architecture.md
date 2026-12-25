# Cấu trúc repo
Đọc khi: thêm thư mục, đổi quyền, làm máy mới. Repo không có ứng dụng: bộ tài liệu kiểm thử + skill + memory. Cần cài: Git, Python 3 (+ Pillow cho build báo cáo HTML).

| Đường dẫn | Vai trò |
|---|---|
| `.claude/skills/` | 12 skill (`SKILL.md`, `references/`, `assets/`, `scripts/`) |
| `.claude/settings.json` | Quyền cho phép sẵn (Edit trong thư mục dự án, chạy script soát, git đọc). Commit/push/xóa vẫn hỏi |
| `memories/` | Bộ nhớ cho AI, bản đồ `MEMORY.md` |
| `srs/` `testing/` `evidence/` | SRS; bảng soát/câu hỏi/checklist/test case/truy vết; khám phá + ảnh + báo cáo HTML (mỗi dự án có thư mục con `<slug>`) |
| `docs/cai-dat-may-moi.md` | Cài máy mới |
| `scripts/xuat-bo-loi.py`, `scripts/bo-loi.json` | Xuất bộ lõi dùng chung (không dữ liệu dự án, không thông tin cá nhân) ra repo riêng; `bo-loi.json` là ranh giới chung/riêng, `kiem-tra-lan-du-an.py` đọc cùng file |
| `scripts/tra-ten-cu.py`, `scripts/ten-cu.json` | Tra tên hàm/biến tiếng Việt cũ → tên tiếng Anh (đổi 12/2026); `--kiem` chạy trong hook pre-commit, chặn code gọi lại tên hàm/hằng cũ |
| `scripts/kiem-truoc-khi-push.py` | Kiểm trước khi push trên bản sao tạm của HEAD: tra-ten-cu, kiem-tra-bo-nho, kiem-tra-lan-du-an, selftest, rồi smoke thật bản Việt và bản Anh (bộ mẫu `evidence/<dự-án>/_src/kiem-truoc-khi-push/en/`), quét chữ Việt trên trang tiếng Anh. `--khong-chay-that`, `--giu` |
| `testing/_template-test-plan.md` | Khuôn test plan dùng chung (người dùng chọn bản đầy đủ 2026-11-19, bản gọn 1–2 trang sẽ lược từ đây khi cần); `build_docs.py` tự sinh `.html` cạnh file |
| `scripts/kiem-tra-may-moi.py` | Kiểm máy mới (Python, Pillow, Git, dự án, `.env`, skill, quyền, chạy thử script soát) |
| `scripts/do-toc-do-phien.py` | Đo phiên gần nhất từ nhật ký: ngữ cảnh đầu, file đọc, phút tới lúc làm, mở dự án khác |
| `scripts/kiem-tra-bo-nho.py` | Kiểm memory: mọi file có trong bản đồ, link không gãy, in cỡ |
| `scripts/lay-nguon.py` | Lấy requirement từ Jira (Cloud: email + API token; Data Center: PAT, chưa thử thật), issue/wiki GitLab (`read_api`), khung Figma (`file_content:read`, 2 lần gọi API) thành bản lưu nguồn `evidence/<dự-án>/tai-lieu/<nguồn>-<mã>/<ngày-giờ>/` (chỉ đọc; không đổi thì không ghi bản mới; đổi thì `thay-doi.md`); token ở `.env`, không theo token khi chuyển hướng sang máy khác; chỉ thư viện chuẩn; thử: `scripts/selftest/test_lay_nguon.py` (máy chủ giả) |
| `scripts/tach-excel.py` | Tách ảnh, text box, hình flow + mũi tên nối hình, ghi chú ô từ `.xlsx` requirement (phần MarkItDown bỏ sót); chỉ thư viện chuẩn; thử: `scripts/selftest/test_tach_excel.py` (file mẫu thật LibreOffice vẽ: `scripts/selftest/mau/`) |
| `scripts/repair-kit.py` | Tự sửa bộ kiểm trên máy người dùng (bản nháp `.kit-repair/`, sổ duyệt `.kit-repairs.json`, không commit) và cập nhật bộ kit; cách làm: `conventions/kit-repair.md` |
| `scripts/tao-du-an.py` | Tạo thư mục dự án mới |
| `scripts/truy-vet.py` | Truy vết requirement ↔ TC (`kiem`/`chot`); cần `testing/<dự-án>/<tính-năng>/truy-vet-cau-hinh.json` |
| `scripts/truy-vet-smoke.py` | Truy vết `testing/<dự-án>/smoke-test.md` ↔ TC gốc + requirement (`kiem`/`chot`); dùng hàm của `truy-vet.py` |
| `scripts/selftest/` | Bài kiểm tự động thư viện chạy test (máy chủ giả localhost): `python -X utf8 scripts/selftest/run_selftest.py`, chạy sau mọi lần sửa `test_automation` |
| `scripts/test_automation/summary_report.py` | Báo cáo tổng kết kiểm thử `testing/<dự-án>/test-summary-report.md/.html` + `duyet-build.json` (form duyệt build, in PDF); xem `project/tu-dong-hoa-test.md` |
| `scripts/build_docs.py`, `scripts/test_automation/docs_pages.py` | Đổi md (SRS, bảng soát, câu hỏi BA, checklist, test case, truy vết, nhật ký khám phá, hướng dẫn chạy test) sang HTML cạnh file md + trang tổng `testing/<dự-án>/index.html` (thẻ từng tính năng: link tài liệu, tiến độ test case, bug, lượt chạy). 0 token, không dùng AI. `--all` mọi dự án, `--check` so nội dung (không ghi), `--stage` git add. Giao diện chung ở `test_automation/theme.py`. Hook `.githooks/pre-commit` tự sinh lại trước commit. Selftest có kiểm bộ đổi md |
| `scripts/auto_login.py`, `scripts/run_tests.py`, `scripts/test_automation/` | Chạy test case tự động bằng Playwright cho mọi dự án (`testing/<dự-án>/auto-config.json`, script ca ở `<tính-năng>/auto/`). Đăng nhập do **người dùng tự chạy**; phiên ở `.phien-dang-nhap/` (gitignore). Chi tiết: `project/tu-dong-hoa-test.md`, hướng dẫn `docs/chay-test-tu-dong.md` |
| `.du-an-hien-tai`, `.env` / `.env.example` | Dự án đang làm; tài khoản test (không commit) / mẫu khóa |
| `scripts/nhap-tai-khoan.py` | Tạo `.env`, ghi URL/tài khoản; `--go-mat-khau` gõ ẩn (getpass treo nếu Claude tự chạy trên Windows: chỉ dùng trong tab terminal) |

Bẫy Windows: chạy Python kèm `-X utf8`; heredoc Git Bash làm méo `\\` trong regex → viết script ra file rồi chạy.
