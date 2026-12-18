"""Khám phá một trang để viết test case và script ca: trang gọi API nào, có ô/nút/bảng nào, tên nào trùng, khổ điện thoại mất gì.

CHỈ ĐỌC: mở trang bằng phiên đã lưu (hoặc không đăng nhập), không điền, không gửi yêu cầu nào ngoài những gì trang tự gửi.
Chỉ bấm khi người dùng nêu tên bằng `--open`, và chỉ bấm tab, nút mở menu/popup, phần thu gọn (từ chối tên giống lưu, gửi, xóa, đặt, thanh toán).
Không in giá trị: không in chữ trong ô, không in giá trị JSON (chỉ tên trường và kiểu), không in đoạn văn trên trang;
tên phần tử và thông báo được che chuỗi giống mật khẩu, token trước khi in (email giữ nguyên).
Lệnh: `python -X utf8 scripts/explore_page.py <đường-dẫn> --account <mã> | --no-login [--wait-text "..."] [--open "<tên tab/menu>"]... [--fast]`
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


# Thứ chỉ mở thêm nội dung (tab chưa chọn, nút mở menu/popup, phần thu gọn); i = số thứ tự để bấm, null = chỉ liệt kê.
_JS_OPENABLE = """(i) => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const list = [...document.querySelectorAll('[role=tab]:not([aria-selected=true]), [aria-haspopup]:not([aria-haspopup=false]), ' +
                                             '[aria-expanded=false], details:not([open]) > summary')].filter(visible);
  if (i !== null) { list[i].click(); return null; }
  return list.map(e => ({
    kind: e.getAttribute('role') === 'tab' ? 'tab' : e.tagName === 'SUMMARY' || e.getAttribute('aria-expanded') === 'false' ? 'phần thu gọn' : 'menu/popup',
    name: clean(e.getAttribute('aria-label') || e.innerText || e.textContent)}));
}"""
# Tên giống thao tác ghi dữ liệu: --open từ chối dù phần tử trông như tab/menu.
_RISKY = re.compile(r"(?i)x[oó]a|delete|remove|g[uử]i|submit|send|l[uư]u|save|đặt (hàng|đơn|lịch|chỗ)|order|thanh to[aá]n|\bpay|checkout|(?<!\w)mua(?!\w)|buy|"
                    r"đăng xuất|log ?out|sign ?out|h[uủ]y|cancel|x[aá]c nh[aậ]n|confirm|duy[eệ]t|approve|reset")


def mask(text):
    """Che chuỗi giống mật khẩu, token trước khi in. Email để nguyên (người dùng chốt 16/12)."""
    text = _SECRET_KV.sub(lambda m: f"{m.group(1)}{m.group(2)}<ẩn>", str(text))
    text = _BEARER.sub("Bearer <ẩn>", text)
    text = _JWT.sub("<ẩn>", text)
    return _LONG_TOKEN.sub("<ẩn>", text)


_mask = mask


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

    # Lệnh khám phá chỉ đọc trang, không kết luận Đạt/Không đạt; nó bấm mở tab/menu bằng code (không phải cú bấm thật)
    # nên đợi theo kiểu "mạng yên một lúc" để bắt cả API gọi trễ. Script ca dùng WebActions.wait_settled (đợi theo sự kiện).
    def _track_network(self, page):
        state = {"inflight": set(), "last": time.monotonic()}

        def started(request):
            state["inflight"].add(request)
            state["last"] = time.monotonic()

        def ended(request):
            state["inflight"].discard(request)
            state["last"] = time.monotonic()

        page.on("request", started)
        page.on("requestfinished", ended)
        page.on("requestfailed", ended)
        self._net = state

    def wait_settled(self, seconds=5, quiet_ms=500, account=None):
        deadline = time.monotonic() + seconds
        self._page.wait_for_timeout(100)
        while time.monotonic() < deadline:
            if not self._net["inflight"] and time.monotonic() - self._net["last"] >= quiet_ms / 1000:
                return
            self._page.wait_for_timeout(100)


def _norm(name):
    return " ".join(str(name).split()).lower()


def _api_entries(cfg, responses):
    hosts = {urlparse(cfg.url).netloc, urlparse(cfg.api_url).netloc}
    apis = []
    for r in responses:
        entry = {"method": r.request.method, "url": _short_url(r.url, urlparse(cfg.url).netloc), "status": r.status, "shape": None}
        if r.request.method == "GET" and urlparse(r.url).netloc in hosts and "json" in (r.headers.get("content-type") or ""):
            try:
                entry["shape"] = json_shape(r.json())
            except Exception:  # noqa: BLE001
                entry["shape"] = None
        apis.append(entry)
    return apis


def open_part(page, x, calls, name):
    """Mở một tab/menu/phần thu gọn tên `name` (chỉ những thứ chỉ mở thêm nội dung); trả dict: đã mở chưa, lý do, ô/nút mới, API mới."""
    found = [i for i, o in enumerate(page.evaluate(_JS_OPENABLE, None)) if _norm(o["name"]) == _norm(name)]
    if _RISKY.search(name):
        return {"name": name, "ok": False, "reason": "tên giống thao tác ghi dữ liệu (lưu, gửi, xóa, đặt, thanh toán…): lệnh khám phá không bấm"}
    if not found:
        return {"name": name, "ok": False, "reason": "không có tab, menu hay phần thu gọn nào tên này đang hiện. Lệnh chỉ mở những thứ đó; "
                                                     "nút thường có thể gửi dữ liệu nên không bấm (xem bằng thao tác tay hoặc script)"}
    if len(found) > 1:
        return {"name": name, "ok": False, "reason": f"có {len(found)} chỗ cùng tên, không đoán chỗ nào"}
    before = set(parse_outline(x.page_outline()))
    start = len(calls)
    page.evaluate(_JS_OPENABLE, found[0])
    x.wait_settled(seconds=10, quiet_ms=1000)
    after = parse_outline(x.page_outline())
    new_items, seen = [], set()
    for key in after:
        if key not in before and key not in seen and key[0] in _FIELDS + _CLICKS + _AREAS + ("heading", "option", "row"):
            seen.add(key)
            new_items.append(key)
    return {"name": name, "ok": True, "new_items": new_items, "new_apis": calls[start:]}


_JS_TEST_IDS = """(attr) => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  return [...document.querySelectorAll('[' + attr + ']')].filter(visible).slice(0, 60).map(e => ({
    id: e.getAttribute(attr), tag: e.tagName.toLowerCase(),
    text: (e.matches('input, textarea, select') ? '' : clean(e.innerText || e.getAttribute('aria-label'))).slice(0, 40)}));
}"""


def explore(page, cfg, url, wait_text=None, seconds=15, open_names=(), mobile=True):
    """Mở `url` trên `page` (bắt API từ trước khi mở), đọc trang ở khổ máy tính; mở thêm các tab/menu tên trong `open_names`;
    rồi (nếu `mobile`) đọc ở khổ điện thoại. Trả dict kết quả khám phá."""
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
    apis = _api_entries(cfg, list(calls))
    items = parse_outline(x.page_outline())
    desktop = {(role, name) for role, name in items}
    tables = page.evaluate(_JS_TABLES)
    messages = page.evaluate(f"() => ({_JS_MESSAGES})(document.body, {json.dumps(_MESSAGE_SELECTOR)})")
    openable = page.evaluate(_JS_OPENABLE, None)
    test_ids = page.evaluate(_JS_TEST_IDS, cfg.test_id_attribute)
    opened = []
    for name in open_names:
        part = open_part(page, x, calls, name)
        if part.get("new_apis") is not None:
            part["new_apis"] = _api_entries(cfg, part["new_apis"])
        opened.append(part)
    mobile_missing = None
    if mobile:
        if opened:
            page.goto(url, wait_until="domcontentloaded")   # về trạng thái lúc mới mở trang rồi mới so khổ điện thoại
            x.wait_settled(seconds=seconds, quiet_ms=1000)
        width, height = _VIEWPORTS["mobile"]
        page.set_viewport_size({"width": width, "height": height})
        x.wait_settled(seconds=5, quiet_ms=1000)
        small = {(role, name) for role, name in parse_outline(x.page_outline())}
        mobile_missing = sorted(k for k in desktop - small if k[0] in _FIELDS + _CLICKS and k[1])
    done = {_norm(p["name"]) for p in opened if p["ok"]}
    return {"url": page.url, "settle": settle, "apis": apis, "items": items, "tables": tables, "messages": messages,
            "test_ids": test_ids, "test_id_attribute": cfg.test_id_attribute,
            "not_opened": [o for o in openable if _norm(o["name"]) not in done], "opened": opened, "mobile_missing": mobile_missing}


def report(data):
    """Kết quả khám phá thành chữ để AI và tester đọc (đã che chuỗi nhạy cảm, có đếm số chuỗi bị che)."""
    hidden = set()

    def mask(text):   # che như hàm mask chung, và đếm để báo người đọc có phần bị ẩn
        result = _mask(text)
        if result != str(text):
            hidden.add(str(text))
        return result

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

    out.append(f"\n## Mã test dev gắn ({data.get('test_id_attribute', 'data-testid')}): dùng khi ô/nút không có tên đọc được")
    if not data.get("test_ids"):
        out.append("- Không có (dev chưa gắn). Dùng tên hiện trên trang.")
    for t in data.get("test_ids") or []:
        call = "ctx.fill" if t["tag"] in ("input", "textarea", "select") else "ctx.click"
        out.append(f"- `{mask(t['id'])}`: {t['tag']}" + (f" “{mask(t['text'])}”" if t["text"] else "") + f" → {call}(\"{mask(t['id'])}\"…)")

    out.append(f"\n## Bảng ({len(data['tables'])})")
    for t in data["tables"]:
        out.append(f"- Bảng {t['index']}" + (f" “{mask(t['name'])}”" if t["name"] else "") + f": {t['rows']} dòng; cột: {', '.join(mask(h) for h in t['heads']) or '(không có tiêu đề cột)'}")

    out.append("\n## Thông báo đang hiện")
    out += [f"- {mask(m)}" for m in data["messages"]] or ["- Không có."]

    for part in data["opened"]:
        out.append(f"\n## Sau khi mở “{mask(part['name'])}”")
        if not part["ok"]:
            out.append(f"- Không mở: {part['reason']}.")
            continue
        out += [f"- {role} “{mask(name)}”" if name else f"- {role} (không tên)" for role, name in part["new_items"]] or ["- Không thấy ô, nút hay vùng mới."]
        for a in part["new_apis"]:
            out.append(f"- API: {a['method']} {mask(a['url'])} → {a['status']}")
            for path, kind in a["shape"] or []:
                out.append(f"    - `{path}`: {kind}")

    out.append("\n## Chưa xem (chỉ hiện khi bấm)")
    for o in data["not_opened"]:
        out.append(f"- {o['kind']} “{mask(o['name'])}”: xem bằng --open \"{mask(o['name'])}\"" if o["name"] else f"- {o['kind']} (không tên)")
    out.append("- Nội dung sau nút thường (Lưu, Gửi, Mở hộp thoại…) và bước sau của form: lệnh không bấm, chỉ thấy khi thao tác tay hoặc chạy script ca.")

    out.append("\n## Khổ điện thoại (375×812): ô/nút không còn thấy")
    if data["mobile_missing"] is None:
        out.append("- Bỏ qua (--fast).")
    else:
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
    if hidden:
        out.append(f"\nĐã che {len(hidden)} chuỗi giống mật khẩu hoặc token (ghi <ẩn>): muốn biết là gì thì mở trang xem bằng mắt.")
    out.append("\nChỉ đọc: lệnh không điền, không gửi yêu cầu nào; chỉ bấm tab/menu nêu ở --open; không in giá trị trong ô hay giá trị JSON.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Khám phá một trang (chỉ đọc) để viết test case và script ca")
    ap.add_argument("path", help="đường dẫn trong hệ thống, ví dụ / hoặc /orders")
    ap.add_argument("--account", help="mã tài khoản đã lưu phiên (scripts/auto_login.py)")
    ap.add_argument("--no-login", action="store_true", help="mở như người chưa đăng nhập")
    ap.add_argument("--project")
    ap.add_argument("--wait-text", help="chờ chữ này hiện trước khi đọc (trang hay 'Đang tải…')")
    ap.add_argument("--open", action="append", default=[], metavar="TÊN",
                    help="mở thêm tab/menu/phần thu gọn có tên này rồi đọc phần mới hiện (dùng nhiều lần được; tên lấy ở mục Chưa xem)")
    ap.add_argument("--fast", action="store_true", help="bỏ bước so khổ điện thoại cho nhanh")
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

    from . import diagnose

    def explain(error):
        print(f"Khám phá không xong: {type(error).__name__}: {(str(error).splitlines() or [''])[0]}")
        for line in diagnose.diagnose(error).lines():
            print(line)

    with sync_playwright() as p:
        if cfg.test_id_attribute != "data-testid":
            p.selectors.set_test_id_attribute(cfg.test_id_attribute)
        try:
            browser = session.launch_browser(p, headless=True)
        except Exception as error:  # noqa: BLE001
            explain(error)
            return 2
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
        try:
            data = explore(page, cfg, cfg.url + (args.path if args.path.startswith("/") else "/" + args.path), args.wait_text,
                           open_names=args.open, mobile=not args.fast)
        except Exception as error:  # noqa: BLE001
            explain(error)
            browser.close()
            return 4
        print(report(data))
        browser.close()
    return 0

