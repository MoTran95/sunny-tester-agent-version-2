#!/usr/bin/env python3
"""Self-test for scripts/test_automation: runs the whole flow against a fake local app (fake accounts, temp project).

    python -X utf8 scripts/selftest/run_selftest.py

Checks: config loading, login + saved sessions, runner verdicts (pass / pass with minor fail / fail / no verdict),
red-box error screenshot with caption, session invalidation, run recording, report page and bug page.
Run it after any change to scripts/test_automation. Exit code 0 = all checks passed.
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import _venv  # noqa: E402

_venv.ensure_playwright()  # chưa có Playwright thì tự chạy lại bằng venv của repo
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import fake_server  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from test_automation import bug_page, config, docs_pages, khung_en, theme, context as context_module, failure_counter, report, results, runner, session  # noqa: E402

FAILED = []


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


CASES = {
    "tc-001": ('{"code": "TC-001", "title": "login ok but shows DEFAULT", "accounts": ["P1"]}', """
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    ctx.check_main("Có Danh sách việc", "Danh sách việc" in ctx.page_text())
    ctx.check_minor("Không có chữ DEFAULT", "DEFAULT" not in ctx.page_text(), mark_text="DEFAULT",
                    error_note="Lỗi ở bước 2: thanh điều hướng hiện chữ DEFAULT, đáng ra không có.")
"""),
    "tc-002": ('{"code": "TC-002", "title": "script error", "accounts": ["P1"]}', """
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    ctx.click("Nút không tồn tại", seconds=1)
"""),
    "tc-003": ('{"code": "TC-003", "title": "missing test data", "accounts": ["P1"]}', """
    ctx.test_data("missing_key")
"""),
    "tc-004": ('{"code": "TC-004", "title": "wait timeout", "accounts": []}', """
    ctx.goto("/"); ctx.wait_text("never appears", timeout_ms=1500)
"""),
    "tc-005": ('{"code": "TC-005", "title": "public login form", "accounts": []}', """
    ctx.goto("/"); ctx.wait_text("Đăng nhập")
    ctx.check_main("Có ô mật khẩu", ctx.field_type("Mật khẩu") == "password")
    ctx.check_main("Có chữ Đăng nhập (khung xanh)", "Đăng nhập" in ctx.page_text(), mark_text="Đăng nhập")
"""),
    "tc-006": ('{"code": "TC-006", "title": "main check fails", "accounts": ["P1"]}', """
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    ctx.check_main("Điều không đúng", "Chữ không có trên trang" in ctx.page_text())
"""),
    "tc-007": ('{"code": "TC-007", "title": "logout invalidates session", "accounts": ["P2"], "invalidates_sessions": ["P2"]}', """
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    ctx.click("Đăng xuất")
    ctx.check_visible("field", "Mật khẩu", "Về form đăng nhập", seconds=8)
"""),
    "tc-008": ('{"code": "TC-008", "title": "sign in from the form with ctx.sign_in", "accounts": [], "draft": True}', """
    ctx.goto("/"); ctx.sign_in("P1")
    ctx.wait_text("Danh sách việc")
    ctx.check_main("Vào Danh sách việc sau khi sign_in", "Danh sách việc" in ctx.page_text())
"""),
    "tc-009": ('{"code": "TC-009", "title": "wrong then correct submit", "accounts": [], "ready_account": "P1", "wrong_attempts": 1}', """
    ctx.goto("/"); ctx.wait_text("Đăng nhập")
    status = ctx.submit_login("P1", "wrong-pass", expect_success=False)
    ctx.check_main("Sai mật khẩu trả 401", status == 401, str(status))
    status = ctx.submit_login("P1", password_of="P1", expect_success=True)
    ctx.check_main("Đúng mật khẩu trả 200", status == 200, str(status))
    ctx.check_main("Đăng nhập đúng không đưa bộ đếm về 0", __import__("test_automation.failure_counter", fromlist=["x"]).read(ctx.cfg)["consecutive_failures"] == 1)
"""),
    "tc-010": ('{"code": "TC-010", "title": "cap refuses the 10th wrong attempt", "accounts": [], "ready_account": "P1", "wrong_attempts": 12}', """
    ctx.goto("/"); ctx.wait_text("Đăng nhập")
    for i in range(12):
        ctx.submit_login("P1", f"wrong-{i}", expect_success=False)
"""),
    # Hàm web dùng chung (web.py): mọi ý phải đạt
    "tc-011": ('{"code": "TC-011", "title": "web helpers", "accounts": []}', """
    ctx.goto("/form"); ctx.check_text("Đơn thử", "Bước 1")
    ctx.check_main("wait_text_gone: Đang tải… biến mất", ctx.wait_text_gone("Đang tải…", 5))
    ctx.click("Lưu")
    ctx.check_equal("field_error: bỏ trống email báo lỗi dưới ô", ctx.field_error("Email"), "Nhập email.")
    ds = ctx.watch_api("POST", "/api/echo")
    ctx.fill_form({"Email": "khach@vi-du.test", "Thành phố": "Huế", "Đồng ý điều khoản": True})
    ctx.type_text("Tìm kiếm", "áo")
    ctx.fill("Mật khẩu", "abc")
    ctx.check_equal("type_text vào ô theo placeholder", ctx.field_value("Tìm kiếm"), "áo")
    ctx.check_equal("field_type/field_length ô mật khẩu", (ctx.field_type("Mật khẩu"), ctx.field_length("Mật khẩu")), ("password", 3))
    kq = ctx.expect_api("POST", "/api/echo", lambda: ctx.click("Lưu"))
    ctx.check_status("expect_api: Lưu gửi POST /api/echo trả 201", kq, 201)
    ctx.check_json("fill_form gửi đúng email, thành phố, ô đồng ý", kq, {"email": "khach@vi-du.test", "city": "hue", "agree": True})
    ctx.check_text("Đã lưu khach@vi-du.test · hue", "Bước 3")
    ctx.check_main("watch_api ghi đúng 1 yêu cầu", ds.statuses == [201], str(ds))
    ctx.check_main("read_messages thấy thông báo", any("Đã lưu" in m for m in ctx.read_messages()), str(ctx.read_messages()))
    ctx.check_equal("read_table theo chữ trong bảng", ctx.read_table("Mã đơn"),
                    [{"Mã đơn": "DH-1", "Trạng thái": "Mới"}, {"Mã đơn": "DH-2", "Trạng thái": "Đã giao"}])
    ctx.check_equal("is_enabled: nút Đặt hàng bị vô hiệu", ctx.is_enabled("Đặt hàng"), False)
    hd = ctx.handle_dialogs(accept=True)
    ctx.click("Xóa")
    ctx.check_text("Đã xóa", "Bước 4")
    ctx.check_equal("handle_dialogs ghi chữ hộp thoại", hd, ["Bạn chắc chắn muốn xóa?"])
    ctx.check_equal("blur làm mờ 1 vùng", ctx.blur("#demo"), 1)
    ctx.screenshot("form", hide="#demo")
    ctx.check_main("page_outline có tên nút Lưu", "Lưu" in ctx.page_outline())
    ctx.check_texts(["Email", "Thành phố"], "check_texts: có đủ nhãn", main=False)
    ctx.open_route("#tab-2")
    ctx.check_main("open_route đổi phần sau dấu #", ctx.wait_url("#tab-2", 3))
"""),
    # Hàm API dùng chung (api.py): mọi ý phải đạt
    "tc-012": ('{"code": "TC-012", "title": "api helpers", "accounts": ["P1"]}', """
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    me = ctx.api_get("/api/me")
    ctx.check_status("api_get dùng phiên đăng nhập của trang", me, 200)
    ctx.check_json("check_json đúng người", me, {"employeeId": "P1"})
    items = ctx.api_get("/api/items")
    ctx.check_equal("get theo đường dẫn chấm", items.get("items.1.name"), "Vở")
    ctx.check_equal("không có trường thì trả mặc định", items.get("items.5.name", "-"), "-")
    try:
        ctx.api_post("/api/echo", {"a": 1}); refused = ""
    except Exception as error:
        refused = str(error)
    ctx.check_main("POST chưa có allow_write bị từ chối", "allow_write" in refused, refused)
    echo = ctx.api_post("/api/echo", {"a": 1}, allow_write=True)
    ctx.check_equal("allow_write=True thì gửi được", (echo.status, echo.get("a")), (201, 1))
    try:
        ctx.api_get("http://example.invalid/x"); outside = ""
    except Exception as error:
        outside = str(error)
    ctx.check_main("không gọi địa chỉ ngoài dự án", "địa chỉ test" in outside, outside)
    tab = ctx.new_tab("/", account="P1")
    ctx.check_main("new_tab cùng phiên đăng nhập", ctx.has_text("Danh sách việc", 10, account=tab))
"""),
    "tc-013": ('{"code": "TC-013", "title": "check_text fails when text is missing", "accounts": []}', """
    ctx.goto("/form"); ctx.wait_text("Đơn thử")
    ctx.check_text("Chữ không bao giờ có", "Bước 2", seconds=1)
"""),
    "tc-014": ('{"code": "TC-014", "title": "missing field gives no verdict", "accounts": []}', """
    ctx.goto("/form"); ctx.wait_text("Đơn thử")
    ctx.fill("Ô không tồn tại", "x", seconds=1)
"""),
    # Các thành phần web thường gặp trên trang /lab: mọi ý phải đạt
    "tc-015": ('{"code": "TC-015", "title": "common web patterns", "accounts": []}', """
    from test_automation.web import to_number
    ctx.goto("/lab"); ctx.check_text("Phòng thử", "Bước 1")
    ctx.has_text("Bút bi")
    ctx.check_equal("table_column trang 1", ctx.table_column(0, "Tên"), ["Bút bi", "Vở kẻ ngang", "Áo thun"])
    ctx.check_equal("to_number giá kiểu Việt", to_number(ctx.table_column(0, "Giá")[2], decimal=","), 150000)
    rows = ctx.read_all_pages(0, pager=ctx.region("Phân trang"))
    ctx.check_equal("read_all_pages đọc đủ 7 dòng qua 3 trang", len(rows), 7)
    ctx.sort_by("Tên")
    ctx.check_sorted("sort_by + check_sorted: tên tăng dần", ctx.table_column(0, "Tên"))
    ctx.search("áo", "Tìm sản phẩm")
    ctx.has_text("Áo mưa")
    ctx.check_all("search + check_all: mọi dòng có chữ áo", ctx.table_column(0, "Tên"), lambda t: "áo" in t.lower())
    ctx.click("Chọn", account=ctx.row("Áo mưa"))
    ctx.check_text("Đã chọn Áo mưa", "Bước 5")
    ctx.click("Xem", account=ctx.card("Thẻ B"))
    ctx.open_menu("Tài khoản", "Hồ sơ")
    ctx.check_text("Mở Hồ sơ", "Bước 6")
    ctx.choose_suggestion("Thành phố gợi ý", "H", "Huế")
    ctx.check_equal("choose_suggestion", ctx.field_value("Thành phố gợi ý"), "Huế")
    ctx.fill_date("Ngày giao", "2026-12-20")
    ctx.check_equal("fill_date", ctx.field_value("Ngày giao"), "2026-12-20")
    ctx.check_equal("field_attr", ctx.field_attr("Tìm sản phẩm", "type"), "search")
    ctx.click("Mở hộp thoại")
    ctx.click("Đồng ý", account=ctx.dialog("Xác nhận đơn"))
    ctx.check_text("Đã đặt đơn", "Bước 7")
    ctx.click("Mở hộp thoại")
    ctx.check_main("close_dialog bằng Escape", ctx.close_dialog())
    tb = ctx.watch_messages()
    ctx.click("Báo nhanh")
    ctx.check_main("watch_messages bắt toast chỉ hiện 0,3 giây", ctx.poll_until(lambda: "Đã gửi yêu cầu" in tb, seconds=3), str(tb))
    ctx.hover("Gợi ý")
    ctx.check_text("Giá đã gồm thuế", "Bước 8")
    f = ctx.expect_download(lambda: ctx.click("Tải CSV"), allow_download=True)
    ctx.check_equal("expect_download lưu tệp", (f["name"], f["size"] > 0), ("san-pham.csv", True))
    tab = ctx.expect_popup(lambda: ctx.click("Mở tab đơn"))
    ctx.check_text("Đơn thử", "Bước 9", account=tab)
    fr = ctx.frame('iframe[title="Khung thanh toán"]')
    ctx.fill("Số thẻ thử", "4242", account=fr)
    ctx.click("Thanh toán", account=fr)
    ctx.check_text("Đã nhận 4 số", "Bước 10", account=fr)
    n = ctx.load_more_by_scroll()
    ctx.check_equal("load_more_by_scroll tải thêm 2 lần", n, 2)
    ctx.check_text("Bài 15", "load_more_by_scroll: có bài cuối (đủ 15 bài)", match="exact")
    ctx.check_visible("field", "Ngày giao", "check_visible ô")
    ctx.check_visible("button", "Tiếp", "check_visible nút")
    ctx.set_viewport("mobile")
    ctx.check_equal("set_viewport", ctx.viewport_size(), {"width": 375, "height": 812})
"""),
    # Các kiểu gọi và kiểm API thường gặp: mọi ý phải đạt
    "tc-016": ('{"code": "TC-016", "title": "common api patterns", "accounts": ["P1"]}', """
    import re
    ctx.goto("/"); ctx.wait_text("Danh sách việc")
    ctx.check_status("anonymous=True gọi như chưa đăng nhập", ctx.api_get("/api/me", anonymous=True), 401)
    ctx.check_status("có phiên thì 200", ctx.api_get("/api/me"), 200)
    ctx.check_status("thiếu token thì 401", ctx.api_get("/api/secure"), 401)
    ctx.set_api_headers({"Authorization": "Bearer test-token"})
    ctx.check_status("set_api_headers gửi token", ctx.api_get("/api/secure"), 200)
    one = ctx.api_get("/api/products/3")
    ctx.check_json("check_json: giá trị, regex, hàm", one, {"name": "Áo thun", "createdAt": re.compile("2026-12-.*Z"), "price": lambda v: v > 100000})
    ctx.check_types("check_types: hợp đồng", ctx.api_get("/api/products", params={"page": 1}),
                    {"items.*.id": int, "items.*.price": int, "items.*.createdAt": "iso-datetime", "items.*.name": "non-empty", "total": int})
    ctx.check_equal("api_get_all đọc đủ 7", len(ctx.api_get_all("/api/products", params={"size": 3})), 7)
    ctx.check_status("404 khi không có", ctx.api_get("/api/products/99"), 404)
    ctx.check_header("check_header", one, "content-type", re.compile("^application/json"))
    ctx.check_json("api_put", ctx.api_put("/api/products/1", {"price": 1}, allow_write=True), {"price": 1})
    ctx.check_status("api_patch", ctx.api_patch("/api/products/1", {"price": 2}, allow_write=True), 200)
    ctx.check_status("api_delete", ctx.api_delete("/api/products/1", allow_write=True), 204)
    try:
        ctx.api_delete("/api/products/1"); refused = ""
    except Exception as error:
        refused = str(error)
    ctx.check_main("DELETE thiếu allow_write bị từ chối", "allow_write" in refused, refused)
"""),
    # Kiểm chặt: MỌI ý dưới đây phải SAI (bài thử ngược: hàm kiểm phải bắt được điều sai)
    "tc-017": ('{"code": "TC-017", "title": "strict checks must catch wrong things", "accounts": []}', """
    ctx.goto("/form"); ctx.wait_text("Đơn thử")
    ctx.check_text("đơn thử", "SAI 1", seconds=1)
    ctx.check_texts(["Email", "Không có chữ này"], "SAI 2", seconds=1)
    ctx.check_manual("SAI 3: máy đã thấy điều sai thì ý kiểm tay thành Không đạt", "xem video", seen_wrong=True, seen="có điều sai")
    ctx.check_equal("SAI 4: chữ '5' khác số 5", "5", 5)
    ctx.check_sorted("SAI 5", ["b", "a", "c"])
    ctx.check_all("SAI 6", [1, 2, 3], lambda x: x < 3)
    ctx.check_visible("field", "Ô không có", "SAI 7", seconds=1)
    ctx.click("Lưu")
    ctx.check_field_error("Email", "", "SAI 8", seconds=1)
    ctx.check_field_error("Email", "Nhập email đúng.", "SAI 9", seconds=1)
    items = ctx.api_get("/api/items")
    ctx.check_json("SAI 10: trường không có", items, {"missing.field": None})
    ctx.check_json("SAI 11: chữ '2' khác số 2", items, {"total": "2"})
    ctx.check_types("SAI 12: sai kiểu", items, {"items.*.id": str})
    ctx.check_status("SAI 13", items, 201)
    ctx.check_header("SAI 14", items, "content-type", "text/html")
    import re
    ctx.check_text("Đơn", "SAI 15: 'exact' không nhận chữ chỉ là một phần", match="exact", seconds=1)
    ctx.check_sorted("SAI 16: giảm dần", [1, 3, 2], reverse=True)
    ctx.check_status("SAI 17: không thuộc danh sách mã", items, [201, 204])
    ctx.check_json("SAI 18: hàm điều kiện", items, {"total": lambda v: v > 5})
    ctx.check_json("SAI 19: mẫu chữ trên số", items, {"total": re.compile("2")})
    ctx.check_types("SAI 20: không phải email", items, {"items.*.name": "email"})
    ctx.check_header("SAI 21: mẫu header", items, "content-type", re.compile("^text/html"))
    ctx.check_visible("button", "Nút không có", "SAI 22", seconds=1)
    ctx.check_visible("text", "Chữ không có ở đâu", "SAI 23", seconds=1)
    ctx.check_equal("SAI 24: None khác chuỗi rỗng", None, "")
    ctx.check_all("SAI 25", ["a", "b"], lambda t: t == "a")
    ctx.check_main("SAI 26: ý tự viết", ctx.has_text("Không có chữ này", 1), expected="có", seen="không")
    ctx.check_minor("SAI 27: ý phụ tự viết", ctx.has_text("Không có chữ này", 1), expected="có", seen="không")
"""),
    "tc-018": ('{"code": "TC-018", "title": "ambiguous click gives no verdict", "accounts": []}', """
    ctx.goto("/lab"); ctx.wait_text("Phòng thử")
    ctx.click("Xem")
"""),
    "tc-019": ('{"code": "TC-019", "title": "check_all on empty list gives no verdict", "accounts": []}', """
    ctx.goto("/lab"); ctx.has_text("Bút bi")
    ctx.search("không có sản phẩm này", "Tìm sản phẩm")
    ctx.check_all("mọi dòng đúng", ctx.table_column(0, "Tên"), lambda t: True)
"""),
    "tc-020": ('{"code": "TC-020", "title": "download without permission gives no verdict", "accounts": []}', """
    ctx.goto("/lab"); ctx.wait_text("Phòng thử")
    ctx.expect_download(lambda: ctx.click("Tải CSV"))
"""),
    # Trang phản hồi chậm sau thao tác: hàm kiểm phải đợi trang xử lý xong (không được Đạt sai vì kiểm quá sớm). Mọi ý phải SAI.
    "tc-022": ('{"code": "TC-022", "title": "slow page: checks wait for the page, no false pass", "accounts": []}', """
    ctx.goto("/slow"); ctx.click("Lưu")
    ctx.fill("Tìm", "Vở")
    ctx.check_text("Bút bi", "SAI 16: danh sách lọc sau khi ngừng gõ", seconds=1)
    tw = ctx.watch_texts(["Đã gửi"])
    ctx.click("Gửi")
    ctx.check_seen("đã gửi", tw, "SAI 17: toast chớp nhanh nhưng khác hoa thường", seconds=1)
"""),
    # Cùng trang, kiểm đúng điều trang làm, kèm trang tự hỏi máy chủ đều đặn: phải Đạt, không đợi mãi.
    "tc-023": ('{"code": "TC-023", "title": "slow page with polling: right checks pass", "accounts": []}', """
    ctx.goto("/slow?poll"); ctx.click("Lưu")
    ctx.check_text("Lỗi lưu", "Bước 2: trang báo lỗi lưu")
    ctx.fill("Tìm", "Vở")
    ctx.check_text("Vở", "Bước 3: còn mục Vở", seconds=1)
    tw = ctx.watch_texts(["Đang tải…", "Đã gửi"])
    nut = ctx.watch_button("Gửi")
    ctx.click("Gửi", count=3)
    ctx.check_seen("Đang gửi…", [s["text"] for s in nut], "Bước 4: nút đổi chữ trong lúc gửi")
    ctx.check_main("Bước 4: nút bị vô hiệu trong lúc gửi", any(s["disabled"] for s in nut), expected="có", seen=str(nut))
    ctx.check_seen("Đã gửi", tw, "Bước 4: toast chỉ hiện 0,3 giây vẫn được ghi")
    ctx.check_equal("Bước 4: bấm ba lần nhanh, trang chỉ gửi một lần", tw.count("Đã gửi"), 1)
    ctx.wait_text_gone("Đã gửi")
    ctx.check_text("Đã gửi", "Bước 4: toast đã tự ẩn trước lúc kiểm vẫn tính là đã hiện", brief=True)
    truoc = ctx.current_url()
    ctx.open_route("#hai")
    ctx.go_back()
    ctx.check_equal("Bước 5: Back về địa chỉ trước", ctx.current_url(), truoc)
    ctx.reload()
    ctx.check_seen("Đang tải…", tw, "Bước 6: chữ chớp nhanh lúc tải lại trang vẫn được ghi")
    ctx.check_equal("Bước 6: Đang tải… ghi được ở lần tải lại (lần mở đầu đã qua trước khi theo dõi)", tw.count("Đang tải…"), 1)
"""),
    # Chữ hiện rồi tự ẩn trước lúc kiểm mà script không nói đó là thông báo chớp nhanh: không đoán, Không kết luận.
    "tc-024": ('{"code": "TC-024", "title": "text that hid before the check, intent unknown, gives no verdict", "accounts": []}', """
    ctx.goto("/slow"); ctx.click("Gửi")
    ctx.wait_text_gone("Đã gửi")
    ctx.check_text("Đã gửi", "Bước 2")
"""),
    "tc-025": ('{"code": "TC-025", "title": "script breaking the writing rules is refused, never run", "accounts": []}', """
    ctx.goto("/lab"); ctx.check_text("Phòng thử", "Bước 1")
    ctx.check_text("Không có chữ này", "Bước 2", absent=True)
    ctx.page.wait_for_timeout(100)
"""),
    "tc-026": ('{"code": "TC-026", "title": "manual check: automatic part passes, case still has no verdict", "accounts": []}', """
    ctx.goto("/lab"); ctx.check_text("Phòng thử", "Bước 1")
    ctx.check_manual("Bước 2: không gửi yêu cầu nào", "xem tab Network trong video", seen_wrong=False, seen="")
"""),
    "tc-021": ('{"code": "TC-021", "title": "error text not tied to the field gives no verdict", "accounts": []}', """
    ctx.goto("/lab"); ctx.has_text("Bút bi")
    ctx.check_field_error("Tìm sản phẩm", "Trang 1", "Bước 2", seconds=1)
"""),
}


def build_project(root, base_url):
    project = root / "testing" / "demo"
    (project / "feature" / "auto").mkdir(parents=True)
    (root / ".env").write_text(
        f"FAKE_URL={base_url}\nFAKE_P1_USER=P1\nFAKE_P1_PASSWORD=fake-pass-1\nFAKE_P2_USER=P2\nFAKE_P2_PASSWORD=fake-pass-2\n", encoding="utf-8")
    (project / "auto-config.json").write_text(json.dumps({
        "env_prefix": "FAKE", "default_url": "http://127.0.0.1:1",
        "login": {"id_labels": ["Tên đăng nhập"], "button_labels": ["Đăng nhập"], "login_api": "/api/auth/sign-in",
                  "session_check_api": "/api/me", "session_minutes": 10,
                  "max_consecutive_failures": 9, "block_minutes": 5},
        "screenshot_hide": ["#secret-box"]}, ensure_ascii=False), encoding="utf-8")
    (project / "auto-data.json").write_text(json.dumps({"version": "9.9.9"}), encoding="utf-8")
    rows, test_case_rows = [], []
    for i, (name, (info, body)) in enumerate(sorted(CASES.items()), start=1):
        (project / "feature" / "auto" / f"{name}.py").write_text(f"CASE_INFO = {info}\n\n\ndef run(ctx):{body}", encoding="utf-8")
        rows.append(f"| {i} | Smoke {name} | [Demo · {name.upper()}](feature/test-case.md#{name}) | Fixed | why | 1 min | yes |")
        test_case_rows.append(f'| <a id="{name}"></a>{name.upper()} | Situation | High | pre | 1. Open page<br>2. Look | data | | src | | Not run | me | None |')
    (project / "smoke-test.md").write_text("| # | Smoke case | Source | Part | Why | Time | Auto |\n|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    (project / "feature" / "test-case.md").write_text(
        "| Mã | Tình huống | Ưu tiên | Điều kiện trước | Các bước | Dữ liệu test | Kết quả mong đợi | Nguồn | Kết quả thực tế | Trạng thái | Người viết | Tự động hóa |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(test_case_rows) + "\n", encoding="utf-8")
    bug_dir = project / "feature" / "bug"
    bug_dir.mkdir()
    (bug_dir / "BUG-001.md").write_text(
        "# [Demo] Chữ DEFAULT vẫn hiện\n\n## Môi trường\n- Trình duyệt: Chrome\n\n## Mức độ nghiêm trọng\n**Rất nhỏ.** Chữ thừa. [Giả định: không gây nhầm]\n\n"
        "## Mức độ ưu tiên đề xuất\n**Thấp** — không chặn.\n\n## Thông tin đã gắn nhãn Giả định (cần kiểm lại)\n1. Không gây nhầm.\n", encoding="utf-8")
    return project


def png_pixel(path, x, y):
    """Màu (R, G, B) của một điểm trong ảnh PNG 8 bit (ảnh chụp của trình duyệt), chỉ dùng thư viện chuẩn của Python."""
    import struct
    import zlib
    data = Path(path).read_bytes()
    pos, idat, width = 8, b"", 0
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, _, depth, color = struct.unpack(">IIBB", body[:10])
            if depth != 8 or color not in (2, 6):
                raise ValueError(f"PNG không phải 8 bit RGB/RGBA: depth={depth}, color={color}")
            channels = 3 if color == 2 else 4
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw, stride, prev = zlib.decompress(idat), width * channels, bytearray(width * channels)
    for row in range(y + 1):
        start = row * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            a = line[i - channels] if i >= channels else 0
            b = prev[i]
            c = prev[i - channels] if i >= channels else 0
            if kind == 1:
                line[i] = (line[i] + a) & 255
            elif kind == 2:
                line[i] = (line[i] + b) & 255
            elif kind == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif kind == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
    return tuple(prev[x * channels:x * channels + 3])


def main():
    server, base_url = fake_server.start()
    root = Path(tempfile.mkdtemp(prefix="selftest-"))
    config.ROOT = root
    try:
        project = build_project(root, base_url)
        print("1. Config")
        cfg = config.load("demo")
        check("load config", cfg.url == base_url and cfg.env_prefix == "FAKE")
        check("list accounts from .env", cfg.available_accounts() == ["P1", "P2"], str(cfg.available_accounts()))

        print("2. Login and saved sessions")
        with sync_playwright() as p:
            for account in ("P1", "P2"):
                exit_code, _, _ = session.login(p, cfg, account, headless=True)
                check(f"login {account}", exit_code == 0 and session.session_file(cfg, account).exists())
            # Gửi form đăng nhập như tester: gõ, bấm một lần, ghi lại điều thấy được (session.send_login_form)
            browser = session.launch_browser(p, True)
            username, password = cfg.get_credentials("P1")

            from test_automation import watch

            def send(query, typed=None, via="button"):
                context = browser.new_context()
                watch.install(context)   # như thư viện: người canh có mặt từ lúc trang mở
                page = context.new_page()
                page.goto(base_url + "/reset-form" + query, wait_until="domcontentloaded")
                before = fake_server.Handler.sign_in_count
                result = session.send_login_form(page, cfg, username, password if typed is None else typed, via=via, wait_ms=3_000)
                page.wait_for_timeout(300)   # cho yêu cầu thừa (nếu có) kịp tới máy chủ giả trước khi đếm
                context.close()
                return result, fake_server.Handler.sign_in_count - before

            def noted(r, text):
                return any(text in x for x in r.notes)

            CLEARED = "Trang tự xóa chữ đã gõ trong ô 'Mật khẩu *'"
            # Chứng minh trang giả tái hiện đúng lỗi cũ: gõ ngay khi form vừa hiện (không đợi) thì trang xóa mất chữ
            rctx = browser.new_context()
            watch.install(rctx)
            rpage = rctx.new_page()
            rpage.goto(base_url + "/reset-form", wait_until="domcontentloaded")
            rpage.locator("#p").fill("abc")
            watch.wait_ready(rpage)
            check("fake page reproduces the old race: typing before the page is ready gets wiped", rpage.locator("#p").input_value() == "")
            rctx.close()
            r, n = send("?once", via="enter_in_password")
            check("watcher never writes the password into notes (Enter pressed inside the password box)",
                  noted(r, CLEARED) and not any(password in x for x in r.notes), str(r.notes))
            r, n = send("")
            check("login form: page clears the box after a slow /api/me -> script waits until ready, 200, server got 1, no note",
                  (r.outcome, r.status, n) == ("answered", 200, 1) and r.notes == [], str(r))
            r, n = send("?hover1")
            check("login form: box cleared before the click -> clicked once anyway, nothing sent, clearing noted, not retyped",
                  (r.outcome, n) == ("not_sent", 0) and noted(r, CLEARED + " trước khi bấm"), str(r))
            r, n = send("?once")
            check("login form: box cleared after the click, nothing sent -> recorded as seen, not retried",
                  (r.outcome, n) == ("not_sent", 0) and noted(r, CLEARED + " sau khi bấm 'Đăng nhập'"), str(r))
            r, n = send("?double")
            check("login form: page sends twice -> not blocked (server got 2), noted", (r.outcome, r.status, n) == ("answered", 200, 2)
                  and noted(r, "Trang gửi 2 yêu cầu"), str(r))
            r, n = send("?swap")
            check("login form: page sends other text -> not blocked, real 401", (r.outcome, r.status, n) == ("answered", 401, 1), str(r))
            r, n = send("?hash")
            check("login form: page encrypts the password -> 200", (r.outcome, r.status, n) == ("answered", 200, 1), str(r))
            r, n = send("?trim", typed=password + " ")
            check("login form: page trims a trailing space -> 200", (r.outcome, r.status, n) == ("answered", 200, 1), str(r))
            r, n = send("?plain")
            check("login form: plain page -> 200, no note", (r.outcome, r.status) == ("answered", 200) and r.notes == [], str(r))
            r, n = send("?blank")
            check("login form: after the click the page empties the box and sends -> real answer, clearing noted",
                  (r.outcome, n) == ("answered", 1) and r.status != 200 and noted(r, CLEARED + " sau khi bấm"), str(r))
            r, n = send("?always")
            check("login form: page clears on every keystroke -> nothing sent, clearing noted", (r.outcome, n) == ("not_sent", 0)
                  and noted(r, CLEARED), str(r))
            r, n = send("?silent&plain")
            check("login form: page sends nothing -> not_sent, no status guessed", (r.outcome, r.status, n) == ("not_sent", None, 0)
                  and noted(r, "không gửi yêu cầu đăng nhập nào"), str(r))
            # Người canh trên mọi trang: trang tự xóa chữ đã gõ thành lưu ý của ca
            from test_automation import watch
            wctx = browser.new_context()
            watch.install(wctx)
            page = wctx.new_page()
            page.goto(base_url + "/reset-form?hover1&plain", wait_until="domcontentloaded")
            watch.type_like_user(page.locator("#p"), "abc")
            page.locator("button").hover()
            notes = watch.notes_from(watch.take_events(page))
            check("watcher: the page clearing a typed box becomes a case note", any("Trang tự xóa chữ đã gõ trong ô 'Mật khẩu *'" in x for x in notes), str(notes))
            watch.type_like_user(page.locator("input[name=u]"), "Khách thử 1")
            check("typing like a user puts exactly the text in the box", page.locator("input[name=u]").input_value() == "Khách thử 1")
            watch.type_like_user(page.locator("input[name=u]"), "")
            check("typing an empty value leaves the box empty", page.locator("input[name=u]").input_value() == "")
            wctx.close()
            page = browser.new_context().new_page()
            page.goto(base_url + "/reset-form?always", wait_until="domcontentloaded")
            ok, desc = session.login_once(page, cfg, username, password)
            check("login_once on a page that keeps clearing: fails with what was seen", not ok and "không gửi yêu cầu đăng nhập nào" in desc, desc)
            browser.close()

        print("2b. Explore page (read-only)")
        from test_automation import explore

        def run_explore(argv):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = explore.main(["--project", "demo"] + argv)
            return code, buf.getvalue()

        code, lab = run_explore(["/lab", "--no-login"])
        check("explore /lab exits 0", code == 0, lab[-300:])
        check("explore lists the API the page calls, query values hidden", "GET /api/products?page=&size=&sort=&q= → 200" in lab, lab[:600])
        check("explore shows JSON field names and types", "`items.*.price`: int" in lab and "`total`: int" in lab)
        check("explore lists fields by accessible name", "searchbox “Tìm sản phẩm”" in lab and "combobox “Thành phố gợi ý”" in lab)
        check("explore warns about duplicate names", "“Xem”: 2 button" in lab)
        check("explore lists tables with columns", "“Sản phẩm”: 3 dòng; cột: Tên, Giá, Thao tác" in lab)
        check("explore suggests ctx calls", 'ctx.fill("Tìm sản phẩm"' in lab and "ctx.check_types(" in lab)
        code, form = run_explore(["/form", "--no-login"])
        check("explore never prints the demo password shown on the page", code == 0 and "fake-demo" not in form and "Email" in form)
        code, home = run_explore(["/", "--account", "P1"])
        check("explore with a saved session sees the signed-in API", code == 0 and "GET /api/me → 200" in home, home[:400])
        check("explore refuses --account together with --no-login", run_explore(["/", "--account", "P1", "--no-login"])[0] == 2)
        check("explore lists what only shows after a click",
              'tab “Đánh giá”: xem bằng --open "Đánh giá"' in lab and "phần thu gọn “Bộ lọc nâng cao”" in lab and "menu/popup “Tài khoản”" in lab, lab[-1500:])
        code, opened = run_explore(["/lab", "--no-login", "--fast", "--open", "Đánh giá", "--open", "Bộ lọc nâng cao", "--open", "Tài khoản",
                                    "--open", "Xóa", "--open", "Mở hộp thoại"])
        part = lambda name: opened.split(f"## Sau khi mở “{name}”", 1)[-1].split("\n## ", 1)[0]
        check("--open a tab shows its new field and the API it calls",
              code == 0 and "textbox “Viết đánh giá”" in part("Đánh giá") and "API: GET /api/products/1 → 200" in part("Đánh giá"), opened[-2500:])
        check("--open a collapsed part and a menu shows what appears", "spinbutton “Giá tối đa”" in part("Bộ lọc nâng cao")
              and "menuitem “Hồ sơ”" in part("Tài khoản"))
        check("--open refuses names that look like writing data", "Không mở: tên giống thao tác ghi dữ liệu" in part("Xóa"))
        check("--open refuses ordinary buttons (only tabs, menus, collapsed parts)", "Không mở: không có tab, menu" in part("Mở hộp thoại"))
        check("opened tab is no longer listed as not seen", 'xem bằng --open "Đánh giá"' not in opened)
        check("--fast skips the phone-size pass", "Bỏ qua (--fast)." in opened)
        masked_report = explore.report({"url": base_url + "/x", "settle": 0.1, "apis": [], "items": [("button", "Gửi cho khach@vi-du.test")],
                                        "tables": [], "messages": ["token=abc123", "password: Bi-mat-9"], "not_opened": [], "opened": [], "mobile_missing": []})
        check("explore says how many strings it hid", "Đã che 2 chuỗi" in masked_report and "abc123" not in masked_report
              and "Bi-mat-9" not in masked_report
              and "khach@vi-du.test" in masked_report, masked_report[-400:])

        print("2d. Script vs test case (doi-chieu-script.py)")
        import importlib.util
        spec = importlib.util.spec_from_file_location("doi_chieu", Path(__file__).resolve().parents[1] / "doi-chieu-script.py")
        dc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dc)
        exp = dc.expected_by_step("Bước 3: nút đổi chữ.<br>Bước 4: vào cửa hàng; có lời chào<br>Bước 5, 6: hiện form")
        check("expected results split by step and by ';'", exp == {3: ["nút đổi chữ"], 4: ["vào cửa hàng", "có lời chào"], 5: ["hiện form"], 6: ["hiện form"]}, str(exp))
        tmp = root / "doi-chieu"
        tmp.mkdir()
        (tmp / "tc.py").write_text("def run(ctx):\n    import time\n    time.sleep(1)\n"
                                   "    ctx.check_text('Chào', 'Bước 4')\n    ctx.check_main('Bước 5 và 6: có form', True)\n"
                                   "    ctx.check_main('không ghi bước', True, expected='a', seen='a')\n"
                                   "    ctx.click('Lưu')\n    ctx.check_text('Lỗi', 'Bước 5', absent=True)\n"
                                   "    ctx.check_text('Đã lưu', 'Bước 5')\n    ctx.check_text('Lỗi khác', 'Bước 5', absent=True)\n", encoding="utf-8")
        errs = dc.compare("TC-1", "Bước 3: nút đổi chữ.<br>Bước 4: vào cửa hàng; có lời chào<br>Bước 5, 6: hiện form", tmp / "tc.py")
        check("a step with an expected result but no check is an error", any(e.startswith("Bước 3:") for e in errs), str(errs))
        check("fewer checks than expected items, unmapped check, check_main without evidence, fixed value, time wait: all errors",
              any("Bước 4: test case có 2 ý" in r for r in errs) and any("không ghi “Bước N”" in r for r in errs)
              and any("expected=/seen=" in r for r in errs) and any("số giây" in r for r in errs)
              and any("giá trị cố định" in r for r in errs), str(errs))
        check("every 'not shown' check is an error (only check what DOES show)",
              sum("KHÔNG hiện" in r and "absent=True" in r for r in errs) == 2, str(errs))
        (tmp / "chung.py").write_text("def kiem_form(ctx, buoc):\n    ctx.check_text('Form', buoc)\n"
                                      "    ctx.check_visible('button', 'Gửi', buoc)\n"
                                      "def cho(ctx):\n    ctx.page.wait_for_timeout(500)\n", encoding="utf-8")
        (tmp / "tc2.py").write_text("from chung import cho, kiem_form\ndef run(ctx):\n    ctx.click('Lưu')\n    cho(ctx)\n"
                                    "    kiem_form(ctx, 'Bước 3')\n    kiem_form(ctx, 'Bước 4')\n", encoding="utf-8")
        errs2 = dc.compare("TC-2", "Bước 3: nút đổi chữ.<br>Bước 4: vào cửa hàng; có lời chào", tmp / "tc2.py")
        check("checks inside a shared helper count for its step; time waits and ctx.page inside the helper are errors",
              not any(e.startswith("Bước") for e in errs2) and any("chung.py dòng 5" in r and "số giây" in r for r in errs2)
              and any("chung.py" in r and "ctx.page" in r for r in errs2), str(errs2))
        (tmp / "tc3.py").write_text("from playwright.sync_api import expect\ndef run(ctx):\n    ctx.button('Lưu').click()\n"
                                    "    ctx.check_main('Bước 1: có', not ctx.has_text('Lỗi'), expected='a', seen='b')\n"
                                    "    ctx.check_equal('Bước 1: không gửi', ctx.watch_api('POST', '/x').statuses, [])\n"
                                    "    xs = [1, 1]\n    ctx.check_equal('Bước 1: đếm', xs.count(1), 2)\n", encoding="utf-8")
        errs3 = dc.rule_errors(tmp / "tc3.py")
        check("raw Playwright (import, Locator.click), 'not ctx.has_text' and '== []' are errors; list.count(x) is not",
              any("playwright" in e for e in errs3) and any("`.click(" in e for e in errs3) and any("not ctx.has_text" in e for e in errs3)
              and any("danh sách rỗng" in e for e in errs3) and not any("count" in e for e in errs3) and len(errs3) == 4, str(errs3))

        print("2c. Error diagnosis (plain-language cause and next step)")
        from test_automation import diagnose
        from test_automation.errors import AmbiguousTarget, SessionExpired as Expired
        samples = [
            ("TimeoutError: Locator.click: Timeout 1000ms exceeded.\nCall log:\n  - waiting for locator(\"#x\")", "not_found"),
            ("TimeoutError: Locator.click: Timeout 5000ms exceeded.\n  - <div class=overlay></div> intercepts pointer events", "covered"),
            ("Error: Locator.click: Element is not attached to the DOM", "page_changed"),
            ("Error: Page.goto: net::ERR_CONNECTION_REFUSED at http://127.0.0.1:1/", "site_unreachable"),
            ("TimeoutError: Page.goto: Timeout 30000ms exceeded.", "site_unreachable"),
            ("Error: BrowserType.launch: Executable doesn't exist at C:/x/chrome.exe. Run playwright install", "browser_missing"),
            ("Error: Target page, context or browser has been closed", "browser_closed"),
            ("Error: Locator.click: Error: strict mode violation: locator resolved to 2 elements", "ambiguous"),
            ("AttributeError: 'Context' object has no attribute 'clik'", "script_bug"),
            ("SyntaxError: invalid syntax", "selector_invalid"),
            ("RuntimeError: something nobody has seen", "unknown"),
            (AmbiguousTarget("Có 2 nút 'Xem' đang hiện"), "ambiguous"),
        ]
        for error, kind in samples:
            got = diagnose.diagnose(error)
            check(f"diagnose {kind}: {str(error)[:45]}", got.kind == kind, got.kind)
        check("unknown error never suggests a verdict, asks the user", "Không kết luận" in diagnose.diagnose("RuntimeError: x").action
              and diagnose.diagnose("RuntimeError: x").permission == diagnose.ASK)
        check("re-login is automatic for a normal case", diagnose.diagnose(Expired("Phiên của P1 đã hết hạn")).permission == diagnose.AUTO)
        check("no automatic re-run for a case that enters wrong passwords",
              diagnose.diagnose(Expired("Phiên của P1 đã hết hạn"), {"wrong_attempts": 2}).permission == diagnose.ASK)
        check("Playwright version not yet self-tested gives a warning", "chưa qua bài tự kiểm" in (diagnose.version_warning(root) or ""))
        diagnose.mark_version_checked(root)
        check("after marking, no warning", diagnose.version_warning(root) is None)

        print("3. Runner")
        argv = ["--project", "demo"]
        for name in sorted(CASES):
            argv += ["--case-id", f"feature/{name}"]
        exit_code = runner.main(argv)
        check("runner exit code is 'no verdict' (4) because some cases cannot conclude... but a fail exists", exit_code in (results.EXIT_FAIL, results.EXIT_NO_VERDICT))
        result_files = sorted(cfg.screenshots_dir.glob("result-*.json"))
        check("result json written", len(result_files) == 1)
        data = json.loads(result_files[-1].read_text(encoding="utf-8"))
        by_case = {r["case_id"].split("/")[-1]: r for r in data["results"]}
        expected = {"tc-001": results.PASS_MINOR_FAIL, "tc-002": results.NO_VERDICT, "tc-003": results.NO_VERDICT, "tc-004": results.NO_VERDICT,
                    "tc-005": results.PASS, "tc-006": results.FAIL, "tc-007": results.PASS, "tc-008": results.PASS,
                    "tc-009": results.PASS, "tc-010": results.NO_VERDICT, "tc-011": results.PASS, "tc-012": results.PASS,
                    "tc-013": results.FAIL, "tc-014": results.NO_VERDICT, "tc-015": results.PASS, "tc-016": results.PASS,
                    "tc-017": results.FAIL, "tc-018": results.NO_VERDICT, "tc-019": results.NO_VERDICT, "tc-020": results.NO_VERDICT,
                    "tc-021": results.NO_VERDICT, "tc-022": results.FAIL, "tc-023": results.PASS,
                    "tc-024": results.NO_VERDICT, "tc-025": results.NO_VERDICT, "tc-026": results.NO_VERDICT}
        for name, verdict in expected.items():
            check(f"verdict {name} = {verdict}", by_case[name]["verdict"] == verdict, by_case[name]["verdict"])
        check("tc-003 says test data is missing", "missing_key" in by_case["tc-003"]["reason"])
        check("tc-004 says wait timed out", "quá" in by_case["tc-004"]["reason"])
        check("tc-014 says which field was not found", "Ô không tồn tại" in by_case["tc-014"]["reason"], by_case["tc-014"]["reason"])
        slow = by_case["tc-022"]["checks"]
        check("tc-022: on a slow page every check catches what the page does after the action (no false pass)",
              len(slow) == 2 and not any(c["passed"] for c in slow), str(slow)[:400])
        check("every wrong check says what was expected and what was seen",
              all(c["expected"] and c["seen"] for c in slow + by_case["tc-017"]["checks"] if not c["passed"]),
              str([c["title"] for c in slow + by_case["tc-017"]["checks"] if not (c["expected"] and c["seen"])]))
        check("every wrong web check has a picture taken at that moment", all(c["image"] and (root / c["image"]).exists() for c in slow),
              str([c["image"] for c in slow]))
        shot = root / slow[0]["image"] if slow and slow[0]["image"] else None
        pixel = png_pixel(shot, 460, 30) if shot and shot.exists() else None
        check("area listed in screenshot_hide is covered in the picture (not the green secret box)",
              pixel is not None and pixel[1] < 150 and pixel[0] > 150, str(pixel))
        check("tc-025: script that checks 'not shown' / uses ctx.page is refused before running, with the rule broken",
              "vi phạm quy tắc" in by_case["tc-025"]["reason"] and "KHÔNG hiện" in by_case["tc-025"]["reason"]
              and "ctx.page" in by_case["tc-025"]["reason"] and not by_case["tc-025"]["checks"], by_case["tc-025"]["reason"])
        check("tc-026: a manual check never lets the case say Đạt, and the reason names it",
              "KIỂM TAY" in by_case["tc-026"]["reason"] and "không gửi yêu cầu nào" in by_case["tc-026"]["reason"]
              and by_case["tc-026"]["videos"], by_case["tc-026"]["reason"])
        sai3 = [c for c in by_case["tc-017"]["checks"] if c["title"].startswith("SAI 3")]
        check("manual check with a wrong thing seen becomes a failed main check", sai3 and not sai3[0]["passed"] and sai3[0]["seen"], str(sai3))
        strict = by_case["tc-017"]["checks"]
        # Lớp chặn: hàm kiểm nào của thư viện cũng phải có mặt trong ca "mọi ý phải SAI" (thêm hàm mới mà quên bài thử ngược thì FAIL ở đây)
        import re as _re
        lib = Path(__file__).resolve().parents[1] / "test_automation"
        names = sorted({m for f in lib.glob("*.py") for m in _re.findall(r"\n    def (check_[a-z_]+)\(", f.read_text(encoding="utf-8"))})
        must_fail = CASES["tc-017"][1] + CASES["tc-022"][1]
        missing = [n for n in names if f"ctx.{n}(" not in must_fail]
        check(f"every check function ({len(names)}) has a must-fail case", not missing and len(names) >= 13, str(missing))
        check("tc-017: all 27 strict checks report wrong things as wrong", len(strict) == 27 and not any(c["passed"] for c in strict),
              str([c["title"] for c in strict if c["passed"]]))
        for name, words in (("tc-018", "Có 2 nút 'Xem'"), ("tc-019", "danh sách rỗng"), ("tc-020", "Từ chối tải tệp"), ("tc-021", "không xác định được"),
                            ("tc-024", "tự ẩn trước lúc kiểm")):
            check(f"{name} says why there is no verdict", words in by_case[name]["reason"], by_case[name]["reason"])
        for name, kind in (("tc-002", "not_found"), ("tc-003", "test_data_missing"), ("tc-004", "not_found"), ("tc-010", "failure_cap"),
                           ("tc-014", "not_found"), ("tc-018", "ambiguous"), ("tc-019", "precondition"), ("tc-020", "download_not_allowed")):
            check(f"{name} has diagnosis {kind}", by_case[name].get("diagnosis", {}).get("kind") == kind, str(by_case[name].get("diagnosis")))
        check("passed and failed cases have no diagnosis", not by_case["tc-005"]["diagnosis"] and not by_case["tc-006"]["diagnosis"])
        check("tc-010 (wrong-password cap) says stop, do not re-run", by_case["tc-010"]["diagnosis"].get("permission") == diagnose.STOP)
        check("draft script carries a note", any("bản nháp" in n for n in by_case["tc-008"]["notes"]), str(by_case["tc-008"]["notes"]))
        lab_api = [a for a in by_case["tc-015"]["apis"] if a["url"].startswith("/api/products?")]
        check("run records the API a case triggered, field names and types only",
              len(lab_api) == 1 and lab_api[0]["status"] == 200 and "items.*.price: int" in (lab_api[0]["shape"] or []), str(by_case["tc-015"]["apis"])[:400])
        for name in ("tc-011", "tc-012", "tc-015", "tc-016", "tc-023"):   # in ý sai để dễ sửa khi hàm web/api hỏng
            wrong = [c for c in by_case[name].get("checks", []) if not c.get("passed", True)]
            if wrong:
                print(f"    {name} ý sai: {wrong}")
        t1 = by_case["tc-001"]
        check("tc-001 has a red-box screenshot with caption", len(t1["error_images"]) == 1 and "bước 2" in next(iter(t1["error_image_captions"].values()), ""))
        check("red-box image file exists", (root / t1["error_images"][0]).exists())
        check("tc-007 removed the invalidated session file", not session.session_file(cfg, "P2").exists())
        check("tc-005 has a green/red check image (-kiem)", any("-kiem" in a for a in by_case["tc-005"]["images"]), str(by_case["tc-005"]["images"]))
        ffmpeg_ok = not context_module.Context._warned_no_ffmpeg   # thư viện tự ghi nhận khi thiếu ffmpeg của Playwright
        if ffmpeg_ok:
            check("tc-001 (minor fail) keeps its video", len(by_case["tc-001"]["videos"]) == 1 and (root / by_case["tc-001"]["videos"][0]).exists(), str(by_case["tc-001"]["videos"]))
        else:
            print("  [SKIP] video check: ffmpeg of Playwright is not installed")
        check("tc-005 (pass) has no kept video", by_case["tc-005"]["videos"] == [])
        check("tc-010 stopped at the cap of 9 consecutive failures", "trần 9" in by_case["tc-010"]["reason"], by_case["tc-010"]["reason"])
        check("counter file says 9", failure_counter.read(cfg)["consecutive_failures"] == 9, str(failure_counter.read(cfg)))
        check("tc-001 still has its session file", session.session_file(cfg, "P1").exists())

        print("4. Session check before running")
        exit_code = runner.main(["--project", "demo", "--case-id", "feature/tc-007"])
        check("expired/missing session stops the run (exit 3)", exit_code == results.EXIT_SESSION, str(exit_code))

        print("5. Run record, report page, bug page")
        # Lượt smoke cũng phải có kết luận: dựng kết luận mẫu, liệt kê đúng các case chưa có kết quả mà bộ kiểm báo.
        smoke_conclusion = {"headline": "Chưa nhận bản 9.9.9 vì case số 1 còn lỗi đã biết và 4 case chưa có kết luận.",
                            "passed": ["Các case có kết luận Đạt trong lượt này."], "not_tested": [], "risks": [],
                            "suggestion": "Chạy lại các case chưa có kết luận sau khi có phiên đăng nhập mới."}
        for _ in range(3):
            try:
                run_record = report.add_run(cfg, "smoke", "9.9.9", data["results"], sources=[str(result_files[-1].relative_to(root))],
                                            status_override={"1": "Đạt kèm lỗi đã biết"}, bug={"1": ["BUG-001"]}, conclusion=smoke_conclusion)
                break
            except report.ConclusionError as error:
                missing = re.findall(r"([A-Z]+-\d+) đang `([^`]+)` nhưng không được nêu", str(error))
                if not missing:
                    raise
                for code, status in missing:
                    smoke_conclusion["not_tested"].append({"cases": code, "status": status,
                                                           "reason": "Ca mẫu của bài tự kiểm chưa có kết luận trong lượt chạy giả."})
        check("run with a failed case is recorded as reject build", run_record["verdict"] == report.REJECT_BUILD, run_record["verdict"])
        check("run number and history", run_record["number"] == 1 and len(report.read_results_data(cfg, "smoke")["runs"]) == 1)
        md = (project / "smoke-ket-qua.md").read_text(encoding="utf-8")
        page = (project / "smoke-ket-qua.html").read_text(encoding="utf-8")
        check("report md has the 3 expected columns", "| Các bước |" in md and "Kết quả mong đợi" in md and "Kết quả thực tế" not in md)
        check("report html shows the red-box caption", "Lỗi ở bước 2: thanh điều hướng hiện chữ DEFAULT" in page)
        check("report html has drag/scroll helper", "scrollLeft" in page)
        check("report links the bug page", "BUG-001.html" in page)
        try:
            report.add_run(cfg, "feature", "9.9.9", data["results"], status_override={"6": "Bị chặn"}, bug={"1": ["BUG-001"]}, blocked_by={"6": ["BUG-001"]})
            refused = False
        except report.ConclusionError:
            refused = True
        check("a feature run without a conclusion is not recorded", refused and not (project / "run-results" / "feature.json").exists())
        feature_table = report.read_table(cfg, "feature")
        feature_status = {}
        for result in data["results"]:
            feature_status[result["case_id"].partition("/")[2].upper()] = "Chưa chạy" if result["verdict"] == results.NO_SCRIPT else result["verdict"]
        # tc-006 và tc-013 (ca cố ý Không đạt) ghi là Bị chặn để lượt này ra "chưa chạy hết", không phải "trả bản"
        for number in ("6", "13", "17", "22"):
            feature_status[[b["id"] for b in feature_table if b["number"] == number][0]] = "Bị chặn"
        pending = [(b["id"], feature_status.get(b["id"], "Chưa chạy")) for b in feature_table if feature_status.get(b["id"], "Chưa chạy") not in report.HAS_VERDICT]
        feature_conclusion = {
            "headline": "Chưa thể nhận bản 9.9.9: có ca Không đạt và có ca chưa có kết quả, nêu từng ca bên dưới.",
            "passed": ["Các ca Đạt chạy trọn, đã kiểm trên giao diện giả của bài tự kiểm."],
            "not_tested": [{"cases": code, "status": status, "reason": "Ca này chưa có kết luận trong bài tự kiểm vì script lỗi, quá hạn hoặc bị chặn."} for code, status in pending],
            "risks": [{"title": "Kết quả chỉ trên giao diện giả", "detail": "Đây là bài tự kiểm thư viện, không phản ánh hệ thống thật; không dùng để quyết nhận hay trả bản."}],
            "suggestion": "Đề xuất chỉ dùng bài này để kiểm thư viện; quyết nhận hay trả bản là việc của người kiểm thử.",
        }
        feature_run = report.add_run(cfg, "feature", "9.9.9", data["results"], status_override={"6": "Bị chặn", "13": "Bị chặn", "17": "Bị chặn", "22": "Bị chặn"}, bug={"1": ["BUG-001"]},
                                     blocked_by={"6": ["BUG-001"], "13": ["BUG-001"], "17": ["BUG-001"], "22": ["BUG-001"]}, conclusion=feature_conclusion)
        feature_page = (project / "feature" / "ket-qua-test-case.html").read_text(encoding="utf-8")
        check("feature page lists every test case of the feature", feature_page.count("<tr><td class=\"nw\">TC-") >= 10, str(feature_page.count("<tr><td class=\"nw\">TC-")))
        check("feature page shows blocked-by link and bug table", "Bị chặn bởi" in feature_page and "Bug đã mở" in feature_page)
        check("feature run verdict is 'not all run' (blocked and no-verdict cases remain)", feature_run["verdict"] == report.NOT_ALL_RUN, feature_run["verdict"])
        bug_html = project / "feature" / "bug" / "BUG-001.html"
        check("bug page built", bug_html.exists() and "Sao chép" in bug_html.read_text(encoding="utf-8"))
        print("5b. Summary report (test summary, reviewer form, stale decision)")
        from test_automation import summary_report

        model = summary_report.build_model(cfg)
        pages = summary_report.render_pages(cfg)
        md_path, html_path = summary_report.page_paths(cfg)
        check("summary picks the build of the newest run", model["build"] == "9.9.9" and set(model["based_on"]) == {"smoke", "feature"}, str(model.get("based_on")))
        check("summary writes an md and an html page", set(pages) == {md_path, html_path})
        summary_html, summary_md = pages[html_path], pages[md_path]
        check("summary html has the reviewer form, download button and print button",
              'data-k="approver.decision"' in summary_html and "Tải file duyệt" in summary_html and "In / Lưu PDF" in summary_html and "window.print" in summary_html)
        check("summary html embeds the run numbers the decision is based on", '"based_on"' in summary_html and '"smoke": 1' in summary_html)
        check("summary md shows empty reviewer fields before any decision", "(chưa điền)" in summary_md and "Duyệt build" in summary_md)
        approval = {"approvals": [{"build": "9.9.9", "based_on": model["based_on"], "approver": {"name": "Người duyệt thử", "decision": "Nhận có điều kiện", "conditions": "Sửa BUG-001", "date": "2026-01-01"}}]}
        summary_approval = project / summary_report.APPROVAL_FILE
        summary_approval.write_text(json.dumps(approval), encoding="utf-8")
        recorded_md = summary_report.render_pages(cfg)[md_path]
        check("a decision for the same runs is shown and still valid", "Người duyệt thử" in recorded_md and "Còn hiệu lực" in recorded_md)
        approval["approvals"][0]["based_on"] = dict(model["based_on"], smoke=0)
        summary_approval.write_text(json.dumps(approval), encoding="utf-8")
        check("a decision made before a newer run is marked stale", "Đã lỗi thời" in summary_report.render_pages(cfg)[md_path])
        approval["approvals"][0]["build"] = "8.8.8"
        summary_approval.write_text(json.dumps(approval), encoding="utf-8")
        other_md = summary_report.render_pages(cfg)[md_path]
        check("a decision for another build is only listed as history", "Các lần duyệt khác" in other_md and "Còn hiệu lực" not in other_md)
        lk = summary_report.Linker(cfg, model)
        check("summary: a TC code in a feature suite links to its row", "feature/test-case.md#tc-001" in lk.link("Xem TC-001.", "md", "feature"), lk.link("Xem TC-001.", "md", "feature"))
        check("summary: a smoke code links to the original test case", "feature/test-case.md#tc-" in lk.link("SM-01", "md", "smoke"))
        check("summary: a bug code links to its file", "feature/bug/BUG-001.md" in lk.link("BUG-001", "md", "smoke"))
        check("summary: an unknown code stays plain text", lk.link("TC-999", "md", "feature") == "TC-999")
        check("summary: a TC code in smoke text links only after a feature name",
              "feature/test-case.md#tc-002" in lk.link("Ở feature TC-002", "md", "smoke") and lk.link("Xem TC-002", "md", "smoke") == "Xem TC-002")
        check("summary: html links are escaped and point to html pages", lk.link("a<b TC-001", "html", "feature") == 'a&lt;b <a href="feature/test-case.html#tc-001">TC-001</a>', lk.link("a<b TC-001", "html", "feature"))
        check("summary: the bug table links every case that found the bug", "feature/test-case.md#tc-" in summary_md and "[BUG-001](feature/bug/BUG-001.md)" in summary_md)
        summary_approval.unlink()
        base_md = summary_report.render_pages(cfg)[md_path]
        check("summary without a milestone says not recorded, and without a test plan has no plan check",
              "| Sprint / Release | (chưa ghi) |" in base_md and "Đối chiếu tiêu chí kết thúc" not in base_md, base_md[:900])
        summary_report.save_milestone(cfg, "9.9.9", "Sprint 12")
        plan_file = project / summary_report.PLAN_INFO
        plan_file.write_text(json.dumps({"ti_le_dat": "100%", "bug_nghiem_trong": "0", "bug_lon": "1", "tc_bat_buoc": "Tất cả",
                                         "regression_tang": "Tầng 1", "han_nop": "2000-01-01"}, ensure_ascii=False), encoding="utf-8")
        plan_pages = summary_report.render_pages(cfg)
        plan_md, plan_html = plan_pages[md_path], plan_pages[html_path]
        check("summary shows the milestone of the build", "| Sprint / Release | Sprint 12 |" in plan_md and "Sprint 12" in plan_html)
        check("summary compares with the test plan exit criteria (pass rate below 100% is not met)",
              "Đối chiếu tiêu chí kết thúc trong test plan" in plan_md and "| Tỉ lệ test case Đạt tối thiểu | 100% |" in plan_md
              and "Chưa đạt |" in plan_md.split("Tỉ lệ test case Đạt tối thiểu")[1].splitlines()[0], plan_md[plan_md.find("Đối chiếu"):][:900])
        check("plan check: open bug counts by severity and due date",
              "| Bug mức Nghiêm trọng còn mở tối đa | 0 | 0 | Đạt |" in plan_md and "| Hạn nộp | 2000-01-01 |" in plan_md and "Trễ hạn" in plan_md, plan_md[plan_md.find("Đối chiếu"):][:900])
        check("plan check: text criteria are left to the approver", "| Test case bắt buộc chạy | Tất cả |" in plan_md and "Người duyệt đánh giá" in plan_md)
        check("plan check is on the html page too", "Đối chiếu tiêu chí kết thúc trong test plan" in plan_html and "Trễ hạn" in plan_html)
        plan_file.unlink()
        (project / summary_report.MILESTONE_FILE).unlink()
        check("md of the summary is not converted as a plain document", md_path not in docs_pages.collect_sources("demo"))
        print("6. Docs pages (markdown to HTML)")
        sample = Path(root / "docs-sample")
        sample.mkdir()
        other = sample / "other.md"
        other.write_text("# Other", encoding="utf-8")
        md = chr(10).join([
            "# Title", "", "<!-- hidden", "comment -->", "",
            "Text with **bold**, `code <b>`, [link](other.md#x) and [web](https://example.com/a).", "",
            '<a id="tc-001"></a>', "",
            "| A | B | C | D | E | F |", "|---|---|---|---|---|---|",
            '| <a id="r1"></a>1 | Đạt | x' + chr(92) + '|y | Không đạt | | z<br>w |', "",
            "- one", "  - nested", "- two", "", "1. first", "2. second", "", "> note"])
        body, title, heads = docs_pages.render_markdown(md, sample / "a.md", {other.resolve()})
        check("docs: title found", title == "Title", title)
        check("docs: md link to a converted file becomes .html", 'href="other.html#x"' in body, body[:300])
        check("docs: web link kept, inline code escaped", 'href="https://example.com/a"' in body and "<code>code &lt;b&gt;</code>" in body)
        check("docs: comment hidden, anchor kept", "hidden" not in body and '<a id="tc-001"></a>' in body)
        check("docs: wide table (6 cols) with status badges and escaped pipe", 'class="wrap lon"' in body and 'class="badge ok">Đạt' in body and 'class="badge bad">Không đạt' in body and "x|y" in body)
        check("docs: nested list and ordered list", body.count("<ul>") == 2 and "nested" in body and "<ol>" in body and body.count("<li id=") >= 4, body[-300:])
        print("7. Line anchors, code links, sync freshness, offline fonts")
        srs_dir = root / "srs" / "demo"
        srs_dir.mkdir(parents=True)
        (srs_dir / "feature.md").write_text(chr(10).join(["# SRS", "", "| Mã | Nội dung |", "|---|---|", "| `DEMO-S01-AC01` | Mở form |", "| `DEMO-R01` | Quy tắc |"]) + chr(10), encoding="utf-8")
        (project / "feature" / "checklist.md").write_text("# Checklist" + chr(10) + chr(10) + "- Theo S01-AC01 và R01, xem [SRS](../../../srs/demo/feature.md#L5)" + chr(10), encoding="utf-8")
        changed, _ = docs_pages.sync("demo")
        check("sync writes pages on first run", len(changed) > 0, str(changed))
        srs_html = (srs_dir / "feature.html").read_text(encoding="utf-8")
        check("SRS table rows have line anchors", 'id="L5"' in srs_html and 'id="L6"' in srs_html)
        checklist_html = (project / "feature" / "checklist.html").read_text(encoding="utf-8")
        check("requirement codes link to the SRS row", 'class="ma" href="../../../srs/demo/feature.html#L5">S01-AC01</a>' in checklist_html, checklist_html[-400:])
        check("md link with #L anchor points to the html page", 'feature.html#L5">SRS</a>' in checklist_html)
        check("the defining cell does not link to itself", 'class="ma"' not in srs_html)
        changed_again, _ = docs_pages.sync("demo", write=False)
        check("second sync finds nothing stale (pages are idempotent)", changed_again == [], str(changed_again))
        (srs_dir / "feature.md").write_text((srs_dir / "feature.md").read_text(encoding="utf-8") + "- thêm" + chr(10), encoding="utf-8")
        check("editing the md makes the check report a stale page", len(docs_pages.sync("demo", write=False)[0]) > 0)
        idx = (project / "index.html").read_text(encoding="utf-8")
        check("nav: index has the top menu and back-to-top", 'class="dh"' in idx and 'id="dh-top"' in idx and idx.count("<!--dh-->") == 1)
        check("nav: feature page has back link to its card, breadcrumb and tabs", 'href="../index.html#tn-feature"' in checklist_html and "dh-crumb" in checklist_html and "dh-tabs" in checklist_html, checklist_html[:1200])
        check("nav: the SRS page of a feature also has the bar", "dh-back" in srs_html)
        check("nav: bar is inserted once (idempotent)", checklist_html.count("<!--dh-->") == 1 and srs_html.count("<!--dh-->") == 1)
        fonts = root / "docs" / "thuong-hieu" / "fonts"
        fonts.mkdir(parents=True)
        (fonts / "Fraunces-roman-latin.woff2").write_bytes(b"x")
        (fonts / "fonts.json").write_text('[{"family": "Fraunces", "weight": "400 700", "style": "normal", "file": "Fraunces-roman-latin.woff2", "unicode_range": "U+0000-00FF", "subset": "latin"}]', encoding="utf-8")
        check("local font files replace Google Fonts", "@font-face" in theme.font_head(srs_dir) and "googleapis" not in theme.font_head(srs_dir))
        print("8. Brand config (logo)")
        check("no logo file yet: no brand block", theme.brand_html() == "")
        (root / "docs" / "thuong-hieu" / "logo-khac.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
        (root / "docs" / "thuong-hieu" / "brand.json").write_text('{"name": "Công ty Khác", "logo": "docs/thuong-hieu/logo-khac.svg"}', encoding="utf-8")
        block = theme.brand_html()
        check("repo-wide brand.json sets name and logo (svg)", 'alt="Công ty Khác"' in block and "data:image/svg+xml;base64," in block, block[:120])
        check("the summary report never shows the logo, even when a logo is configured", 'class="brand"' not in summary_report.render_pages(cfg)[summary_report.page_paths(cfg)[1]]
              and 'class="brand"' in report.render_pages(cfg, "smoke")[report.page_files(cfg, "smoke")[1]])
        (project / "brand.json").write_text('{"logo_enabled": false}', encoding="utf-8")
        check("project brand.json can switch the logo off", theme.brand_html("demo") == "" and theme.brand_html() != "")
        (project / "brand.json").write_text("not json", encoding="utf-8")
        check("a broken brand file falls back safely", theme.brand_html("demo") != "")
        (project / "brand.json").unlink()
        print("8b. English page frame (project written in English)")
        check("en frame: a Vietnamese project keeps its pages unchanged", khung_en.translate(project / "feature" / "test-case.html", "<h2>Kết luận</h2> Đạt") == "<h2>Kết luận</h2> Đạt")
        en_page = khung_en.english_text('<html lang="vi"><h2>2. Kết luận</h2><td>Đạt</td><td>Cao</td> | Mở trang khi chưa đăng nhập | Tổng 3 test case của 1 tính năng: 3 đã có kết luận (100%), trong đó 2 Đạt, 0 Đạt kèm lỗi, 1 Không đạt;')
        check("en frame: labels, values and counted sentences become English", 'lang="en"' in en_page and "2. Conclusion" in en_page and "<td>Passed</td><td>High</td>" in en_page
              and "In total 3 test cases" in en_page, en_page)
        check("en frame: short words inside requirement text are not translated word by word", "Mở trang khi chưa đăng nhập" in en_page, en_page)
        suite_page = khung_en.english_text('<html lang="vi"><title>Kết quả Smoke test demo</title><p class="eyebrow">Kết quả chạy smoke test</p>'
                                           '<a>Bộ smoke test</a><b>Kết quả smoke</b><a>Kết quả regression tầng 2</a><div>5 case chọn từ các test case</div>'
                                           '<div>Chưa có lượt chạy ghi lại</div><li>Chưa có bug</li><h1>Kết quả Regression Tầng 1 demo</h1>')
        check("en frame: smoke and regression page labels become English", khung_en.leftover(suite_page) == [], str(khung_en.leftover(suite_page)))
        check("en frame: leftover() finds Vietnamese left on a page", khung_en.leftover("ok <b>Chưa dịch</b>") != [] and khung_en.leftover("all English") == [])
        print("9. New project and other machines")
        (project / "ten-tinh-nang.json").write_text('{"feature": "Tính năng mẫu"}', encoding="utf-8")
        check("feature display names come from the project's own file",
              report.feature_names("demo") == {"feature": "Tính năng mẫu"} and report.suite_title("feature", "demo") == "Test case Tính năng mẫu")
        check("a feature that is not listed shows its folder name", report.suite_title("khac", "demo") == "Test case khac")
        stub = {"env_prefix": "X", "default_url": "<địa chỉ>", "login": {"id_labels": ["<nhãn>"], "session_minutes": "<số>", "login_api": "/api/ok"}}
        check("config placeholders are found by key", config._placeholder_keys(stub) == ["default_url", "login.id_labels[0]", "login.session_minutes"],
              str(config._placeholder_keys(stub)))
        no_cap = config.Config("demo", {"env_prefix": "X", "default_url": "http://x", "login": {
            "id_labels": ["a"], "button_labels": ["b"], "login_api": "/a", "session_check_api": "/b", "session_minutes": 1}}, {})
        check("no cap in the config: deliberate wrong input is refused, no default number",
              no_cap.max_consecutive_failures is None and failure_counter.refusal_reason(no_cap) == failure_counter.NO_CAP)
        check("unknown lockout: the refusal tells the AI exactly what to ask the tester",
              "Nhập sai mật khẩu nhiều lần có bị khóa không" in failure_counter.NO_CAP and "lockout: false" in failure_counter.NO_CAP)
        content, integrity = docs_pages.split_srs_errors(["bằng chứng: BỘ KIỂM ĐÃ BỊ SỬA RỒI COMMIT trên máy này (x): khác bản gốc trên GitHub",
                                                   "bằng chứng: dòng 9 X-R01: \"Please fill out this field.\" KHÔNG có trên màn hình"])
        check("overview red box: checker-differs-from-GitHub is reported apart from SRS text errors",
              len(integrity) == 1 and len(content) == 1 and "Please fill" in content[0])
        no_lock = config.Config("demo", {"env_prefix": "X", "default_url": "http://x", "login": {
            "id_labels": ["a"], "button_labels": ["b"], "login_api": "/a", "session_check_api": "/b", "session_minutes": 1,
            "lockout": False}}, {})
        check("tester confirmed no lockout (lockout: false): wrong input allowed without a cap or a question",
              no_lock.lockout is False and failure_counter.refusal_reason(no_lock) is None)
        fake_table = [{"number": "1", "id": "TC-001"}, {"number": "2", "id": "TC-002"}, {"number": "3", "id": "TC-003"}]
        fake_results = {"1": {"status": "Đạt"}, "2": {"status": "Bỏ qua"}, "3": {"status": "Chưa chạy"}}
        good = {"headline": "Chưa thể nhận bản này: 1 trong 3 case đã Đạt, 2 case chưa có kết quả như nêu bên dưới.",
                "passed": ["TC-001 đăng nhập đúng vào được Danh sách việc"],
                "not_tested": [{"cases": "TC-002", "status": "Bỏ qua", "reason": "Bước làm của ca này làm hệ thống chặn đăng nhập, người kiểm thử tự làm."},
                               {"cases": "TC-003", "status": "Chưa chạy", "reason": "Chưa có script vì chưa rõ màn hình hiện lúc hết hạn phiên."}],
                "risks": [{"title": "Phiên hết hạn chưa kiểm", "detail": "Người dùng để yên lâu có thể bị đưa về form đăng nhập giữa lúc làm việc; chưa kiểm."}],
                "suggestion": "Đề xuất chạy lại TC-003 khi có câu trả lời của BA; nhận hay trả bản do người kiểm thử quyết."}
        check("a complete conclusion passes the validator", report.validate_conclusion("feature", fake_table, fake_results, good) == [],
              str(report.validate_conclusion("feature", fake_table, fake_results, good)))
        check("a feature run without a conclusion is refused", len(report.validate_conclusion("feature", fake_table, fake_results, None)) == 1)
        vague = dict(good, headline="Chưa thể nhận bản này vì còn một số lỗi và nhiều case chưa chạy xong.")
        check("vague wording is refused", any("chung chung" in x for x in report.validate_conclusion("feature", fake_table, fake_results, vague)))
        missing = dict(good, not_tested=good["not_tested"][:1])
        check("a case without a result must be listed", any("TC-003" in x for x in report.validate_conclusion("feature", fake_table, fake_results, missing)))
        wrong = dict(good, not_tested=[dict(good["not_tested"][0], status="Chưa chạy"), good["not_tested"][1]])
        check("the listed status must match the real status", any("TC-002" in x for x in report.validate_conclusion("feature", fake_table, fake_results, wrong)))
        check("a smoke run without a conclusion is refused too", len(report.validate_conclusion("smoke", fake_table, fake_results, None)) == 1)
        manual_dir = root / "testing" / "demo-manual"
        manual_dir.mkdir(parents=True)
        (manual_dir / "auto-config.json").write_text(json.dumps({"env_prefix": "M", "default_url": "http://127.0.0.1:1",
                                                                  "login": {"mode": "manual", "session_check_api": "/api/me", "session_minutes": 10}}), encoding="utf-8")
        manual_cfg = config.load("demo-manual")
        check("manual-login project needs only the session check, no form labels", manual_cfg.login_mode == "manual" and manual_cfg.id_labels == [])
        (manual_dir / "auto-config.json").write_text(json.dumps({"env_prefix": "M", "default_url": "http://127.0.0.1:1", "login": {"mode": "manual"}}), encoding="utf-8")
        try:
            config.load("demo-manual")
            missing_keys = False
        except config.ConfigError as error:
            missing_keys = "session_check_api" in str(error)
        check("manual-login config still requires the session check keys", missing_keys)
        check("run banner names project and address", "demo" in config.load("demo").banner() and "127.0.0.1" in config.load("demo").banner())
        video_html = bug_page._images_in_line("- Video: evidence/demo/chay-test/video/khong-co-tren-may-nay.webm", str(project))
        check("bug page embeds a video even when the file is not on this machine", "<video" in video_html, video_html[:80])
        # chặn kết luận không có cơ sở
        check("constant check is found", results.constant_checks('ctx.check_main("a", True)\nctx.check_main("b", x or True)\nctx.check_main("c", x == 1)') == [1, 2])
        fake = results.CaseResult(case_id="x/tc-1")
        fake.checks.append(results.Check("main", "Bước 2: hiện “Enter your email address.”", True, "", [], "", ""))
        fake.compute_verdict()
        results.guard_verdict(fake, "ctx.check_text('Enter your email address.')", "Hiện `Enter your email address.` và `Enter your password.`")
        check("pass without checking an expected text gives no verdict", fake.verdict == results.NO_VERDICT and "Enter your password." in fake.reason, fake.reason)
        fake2 = results.CaseResult(case_id="x/tc-2")
        fake2.checks.append(results.Check("main", "ok", True, "", [], "", ""))
        fake2.compute_verdict()
        results.guard_verdict(fake2, "ctx.check_main('ok', True)", "")
        check("constant check gives no verdict", fake2.verdict == results.NO_VERDICT, fake2.reason)
        try:
            report.add_run(cfg, "smoke", "9.9.8", [], status_override={"1": "Đạt"}, conclusion=smoke_conclusion)
            refused = False
        except ValueError:
            refused = True
        check("overriding a case to Đạt by hand is refused", refused)
        bad = report.validate_conclusion("x", [{"number": "1", "id": "TC-001"}, {"number": "2", "id": "TC-002"}],
                                         {"1": {"status": "Không đạt"}, "2": {"status": "Đạt"}},
                                         {"headline": "TC-001 Đạt và 2 ca Đạt trong lượt chạy build thử nghiệm này.", "passed": [],
                                          "not_tested": [], "risks": [], "suggestion": "Nhận build sau khi Dev xác nhận lại."})
        check("conclusion numbers must match recorded results", sum("máy" in x for x in bad) == 2, str(bad))
    finally:
        server.shutdown()
        shutil.rmtree(root, ignore_errors=True)
    print("\nRESULT:", "ALL OK" if not FAILED else f"{len(FAILED)} FAILED: {FAILED}")
    if not FAILED:   # ghi bản Playwright đã qua bài tự kiểm trên máy này: bộ chạy nhắc khi bản đang cài khác bản này
        from test_automation import diagnose as _diagnose
        _diagnose.mark_version_checked(HERE.parent.parent)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
