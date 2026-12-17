---
name: feature-exploration-report
description: Lập báo cáo khám phá dạng HTML cho người mới từ lượt khám phá thật (vai trò, ảnh khoanh nút đánh số, sơ đồ luồng, điểm mơ hồ kèm bằng chứng). Dùng khi nghe "báo cáo khám phá", "làm báo cáo HTML cho feature X", "mô tả vai trò, luồng của hệ thống". Không dùng cho SRS (srs-from-website), bug hay test case.
---

# Báo cáo khám phá feature (HTML)

## Bước 0, bắt buộc trước mọi việc: kiểm máy đủ đồ chưa
Chạy `python -X utf8 scripts/check-ready.py feature-exploration-report` (Mac: `python3`). Ra `CHƯA SẴN SÀNG` thì **dừng**, gửi người test nguyên danh sách THIẾU kèm câu "Dán câu này cho AI", không làm tiếp, không tự thay bằng cách khác (chụp bằng trình duyệt của app, đọc mã trang, viết thông báo theo thuộc tính `required`/`type`). Chỉ ra `SẴN SÀNG` mới sang bước 1. *Từng xảy ra ở máy học viên: thiếu đồ mà AI vẫn làm, SRS ghi câu mặc định của trình duyệt thay cho câu thật trên trang, báo cáo ghi 5 ảnh mà không có ảnh nào.*

Biến một lượt khám phá thật trên hệ thống thành **một file HTML tự chứa**, mở được ngay trong khung xem trước của app. Khuôn: `assets/report-template.src.html`; sơ đồ mẫu: `assets/so-do-mau/`.

Ngôn ngữ: **tiếng Việt**, dùng đúng thuật ngữ IT, dễ hiểu (xem `references/report-structure.md` mục "Thuật ngữ").

## Quy tắc không được phá

1. **Chỉ ghi điều đã nhìn thấy trên màn hình.** Điều chưa kiểm chứng ghi `❓ chưa xác nhận`. Không suy đoán công thức, quyền, ý nghĩa thiết kế. Không kết luận “lỗi” hay “đúng thiết kế” khi chưa có tài liệu — viết “đã thấy / vì sao chưa rõ / cần làm rõ”.
2. **Trung thực về bằng chứng.** Chỗ nào không có ảnh thì nói “không có ảnh, chỉ ghi nhận trong báo cáo”. Không dựng lại ảnh, không gán ảnh cho khoảnh khắc khác.
3. **Mật khẩu:** với tài khoản test mình tự nhập mật khẩu (người dùng dặn lại 2026-11-20). Không ghi mật khẩu vào báo cáo, bộ nhớ hay chat.
4. **Hỏi trước khi tạo/sửa dữ liệu thật, tải file, gửi thứ có thể ra ngoài** (SMS, email…). Dữ liệu test do mình tạo thì ghi rõ mã để người dùng nhận ra.
5. **Hỏi người dùng khi chưa rõ**, đừng tự quyết (xem mục 7 của báo cáo).
6. **Giữ đúng giao diện đã chốt, ở mọi dự án:** không viết CSS, không đổi màu/font trong báo cáo, không vẽ SVG sơ đồ bằng tay. Font (Be Vietnam Pro), màu, CSS, logo do `build-embed.py` chèn (từ `assets/` và `docs/thuong-hieu/`), cùng giao diện thương hiệu với mọi trang HTML khác của repo. Sơ đồ viết bằng JSON (`data-so-do`), `ve-so-do.py` vẽ. Cần kiểu sơ đồ mới thì hỏi người dùng trước. Chi tiết: `references/so-do.md`.
7. **Bắt buộc đủ 3 sơ đồ (máy chặn):** tổng quan, tuần tự luồng chính, trạng thái, mỗi cái một JSON trong `_src/so-do/` điền điều đã thấy thật (không để JSON mẫu), gắn bằng `data-so-do`, rồi build. Tính năng thật sự không có loại sơ đồ nào thì ghi lý do cho người đọc: `<p class="khong-so-do" data-loai="trang-thai">lý do</p>`. Đã khám phá bằng ảnh chụp máy mà thiếu báo cáo, thiếu sơ đồ, thì `check-srs`, trang tổng và hook báo lỗi. Sơ đồ phải ĐÚNG, không chỉ có: Mỗi ý (vai trò, bước, trạng thái, chuyển) PHẢI có "anh": ["03"] trỏ ảnh chụp bằng scripts/chup-thao-tac.py chứng minh ý đó, hoặc "chua-thu": true kèm ❓ trong chữ. Câu trích, lệnh (POST /api/...), mã máy chủ trả, cookie, nút bấm phải đúng điều máy ghi ở chính ảnh đã trỏ; máy kiểm và báo lỗi. Trang báo cáo dựng ra do máy dựng (hook, `build_docs.py` tự dựng lại khi nguồn đổi; trang mang dấu nguồn và dấu nội dung), không sửa tay trang `.html` trong `evidence/` (hook chặn, bộ kiểm báo). **Chữ mô tả viết bằng lời thường cho tester đọc hiểu (người dùng chốt 2026-12-17: "quay về cách 20/11"):** mỗi ý giải thích bằng tiếng Việt thông thường, chữ thật trên màn hình đặt trong “…”. Không viết sơ đồ chỉ toàn chữ màn hình (máy móc, người đọc không hiểu). Máy kiểm: mỗi ý trỏ ảnh phải có ít nhất một chỗ đối chiếu được với điều máy ghi ở ảnh đó (câu trích “…”, tên nút/ô, lệnh/mã máy chủ trả, hoặc thao tác bấm/điền ngay trước ảnh); câu trích phải đúng y chữ trên màn hình (ngoặc kép chỉ dành cho chữ màn hình, không đặt lời diễn giải trong ngoặc kép). Ví dụ đúng: ô trạng thái `"ten": "Đã đăng nhập", "dong": ["vào cửa hàng, “WELCOME, SUNNY”"]`; mũi tên `"401: cần đăng nhập"`; bước `"Bấm Sign out"`. Ví dụ sai: ô chỉ ghi `"Welcome back, Sunny!"` (máy móc), hoặc `"Đã vào cửa hàng thành công"` không có chữ nào đối chiếu được. Chữ của ô đặt trong `"dong"` (vẽ trong ô) thay vì `"ghi-chu"` (vẽ bên phải, dễ đè mũi tên). Chỉ ghi điều CÓ trên màn hình (người dùng chốt 2026-12-17): chữ "không hiện / không có / không thấy / chưa hiện" trong sơ đồ là lỗi. Ô tô đỏ (`kieu: "loi"`) phải trỏ ảnh có dấu hiệu lỗi máy ghi (mã ≥ 400, ô báo lỗi, viền đỏ); ô tô xanh (`ok`) không được trỏ ảnh có dấu hiệu lỗi; mũi tên phải trỏ ảnh của trạng thái đích. Thư mục ảnh không có `.chup.json` thì báo cáo và sơ đồ là lỗi, `build-embed.py` không ghi trang. Dưới mỗi sơ đồ máy in danh sách "Bằng chứng từng ý" (ý nào ứng ảnh nào) cho người đọc tự đối chiếu. Ví dụ: viết "Bấm Sign in, hiện “Enter your email address.”", không viết "Vào trang cửa hàng" khi màn hình không có chữ đó. Từ khẳng định điều hệ thống làm (khóa, lưu, đăng nhập, hợp lệ, báo lỗi, chuyển trang) không có trong từ nối: phải là chữ trên màn hình. Ý ghi ❓ và sơ đồ bị bỏ được đếm, hiện khung vàng ở đầu báo cáo và trên trang tổng; ghi ❓ cho điều ảnh đã có là lỗi.
7a. **Chụp khi trang đã xong, không che (người dùng chốt 2026-12-17, mọi dự án):** bước chụp phải chờ chữ CHỈ có ở trạng thái cuối (ví dụ tên sản phẩm, tiêu đề nội dung), không chờ chữ có sẵn ở khung trang (thanh menu) hay thông báo tự tắt; máy báo lỗi ảnh còn chữ đang tải ("Loading…", "Đang tải…"). Thông báo tự tắt (toast) không dùng làm bằng chứng chính vì lúc chụp có khi còn có khi đã tắt: dùng chữ cố định trên trang. Ảnh không che gì (`screenshot_hide` rỗng) trừ khi người test dặn che chỗ nào. Báo cáo viết lời thường cho tester: không đưa tên script, `.chup.json`, "máy ghi", "lệnh gửi" vào chữ người đọc; mã máy chủ ghi kèm nghĩa ("máy chủ đồng ý (200)", "từ chối (401)").
7b. **Đã khám phá rồi thì KHÔNG khám phá lại.** Nếu đã có `evidence/<hệ thống>/features/<feature>/bao-cao.md` (hoặc báo cáo tổng) và ảnh, và mục 0 "Bảng phủ" của nhật ký không còn ô trống (khuôn ở `srs-from-website/assets/exploration-log-template.md`), dựng/sửa báo cáo HTML **từ đó**, không mở trình duyệt, không chụp lại. Chỉ khám phá lại khi **người dùng nói rõ** "khám phá lại" hoặc "feature đã đổi" (và phần nào đổi → chỉ làm phần đó). Thiếu bằng chứng → ghi "không có ảnh" và hỏi người dùng, không tự chụp bù. *Người dùng hết token để chạy lại.*
8. **Báo cáo khám phá luôn là bản mới nhất** (người dùng dặn 2026-11-20, mọi dự án): mỗi lần khám phá thêm (ca mới, feature đổi, phát hiện mới, kể cả ca không có ảnh) phải cập nhật **cùng lượt**, trước khi trả lời: (a) nhật ký `bao-cao.md`: thêm hàng cuối, sửa Bảng phủ; (b) `_src/*.src.html`: chỉ phần liên quan (Grep tìm chỗ, không đọc cả file): bảng/thẻ/luồng, "Làm được", điểm mơ hồ M-xx, mục Chưa thử, số ảnh ở chip đầu trang; ca không có ảnh ghi vào luồng kèm "không ảnh, nhật ký hàng N"; (c) build lại (bước 6) rồi `build_docs.py --all`. Trả lời nói rõ **đã thêm gì vào báo cáo**. Không để phát hiện chỉ nằm trong chat hoặc chỉ trong nhật ký. *Từng bị bỏ sót: làm thêm ca rồi chỉ sửa nhật ký, người dùng mở báo cáo thấy bản cũ.*

## Đọc gì cho từng việc
Luôn đọc: `memories/user/working-preferences.md`, `memories/project/overview.md`, và `memories/modules/<slug>/overview.md` của **dự án hiện tại** (slug trong `.du-an-hien-tai`; chưa có thì hỏi người dùng trước, xem `CLAUDE.md` bước 0). `<hệ thống>` trong các đường dẫn dưới đây chính là slug đó. **Không mở file của dự án khác, kể cả để làm mẫu**: dùng khuôn trong `assets/` (và `srs/_template.md`). Thêm theo việc:

| Việc | Đọc | Không cần đọc |
|---|---|---|
| Khám phá + làm báo cáo mới | `references/report-structure.md`, `references/evidence-and-build.md`, `references/so-do.md`, `assets/report-template.src.html`, `assets/so-do-mau/*.json`, `memories/user/document-preferences.md`, `memories/pitfalls/dont-trigger-lockouts.md`. Thêm các file khám phá của dự án hiện tại trong `memories/modules/<slug>/` (xem bảng của `memories/MEMORY.md`) và bộ nhớ của feature nếu có | File HTML đã build (~500 KB, đọc vô ích); ảnh cũ trong `evidence/` trừ khi dùng lại; `scripts/*.py`, `assets/giao-dien-chuan.css`, `assets/fonts/` (chỉ chạy/được chèn tự động) |
| Sửa báo cáo có sẵn | Phần cần sửa trong file `*.src.html` (tìm bằng Grep) hoặc file JSON sơ đồ trong `_src/so-do/`, `references/evidence-and-build.md` (mục build, soát), `references/so-do.md` nếu sửa sơ đồ. Nếu dự án đã có ghi chú về báo cáo: thêm file đó trong `memories/modules/<slug>/` (xem bảng của `memories/MEMORY.md`) | File HTML đã build; cả file nguồn nếu chỉ sửa một mục |
| Sửa chính skill này | `memories/project/skills.md`, file cần sửa | Báo cáo và ảnh |

Ảnh: chỉ mở những ảnh cần khoanh nút hoặc cần kiểm, không mở hàng loạt (một phiên trước mở 41 ảnh trước khi viết dòng đầu tiên).

## Quy trình

0. **Đọc đúng những file cần cho việc này** (bảng "Đọc gì cho từng việc" ngay dưới), sau `CLAUDE.md` và `memories/MEMORY.md`. Không đọc thêm cho chắc.
1. **Chốt phạm vi** (hỏi nếu thiếu): tên feature, URL hệ thống/phiên bản, danh sách tài khoản + vai trò đã biết, được phép tạo dữ liệu test không, tích hợp bên ngoài (SMS/email/…) là thật hay mô phỏng. **Ngữ cảnh hệ thống** (tài khoản, bản đồ feature, điều đã/chưa khám phá) đọc ở `memories/modules/<slug>/` của dự án hiện tại; chỉ khám phá thêm phần còn thiếu. **Không đọc ngữ cảnh của dự án khác**, mọi thông tin về hệ thống phải lấy từ khám phá thật của dự án này.
2. **Khám phá thật** — chỉ khi feature **chưa có** nhật ký/ảnh, hoặc người dùng nói rõ đã đổi/khám phá lại (quy tắc 7); đã có thì bỏ bước này và bước 5 chụp thêm, đi thẳng bước 3–4 từ nhật ký cũ. Cách làm, bằng trình duyệt (xem `references/evidence-and-build.md` mục "Chụp ảnh"). Với mỗi vai trò: màn hình đầu, từng nút, trường nhập, thông báo (chép **nguyên văn**), trạng thái chuyển. Chạy hết luồng chính rồi các nhánh (thành công, từ chối, trả lại/hoàn tác, nhập sai).
3. **Ghi nhật ký gốc bằng Markdown** (`evidence/<hệ thống>/features/<feature>/bao-cao.md`) ngay trong lúc khám phá: bảng thao tác → kết quả → số ảnh. Đây là nguồn sự thật để dựng HTML. Giữ mục “Chưa thử” và “Câu hỏi cho team”.
4. **Dựng nguồn HTML** từ `assets/report-template.src.html` → `evidence/<hệ thống>/features/<feature>/_src/<ten>.src.html`. Cấu trúc 7 mục và cách viết từng mục: `references/report-structure.md`. Giữ nguyên `<style id="giao-dien-chuan">` rỗng. **Sơ đồ:** chép `assets/so-do-mau/*.json` sang `_src/so-do/`, sửa nội dung (cách viết: `references/so-do.md`), xem thử bằng `scripts/ve-so-do.py`.
5. **Khoanh nút trên ảnh**: toạ độ lấy từ `"vi_tri"` trong `<ảnh>.chup.json` (không mở ảnh đo tay, không đoán), điền `<i class="mk" ...>`; vị trí số do script tự chọn. Chi tiết: `references/evidence-and-build.md`.
6. **Build**: `python -X utf8 scripts/build-embed.py --src <src.html> --out <report.html> --shots <thư_mục_ảnh>`. Phải ≤ 512 KiB (build tự giảm chất lượng ảnh thu nhỏ nếu vượt). Build in **LỖI** (bằng chứng sai, sơ đồ vẽ tay, ảnh trùng số, thiếu `.chup.json`) thì không ra trang; in **Cảnh báo** (CSS riêng đổi font/màu…) thì sửa cho hết rồi mới giao.
7. **Soát**: chạy thêm `--review <thư_mục>` và xem từng tranh ghép (khung có đúng ô? số có đè chữ/đè nhau?); mở file thật trong khung xem trước kiểm tra ảnh hiện, thanh tab cuộn đúng. Xong mới giao.
8. **Cập nhật bộ nhớ** (`memories/modules/<hệ thống>/feature-<tên>.md` + `MEMORY.md`): kết quả khám phá, bẫy mới, khoảng trống bằng chứng.
9. **Trả lời người dùng**: đưa **một link** trang tổng `testing/<dự-án>/index.html#tn-<tính-năng>` kèm "bấm nút Báo cáo khám phá (sơ đồ, ảnh khoanh nút) trong thẻ tính năng" (nút tự có khi file `*.html` nằm ở `evidence/<dự-án>/features/<tính-năng>/`; chạy `build_docs.py --all` rồi mở thử trang tổng); nêu file, điều đã kiểm tra, điều **chưa** kiểm tra, và các câu cần họ trả lời.

## Khi người dùng nhờ sửa báo cáo đã có

Sửa **file nguồn `*.src.html`**, chạy lại build — không sửa file đã build. Lỗi hay gặp: khung vẽ sai ô (không phải chỉ chồng số) → soát bằng `--review`. Đổi từ ngữ → áp cho toàn bộ báo cáo, rồi grep lại các từ cũ.


## Tệp trong skill

- `references/report-structure.md` — 7 mục báo cáo, văn phong, bảng thuật ngữ IT, quy tắc sơ đồ.
- Ngữ cảnh riêng của từng hệ thống (tài khoản, bản đồ feature, độ phủ khám phá) **không nằm trong skill**: ở `memories/modules/<slug>/` của dự án hiện tại.
- `references/evidence-and-build.md` — chụp ảnh, đặt tên, khoanh nút, build, soát, các bẫy đã gặp.
- `references/so-do.md` — giao diện chuẩn, cách viết JSON cho ba kiểu sơ đồ (tổng quan, tuần tự, trạng thái), bảng màu.
- `assets/report-template.src.html` — khung HTML nguồn (thanh tab, mẫu step/flow/điểm mơ hồ, chỗ đặt sơ đồ).
- `assets/giao-dien-chuan.css` — CSS chuẩn duy nhất (màu, cỡ chữ, bố cục); `assets/fonts/do-rong-chu.json` — bảng độ rộng chữ của Be Vietnam Pro; `scripts/giao_dien.py` — nạp font thương hiệu (cắt theo chữ thật), logo, CSS.
- `assets/so-do-mau/` — ba file JSON mẫu (nội dung trung lập) để chép sang dự án.
- `scripts/build-embed.py` — chèn CSS + font chuẩn, vẽ sơ đồ từ JSON, nhúng ảnh thu nhỏ, tự đặt số thứ tự, JS thanh tab, kiểm tra giới hạn 512 KiB.
- `scripts/ve-so-do.py` — vẽ sơ đồ theo mẫu đã chốt; chạy riêng để xem thử.
