# Kết quả chạy smoke test — ecommerce-lite

> File tự sinh từ `testing/ecommerce-lite/run-results/smoke.json` bằng `scripts/build_report.py` — đừng sửa tay, chạy lại là ghi đè. Bản dễ xem: `smoke-ket-qua.html`.

| | |
|---|---|
| Build | **Không có số bản ở chân trang** |
| Lượt | 5 / 5 (lượt mới nhất) |
| Thời điểm | 2026-12-17 21:27:29 |
| Người chạy | Mo Tran |
| Cách chạy | Tự động (Playwright) |
| Kết luận | **Trả build** |
| Ghi chú | Lượt smoke 2026-12-17 trên repo làm việc, sau lượt kiểm trước khi push |

## Kết luận và rủi ro

Trả build theo tiêu chí smoke: 4 case Đạt, 1 case Không đạt là TC-007 vì form đăng nhập hiện ra khi tải lại trang lúc đã đăng nhập (BUG-001, nghi lỗi, chờ BA trả lời câu A1).

Số liệu lượt này: 5 trên 5 case đã có kết quả (100%): 4 Đạt, 1 Không đạt.

**Đã kiểm và đạt**

- TC-001: mở trang khi chưa đăng nhập thì hiện form đăng nhập có ô email, ô mật khẩu và nút Sign in.
- TC-004: email đúng, mật khẩu sai thì hiện “Email or password is incorrect.” và vẫn ở form.
- TC-002: đăng nhập đúng bằng tài khoản SHOPPER thì vào cửa hàng, có “WELCOME, SUNNY”.
- TC-008: bấm Sign out thì hiện “You have been signed out.” và quay về form đăng nhập.

**Chưa có kết quả và vì sao**

| Case | Trạng thái | Lý do |
|---|---|---|
| Các hành trình ngoài đăng nhập: duyệt cửa hàng, giỏ và đặt hàng, xem đơn, hồ sơ, cổng quản trị | Chưa có test case | Chỉ tính năng Đăng nhập có test case; các hành trình này chưa có test case nên smoke không kiểm được. |

**Rủi ro để người kiểm thử đánh giá**

- **Form đăng nhập hiện ra khi tải lại trang.** Người dùng đã đăng nhập, mỗi lần tải lại trang đều thấy form đăng nhập hiện ra trước khi vào lại cửa hàng (4/4 lần thử ngày 2026-12-17). Phiên vẫn còn, không phải đăng nhập lại. Chưa biết đây có phải lỗi: chờ BA trả lời câu A1.
- **Test case chưa khớp SRS chụp lại 17/12.** SRS Đăng nhập được chụp lại bằng máy ngày 2026-12-17; 18 test case (có 4 case smoke) cần xem lại theo SRS mới, chưa làm. Kết quả lượt này vẫn chấm theo test case hiện có.
- **Phạm vi smoke hẹp.** Smoke chỉ cho biết người dùng đăng nhập, giữ phiên và đăng xuất được; nếu mua hàng hoặc xem đơn hỏng thì lượt này không phát hiện, chưa kiểm.

**Đề xuất (người kiểm thử hoặc PO quyết định)**

Gửi câu A1 cho BA. BA nói form không được hiện thì Dev sửa BUG-001 rồi chạy lại smoke; BA nói được hiện thì sửa TC-007, đóng bug và chạy lại smoke.

## Kết quả lượt mới nhất

| ID | Smoke case | Các bước | Kết quả mong đợi | Status | Evidence | Bug | Số lần chạy |
|---|---|---|---|---|---|---|---|
| SM-01 | Hiện form đăng nhập khi mở trang chủ lúc chưa đăng nhập (Đăng nhập · TC-001) | 1. Mở https://staging-ecommerce-lite.vercel.app/ trong cửa sổ ẩn danh.<br>2. Nhìn màn hình hiện ra. | Bước 2: hiện WELCOME BACK, Sign in to your workspace, hai tab Sign in và Create account, ô Email address, ô Password có nút Show, liên kết Forgot password?, ô Remember me on this device, nút Sign in; khung Customer training login có nút Use customer; vẫn ở form đăng nhập, không vào thẳng cửa hàng. | Đạt | [dang-nhap-tc-001-form-dang-nhap-20261217-212645.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-001-form-dang-nhap-20261217-212645.png)<br>[dang-nhap-tc-001-kiem-20261217-212646.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-001-kiem-20261217-212646.png) | — | 5 |
| SM-02 | Hiện `Email or password is incorrect.` khi email đúng nhưng mật khẩu sai (Đăng nhập · TC-004) | 1. Mở https://staging-ecommerce-lite.vercel.app/ và mở F12, tab Network.<br>2. Ở ô email nhập shopper@sunny.test.<br>3. Ở ô mật khẩu nhập Sai@Matkhau1.<br>4. Nhấn Enter.<br>5. Nhìn màn hình và tab Network. | Bước 5: Network có POST /api/auth/login trả 401; hiện Email or password is incorrect. (cùng chữ như khi email không tồn tại); vẫn ở form; ô mật khẩu giữ nguyên nội dung. | Đạt | [dang-nhap-tc-004-sai-mat-khau-20261217-212653.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-004-sai-mat-khau-20261217-212653.png)<br>[dang-nhap-tc-004-kiem-20261217-212653.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-004-kiem-20261217-212653.png) | — | 5 |
| SM-03 | Đăng nhập thành công và vào cửa hàng khi nhập đúng email và mật khẩu (Đăng nhập · TC-002) | 1. Mở https://staging-ecommerce-lite.vercel.app/ và mở F12, tab Network.<br>2. Bấm nút Use customer (trang tự điền email và mật khẩu).<br>3. Bấm nút Sign in.<br>4. Chờ vài giây, nhìn màn hình và tab Network. | Bước 3: nút đổi thành Signing in….<br>Bước 4: vào cửa hàng có Shop, My orders, Profile, Bag, lời chào WELCOME, SUNNY; Network có POST /api/auth/login trả 200. | Đạt | [dang-nhap-tc-002-cua-hang-sau-dang-nhap-20261217-212657.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-002-cua-hang-sau-dang-nhap-20261217-212657.png)<br>[dang-nhap-tc-002-kiem-20261217-212658.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-002-kiem-20261217-212658.png) | — | 5 |
| SM-04 | Vẫn đăng nhập và vào lại cửa hàng khi tải lại trang sau khi đã đăng nhập (Đăng nhập · TC-007) | 1. Mở https://staging-ecommerce-lite.vercel.app/, bấm Use customer, bấm Sign in, chờ vào cửa hàng.<br>2. Tải lại trang (F5).<br>3. Nhìn màn hình. | Bước 3: không hiện form đăng nhập; hiện Loading your store… rồi vào lại cửa hàng. | Không đạt | [dang-nhap-tc-007-cua-hang-sau-tai-lai-20261217-212713.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-007-cua-hang-sau-tai-lai-20261217-212713.png)<br>🎬 [dang-nhap-tc-007-shopper-20261217-212714.webm](../../evidence/ecommerce-lite/chay-test/video/dang-nhap-tc-007-shopper-20261217-212714.webm) (video quay lại ca) | [BUG-001](dang-nhap/bug/BUG-001.md) | 5 |
| SM-05 | Về form đăng nhập và báo đã đăng xuất khi bấm Sign out (Đăng nhập · TC-008) | 1. Mở https://staging-ecommerce-lite.vercel.app/ và mở F12, tab Network.<br>2. Bấm Use customer, bấm Sign in, chờ vào cửa hàng.<br>3. Bấm Sign out trên thanh cửa hàng.<br>4. Nhìn màn hình và tab Network. | Bước 3: hiện thông báo You have been signed out..<br>Bước 4: quay về form đăng nhập (Sign in to your workspace); ô Email address vẫn giữ email vừa dùng để đăng nhập; ô Password trống; Network có POST /api/auth/logout trả 200. | Đạt | [dang-nhap-tc-008-sau-dang-xuat-20261217-212728.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-008-sau-dang-xuat-20261217-212728.png)<br>[dang-nhap-tc-008-kiem-20261217-212729.png](../../evidence/ecommerce-lite/chay-test/dang-nhap-tc-008-kiem-20261217-212729.png) | — | 5 |

## Lịch sử các lượt

| Lượt | Build | Thời điểm | Người chạy | Kết quả | Kết luận |
|---|---|---|---|---|---|
| 5 | Không có số bản ở chân trang | 2026-12-17 21:27:29 | Mo Tran | 4 Đạt, 1 Không đạt | Trả build |
| 4 | Không có số bản ở chân trang | 2026-11-20 11:57:37 | Mo Tran | 5 Đạt | Nhận build |
| 3 | Không có số bản ở chân trang | 2026-11-20 11:54:05 | Mo Tran | 4 Đạt, 1 Đạt kèm ý phụ sai | Nhận build |
| 2 | Không có số bản ở chân trang | 2026-11-20 11:49:41 | Mo Tran | 4 Đạt, 1 Đạt kèm ý phụ sai | Nhận build |
| 1 | Không có số bản ở chân trang | 2026-11-20 12:00:00 | Mo Tran | 5 Đạt | Nhận build |

## Từng case qua các lượt (tối đa 8 lượt gần nhất)

| ID | Lượt 1 (Không có số bản ở chân trang) | Lượt 2 (Không có số bản ở chân trang) | Lượt 3 (Không có số bản ở chân trang) | Lượt 4 (Không có số bản ở chân trang) | Lượt 5 (Không có số bản ở chân trang) |
|---|---|---|---|---|---|
| SM-01 | Đạt | Đạt | Đạt | Đạt | Đạt |
| SM-02 | Đạt | Đạt kèm ý phụ sai | Đạt kèm ý phụ sai | Đạt | Đạt |
| SM-03 | Đạt | Đạt | Đạt | Đạt | Đạt |
| SM-04 | Đạt | Đạt | Đạt | Đạt | Không đạt |
| SM-05 | Đạt | Đạt | Đạt | Đạt | Đạt |

Các bước và Kết quả mong đợi lấy từ test case gốc. Bị chặn: chưa test được vì bug khác (xem cột Bug). Số lần chạy: số lượt có kết luận Đạt, Đạt kèm lỗi đã biết, Đạt kèm ý phụ sai hoặc Không đạt; lượt Không kết luận và Chưa chạy không tính.
