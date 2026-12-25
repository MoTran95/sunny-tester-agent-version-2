# Hướng dẫn xây bộ skill AI cho Tester: từng bước, kèm prompt mẫu

Dành cho người hướng dẫn (mentor) dạy người mới. Mỗi bước có: **mục đích**, **prompt mẫu để copy**, **cách kiểm đầu ra**, **lỗi hay gặp**. Ví dụ dùng hệ thống trung lập "Giỏ hàng" (mã `CART`), không gắn với dự án nào. Thay `<...>` bằng thông tin thật.

---

## PHẦN 0. Hiểu đúng trước khi làm

### 0.1. Skill là gì
Skill là **một thư mục hướng dẫn cố định** để AI làm một việc đúng cách mỗi lần. Thay vì mỗi lần gõ lại một đoạn prompt dài, ta viết một lần vào `SKILL.md`, về sau chỉ cần nói "viết test case cho tính năng X".

```
.claude/skills/<tên-skill>/
├── SKILL.md        ← ngắn: mô tả, nguyên tắc, quy trình, bảng "đọc gì cho việc nào"
├── references/     ← chi tiết, chỉ đọc khi cần (quy tắc, bài học, ví dụ)
├── assets/         ← khuôn file đầu ra (mẫu md)
└── scripts/        ← việc lặp, chắc chắn: để máy làm (0 token), AI chỉ làm phần phán đoán
```

`SKILL.md` bắt đầu bằng 2 dòng khai báo:
```
---
name: tao-smoke-test
description: <làm gì> Dùng khi nghe "<câu 1>", "<câu 2>". Không dùng để <việc của skill khác>.
---
```
**`description` là quan trọng nhất**: AI đọc nó để quyết định có gọi skill không. Luôn có đủ ba ý: làm gì, nghe câu nào thì dùng, **không dùng cho việc gì** (tránh gọi nhầm skill khác).

### 0.2. Sáu nguyên tắc chất lượng (rút từ bộ skill thật; dạy người mới thuộc lòng)
| # | Nguyên tắc | Vì sao |
|---|---|---|
| 1 | **Không bịa.** Điều chưa có trong requirement thì chỉ là câu hỏi, không phải sự thật. Chỗ tự thêm gắn nhãn `Giả định` / `Suy luận` | AI hay tự điền chỗ bỏ ngỏ và trông rất chuyên nghiệp, nhưng sai |
| 2 | **Mỗi skill một việc**, có "Không dùng để…" | Làm quá việc được giao (đang phân tích mà dựng luôn 62 test case) là lỗi thật đã gặp |
| 3 | **Việc lặp giao cho script, AI làm phần phán đoán** | Đếm, kiểm trích dẫn, sinh bảng, sinh HTML: script làm 0 token và không sai |
| 4 | **Có máy kiểm đầu ra** (script soát) và chỉ in kết luận ngắn | AI tự soát thì dễ bỏ sót; script bắt được lỗi cố tình gài |
| 5 | **Con người duyệt ở các điểm quyết định** (danh sách tình huống, đóng bug, nhận build); AI dừng chờ | Quyết định có hậu quả không để AI tự chốt |
| 6 | **Dùng chung nhiều dự án**: skill không chứa tên, tài khoản, nghiệp vụ, con số của dự án nào; dữ liệu dự án nằm riêng | Đổi dự án không phải viết lại skill; không lẫn thông tin |

### 0.3. Bộ 11 skill và thứ tự làm quy trình test
```
Khám phá/SRS ─► Phân tích requirement ─► Test plan ─► Test case ─► Smoke + Regression
        ─► Chạy test tự động ─► Bug ─► Re-test ─► Báo cáo tổng kết
   (+ báo cáo khám phá HTML tùy chọn)
```
| Bước | Skill | Ra gì |
|---|---|---|
| 1a | `srs-from-website` | SRS có mã cố định + bằng chứng |
| 1a+ | `feature-exploration-report` | Báo cáo khám phá HTML cho người mới |
| 1b | `phan-tich-requirement` | Bảng phân tích + câu hỏi cho BA |
| 2 | `tao-test-plan` | Test plan 12 mục (HTML/PDF) |
| 3 | `tao-checklist-test-case` | `test-case.md` |
| 4 | `tao-smoke-test`, `de-xuat-regression` | `smoke-test.md`, `regression-test.md` |
| 5 | `chay-test-tu-dong` | Chạy Playwright, trang kết quả |
| 6 | `tao-bug-report` | `BUG-nnn.md` + HTML |
| 7 | `lap-ke-hoach-retest` | Kế hoạch + lịch sử re-test |
| 8 | `tao-test-summary-report` | Báo cáo tổng kết, duyệt build |

**Thứ tự học và build** (khuyên): Bước A khung repo → B SRS → C phân tích requirement → D test case → E smoke/regression → F chạy tự động → G bug → H re-test → I test plan + báo cáo tổng kết. Skill sau dùng đầu ra của skill trước, nên làm đúng thứ tự.

---

## PHẦN 1. Công thức prompt tạo một skill (dùng cho MỌI skill)

### 1.1. Khuôn 7 phần
Khi nhờ AI tạo skill, prompt gồm 7 phần. Thiếu phần nào AI sẽ tự đoán phần đó.

```
Hãy tạo skill tên <tên> trong .claude/skills/<tên>/.

1. VIỆC DUY NHẤT: <skill làm gì, một câu>. KHÔNG làm: <việc của skill khác>.
2. ĐẦU VÀO: <file/thông tin cần>. Thiếu thì hỏi (tối đa 3 câu), không đoán.
3. ĐẦU RA: <file nào, nằm ở đâu, khuôn thế nào>. Mẫu: <dán mẫu hoặc mô tả cột>.
4. QUY TẮC KHÔNG ĐƯỢC PHÁ (kèm lý do): <3–8 quy tắc>.
5. QUY TRÌNH: <các bước đánh số>. Điểm dừng chờ tôi duyệt: <ở đâu>.
6. KIỂM TRA: viết script kiểm đầu ra, chỉ in kết luận ngắn; liệt kê lỗi nó phải bắt.
7. CHẤT LƯỢNG: SKILL.md ngắn, chi tiết đặt ở references/, khuôn đặt ở assets/,
   việc lặp đưa vào scripts/. Skill không chứa thông tin riêng của dự án nào.

Trước khi viết: tham khảo các skill đã có trong .claude/skills/ để giữ cùng phong cách,
rồi in ra dàn ý skill để tôi duyệt. Chưa viết file khi tôi chưa duyệt.
```
Mẹo: **luôn bắt AI in dàn ý trước, duyệt rồi mới viết file**. Sửa dàn ý rẻ hơn sửa file nhiều.

### 1.2. Vòng lặp cải tiến (quan trọng hơn prompt đầu tiên)
Prompt đầu tiên chỉ ra bản 60%. Chất lượng đến từ vòng lặp này:

1. **Thử trên việc thật** (một tính năng thật, không dùng ví dụ giả).
2. **Chê cụ thể** bằng lời của bạn: "câu hỏi này đọc không hiểu", "đang làm quá việc được giao", "con số này tự bịa". Càng cụ thể càng tốt.
3. **Ghi quy tắc vào skill ngay trong lượt đó**, kèm lý do và câu chuyện đã xảy ra. Prompt:
```
Tôi vừa chê: "<câu chê>". Hãy ghi thành quy tắc trong skill <tên>:
nêu quy tắc, lý do (kể ngắn chuyện vừa xảy ra), và cách tránh.
Nếu có thể, thêm vào script kiểm để lần sau máy tự bắt.
```
4. **Thử lại ở phiên mới** (cửa sổ chat mới, không có trí nhớ cũ) để biết skill tự đứng được hay chỉ chạy nhờ ngữ cảnh cũ.
5. **Cố tình làm hỏng đầu ra** (xem 1.3) để thử máy kiểm.

### 1.3. Thử máy kiểm bằng "bản cố tình hỏng"
Prompt:
```
Tạo 5 bản cố tình hỏng của file đầu ra (ví dụ: trích dẫn sai một chữ, thiếu một cột,
mã requirement bị bỏ sót, link gãy, từ cấm lọt vào). Chạy script kiểm trên từng bản.
Báo cáo script bắt được bao nhiêu trên 5. Chỗ nào không bắt được thì bổ sung script.
```
Mục tiêu: bắt đủ 100%. Bộ skill thật đã làm kiểu này (ví dụ 13/13 bản hỏng được bắt).

### 1.4. Tách rõ ba loại thông tin (tránh sai lầm lớn nhất)
| Loại | Nằm ở | Ví dụ |
|---|---|---|
| Quy tắc làm việc dùng chung | `SKILL.md` + `references/` | "không bịa kết quả mong đợi" |
| Dữ liệu từng dự án | `memories/modules/<dự-án>/`, `testing/<dự-án>/` | tài khoản test, từ ngữ BA, con số ngưỡng |
| Sở thích người dùng | `memories/user/` | "xưng hô thế nào, tiếng Việt" |

Con số ngưỡng an toàn (số lần nhập sai, thời gian khóa…): **không bao giờ để AI tự đặt**; lấy từ requirement hoặc hỏi người test.

---

## PHẦN 2. BƯỚC A: Dựng khung repo (làm một lần)

**Mục đích:** AI nhớ được ngữ cảnh giữa các phiên, biết đọc gì, lưu gì, ở đâu.

### A1. Tạo `CLAUDE.md` (AI đọc đầu tiên mỗi phiên)
```
Hãy tạo CLAUDE.md ở gốc repo cho dự án testing nhiều dự án. Nội dung:
- Giao tiếp tiếng Việt.
- Quy trình bắt buộc mỗi yêu cầu: (0) xác định dự án đang làm đọc từ file .du-an-hien-tai,
  chưa có thì hỏi; (1) đọc CLAUDE.md; (2) đọc memories/MEMORY.md (bảng "File | Khi | Chứa");
  (3) chỉ mở file có cột "Khi" khớp việc; (4) làm; (5) cập nhật memory trước khi kết thúc.
- Quy tắc cứng: không dùng kiến thức dự án khác; không tự đặt con số ngưỡng an toàn;
  ghi ngay điều tôi dặn vào đúng chỗ trong cùng lượt.
Giữ file ngắn gọn, ưu tiên bảng và gạch đầu dòng.
```
### A2. Tạo thư mục trí nhớ `memories/`
```
Tạo thư mục memories/ gồm: MEMORY.md (bảng chỉ mục cho AI: File | Khi | Chứa),
user/working-preferences.md (quy tắc cốt lõi của tôi: tiếng Việt, hỏi không đoán,
không ghi mật khẩu, chỉ commit khi tôi nhờ), project/overview.md (repo là gì, danh sách dự án),
conventions/, modules/<dự-án>/, decisions/decision-log.md, pitfalls/.
Quy ước: memory chỉ cho AI đọc, viết ngắn; chỉ ghi điều KHÔNG suy ra được từ code
(lý do, ràng buộc, quyết định, bẫy, sở thích).
```
### A3. Cấu trúc thư mục dự án
`srs/<dự-án>/` (đặc tả) · `testing/<dự-án>/` (test case, smoke, regression, bug, kết quả) · `evidence/<dự-án>/` (ảnh, nhật ký khám phá) · `memories/modules/<dự-án>/`. Một script `tao-du-an.py` tạo đủ thư mục khi có dự án mới.

### A4. Máy kiểm bộ nhớ
```
Viết scripts/kiem-tra-bo-nho.py: kiểm bảng MEMORY.md khớp file thật; kiểm không lẫn
thông tin giữa các dự án; không có mật khẩu trong file; chỉ in kết luận ngắn.
```
**Kiểm đầu ra:** mở phiên mới, nói "xin chào, mình muốn test dự án mới": AI phải hỏi tên dự án trước tiên.
**Lỗi hay gặp:** CLAUDE.md quá dài (AI bỏ sót); ghi con số ngưỡng vào skill thay vì dữ liệu dự án.

---

## PHẦN 3. BƯỚC B: Skill `srs-from-website` (khám phá và viết SRS)

**Mục đích:** biến hệ thống thật (hoặc tài liệu yêu cầu văn bản) thành SRS: mỗi tình huống một dòng, có **mã cố định** (`CART-S01-AC02`) và **bằng chứng** (ảnh/trích dẫn).

**Vì sao cần mã cố định:** requirement đổi thì so mã cũ/mới để biết đúng test case nào bị ảnh hưởng.

### Prompt
```
Tạo skill srs-from-website. Việc duy nhất: viết SRS. Hai chế độ:
(a) Khám phá website thật rồi viết SRS từ những gì quan sát được.
(b) Chuyển tài liệu yêu cầu dạng văn bản thành SRS (không mở trình duyệt, chép đúng câu chữ).
Khuôn SRS: Story + tiêu chí chấp nhận (AC). Mã: <TIỀN_TỐ>-S01-AC01. Mỗi AC có nhãn nguồn:
"quan sát" / "theo tài liệu" / "suy luận", kèm bằng chứng (ảnh hoặc trích nguyên văn).
Quy tắc: chỉ ghi điều quan sát được; thao tác bị chặn thì ghi "Chưa khám phá", không đi đường vòng;
mật khẩu tài khoản test không hiện trong chat; chỉ GET khi đọc API; chờ ≥8 giây sau khi bấm Lưu.
Cổng chất lượng: trước khi viết SRS phải có "Bảng phủ" (mọi chức năng đã khám phá hoặc ghi lý do chưa).
Viết 2 script: kiểm-bảng-phủ (in ĐỦ/CÒN THIẾU) và check-srs (ID trùng/gãy, AC thiếu nhãn
hoặc bằng chứng, link gãy). Khuôn đặt ở srs/_template.md.
Vừa xong chế độ khám phá thì in dàn ý để tôi duyệt.
```
### Cách chạy skill (để dạy người mới)
```
Khám phá tính năng Giỏ hàng trên <địa chỉ staging> rồi viết SRS.
```
AI hỏi địa chỉ/tài khoản → khám phá → lưu nhật ký + ảnh vào `evidence/` → viết SRS → chạy hai script kiểm.
**Kiểm đầu ra:** mở SRS, chọn ngẫu nhiên 3 AC: mỗi AC có mã, nhãn nguồn, bằng chứng mở ra được; `check-srs.py` báo 0 lỗi.
**Lỗi hay gặp:** AC viết từ "hiểu biết chung về giỏ hàng" chứ không từ quan sát (nhãn nguồn sai); thiếu bằng chứng.

### Skill phụ: `feature-exploration-report` (tùy chọn)
Dựng báo cáo HTML cho **người mới** hiểu hệ thống: vai trò, ảnh khoanh nút đánh số, sơ đồ luồng, điểm mơ hồ kèm bằng chứng. Prompt rút gọn:
```
Tạo skill feature-exploration-report: lập báo cáo HTML tự chứa từ nhật ký và ảnh khám phá có sẵn
(không khám phá lại). Nội dung: vai trò, ảnh khoanh nút đánh số, sơ đồ luồng, E2E, điểm mơ hồ.
Script: dựng HTML nhúng ảnh (file ≤512 KiB), vẽ sơ đồ từ JSON sang SVG.
Không dùng cho SRS, bug, test case.
```

---

## PHẦN 4. BƯỚC C: Skill `phan-tich-requirement`

**Mục đích:** đọc requirement **trước khi viết test** để tìm chỗ thiếu, mơ hồ, mâu thuẫn, số liệu sai. Ra hai file: **bảng phân tích** (✅ đã rõ / ❓ cần hỏi, có trích nguyên văn) và **file câu hỏi cho BA**. Xong thì **dừng chờ BA**.

Đây là skill có nhiều bài học nhất; dạy kỹ.

### Cách làm cốt lõi: Tách – Xoay – Lọc
- **Tách:** mỗi ý một mã/một dòng.
- **Xoay:** nhìn mỗi ý qua nhiều góc (dữ liệu, trạng thái, người dùng, thông báo, giới hạn…), chỉ góc liên quan chức năng.
- **Lọc:** quyết ✅ (requirement đã nói rõ hoặc suy ra được) hay ❓ (chưa đủ căn cứ để biết kết quả đúng).

### Prompt
```
Tạo skill phan-tich-requirement. Việc duy nhất: phân tích requirement, tạo (1) bảng phân tích
và (2) file câu hỏi cho BA, rồi DỪNG chờ BA. KHÔNG viết checklist/test case.
Quy tắc (kèm lý do):
1. Chưa có trong requirement thì chưa phải sự thật: chỉ là câu hỏi. (AI hay tự điền chỗ trống.)
2. Requirement ghi rõ thì suy luận tiếp và ghi ✅ "suy ra từ <mã>"; ghi chưa rõ thì hỏi, không lấp bằng
   kinh nghiệm. (Hỏi cái đã rõ thì bị chê "vô tri".)
3. Trích nguyên văn đúng từng ký tự, script kiểm.
4. Tính lại mọi con số/công thức bằng script nhỏ. (Lần thật đã bắt 2 chỗ tài liệu tự lệch.)
5. Chỉ xét chức năng; không tự suy bảo mật/hiệu năng trừ khi requirement nói.
6. Câu hỏi đọc là hiểu: kể tình huống có số → hỏi → nói "mình đang hiểu thế này".
   Một từ cho một khái niệm; không để mã nội bộ làm nội dung chính.
7. Không tự trả lời thay BA; quyết định của người test ghi là "người dùng chốt, chưa có BA xác nhận".
8. Chia câu hỏi 3 nhóm: A hỏi ngay / B hỏi sau / C tự kiểm tra trước.
9. Một nguồn câu chữ: câu hỏi viết một lần ở file câu hỏi; bảng chỉ ghi số câu + tiêu đề.
Chưa có SRS thì tự tạo SRS trước (đừng hỏi người dùng), rồi phân tích trên SRS đó.
Script: kiem-tra.py (số cột, trích nguyên văn, phủ mã, trường câu hỏi, khớp bảng/câu hỏi,
từ dịch máy); ghi-tl.py (ghi câu trả lời BA TL-xx từ một file JSON nhỏ: cập nhật mọi dòng liên quan).
Khuôn ở assets/. Nhãn trường (**Hỏi:**, **Mình đang hiểu:**) cố định vì script đọc theo.
```
### Cách chạy
```
Phân tích requirement file <đường dẫn>.
```
Khi có trả lời BA:
```
Ghi câu trả lời BA cho tính năng Giỏ hàng. A1: <câu BA trả lời nguyên văn>. A2: …
```
**Kiểm đầu ra:** `kiem-tra.py` 0 lỗi; đọc to 3 câu hỏi: người ngoài đọc có hiểu không? Có câu nào hỏi điều requirement đã rõ không?
**Lỗi hay gặp (đã xảy ra thật):** câu hỏi "máy móc như dịch từ tiếng Anh"; hỏi điều đã suy ra được; làm quá việc (dựng cả test case); chép lại cùng một đoạn ở hai nơi làm bảng phình.

### Cách viết câu hỏi BA (dạy riêng, hay bị sai)
Khuôn mỗi câu:
```
**A1. <tiêu đề ngắn>**
**Tình huống:** Khách thêm 3 sản phẩm giá 100.000đ, áp mã giảm 10%. Hệ thống đang hiện 270.000đ.
**Hỏi:** Giảm giá tính trên từng sản phẩm hay trên tổng đơn?
**Mình đang hiểu:** trên tổng đơn (đây là đoán, chưa có trong tài liệu).
**BA trả lời:** …
```

---

## PHẦN 5. BƯỚC D: Skill `tao-checklist-test-case`

**Mục đích:** viết **một file `test-case.md`** từ SRS + câu trả lời BA. Quy trình **in danh sách tình huống trong chat để bạn duyệt trước**, rồi mới viết chi tiết.

### Prompt
```
Tạo skill tao-checklist-test-case. Một đường duy nhất cho "tạo checklist" và "tạo test case".
Quy trình: (1) chọn tình huống theo kỹ thuật thiết kế (phân vùng tương đương, giá trị biên,
bảng quyết định, chuyển trạng thái); (2) IN DANH SÁCH NGẮN trong chat, DỪNG chờ tôi duyệt
(feature >40 dòng thì duyệt theo nhóm requirement); (3) viết chi tiết; (4) một file test-case.md.
Bảng gộp 13 cột: Mã | Tình huống | Ưu tiên | Kỹ thuật | Điều kiện trước | Các bước | Dữ liệu test |
Kết quả mong đợi | Nguồn | Kết quả thực tế | Trạng thái | Người viết | Tự động hóa.
Quy tắc: mỗi dòng có cột Nguồn trỏ về mã requirement (không có thì nhãn Suy luận/Giả định);
kết quả mong đợi chỉ từ requirement hoặc câu trả lời BA, thiếu thì ghi "CẦN XÁC NHẬN";
Trạng thái mặc định "Chưa chạy"; mật khẩu không ghi vào test case.
Script: sinh-bang.py (JSON → bảng md, giữ 3 cột ghi khi chạy), kiem-tra-tc.py (phủ đủ mã
requirement, đủ cột, không thiếu nguồn). Mỗi test case có neo <a id="tc-005">.
Cập nhật khi requirement đổi: dùng truy vết (so băm theo mã) để biết case nào cần xem lại.
```
### Cách chạy
```
Viết test case cho tính năng Giỏ hàng.
```
→ AI in danh sách tình huống → bạn gật hoặc sửa ("bỏ TC này", "thêm biên 99/100 sản phẩm") → AI viết chi tiết.
**Kiểm đầu ra:** `kiem-tra-tc.py` báo phủ đủ; lấy mẫu 5 test case: bước làm theo được, kết quả mong đợi có nguồn.
**Lỗi hay gặp:** bước mơ hồ ("kiểm tra giỏ hàng"); kết quả mong đợi bịa; bỏ sót mã requirement.

---

## PHẦN 6. BƯỚC E: Smoke và Regression

### E1. `tao-smoke-test`
**Mục đích:** trả lời "build này đủ ổn để test sâu chưa?". Case vào smoke khi **hỏng thì việc test khác vô nghĩa**, không phải vì nó nhanh/dễ.
```
Tạo skill tao-smoke-test: một file smoke-test.md chọn từ test case có sẵn (không tạo test case mới).
Nguyên tắc: mục đích trước thời gian (thời gian chỉ là mục tiêu mềm). Quy trình:
liệt kê test case bằng script (không đọc cả file); xác định 3–6 hành trình then chốt TỪ DANH SÁCH
CHỨC NĂNG (không từ test case); chọn luồng đúng cơ bản mỗi hành trình, KHÔNG chọn theo cột Ưu tiên;
loại case có thể khóa tài khoản, có tác dụng phụ không đảo ngược (gửi email, thanh toán, xóa);
hành trình không có test case thì nói rõ + hỏi tôi có cho đề xuất case mới.
Bảng 7 cột: # | Smoke case | Mã case gốc (link) | Phần | Vì sao chọn | Thời gian ước tính | Nên tự động hóa?
Kèm bảng tiêu chí trả build: Case | Đạt khi (ý chính; ý phụ chỉ ghi nhận) | Không đạt thì dừng vì.
Script: liet-ke-tc.py (gắn cờ ⚠️ lệch hệ thống, SAI-N nhập sai N lần, CHO chờ lâu, PHU tác dụng phụ),
truy-vet-smoke.py (kiem, chot).
```
Câu chạy: `Đề xuất bộ smoke test.` · `Chạy smoke trên <staging>, build 1.2.3.`
**Lỗi hay gặp:** chọn theo "dễ chạy"; đưa case khóa tài khoản vào smoke; chép cả kết quả mong đợi dài vào tiêu chí (phải tách ý chính/phụ).

### E2. `de-xuat-regression`
**Mục đích:** bộ regression **ba tầng** (lõi / vùng bị ảnh hưởng / toàn bộ), chọn từ test case có sẵn, có phân tích ảnh hưởng.
```
Tạo skill de-xuat-regression: một file regression-test.md. Ba tầng: Tầng 1 lõi (mỗi dòng một case),
Tầng 2 vùng bị ảnh hưởng (mỗi dòng một vùng, nhiều link), Tầng 3 toàn bộ (một dòng).
Chỉ chọn case có sẵn; thiếu thì ghi mục "Đề xuất viết thêm". Bảng phân tích ảnh hưởng có nhãn nguồn:
Có trong tài liệu / Suy luận / Giả định. Chưa có release note thì phân tích theo VÙNG, không bịa thay đổi.
Hỏi tối đa 3 câu. Hỗ trợ: requirement đổi → cập nhật regression theo; bug lọt production → đề xuất
case chặn bug quay lại. Chạy và ghi kết quả từng tầng.
```
Câu chạy: `Đề xuất regression cho release note này: …` · `Bug lọt production, viết case chặn lại.`

---

## PHẦN 7. BƯỚC F: Skill `chay-test-tu-dong` (Playwright)

**Mục đích:** viết script cho từng test case, chạy, ghi lượt chạy, sinh trang kết quả có ảnh/video, tự tạo bug khi Không đạt.

### Năm nguyên tắc (dạy thuộc)
1. Viết script ca **một lần**, chạy lại 0 token.
2. **Chỉ kết luận Đạt/Không đạt khi script chạy trọn.** Script lỗi/quá hạn/phiên hết hạn → `Không kết luận`, không bao giờ "Không đạt giả".
3. Chỉ tin điều đã quan sát, không tin quy tắc BA khi thiết kế cơ chế an toàn.
4. Không làm hệ thống đang test hỏng (không chạm ngưỡng khóa, không đổi dữ liệu thật khi chưa được phép). Ngoài hai điều có nguy cơ thì tự làm, không hỏi dồn.
5. Trang HTML là **sản phẩm tự sinh**: sửa nguồn rồi sinh lại, không sửa tay.

### Prompt (chia 3 giai đoạn, làm lần lượt)
**Giai đoạn 1: thư viện chạy test**
```
Dựng thư viện chạy test bằng Playwright (Python) dùng chung nhiều dự án, trong scripts/test_automation/:
run_tests.py (chạy theo --project, --case-id, --smoke, --feature), auto_login.py (đăng nhập một lần,
lưu phiên; mật khẩu lấy từ file .env, không ghi vào script/kết quả/chat),
build_report.py (add-run ghi lượt; sinh trang kết quả HTML có kết luận, ảnh xanh khi đạt/đỏ khi lỗi, video).
Mỗi ca khai mark_text để có ảnh tô khung. Luôn lưu ảnh/video cho mọi ca kể cả Đạt.
Thêm selftest chạy trên trang giả để kiểm thư viện (mong đợi: RESULT: ALL OK).
Địa chỉ test do người dùng nêu và phải có nhãn môi trường thử (staging/dev/test).
```
**Giai đoạn 2: skill điều phối**
```
Tạo skill chay-test-tu-dong, SKILL.md dưới 70 dòng: năm nguyên tắc ở trên, quy trình 8 bước
(chốt phạm vi → đăng nhập một lần → viết script ca từ khuôn assets/mau-ca-tu-dong.py → chạy →
ghi kết quả vào test case gốc → add-run → bug khi Không đạt → sinh lại trang và kiểm).
Quy tắc đã chốt dời sang references/quy-tac-da-chot.md (mỗi quy tắc kèm lý do).
Giữ token thấp: đọc đúng ca cần bằng script tra cứu, chỉ đọc phần cuối kết quả chạy.
```
**Giai đoạn 3: tính năng mới**
```
Thêm references/chay-tinh-nang-moi.md: khi test case viết từ requirement mà chưa từng chạy thật:
(1) cổng luồng chính (luồng cơ bản chạy được chưa) → (2) đối chiếu giao diện thật với test case →
(3) phân loại khác biệt (test case sai / requirement khác hệ thống / lỗi thật) → (4) phân ca nào tự động được.
Lượt chạy đầu coi là "lượt hiệu chuẩn": ca Không đạt thì kiểm lại test case trước khi kết luận lỗi.
```
Câu chạy: `Chạy smoke trên <staging>, build 1.2.3.` · `Chạy test tính năng Giỏ hàng.`
**Kiểm đầu ra:** mở trang kết quả: có kết luận một câu, ảnh đạt/lỗi, video; mật khẩu không xuất hiện ở đâu; ca Không đạt có bug kèm.
**Lỗi hay gặp:** coi lỗi script là lỗi hệ thống (tạo bug oan); nhập sai quá ngưỡng khóa tài khoản; để mật khẩu vào script.

---

## PHẦN 8. BƯỚC G: Skill `tao-bug-report`

**Mục đích:** viết bug (file md + HTML có nút Sao chép, ảnh lỗi tô đỏ, video) từ ghi chú lỗi hoặc ca Không đạt. **Không bịa.**
```
Tạo skill tao-bug-report. Đầu vào: ghi chú lỗi của tôi hoặc ca test Không đạt. Đầu ra:
testing/<dự-án>/<tính-năng>/bug/BUG-nnn.md + trang HTML (nút Sao chép từng phần, ảnh lỗi tô đỏ
kèm chú thích "Lỗi ở bước N", video).
Quy tắc: không thêm gì ngoài ghi chú; chỗ tự thêm gắn [Giả định: …] và liệt kê cuối file;
kết quả mong đợi chỉ từ requirement hoặc test case (thiếu thì hỏi BA); mỗi nguyên nhân một bug,
chỉ gộp khi ghi chú nói chung nguyên nhân (chưa chắc thì tách + hỏi Dev); thiếu bước tái hiện
hoặc môi trường thì hỏi tối đa 3 câu; kết quả thực tế cấm câu chung chung ("không hoạt động").
Tiêu đề chỉ mô tả lỗi. Thang mức độ nghiêm trọng/ưu tiên: mỗi team tự chọn, hỏi một lần rồi lưu.
Khi chạy test ra Không đạt: tạo bug luôn; trước đó tra bug trùng (script tim-bug-lien-quan.py):
có bug đang mở cùng chỗ thì nối, không tạo mới; bug Đóng mà quay lại thì đề xuất Mở lại.
Lỗi do chính test case viết sai thì sửa test case, không tạo bug. Tạo trên Jira chỉ khi tôi nhờ.
Script: kiem-tra-bug.py, luu-bang-chung.py (chép ảnh/video vào evidence/).
```
Câu chạy: `Viết bug: <dán ghi chú lỗi>` · `Tạo bug 01 trên Jira.`
**Kiểm đầu ra:** bug đọc xong người khác tái hiện được; có dòng nào là "Giả định" thì bạn đã duyệt.
**Lỗi hay gặp:** kết quả mong đợi tự bịa; gộp hai lỗi khác nguyên nhân vào một bug.

---

## PHẦN 9. BƯỚC H: Skill `lap-ke-hoach-retest`
**Mục đích:** lập kế hoạch re-test cho bug đã sửa; ghi lịch sử; gợi ý Đóng/Mở lại (bạn chốt).
```
Tạo skill lap-ke-hoach-retest. Mỗi bug một file retest/BUG-nnn-ke-hoach.md, bảng 5 cột:
Mã bug | Bước tái hiện | Biến thể (≤3) | Bằng chứng | Đạt→Đóng / Không đạt→Mở lại (kèm build).
Phạm vi ảnh hưởng của bug phải được kiểm ĐỦ từng chỗ; một chỗ chưa đạt thì chưa đóng.
Thiếu số build thì hỏi. Khi tôi nhờ: chạy re-test, ghi mục "Lịch sử re-test" vào file bug.
Trạng thái bug (Mở / Chờ re-test / Mở lại / Đóng) chỉ ghi khi tôi chốt. Bug Đóng thì hỏi rồi xóa kế hoạch.
Nghe "test lại bug 01" thì hỏi một câu: build nào và chạy luôn hay chỉ lập kế hoạch.
Script: kiem-ke-hoach.py, ghi-lich-su-retest.py (mặc định xem trước), tong-hop-retest.py, dat-trang-thai-bug.py.
```
Câu chạy: `Build 1.2.4 đã sửa bug 01, test lại.` **Lỗi hay gặp:** đóng bug khi mới kiểm đúng bước tái hiện mà bỏ sót vùng ảnh hưởng.

---

## PHẦN 10. BƯỚC I: Test plan và Báo cáo tổng kết

### I1. `tao-test-plan`
```
Tạo skill tao-test-plan: kế hoạch kiểm thử 12 mục, HTML không logo, in PDF. Lập ngay sau phân tích requirement.
Test plan là phần CHƯA test: không ghi kết quả test. Số liệu (số test case, smoke, regression)
đọc tự động từ tài liệu dự án bằng script. Chỗ chưa biết (ngưỡng tiêu chí, tên người, ngày) ghi
"……………" rồi hỏi người test BẰNG PHIẾU HTML (họ điền và tải file JSON), không đoán, không dùng
hộp chọn. Một nguồn: test-plan.md sinh ra từ test-plan-nguon.txt (có {{…}}) + số liệu + JSON thông tin.
Script: sinh-test-plan.py (khoi-tao, dat, sinh, kiem, gon, phieu), kiem-tra-test-plan.py (đúng 12 mục,
bắt kết quả test/link gãy/chỗ trống), xuat-pdf.py.
```
Câu chạy: `Lập test plan cho build 1.2.3.` rồi sau bước E: `Cập nhật test plan.`

### I2. `tao-test-summary-report`
```
Tạo skill tao-test-summary-report: báo cáo tổng kết cho một build từ các lượt chạy (smoke, regression,
tính năng), bug, độ phủ requirement. 9 mục, HTML không logo, có form người test + người duyệt build
(Nhận / Không nhận / Nhận có điều kiện), nút In / Lưu PDF, mọi mã có link.
Số liệu do chương trình tính; AI KHÔNG tự điền tên, quyết định, ngày duyệt.
Quyết định gắn số lượt: có lượt mới thì "Đã lỗi thời".
```
Câu chạy: `Tạo test summary report cho build 1.2.3.`

---

## PHẦN 11. Kiểm chất lượng bộ skill (làm sau khi build xong từng skill)

| Việc kiểm | Cách làm | Đạt khi |
|---|---|---|
| Skill tự đứng được | Mở **phiên chat mới**, chỉ nói câu tự nhiên ("viết test case cho tính năng X") | AI gọi đúng skill, không cần bạn giải thích lại |
| Không gọi nhầm | Thử câu gần nghĩa ("test lại bug 01" có nhầm sang viết bug mới không?) | Gọi đúng skill nhờ mục "Không dùng để…" |
| Máy kiểm bắt lỗi | Bản cố tình hỏng (mục 1.3) | Bắt đủ |
| Dùng chung dự án | Tạo **dự án giả thứ hai** chỉ có requirement văn bản, chạy quy trình | Skill không chứa thông tin dự án thứ nhất; ghi lỗi gặp |
| Không lẫn thông tin | `kiem-tra-lan-du-an.py` | 0 lỗi |
| Tiết kiệm token | SKILL.md ngắn; script in kết luận ngắn; không đọc cả file lớn | Không phải đọc lại cả file sinh ra khi script báo 0 lỗi |

Prompt rà soát:
```
Rà soát skill <tên> như người mới chưa biết gì: (1) description có đủ làm gì / khi nào dùng /
không dùng cho gì không? (2) SKILL.md có quá 90 dòng không, phần nào nên dời sang references/?
(3) việc lặp nào còn để AI làm tay mà script làm được? (4) có thông tin riêng dự án nào lọt vào skill?
Liệt kê lỗi theo mức nặng/nhẹ, chưa sửa, chờ tôi duyệt.
```

---

## PHẦN 12. Lộ trình dạy người mới (gợi ý 5 buổi)

| Buổi | Nội dung | Bài tập |
|---|---|---|
| 1 | Phần 0–2: skill là gì, 6 nguyên tắc, dựng khung repo | Tạo `CLAUDE.md` + `memories/` cho một dự án giả |
| 2 | Phần 3–4: SRS + phân tích requirement | Từ một đoạn requirement 1 trang, ra bảng phân tích + 5 câu hỏi BA đọc là hiểu |
| 3 | Phần 5–6: test case, smoke, regression | Duyệt danh sách tình huống; chọn smoke 5 case, giải thích "vì sao chọn" theo mục đích |
| 4 | Phần 7–9: chạy tự động, bug, re-test | Chạy 3 ca trên staging; viết 1 bug không bịa |
| 5 | Phần 10–11: test plan, tổng kết, kiểm chất lượng | Tự tạo bản cố tình hỏng cho một skill và xem script bắt |

### Bí quyết cho người dạy
1. **Cho học viên chê**, đừng chỉ cho họ copy prompt. Chất lượng đến từ vòng "thử → chê → ghi quy tắc".
2. Mỗi quy tắc phải có **lý do và chuyện thật** đã xảy ra; không có lý do thì AI và người sau đều dễ bỏ qua.
3. Luôn **in dàn ý trước, duyệt, mới viết**.
4. Việc nào lặp lại thì hỏi: "script làm được không?"
5. Sau mỗi quy tắc mới: ghi vào skill + `memories/` trong **cùng lượt**, không để chỉ nằm trong chat.

## Phụ lục: bảng lỗi hay gặp khi build skill
| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| AI gọi nhầm skill | `description` thiếu "Không dùng để…" | Bổ sung câu loại trừ + thêm câu kích hoạt đúng |
| AI làm quá việc được giao | Skill không nói rõ điểm dừng | Thêm "xong thì dừng chờ…" và "không làm…" |
| AI bịa số liệu/quy tắc | Không có quy tắc "chưa có trong nguồn thì là câu hỏi" | Thêm quy tắc + script kiểm trích nguyên văn |
| Tốn token, phiên chậm | SKILL.md dài, đọc cả file lớn | Dời chi tiết sang references/, thêm bảng "đọc gì cho việc nào", dùng script tra cứu |
| File đầu ra mỗi lần một kiểu | Thiếu khuôn | Thêm `assets/` mẫu + script sinh bảng |
| Số liệu viết tay hay sai | AI đếm tay | Chuyển sang script sinh tự động |
| Lẫn thông tin giữa dự án | Ghi thông tin dự án vào skill | Dời sang `memories/modules/<dự-án>/`; thêm script quét lẫn |
