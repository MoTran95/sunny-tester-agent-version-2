"""Khám phá một trang để viết test case và script ca: trang gọi API nào, có ô/nút/bảng nào, tên nào trùng, khổ điện thoại mất gì.

CHỈ ĐỌC: mở trang bằng phiên đã lưu (hoặc không đăng nhập), không bấm, không điền, không gửi yêu cầu nào ngoài những gì trang tự gửi.
Không in giá trị: không in chữ trong ô, không in giá trị JSON (chỉ tên trường và kiểu), không in đoạn văn trên trang;
tên phần tử và thông báo được che chuỗi giống mật khẩu, token, email trước khi in.
Lệnh: `python -X utf8 scripts/explore_page.py <đường-dẫn> --account <mã> | --no-login [--wait-text "..."]`
"""
import argparse
import json
import re
import time
from urllib.parse import parse_qsl, urlparse

from . import config, session
from .web import _JS_MESSAGES, _MESSAGE_SELECTOR, _VIEWPORTS, WebActions

_SECRET_KV = re.compile(r"(?i)\b(mật khẩu|mat khau|password|passwd|pwd|token|secret|api[_-]?key)(\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|\S+)")
_BEARER = re.compile(r"(?i)\bbearer\s+[\w\-.~+/=]+")
_JWT = re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+")
_LONG_TOKEN = re.compile(r"(?<![\w-])(?=[A-Za-z0-9+/=_-]*\d)(?=[A-Za-z0-9+/=_-]*[a-z])(?=[A-Za-z0-9+/=_-]*[A-Z])[A-Za-z0-9+/=_-]{32,}(?![\w-])")
_EMAIL = re.compile(r"([\w.+-])[\w.+-]*@([\w-]+(?:\.[\w-]+)+)")

_LINE = re.compile(r'^(\s*)- (\w+)(?: "((?:[^"\\]|\\.)*)")?')
_FIELDS = ("textbox", "searchbox", "combobox", "spinbutton", "checkbox", "radio", "switch", "slider")
_CLICKS = ("button", "link", "tab", "menuitem")
_AREAS = ("navigation", "region", "form", "dialog", "alertdialog", "main", "complementary", "banner", "contentinfo", "search")
_MAX_SHAPE = 25

_JS_TABLES = """() => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  return [...document.querySelectorAll('table, [role=table], [role=grid]')].filter(visible).map((t, i) => {
    const name = t.getAttribute('aria-label') || clean(t.querySelector('caption')?.innerText) || '';
    const heads = [...t.querySelectorAll('th, [role=columnheader]')].map(h => clean(h.innerText));
    const rows = t.tagName === 'TABLE' ? [...t.querySelectorAll('tbody tr')].filter(visible).length
                                         : t.querySelectorAll('[role=row]').length - 1;
    return {index: i, name, heads, rows};
  });
}"""


def mask(text):
    """Che chuỗi giống mật khẩu, token, email trước khi in."""
    text = _SECRET_KV.sub(lambda m: f"{m.group(1)}{m.group(2)}<ẩn>", str(text))
    text = _BEARER.sub("Bearer <ẩn>", text)
    text = _JWT.sub("<ẩn>", text)
    text = _LONG_TOKEN.sub("<ẩn>", text)
    return _EMAIL.sub(lambda m: f"{m.group(1)}***@{m.group(2)}", text)


def parse_outline(outline):
    """Cây trợ năng → danh sách (vai trò, tên). Chỉ lấy vai trò và tên, bỏ chữ trong ô và đoạn văn."""
    items = []
    for line in outline.splitlines():
        m = _LINE.match(line)
        if m and m.group(2) not in ("text", "paragraph", "code", "strong", "emphasis", "generic"):
            items.append((m.group(2), (m.group(3) or "").replace('\\"', '"')))
    return items


def json_shape(data, prefix="", out=None):
    """Tên trường và kiểu của dữ liệu JSON (danh sách ghi [*], chỉ xem phần tử đầu); không lấy giá trị."""
    out = [] if out is None else out
    if len(out) >= _MAX_SHAPE:
        return out
    if isinstance(data, dict):
        if not data:
            out.append((prefix or "(gốc)", "dict rỗng"))
        for key, value in data.items():
            json_shape(value, f"{prefix}.{key}" if prefix else key, out)
    elif isinstance(data, list):
        if not data:
            out.append((prefix or "(gốc)", "list rỗng"))
        else:
            json_shape(data[0], f"{prefix}.*" if prefix else "*", out)
    else:
        out.append((prefix or "(gốc)", "None" if data is None else type(data).__name__))
    return out


def _short_url(url, base_host):
    u = urlparse(url)
    params = "&".join(f"{k}=" for k, _ in parse_qsl(u.query, keep_blank_values=True))
    host = "" if u.netloc == base_host else u.netloc
    return f"{host}{u.path}" + (f"?{params}" if params else "")


class _Explorer(WebActions):
    def __init__(self, cfg, page):
        self.cfg, self._page = cfg, page

    def page_for(self, account=None):
        return self._page


def explore(page, cfg, url, wait_text=None, seconds=15):
    """Mở `url` trên `page` (bắt API từ trước khi mở), đọc trang ở khổ máy tính rồi khổ điện thoại; trả dict kết quả khám phá."""
    x = _Explorer(cfg, page)
    x._track_network(page)
    calls = []
    page.on("response", lambda r: calls.append(r) if r.request.resource_type in ("fetch", "xhr") else None)
    start = time.monotonic()
    page.goto(url, wait_until="domcontentloaded")
    if wait_text:
        x.has_text(wait_text, seconds, match="loose")
    x.wait_settled(seconds=seconds, quiet_ms=1500)   # khám phá: chờ yên lâu hơn để bắt cả API gọi trễ
    settle = time.monotonic() - start
    hosts = {urlparse(cfg.url).netloc, urlparse(cfg.api_url).netloc}
    apis = []
    for r in calls:
        entry = {"method": r.request.method, "url": _short_url(r.url, urlparse(cfg.url).netloc), "status": r.status, "shape": None}
        if r.request.method == "GET" and urlparse(r.url).netloc in hosts and "json" in (r.headers.get("content-type") or ""):
            try:
                entry["shape"] = json_shape(r.json())
            except Exception:  # noqa: BLE001
                entry["shape"] = None
        apis.append(entry)
    items = parse_outline(x.page_outline())
    desktop = {(role, name) for role, name in items}
    tables = page.evaluate(_JS_TABLES)
    messages = [mask(m) for m in page.evaluate(f"() => ({_JS_MESSAGES})(document.body, {json.dumps(_MESSAGE_SELECTOR)})")]
    width, height = _VIEWPORTS["mobile"]
    page.set_viewport_size({"width": width, "height": height})
    x.wait_settled(seconds=5, quiet_ms=1000)
    mobile = {(role, name) for role, name in parse_outline(x.page_outline())}
    return {"url": page.url, "settle": settle, "apis": apis, "items": items, "tables": tables, "messages": messages,
            "mobile_missing": sorted(k for k in desktop - mobile if k[0] in _FIELDS + _CLICKS and k[1])}


def report(data):
    """Kết quả khám phá thành chữ để AI và tester đọc (đã che chuỗi nhạy cảm)."""
    out = [f"# Khám phá: {mask(_short_url(data['url'], urlparse(data['url']).netloc))}", f"Trang yên sau {data['settle']:.1f} giây."]
    items = [(role, mask(name)) for role, name in data["items"]]

    out.append(f"\n## API trang tự gọi ({len(data['apis'])})")
    if not data["apis"]:
        out.append("- Không có (trang không gọi API khi mở, hoặc dữ liệu nằm sẵn trong HTML).")
    for a in data["apis"]:
        out.append(f"- {a['method']} {mask(a['url'])} → {a['status']}")
        for path, kind in a["shape"] or []:
            out.append(f"    - `{path}`: {kind}")

    out.append("\n## Vùng và tiêu đề")
    for role, name in items:
        if role in _AREAS or role == "heading":
            out.append(f"- {role} “{name}”" if name else f"- {role} (không tên)")

    fields = [(r, n) for r, n in items if r in _FIELDS]
    out.append(f"\n## Ô nhập, ô chọn ({len(fields)})")
    for role, name in fields:
        out.append(f"- {role} “{name}”" if name else f"- {role} **không có tên**: ctx.fill theo nhãn không tìm được, hỏi dev thêm nhãn (label/aria-label)")

    clicks = [(r, n) for r, n in items if r in _CLICKS]
    counts = {}
    for key in clicks:
        counts[key] = counts.get(key, 0) + 1
    out.append(f"\n## Nút, liên kết, tab ({len(clicks)})")
    for (role, name), n in counts.items():
        out.append(f"- {role} “{name}”" + (f" ×{n}" if n > 1 else "") if name else f"- {role} **không có tên**")

    dup_names = {}
    for (role, name), n in counts.items():
        if name:
            dup_names.setdefault(name, []).append((role, n))
    dups = {name: roles for name, roles in dup_names.items() if sum(n for _, n in roles) > 1}
    out.append("\n## Tên trùng (ctx.click(tên) sẽ ra Không kết luận)")
    if not dups:
        out.append("- Không có.")
    for name, roles in dups.items():
        kinds = ", ".join(f"{n} {role}" for role, n in roles)
        hint = "ctx.click(tên) vẫn bấm được nếu chỉ một nút là button, nhưng ghi rõ vùng cho chắc" if len(roles) > 1 and sum(n for r, n in roles if r == "button") == 1 \
            else "tìm trong vùng: account=ctx.row(...) / ctx.card(...) / ctx.region(...) / ctx.dialog(...)"
        out.append(f"- “{name}”: {kinds}. {hint}")

    out.append(f"\n## Bảng ({len(data['tables'])})")
    for t in data["tables"]:
        out.append(f"- Bảng {t['index']}" + (f" “{mask(t['name'])}”" if t["name"] else "") + f": {t['rows']} dòng; cột: {', '.join(mask(h) for h in t['heads']) or '(không có tiêu đề cột)'}")

    out.append("\n## Thông báo đang hiện")
    out += [f"- {m}" for m in data["messages"]] or ["- Không có."]

    out.append("\n## Khổ điện thoại (375×812): ô/nút không còn thấy")
    out += [f"- {role} “{mask(name)}”" for role, name in data["mobile_missing"]] or ["- Không mất gì."]

    out.append("\n## Gợi ý gọi hàm cho script ca (xem đủ ở danh mục hàm)")
    hints = []
    for role, name in fields[:4]:
        if not name:
            continue
        if role == "combobox":
            hints.append(f'ctx.select("{name}", "<lựa chọn>")  # hoặc ctx.choose_suggestion nếu là ô gợi ý khi gõ')
        elif role in ("checkbox", "radio", "switch"):
            hints.append(f'ctx.set_checked("{name}", True)')
        else:
            hints.append(f'ctx.fill("{name}", "<giá trị>")')
    for (role, name), n in list(counts.items())[:4]:
        if name and name not in dups:
            hints.append(f'ctx.click("{name}")')
    for t in data["tables"][:1]:
        hints.append(f'ctx.read_table({json.dumps(t["name"], ensure_ascii=False) if t["name"] else t["index"]})')
    for a in data["apis"]:
        if a["method"] == "GET" and a["shape"] and a["status"] < 400:
            path = a["url"].split("?")[0]
            spec = ", ".join(f'"{p}": {k if k in ("str", "int", "float", "bool", "list", "dict") else repr(k)}' for p, k in a["shape"][:4])
            hints.append(f'ctx.check_types("Bước N: hợp đồng {path}", ctx.api_get("{path}"), {{{spec}}})')
            break
    out += [f"- `{mask(h)}`" for h in hints] or ["- (trang chưa có ô, nút hay API nào để gợi ý)"]
    out.append("\nChỉ đọc: lệnh này không bấm, không điền, không gửi yêu cầu nào; không in giá trị trong ô hay giá trị JSON.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Khám phá một trang (chỉ đọc) để viết test case và script ca")
    ap.add_argument("path", help="đường dẫn trong hệ thống, ví dụ / hoặc /orders")
    ap.add_argument("--account", help="mã tài khoản đã lưu phiên (scripts/auto_login.py)")
    ap.add_argument("--no-login", action="store_true", help="mở như người chưa đăng nhập")
    ap.add_argument("--project")
    ap.add_argument("--wait-text", help="chờ chữ này hiện trước khi đọc (trang hay 'Đang tải…')")
    args = ap.parse_args(argv)
    if re.match(r"^[A-Za-z]:[/\\]", args.path):
        print(f"Đường dẫn '{args.path}' là đường dẫn trên máy, không phải trong hệ thống: Git Bash tự đổi '/…' thành thư mục Git. "
              "Chạy từ PowerShell/Terminal, hoặc đặt MSYS_NO_PATHCONV=1 trước lệnh.")
        return 2
    if bool(args.account) == bool(args.no_login):
        print("Cần đúng một trong hai: --account <mã> hoặc --no-login")
        return 2
    try:
        cfg = config.load(args.project)
    except config.ConfigError as error:
        print(error)
        return 2
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = session.launch_browser(p, headless=True)
        width, height = _VIEWPORTS["desktop"]
        options = {"viewport": {"width": width, "height": height}}
        if args.account:
            f = session.session_file(cfg, args.account)
            if not f.exists():
                print(f"Chưa có phiên đã lưu của {args.account}. Chạy: python -X utf8 scripts/auto_login.py {args.account} --headless")
                return 3
            options["storage_state"] = str(f)
        context = browser.new_context(**options)
        if args.account and not session.is_session_valid(cfg, context):
            print(f"Phiên của {args.account} đã hết hạn. Đăng nhập lại rồi chạy tiếp.")
            return 3
        page = context.new_page()
        data = explore(page, cfg, cfg.url + (args.path if args.path.startswith("/") else "/" + args.path), args.wait_text)
        print(report(data))
        browser.close()
    return 0

