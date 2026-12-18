# Danh mục hàm `ctx` (cho AI viết script ca)
Sinh tự động bởi `python -X utf8 scripts/danh-muc-ham.py` từ docstring của `scripts/test_automation/`; **không sửa tay**.
Đọc file này thay vì đọc code thư viện.

## Quy tắc đúng-sai (kiểm thử phải đúng tuyệt đối: đúng ra Đạt, sai ra Không đạt, không chắc ra Không kết luận)
- **Thao tác** không làm được (không thấy phần tử, mô tả khớp NHIỀU phần tử) → Không kết luận. Khớp nhiều: ghi `exact=True` hoặc tìm trong vùng (`account=ctx.row(...)`, `ctx.card(...)`, `ctx.region(...)`, `ctx.dialog()`).
- **Quan sát** là sự thật: kiểm sai → Không đạt. Không chắc điều mình thấy (lỗi không gắn được với ô, danh sách rỗng, chưa đọc hết trang) → hàm tự ra Không kết luận.
- Chỉ kiểm điều CÓ hiện (phân biệt hoa thường). Không kiểm "KHÔNG hiện" (`absent=True`, `not ctx.has_text`, so với `[]`): lệnh đối chiếu chặn, run_tests không chạy. Đổi sang điều có hiện thay thế (ví dụ "không vào cửa hàng" → vẫn hiện form và nút Sign in); không có thì `ctx.check_manual(...)` (Kiểm tay: ca ra Không kết luận, không bao giờ Đạt; điều sai máy đã thấy được thì ghi `seen_wrong=` để ra Không đạt). Không dùng `ctx.page`, không gọi `.click/.fill/.evaluate…` trên Locator: dùng hàm `ctx.*`. `check_equal`/`check_json` so đúng cả kiểu ('5' khác 5); trường JSON không có là sai.
- Kiểm phần tử có mặt (ô, nút) bằng `check_visible`, không bằng chữ rời rạc trên trang (chữ "Password" có thể khớp nhầm "Forgot password?").
- Không chờ số giây cố định: `has_text`, `wait_text_gone`, `wait_url`, `wait_settled`. Chưa biết tên ô/nút: `print(ctx.page_outline())` một lần khi viết script.
- Hàm API trả `ApiResult`: `.status`, `.ok`, `.json`, `.get("a.b")`, `.text`, `.headers`, `.ms`; `None` khi trang không gửi yêu cầu.
- Ghi/sửa/xóa qua API cần `allow_write=True`, tải tệp cần `allow_download=True`: chỉ khi người dùng cho phép rõ.
- Thiếu hàm cho việc lặp ở từ 2–3 ca: thêm vào `web.py`/`api.py` (docstring có dòng `Ví dụ:`), thêm ca đúng và ca sai vào selftest, chạy lại script này.

## Gặp gì thì dùng hàm nào
| Tình huống trên trang | Hàm |
|---|---|
| Form, kiểm lỗi từng ô | `fill`, `fill_form`, `fill_date`, `select`, `set_checked`, `upload`, `check_field_error`, `field_attr`, `field_native_error` |
| Ô gợi ý khi gõ, menu thả xuống | `choose_suggestion`, `open_menu`, `select` |
| Bảng: đọc, sắp xếp, phân trang, thao tác trên một dòng | `read_table`, `table_column`, `sort_by` + `check_sorted`, `next_page`, `read_all_pages`, `row` |
| Tìm kiếm, lọc | `search`, rồi `check_all` trên `table_column` (rỗng → Không kết luận) |
| Danh sách thẻ, cuộn tải thêm | `card`, `load_more_by_scroll` |
| Hộp thoại trong trang / của trình duyệt | `dialog`, `close_dialog` / `handle_dialogs` |
| Thông báo, toast chớp nhanh | `read_messages` / `watch_messages`; `check_text(..., brief=True)`; chữ chỉ hiện chốc lát ("Đang tải…", kể cả lúc tải lại trang): `watch_texts` + `check_seen` |
| Nút đổi chữ hay bị vô hiệu trong lúc xử lý, bấm nhiều lần nhanh | `watch_button` + `check_seen`, `click(..., count=3)` |
| Tải lại trang, nút Back, đọc địa chỉ | `reload`, `go_back`, `current_url` |
| Tab mới, iframe, tải tệp, rê chuột, khổ điện thoại | `expect_popup`, `new_tab`, `frame`, `expect_download`, `hover`, `set_viewport` |
| Kéo thả (thẻ sang cột khác, sắp lại thứ tự, vùng thả) | `drag`, rồi kiểm điều CÓ hiện ở chỗ mới |
| Ô/nút không có tên đọc được (chỉ có biểu tượng) | gọi bằng mã test dev gắn: `click("save-btn")`, `fill("note-box", …)`; mã có trên trang: `explore_page.py`, mục Mã test |
| Ca tạo dữ liệu mới (đăng ký, tạo đơn), đã được cho phép | `unique_value`, `unique_email` (không gõ cứng tên, email) |
| Trang gọi API nào, mã gì | `watch_api`, `expect_api`, `check_status` |
| Gọi API trực tiếp: đã đăng nhập / chưa đăng nhập / token | `api_get` …, `anonymous=True`, `set_api_headers` |
| Kiểm nội dung, hợp đồng (kiểu dữ liệu), header, phân trang API | `check_json`, `check_types`, `check_header`, `api_get_all` |

## Trang theo tài khoản (`context.py`)
- `ctx.sign_in(account, page_key='')`: Điền form đăng nhập bằng tài khoản test trong `.env` rồi bấm ĐÚNG MỘT LẦN, trên trang chưa đăng nhập `page_key` (mặc định trang ẩn danh của ca). Trang phải đang hiện form. Không thành công → không kết luận ca (điều kiện trước sai). Script ca không thấy mật khẩu. Đăng nhập đúng đưa bộ đếm sai về 0; đăng nhập sai chỉ xảy ra khi `.env` sai.
- `ctx.submit_login(username, password='', *, expect_success, password_of=None, variant='as_is', via='button', page_key='')`: Gửi form đăng nhập ĐÚNG MỘT LẦN trên trang `page_key` (đang hiện form) và trả mã máy chủ trả về (None nếu không có yêu cầu nào). - `username`: chữ gõ vào ô tên đăng nhập, đúng nguyên văn (có thể để trống, có khoảng trắng, chữ thường…). - Mật khẩu: `password` là chữ giả gõ nguyên văn; hoặc `password_of="NV01"` lấy mật khẩu đúng trong `.env` (script không thấy) kèm `variant`: "as_is" | "swap_letter_case" (đổi hoa/thường một chữ cái) | "trailing_space" (thêm một dấu cách cuối). - `via`: "button" | "enter_in_id" | "enter_in_password". - `expect_success=False`: lần cố ý nhập sai. Thư viện từ chối (không kết luận ca) khi vượt trần liên tiếp của bộ đếm, đang bị chặn, hoặc vượt `wrong_attempts` khai trong CASE_INFO. - Làm như tester: đợi trang sẵn sàng, gõ, bấm một lần; không gõ lại, không chặn hay sửa yêu cầu của trang. Điều thấy được (trang xóa/đổi chữ đã gõ, thông báo trang hiện, trang gửi nhiều lần) ghi vào lưu ý của ca. Trang đã gửi mà chưa thấy trả lời: Không kết luận, không đoán mã trả về. Mật khẩu không bao giờ được in ra.

## Dữ liệu ca tạo ra (`context.py`)
- `ctx.unique_value(prefix='auto')`: Giá trị mới mỗi lần chạy, nhìn vào biết ca nào tạo: `<prefix>_<mã ca>_<ngày giờ>_<4 ký tự ngẫu nhiên>`. Dùng cho tên, mã của dữ liệu ca tạo ra (đăng ký, tạo đơn), chỉ khi người dùng đã cho phép tạo dữ liệu thật. Giá trị được ghi vào lưu ý của ca để người test tìm và dọn sau. Ví dụ: `ten = ctx.unique_value("khach")` → `khach_tc005_20261218143005_a1b2`
- `ctx.unique_email(prefix='auto', domain=None)`: Email mới mỗi lần chạy, nhìn vào biết ca nào tạo. Tên miền: `domain`, hoặc `email_domain` trong auto-data.json, mặc định `example.com` (tên miền dành riêng cho ví dụ, không gửi tới ai thật). Ví dụ: `ctx.fill("Email", ctx.unique_email("dangky"))` → `dangky.tc005.20261218143005.a1b2@example.com`

## Thao tác (`context.py`)
- `ctx.goto(path='/', account=None)`: Mở địa chỉ `path` tính từ địa chỉ gốc của dự án. Ví dụ: `ctx.goto("/")`
- `ctx.wait_text(plain, account=None, timeout_ms=20000)`: Chờ chữ hiện trên trang (trang hay ở 'Đang tải…' vài giây). Quá hạn → WaitTimeout (ca ra Không kết luận).
- `ctx.poll_until(fn, seconds=15, account=None)`: Gọi ham() mỗi 0,5 giây tới khi trả giá trị đúng (hoặc hết `giay`); trả giá trị cuối cùng. Dùng cho dữ liệu hiện sau vài giây (số phiên bản ở chân trang, khuyến nghị cập nhật sau khi lưu…). Hết giờ KHÔNG ném lỗi: script tự quyết định đó là Không đạt hay không kết luận.
- `ctx.page_text(account=None)`: Toàn bộ chữ đang hiện trên trang (một chuỗi).
- `ctx.screenshot(title='man-hinh', account=None, hide=None)`: Chụp ảnh bằng chứng của trang. `hide`: bộ chọn hoặc Locator (một hay danh sách) bị che bằng ô màu trong ảnh này. Ví dụ: `ctx.screenshot("sau-dang-nhap", hide="#demo-password")`

## Dữ liệu test và điều kiện trước (`context.py`)
- `ctx.test_data(key)`: Giá trị từ `testing/<dự-án>/auto-data.json` (ví dụ id hồ sơ nháp). Thiếu/rỗng → không kết luận.
- `ctx.precondition(title, passed)`: Kiểm điều kiện trước. Sai → KHÔNG kết luận ca (không phải Không đạt).

## Kiểm tra (`context.py`)
- `ctx.check_main(title, passed, note='', mark_text=None, account=None, error_note='', expected=None, seen=None)`: Ý chính: sai là Không đạt. `mark_text`: chữ trên trang (hoặc danh sách chữ) sẽ được TÔ ĐỎ trong ảnh bằng chứng khi ý này sai. `error_note`: câu mô tả lỗi ở bước nào, in dưới ảnh đó (ví dụ "Lỗi ở bước 5: thanh điều hướng hiện chữ DEFAULT, đáng ra không có"). `expected`, `seen`: mong đợi gì và thấy gì (các hàm check_* tự ghi; tự viết check_main thì nên ghi, để người đọc kết quả tự đối chiếu được). Ý sai thì chụp ảnh trang ngay lúc đó.
- `ctx.check_minor(title, passed, note='', mark_text=None, account=None, error_note='', expected=None, seen=None)`: Ý phụ: sai chỉ ghi nhận, kết luận 'Đạt kèm ý phụ sai'. Tham số như check_main.

## Tìm phần tử (`web.py`)
- `ctx.field(label, *, exact=False, seconds=10, account=None)`: Tìm ô nhập (ô chữ, ô chọn, ô số, ô tìm kiếm) theo nhãn, chữ gợi ý (placeholder) hoặc tên đọc được; trả Locator. Khớp nhiều ô → Không kết luận. Script test không gọi thẳng hàm của Locator: dùng `ctx.fill("Email", …)`, `ctx.field_type(…)`… (lệnh đối chiếu chặn).
- `ctx.button(name, *, exact=False, seconds=10, account=None)`: Tìm nút (hoặc liên kết, tab, mục menu, ô chọn) đang hiện theo tên; nút trùng tên đang ẩn bị bỏ qua; nhiều nút cùng tên → Không kết luận. Trả Locator. Script test không gọi thẳng hàm của Locator: dùng `ctx.click("Sign out")`, `ctx.button_text(…)` (lệnh đối chiếu chặn).
- `ctx.element(text, *, exact=False, seconds=10, account=None)`: Tìm một phần tử đang hiện có chữ `text` (khi không phải ô nhập hay nút). Trả Locator. Script test không gọi thẳng hàm của Locator: dùng `ctx.check_text`, `ctx.wait_text` (lệnh đối chiếu chặn).
- `ctx.row(text, *, seconds=10, account=None)`: Dòng bảng (đúng một dòng) có chữ `text`; đưa vào `account=` để thao tác trong dòng đó. Ví dụ: `ctx.click("Xóa", account=ctx.row("SUN-1049"))`
- `ctx.card(text, *, seconds=10, account=None)`: Thẻ/mục trong danh sách (listitem, article, .card) có chữ `text`; đưa vào `account=` để thao tác trong thẻ đó. Ví dụ: `ctx.click("Thêm vào giỏ", account=ctx.card("Yoga Mat"))`
- `ctx.region(name, *, seconds=10, account=None)`: Vùng có tên (region, form, navigation, group, complementary…) để tìm bên trong. Ví dụ: `ctx.click("Tiếp", account=ctx.region("Phân trang"))`
- `ctx.frame(selector)`: Một iframe (bộ chọn, ví dụ 'iframe[title="Khung thanh toán"]'); đưa vào `account=` để thao tác trong iframe. Ví dụ: `ctx.fill("Số thẻ", "4242…", account=ctx.frame('iframe[title="Khung thanh toán"]'))`
- `ctx.page_outline(account=None)`: Cây trợ năng (vai trò, tên, chữ) dạng văn bản ngắn: AI đọc để biết tên ô/nút đúng trước khi viết script. Có cả chữ đang hiện trên trang (có thể có mật khẩu mẫu): chỉ đọc, không ghi ra file, bug hay chat. Ví dụ: `print(ctx.page_outline())`

## Thao tác (`web.py`)
- `ctx.click(name, *, exact=False, count=1, seconds=10, account=None)`: Bấm nút/liên kết/tab/mục menu theo tên; không có thì bấm phần tử có chữ đó. `count`: số lần bấm liên tiếp rất nhanh như người nhấp đúp/nhấp ba (chỉ đợi trang trước lần bấm đầu). Ví dụ: `ctx.click("Thêm vào giỏ")`, `ctx.click("Sign in", count=3)`
- `ctx.drag(source, target, *, seconds=10, account=None)`: Giữ chuột kéo phần tử `source` thả vào `target`, như người dùng (thẻ sang cột khác, mục lên đầu danh sách, vào vùng thả). Tìm cả hai theo tên nút, chữ hiện trên trang, hoặc mã test dev gắn (data-testid). Kéo xong kiểm điều CÓ hiện (chữ ở cột mới, thứ tự mới), không kiểm chỗ cũ đã trống. Ví dụ: `ctx.drag("Việc A", "Cột Xong")` rồi `ctx.check_text("Việc A: Xong", "Bước 3")`
- `ctx.hover(name, *, seconds=10, account=None)`: Đưa chuột lên nút/phần tử có tên `name` (hiện chú thích, menu khi rê chuột). Ví dụ: `ctx.hover("Gợi ý")` rồi `ctx.check_text("Giá đã gồm thuế", "Bước 3")`
- `ctx.fill(label, value, *, exact=False, seconds=10, account=None)`: Xóa ô rồi gõ từng phím `value` vào ô có nhãn `label`, như người dùng (ô ngày/giờ/màu thì điền thẳng). Ví dụ: `ctx.fill("Email", "khach@vi-du.test")`
- `ctx.type_text(label, text, *, delay_ms=30, seconds=10, account=None)`: Gõ từng phím vào ô (khi trang chỉ nhận chữ gõ thật: ô gợi ý, ô có định dạng). Ví dụ: `ctx.type_text("Tìm kiếm", "áo")`
- `ctx.press(label, key, *, seconds=10, account=None)`: Nhấn phím trong ô có nhãn `label` (Enter, Tab, Escape…). Ví dụ: `ctx.press("Mật khẩu", "Enter")`
- `ctx.fill_date(label, value, *, seconds=10, account=None)`: Điền ngày: ô ngày của trình duyệt (type=date) cần dạng 'YYYY-MM-DD'; ô chữ tự làm thì điền đúng chữ như người dùng gõ. Ví dụ: `ctx.fill_date("Ngày giao", "2026-12-20")`
- `ctx.select(label, option, *, seconds=10, account=None)`: Chọn `option` (đúng chữ hiện trên lựa chọn) trong ô chọn: ô <select> thật hoặc danh sách thả xuống tự làm. Ví dụ: `ctx.select("Thành phố", "Đà Nẵng")`
- `ctx.choose_suggestion(label, typed, option, *, seconds=10, account=None)`: Ô gợi ý khi gõ (autocomplete): gõ `typed` rồi bấm gợi ý có đúng chữ `option`. Ví dụ: `ctx.choose_suggestion("Thành phố", "Hu", "Huế")`
- `ctx.open_menu(name, item, *, seconds=10, account=None)`: Mở menu `name` rồi bấm mục `item` (đúng chữ). Ví dụ: `ctx.open_menu("Tài khoản", "Hồ sơ")`
- `ctx.set_checked(label, checked=True, *, seconds=10, account=None)`: Đánh dấu hoặc bỏ dấu ô chọn/nút gạt/nút tròn có nhãn `label`. Ví dụ: `ctx.set_checked("Ghi nhớ đăng nhập", False)`
- `ctx.upload(label, files, *, seconds=10, account=None)`: Chọn tệp cho ô tải tệp có nhãn `label` (một đường dẫn hoặc danh sách). Chỉ dùng tệp mẫu của dự án. Ví dụ: `ctx.upload("Ảnh đại diện", "testing/<dự-án>/du-lieu/anh-mau.png")`
- `ctx.fill_form(values, *, seconds=10, account=None)`: Điền nhiều ô một lần theo {nhãn: giá trị}: chữ/số → gõ từng phím như người dùng; True/False → đánh dấu ô chọn; ô <select> → chọn. Ví dụ: `ctx.fill_form({"Họ tên": "Khách Thử", "Thành phố": "Huế", "Đồng ý điều khoản": True})`
- `ctx.search(text, label=None, *, seconds=10, account=None)`: Tìm kiếm: điền `text` vào ô tìm kiếm (ô có vai trò searchbox, hoặc ô nhãn `label`), nhấn Enter, chờ trang yên. Ví dụ: `ctx.search("áo")` hoặc `ctx.search("SUN-1049", "Mã đơn")`
- `ctx.sort_by(column, *, seconds=10, account=None)`: Bấm tiêu đề cột `column` của bảng để sắp xếp, rồi chờ trang yên. Ví dụ: `ctx.sort_by("Giá")` rồi `ctx.check_sorted("Bước 3: giá tăng dần", ctx.table_column(0, "Giá"), key=…)`
- `ctx.next_page(*, names=None, seconds=5, account=None)`: Sang trang sau của danh sách/bảng (nút Next/Tiếp/›/»); trả False khi không còn trang sau (nút ẩn hoặc bị vô hiệu). Ví dụ: `while ctx.next_page(account=ctx.region("Phân trang")): …`
- `ctx.handle_dialogs(accept=True, prompt_text=None, account=None)`: Tự trả lời hộp thoại của trình duyệt (alert, confirm, prompt) từ giờ trở đi; trả danh sách chữ trong các hộp thoại đã hiện. Ví dụ: `ds = ctx.handle_dialogs(accept=False)` rồi bấm Xóa, kiểm `ds == ["Bạn chắc chắn muốn xóa?"]`
- `ctx.dialog(title=None, *, seconds=10, account=None)`: Hộp thoại trong trang (modal, role dialog/alertdialog) đang hiện, theo tiêu đề nếu có; đưa vào `account=` để thao tác bên trong. Ví dụ: `ctx.click("Đồng ý", account=ctx.dialog("Xác nhận đơn"))`
- `ctx.close_dialog(*, seconds=5, account=None)`: Đóng hộp thoại trong trang bằng phím Escape; trả True khi không còn hộp thoại nào đang hiện. Ví dụ: `ctx.check_main("Bước 4: Esc đóng hộp thoại", ctx.close_dialog())`
- `ctx.blur(target, account=None)`: Làm mờ vùng có thông tin nhạy cảm (mật khẩu mẫu, số thẻ…) cho mọi ảnh chụp sau đó; `target` là bộ chọn hoặc Locator. Trả số vùng đã làm mờ. Ví dụ: `ctx.blur(ctx.element("Tài khoản mẫu").locator(".."))`
- `ctx.set_viewport(size='desktop', account=None)`: Đổi khổ màn hình: 'mobile' (375×812), 'tablet' (768×1024), 'desktop' (1366×800) hoặc (rộng, cao). Ví dụ: `ctx.set_viewport("mobile")`
- `ctx.load_more_by_scroll(max_times=10, account=None)`: Cuộn xuống cuối trang nhiều lần để trang tải thêm (cuộn vô tận); dừng khi trang không dài thêm. Trả số lần đã tải thêm được. Ví dụ: `ctx.load_more_by_scroll()` rồi đếm số thẻ
- `ctx.expect_download(action, *, allow_download=False, seconds=30, account=None)`: Làm `action()` và nhận tệp trang tải về; lưu vào evidence/<dự-án>/chay-test/tai-ve/. Cần `allow_download=True` (chỉ khi người dùng cho phép tải tệp). Trả {"name": tên tệp, "path": đường dẫn, "size": số byte}. Ví dụ: `f = ctx.expect_download(lambda: ctx.click("Xuất Excel"), allow_download=True)`
- `ctx.expect_popup(action, *, seconds=10, account=None)`: Làm `action()` (bấm liên kết mở tab/cửa sổ mới) và trả tab mới đó (đưa vào `account=` của các hàm khác). Ví dụ: `tab = ctx.expect_popup(lambda: ctx.click("Xem hóa đơn"))`

## Mở trang và chờ (`web.py`)
- `ctx.open_route(route, account=None)`: Mở một trang trong ứng dụng: '#profile' (đổi phần sau dấu #, ứng dụng một trang) hoặc '/orders' (mở địa chỉ), rồi chờ trang yên. Ví dụ: `ctx.open_route("#my-orders")`
- `ctx.new_tab(path='/', account=None)`: Mở tab mới cùng phiên đăng nhập với trang của `account`; trả tab đó (đưa vào tham số `account` của các hàm khác). Ví dụ: `tab2 = ctx.new_tab("/")` rồi `ctx.click("Sign out", account=tab2)`
- `ctx.reload(account=None)`: Tải lại trang (như nhấn F5), rồi đợi trang xử lý xong. Ví dụ: `ctx.reload()`
- `ctx.go_back(account=None)`: Bấm nút Back của trình duyệt, rồi đợi trang xử lý xong. Ví dụ: `ctx.go_back()`
- `ctx.current_url(account=None)`: Địa chỉ trang lúc này, sau khi trang xử lý xong việc đang làm. Ví dụ: `ctx.current_url().endswith("#profile")`
- `ctx.wait_settled(seconds=30, account=None)`: Đợi trang xử lý xong mọi việc do thao tác vừa rồi gây ra (yêu cầu mạng, hẹn giờ đặt lúc thao tác), dựa vào sự kiện, không dựa vào số giây. Mọi hàm thao tác và hàm đọc/kiểm đã tự đợi; chỉ cần gọi khi script đọc trang bằng cách khác. Quá `seconds` mà trang vẫn đang làm dở → Không kết luận (không đi tiếp đoán là đã xong). Ví dụ: `ctx.click("Lọc")` rồi `ctx.wait_settled()`
- `ctx.has_text(text, seconds=10, *, match='contains', account=None)`: Chờ tới khi chữ `text` hiện (tối đa `seconds`); trả True/False, không báo lỗi. `match`: 'contains' (có chứa, phân biệt hoa thường, mặc định), 'exact' (đúng nguyên chữ của phần tử), 'loose' (không phân biệt hoa thường). Ví dụ: `ok = ctx.has_text("Email or password is incorrect.")`
- `ctx.wait_text_gone(text, seconds=10, *, match='loose', account=None)`: Chờ tới khi không còn chữ `text` đang hiện (mặc định không phân biệt hoa thường); trả True/False. Ví dụ: `ctx.wait_text_gone("Đang tải…")`
- `ctx.wait_url(pattern, seconds=10, account=None)`: Chờ địa chỉ trang khớp `pattern` (chữ có trong địa chỉ, hoặc biểu thức chính quy); trả True/False. Ví dụ: `ctx.wait_url("/checkout")`

## Đọc trên trang (`web.py`)
- `ctx.field_value(label, *, seconds=10, account=None)`: Chữ đang có trong ô nhập. Ô mật khẩu: dùng `field_length` để không lấy nội dung. Ví dụ: `ctx.field_value("Email") == "khach@vi-du.test"`
- `ctx.field_length(label, *, seconds=10, account=None)`: Số ký tự trong ô (dùng cho ô mật khẩu: biết còn nội dung mà không đọc nội dung). Ví dụ: `ctx.field_length("Mật khẩu") > 0`
- `ctx.field_type(label, *, seconds=10, account=None)`: Thuộc tính type của ô ('password' khi đang ẩn, 'text' khi bấm Hiện). Ví dụ: `ctx.field_type("Mật khẩu") == "password"`
- `ctx.field_attr(label, name, *, seconds=10, account=None)`: Một thuộc tính của ô (maxlength, required, readonly, disabled, min, max…); None nếu không có. Ví dụ: `ctx.field_attr("Họ tên", "maxlength") == "50"`
- `ctx.field_style(label, prop, *, seconds=10, account=None)`: Giá trị CSS đang áp lên ô sau khi trang xử lý xong (màu viền, màu nền…), dạng trình duyệt trả: 'rgb(220, 38, 38)'. Ví dụ: `ctx.field_style("Email", "border-top-color")`
- `ctx.button_text(name, *, exact=False, seconds=10, account=None)`: Chữ đang hiện trên nút (tìm theo tên đọc được), sau khi trang xử lý xong. Dùng khi chữ trên nút khác tên đọc được, ví dụ nút tên "Show password" hiện chữ "Show". Ví dụ: `ctx.button_text("Hide password") == "Hide"`
- `ctx.viewport_size(account=None)`: Kích thước khung nhìn đang dùng, ví dụ {"width": 375, "height": 812} sau `ctx.set_viewport("mobile")`.
- `ctx.bring_to_front(account=None)`: Đưa tab về phía trước (như bấm vào tab đó), rồi đợi trang xử lý xong. Không ghi `account` là tab chính của ca. Ví dụ: `ctx.bring_to_front()` sau khi làm việc ở `tab2 = ctx.new_tab("/")`
- `ctx.field_error(label, *, seconds=10, account=None)`: Chữ báo lỗi gắn với ô (dòng lỗi dưới ô); '' khi có chỗ báo lỗi nhưng đang trống; None khi không xác định được chỗ báo lỗi của ô. Dùng `check_field_error` để kiểm. Ví dụ: `ctx.field_error("Email")`
- `ctx.field_native_error(label, *, seconds=10, account=None)`: Thông báo kiểm của chính trình duyệt (bong bóng 'Please fill out this field' của ô required/type=email…), chỉ có ý nghĩa sau khi đã bấm gửi form. '' nếu ô hợp lệ. Ví dụ: `ctx.field_native_error("Email") != ""`
- `ctx.is_enabled(name, *, seconds=10, account=None)`: Nút đang bấm được không (False khi bị làm mờ/vô hiệu). Ví dụ: `ctx.is_enabled("Đặt hàng")`
- `ctx.read_table(which=0, *, seconds=10, account=None)`: Đọc bảng đang hiện thành danh sách dòng {tên cột: chữ trong ô}; `which` là số thứ tự bảng (từ 0) hoặc một chữ có trong bảng. Ví dụ: `dong = ctx.read_table("Mã đơn")` rồi `dong[0]["Trạng thái"]`
- `ctx.table_column(which, column, *, seconds=10, account=None)`: Mọi ô của một cột trong bảng (theo thứ tự dòng). Không có cột đó → Không kết luận (kèm tên các cột có thật). Ví dụ: `ctx.table_column("Mã đơn", "Trạng thái")`
- `ctx.read_all_pages(which=0, *, max_pages=20, account=None, pager=None)`: Đọc bảng qua mọi trang (bấm trang sau tới hết); `pager` là vùng chứa nút trang sau nếu trang có nhiều nút cùng tên. Chưa hết mà đã `max_pages` → Không kết luận. Ví dụ: `rows = ctx.read_all_pages("Mã đơn", pager=ctx.region("Phân trang"))`
- `ctx.read_messages(account=None)`: Các thông báo đang hiện lúc này (vùng alert/status, toast, snackbar…), mỗi thông báo một chuỗi. Toast chớp nhanh: dùng `watch_messages`. Ví dụ: `"Đã lưu" in " ".join(ctx.read_messages())`
- `ctx.watch_messages(account=None)`: Bắt đầu ghi MỌI thông báo xuất hiện từ giờ (kể cả toast chỉ hiện nửa giây, kể cả sau khi tải lại trang); trả danh sách tự cập nhật. Ví dụ: `tb = ctx.watch_messages()` … bấm Đăng xuất … `ctx.check_main("Bước 3: có báo đã đăng xuất", "You have been signed out." in tb)`
- `ctx.watch_texts(texts, account=None)`: Bắt đầu ghi mỗi lần một chữ trong `texts` hiện ra trên trang (kể cả chữ chỉ hiện chốc lát như "Đang tải…", kể cả sau khi tải lại trang); trả danh sách tự cập nhật, mỗi lần hiện thêm một phần tử. Kiểm bằng `check_seen`. Ví dụ: `tw = ctx.watch_texts(["Loading your store…"])` … `ctx.reload()` … `ctx.check_seen("Loading your store…", tw, "Bước 3")`
- `ctx.watch_button(name, *, exact=False, seconds=10, account=None)`: Bắt đầu ghi mọi trạng thái của nút `name` từ giờ (chữ trên nút, có bị vô hiệu không), kể cả trạng thái chỉ có chốc lát như "Đang lưu…"; trả danh sách tự cập nhật các {"text", "disabled"}. Kiểm chữ bằng `check_seen("…", [s["text"] for s in nut])`. Ví dụ: `nut = ctx.watch_button("Sign in")` … bấm … `any(s["disabled"] for s in nut)`

## Kiểm (ghi ý kiểm vào kết quả ca) (`web.py`)
- `ctx.check_text(text, step='', *, main=True, absent=False, match=None, seconds=5, title=None, error_note=None, account=None, brief=False)`: Kiểm chữ `text` CÓ hiện (phân biệt hoa thường); tự đặt tên ý, khoanh chữ, câu lỗi. `match`: xem `has_text`. Trả True/False. Không kiểm "KHÔNG hiện" (người dùng chốt 2026-12-17): `absent=True` ra Không kết luận; đổi sang điều CÓ hiện thay thế, không có thì `ctx.check_manual(...)`. Chữ đã hiện sau thao tác rồi tự ẩn trước lúc kiểm: `brief=True` (thông báo chớp nhanh, toast) thì tính là đã hiện; không ghi `brief` thì Không kết luận (không biết chữ đó phải hiện lâu hay chỉ chốc lát). Ví dụ: `ctx.check_text("Email or password is incorrect.", "Bước 5")`, `ctx.check_text("Đã lưu", "Bước 4", brief=True)`
- `ctx.check_manual(title, how, *, seen_wrong=None, seen='')`: Ý KIỂM TAY: điều test case mong đợi mà máy không kiểm chắc được (thường là điều KHÔNG xảy ra, ví dụ "không gửi yêu cầu"). Script không tự kết luận ý này: ca ra Không kết luận kèm danh sách ý kiểm tay (không bao giờ ra Đạt khi còn ý kiểm tay). `how`: tester xem gì để kết luận. `seen_wrong`: điều SAI máy đã THẤY được (ví dụ có yêu cầu gửi đi); True thì ý này thành ý chính Không đạt, vì điều đã thấy thì chắc chắn. `seen`: chữ mô tả điều đã thấy. seen=f"đã gửi {len(ds.statuses)} yêu cầu")` Ví dụ: `ctx.check_manual("Bước 4: không gửi POST /api/auth/login", "xem tab Network trong video", seen_wrong=bool(ds.statuses),
- `ctx.check_seen(text, watched, step='', *, main=True, seconds=5, title=None, error_note=None, account=None)`: Kiểm chữ `text` ĐÃ TỪNG hiện (phân biệt hoa thường) trong danh sách đang ghi (`watch_texts`, `watch_messages`, hoặc chữ của `watch_button`), kể cả chỉ hiện chốc lát. Đợi trang xử lý xong (tối đa `seconds` nữa nếu chưa thấy). Trả True/False. Ví dụ: `ctx.check_seen("You have been signed out.", tb, "Bước 3")`
- `ctx.check_texts(texts, title, *, main=True, match='contains', seconds=5, account=None)`: Kiểm mọi chữ trong `texts` đều hiện (phân biệt hoa thường); ghi chú chữ nào thiếu. Trả True/False. Ví dụ: `ctx.check_texts(["Shop", "My orders", "Bag"], "Bước 4: có đủ mục menu", main=False)`
- `ctx.check_visible(kind, name, title, *, main=True, seconds=5, account=None)`: Kiểm có một ô nhập (`kind`='field'), nút/tab/liên kết/ô chọn ('button') hoặc chữ ('text') tên `name` đang hiện. Trả True/False. Ví dụ: `ctx.check_visible("field", "Mật khẩu", "Bước 2: có ô mật khẩu")`
- `ctx.check_field_error(label, expected, step='', *, main=True, seconds=5, account=None)`: Kiểm dòng lỗi gắn với ô `label` đúng nguyên văn `expected` ('' = không có lỗi). Không gắn được lỗi với ô mà chữ lỗi vẫn hiện chỗ khác → Không kết luận. Ví dụ: `ctx.check_field_error("Email", "Vui lòng nhập email.", "Bước 3")`
- `ctx.check_equal(title, actual, expected, *, main=True, mark_text=None, error_note='', account=None)`: Kiểm `actual == expected` (đúng cả kiểu: '5' khác 5), tự ghi chú 'mong đợi … / thực tế …'. Trả True/False. Ví dụ: `ctx.check_equal("Bước 5: ô email giữ chữ vừa nhập", ctx.field_value("Email"), "a@b.test")`
- `ctx.check_all(title, items, predicate, *, main=True, allow_empty=False, describe=repr)`: Kiểm MỌI phần tử của `items` thỏa `predicate`; ghi chú tới 5 phần tử sai. Danh sách rỗng → Không kết luận (trừ `allow_empty=True`), vì "mọi dòng đều đúng" trên danh sách rỗng là vô nghĩa. Ví dụ: `ctx.check_all("Bước 4: mọi kết quả có chữ áo", ctx.table_column(0, "Tên"), lambda t: "áo" in t.lower())`
- `ctx.check_sorted(title, values, *, key=None, reverse=False, main=True)`: Kiểm `values` đã sắp xếp (tăng dần, hoặc `reverse=True` giảm dần) theo `key` (ví dụ `lambda t: to_number(t, decimal=",")`). Ít hơn 2 giá trị → Không kết luận. Ví dụ: `ctx.check_sorted("Bước 3: tên A→Z", ctx.table_column(0, "Tên"))`

## Hàm phụ (`web.py`)
- `to_number(text, decimal)` (nhập: `from test_automation.web import to_number`): Đổi chữ số trên trang thành số: `decimal` là dấu thập phân của trang ("," kiểu Việt, "." kiểu Anh), bắt buộc ghi để không đoán sai. Ví dụ: `to_number("1.250.000 ₫", decimal=",") == 1250000`

## Gọi API (`api.py`)
- `ctx.set_api_headers(headers)`: Header gửi kèm mọi lần gọi API sau đó trong ca (ví dụ token). Giá trị không bao giờ được in ra. Ví dụ: `ctx.set_api_headers({"Authorization": "Bearer " + token})`
- `ctx.api(method, path, *, json=None, form=None, multipart=None, params=None, headers=None, allow_write=False, anonymous=False, seconds=30, account=None)`: Gọi API; trả ApiResult, không ném lỗi khi mã 4xx/5xx. Mặc định dùng phiên đăng nhập của trang `account` (cookie tự gửi kèm); `anonymous=True`: gọi như người chưa đăng nhập (không cookie, không header chung). Ví dụ: `kq = ctx.api("GET", "/api/orders", params={"page": 1})`
- `ctx.api_get(path, *, params=None, headers=None, anonymous=False, seconds=30, account=None)`: GET một API (chỉ đọc), trả ApiResult. Ví dụ: `me = ctx.api_get("/api/me")` rồi `me.status`, `me.get("user.email")`
- `ctx.api_post(path, json=None, *, allow_write=False, headers=None, anonymous=False, seconds=30, account=None)`: POST JSON tới một API; cần `allow_write=True` (xem quy tắc an toàn đầu file). Ví dụ: `ctx.api_post("/api/search", {"q": "áo"}, allow_write=True)`
- `ctx.api_put(path, json=None, *, allow_write=False, headers=None, seconds=30, account=None)`: PUT JSON (thay cả bản ghi); cần `allow_write=True`. Ví dụ: `ctx.api_put("/api/profile", {"name": "Khách Thử"}, allow_write=True)`
- `ctx.api_patch(path, json=None, *, allow_write=False, headers=None, seconds=30, account=None)`: PATCH JSON (sửa một phần bản ghi); cần `allow_write=True`. Ví dụ: `ctx.api_patch("/api/profile", {"phone": "0900000000"}, allow_write=True)`
- `ctx.api_delete(path, *, allow_write=False, headers=None, seconds=30, account=None)`: DELETE một bản ghi; cần `allow_write=True` (chỉ xóa dữ liệu do chính ca tạo ra). Ví dụ: `ctx.api_delete("/api/cart/items/12", allow_write=True)`
- `ctx.api_get_all(path, *, items='items', page_param='page', first_page=1, params=None, max_pages=20, account=None)`: GET qua mọi trang của API có phân trang (`?page=1,2,…`) tới khi trang trả danh sách rỗng; trả mọi phần tử. Mã khác 200 hoặc quá `max_pages` → Không kết luận. Ví dụ: `ds = ctx.api_get_all("/api/products", items="items")`
- `ctx.local_storage(key, account=None)`: Đọc một giá trị trong localStorage của trang (ví dụ token khi ứng dụng không dùng cookie). Không in giá trị ra. Ví dụ: `ctx.set_api_headers({"Authorization": "Bearer " + ctx.local_storage("token")})`

## Theo dõi yêu cầu của trang (`api.py`)
- `ctx.watch_api(method, path, account=None)`: Bắt đầu ghi mọi yêu cầu trang gửi tới API khớp (`method` None = mọi phương thức; `path` là đuôi đường dẫn hoặc re.compile). Trả ApiWatch tự cập nhật. Ví dụ: `ds = ctx.watch_api("POST", "/api/auth/login")` … rồi `ds.statuses == [401]`
- `ctx.expect_api(method, path, action, seconds=10, account=None)`: Làm `action()` (bấm nút…) và chờ yêu cầu API khớp mà trang gửi ra; trả ApiResult, hoặc None nếu trang không gửi yêu cầu nào. Ví dụ: `kq = ctx.expect_api("POST", "/api/auth/logout", lambda: ctx.click("Sign out"))`

## Kiểm API (`api.py`)
- `ctx.check_status(title, result, expected=200, *, main=True, error_note='')`: Kiểm mã trả về của ApiResult (`expected` là một mã hoặc danh sách mã chấp nhận). Trả True/False. Ví dụ: `ctx.check_status("Bước 4: Customer gọi /api/dashboard bị từ chối", kq, 403)`
- `ctx.check_json(title, result, expected, *, main=True, error_note='')`: Kiểm các trường JSON theo {đường dẫn chấm: mong đợi}; mong đợi là giá trị (so đúng cả kiểu), re.compile (khớp trọn chữ) hoặc hàm trả True/False. Trường không có là sai. Trả True/False. Ví dụ: `ctx.check_json("Bước 4: đúng người dùng", me, {"user.role": "Customer", "user.email": re.compile(r".+@sunny\.test")})`
- `ctx.check_types(title, result, expected, *, main=True, error_note='')`: Kiểm kiểu dữ liệu từng trường (hợp đồng API) theo {đường dẫn: kiểu}; kiểu là str/int/float/bool/list/dict/None, một bộ (int, float), hoặc chữ 'email', 'uuid', 'iso-date', 'iso-datetime', 'url', 'non-empty'. Đường dẫn có `*` kiểm mọi phần tử; danh sách rỗng → Không kết luận. Ví dụ: `ctx.check_types("Bước 3: đúng kiểu", kq, {"items.*.id": int, "items.*.price": (int, float), "items.*.createdAt": "iso-datetime"})`
- `ctx.check_header(title, result, name, expected, *, main=True, error_note='')`: Kiểm một header của câu trả lời: `expected` là chữ (đúng nguyên văn) hoặc re.compile (tìm trong giá trị). Không có header là sai. Ví dụ: `ctx.check_header("Bước 3: trả JSON", kq, "content-type", re.compile(r"^application/json"))`

## Hàm phụ (`api.py`)
- `json_value(data, path, default=None)` (nhập: `from test_automation.api import json_value`): Lấy giá trị trong JSON theo đường dẫn chấm: 'user.email', 'items.0.id', 'items.-1.id'. Không có thì trả `default`. Ví dụ: `json_value(kq.json, "user.role")`
- `json_values(data, path)` (nhập: `from test_automation.api import json_values`): Mọi giá trị khớp đường dẫn có dấu `*` (mọi phần tử của danh sách): 'items.*.price'. Thiếu trường ở phần tử nào thì phần tử đó cho MISSING. Ví dụ: `json_values(kq.json, "items.*.id")`
