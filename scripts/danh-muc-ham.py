#!/usr/bin/env python3
"""Sinh danh mục hàm `ctx` cho AI đọc khi viết script ca (từ docstring của thư viện, không cần Playwright).

    python -X utf8 scripts/danh-muc-ham.py           # ghi lại danh mục
    python -X utf8 scripts/danh-muc-ham.py --check   # chỉ kiểm danh mục còn khớp code (kiem-tra-bo-nho.py gọi)

Ra: .claude/skills/chay-test-tu-dong/references/danh-muc-ham.md. Không sửa tay file đó: sửa docstring rồi chạy lại.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "scripts" / "test_automation"
OUT = ROOT / ".claude" / "skills" / "chay-test-tu-dong" / "references" / "danh-muc-ham.md"
SOURCES = [("context.py", "Context"), ("web.py", "WebActions"), ("api.py", "ApiActions")]
SKIP = {"line", "finalize_videos", "finalize_traces", "capture_error_screenshots", "verify_account_ready", "page_for", "page"}
GROUP = re.compile(r"^\s*#\s*(?:==|---)\s*(.+?)\s*(?:==|---)\s*$")

HEAD = """# Danh mục hàm `ctx` (cho AI viết script ca)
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
| Thông báo, toast chớp nhanh | `read_messages` / `watch_messages`; `check_text(..., brief=True)`; chữ chỉ hiện chốc lát (\"Đang tải…\", kể cả lúc tải lại trang): `watch_texts` + `check_seen` |\n| Nút đổi chữ hay bị vô hiệu trong lúc xử lý, bấm nhiều lần nhanh | `watch_button` + `check_seen`, `click(..., count=3)` |\n| Tải lại trang, nút Back, đọc địa chỉ | `reload`, `go_back`, `current_url` |
| Tab mới, iframe, tải tệp, rê chuột, khổ điện thoại | `expect_popup`, `new_tab`, `frame`, `expect_download`, `hover`, `set_viewport` |
| Kéo thả (thẻ sang cột khác, sắp lại thứ tự, vùng thả) | `drag`, rồi kiểm điều CÓ hiện ở chỗ mới |
| Ô/nút không có tên đọc được (chỉ có biểu tượng) | gọi bằng mã test dev gắn: `click(\"save-btn\")`, `fill(\"note-box\", …)`; mã có trên trang: `explore_page.py`, mục Mã test |
| Ca tạo dữ liệu mới (đăng ký, tạo đơn), đã được cho phép | `unique_value`, `unique_email` (không gõ cứng tên, email) |
| Trang gọi API nào, mã gì | `watch_api`, `expect_api`, `check_status` |
| Gọi API trực tiếp: đã đăng nhập / chưa đăng nhập / token | `api_get` …, `anonymous=True`, `set_api_headers` |
| Kiểm nội dung, hợp đồng (kiểu dữ liệu), header, phân trang API | `check_json`, `check_types`, `check_header`, `api_get_all` |
"""


def _signature(fn):
    args = fn.args
    text = ast.unparse(args)
    return re.sub(r"^self,?\s*", "", text)


def _doc(fn):
    doc = ast.get_docstring(fn) or ""
    lines = [x.strip() for x in doc.splitlines() if x.strip()]
    example = next((x[len("Ví dụ:"):].strip() for x in lines if x.startswith("Ví dụ:")), "")
    summary = " ".join(x for x in lines if not x.startswith("Ví dụ:"))
    return summary, example


def collect():
    groups = []   # [(tên nhóm, [dòng])]
    for file_name, class_name in SOURCES:
        src = (LIB / file_name).read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src)
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef) or fn.name.startswith("_") or fn.name in SKIP:
                continue
            group = "Lõi"
            for i in range(fn.lineno - 2, cls.lineno - 1, -1):
                m = GROUP.match(lines[i])
                if m:
                    group = m.group(1)
                    break
            title = f"{group[:1].upper() + group[1:]} (`{file_name}`)"
            if not groups or groups[-1][0] != title:
                groups.append((title, []))
            summary, example = _doc(fn)
            row = f"- `ctx.{fn.name}({_signature(fn)})`: {summary}"
            if example:
                row += f" Ví dụ: {example}"
            groups[-1][1].append(row)
        module = file_name[:-3]
        for fn in tree.body:   # hàm dùng ngoài ctx (đổi số, đọc JSON)
            if isinstance(fn, ast.FunctionDef) and not fn.name.startswith("_") and ast.get_docstring(fn):
                summary, example = _doc(fn)
                groups.append((f"Hàm phụ (`{file_name}`)", [])) if groups[-1][0] != f"Hàm phụ (`{file_name}`)" else None
                groups[-1][1].append(f"- `{fn.name}({_signature(fn)})` (nhập: `from test_automation.{module} import {fn.name}`): {summary} Ví dụ: {example}")
    out = [HEAD]
    for title, rows in groups:
        out.append(f"\n## {title}\n" + "\n".join(rows) + "\n")
    return "".join(out)


def main(argv):
    text = collect()
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if "--check" in argv:
        if current != text:
            print("Danh mục hàm cũ hơn code thư viện. Chạy: python -X utf8 scripts/danh-muc-ham.py")
            return 1
        print("Danh mục hàm khớp code.")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"Đã ghi {OUT.relative_to(ROOT).as_posix()} ({text.count(chr(10) + '- `')} hàm).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
