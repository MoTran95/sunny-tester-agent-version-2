# Câu hỏi cho BA — Đăng nhập (Ecommerce Lite)

| | |
|---|---|
| Ngày soạn | 2026-11-20 |
| Dùng để | Gửi BA. Mỗi câu có tình huống thật, câu hỏi, cách mình đang hiểu và lý do hỏi |
| Nguồn | [dang-nhap.md](../../../srs/ecommerce-lite/dang-nhap.md) và [bảng phân tích](bang-soat-requirement.md) |
| Cách dùng | Gửi **Phần A** trước (1 câu, thêm 2026-12-17 sau lượt smoke có TC-007 Không đạt). Mã cũ ghi ở cuối mỗi câu để tra chéo |
| Tình trạng | Chưa gửi BA. Chưa có câu trả lời nào cho câu A1 |

## Đọc trước 1 phút
Đăng nhập cho khách hàng (Customer) vào cửa hàng Sunny Store bằng email và mật khẩu, giữ phiên khi tải lại trang và cho đăng xuất. Tài liệu là SRS nháp viết từ việc quan sát hệ thống, chưa có tài liệu nghiệp vụ chính thức.

**Vì sao chỉ có một câu:** người dùng (tester) đã chốt ngày 2026-11-20 rằng dự án chưa làm các phần có điểm chưa rõ (kiểm định định dạng email, Remember me, khung tài khoản mẫu, thông báo khi mở địa chỉ quản trị, thoát đồng thời nhiều tab, giới hạn số lần sai, hạn phiên, thời gian chờ). Các phần còn lại đều đã rõ theo quan sát, trừ câu A1: ngày 2026-12-17 lượt smoke thấy form đăng nhập hiện ra khi tải lại trang lúc đã đăng nhập, khác với test case TC-007. Khi dự án làm các phần đã gác, phân tích lại và thêm câu hỏi vào đây.

---

# Phần A. Hỏi ngay (1 câu)

Các câu này làm đổi kết quả đúng, nên cần trả lời sớm.

## A1. Đã đăng nhập mà tải lại trang thì form đăng nhập có được hiện ra không?

**Người trả lời gợi ý:** BA

Mình đăng nhập bằng tài khoản Customer, vào cửa hàng, rồi tải lại trang (F5). Ngày 2026-12-17 mình thử 4 lần, lần nào cũng vậy: form đăng nhập (“Sign in to your workspace”) hiện ra trước, rồi mới tới “Loading your store…”, sau đó vào lại cửa hàng (“WELCOME, SUNNY”). Phiên vẫn còn, mình không phải đăng nhập lại. Video ở bug [BUG-001](bug/BUG-001.md).

**Hỏi:** Anh/chị cho mình hỏi: khi đã đăng nhập mà tải lại trang, hệ thống có được phép hiện form đăng nhập trong lúc chờ vào lại cửa hàng không?

**Mình đang hiểu:** không được phép; trong lúc chờ chỉ hiện “Loading your store…”. Test case TC-007 viết theo hướng này, nhưng đây là mình đoán từ lần quan sát ngày 2026-11-20, chưa có tài liệu nào chốt.

**Vì sao hỏi:** câu trả lời quyết định TC-007 đúng hay sai. Không được phép thì [BUG-001](bug/BUG-001.md) giữ nguyên để Dev sửa; được phép thì mình sửa TC-007 và đóng bug.

**Anh/chị chọn:**

- [ ] Không được phép hiện form đăng nhập khi đã đăng nhập (giữ bug)
- [ ] Được phép, form chớp lên trong lúc chờ là bình thường (sửa TC-007, đóng bug)
- [ ] Khác: ______

**Câu trả lời của BA:** ______

*Mã cũ: LOGIN-S03-AC01.*

---

# Phần B. Hỏi sau, gom một lần (0 câu)

Không có.

---

# Phần C. Mình tự kiểm tra trên hệ thống trước (0 mục)

Không có.

---

## Lịch sử thay đổi
| Ngày | Thay đổi |
|---|---|
| 2026-11-20 | Tạo mới (không có câu hỏi) |
| 2026-12-17 | Thêm câu A1 (form đăng nhập hiện ra khi tải lại trang lúc đã đăng nhập), sau lượt smoke có TC-007 Không đạt; tester chốt báo bug BUG-001 và hỏi BA |
