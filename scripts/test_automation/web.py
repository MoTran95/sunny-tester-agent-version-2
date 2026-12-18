"""Hàm thao tác web dùng chung cho script ca (mọi trang web, không riêng tính năng nào).

Gắn vào `ctx` (lớp Context kế thừa WebActions), nên script ca gọi `ctx.fill(...)`, `ctx.click(...)`…
Nguyên tắc đúng-sai (Sunny chốt 2026-12-16: kiểm thử phải đúng tuyệt đối, sai phải ra sai, không nửa vời):
- Tìm phần tử theo nhãn, vai trò, chữ người dùng nhìn thấy (khuyến nghị chính thức của Playwright).
- **Thao tác** không làm được (không thấy phần tử, mô tả khớp nhiều phần tử) → Không kết luận. Không bao giờ đoán phần tử nào.
- **Quan sát** trên trang là sự thật: kiểm sai thì ra Không đạt. Không chắc điều mình thấy (không gắn được lỗi với ô,
  danh sách rỗng nên "mọi dòng đều đúng" là vô nghĩa) → Không kết luận.
- Kiểm chữ CÓ hiện: phân biệt hoa thường. Kiểm chữ KHÔNG hiện: không phân biệt hoa thường (chặt hơn cho cả hai chiều).
- Không chờ số giây cố định: chờ tới khi điều kiện đúng, có hạn chờ (`seconds`).
Tham số `account` của mọi hàm: mã tài khoản (trang của tài khoản đó), một tab (`ctx.new_tab`, `ctx.expect_popup`),
một vùng để tìm bên trong (`ctx.row`, `ctx.card`, `ctx.region`, `ctx.dialog`), hoặc một iframe (`ctx.frame`).
Danh mục hàm cho AI: `.claude/skills/chay-test-tu-dong/references/danh-muc-ham.md` (sinh bằng `scripts/danh-muc-ham.py`).
"""
import json
import re
import time

from .errors import AmbiguousTarget, PreconditionNotMet, WaitTimeout
from . import watch
from .watch import type_like_user

_MESSAGE_SELECTOR = ("[role=alert],[role=status],[aria-live=polite],[aria-live=assertive],.toast,.snackbar,.notification,"
                     ".Toastify__toast,.ant-message-notice,.ant-notification-notice,.MuiAlert-root,.MuiSnackbar-root")

_JS_TABLE = """(root, which) => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const sel = 'table, [role=table], [role=grid]';
  const tables = [...(root.matches && root.matches(sel) ? [root] : []), ...root.querySelectorAll(sel)].filter(visible);
  const t = typeof which === 'number' ? tables[which] : tables.find(x => x.innerText.includes(which));
  if (!t) return null;
  const html = t.tagName === 'TABLE';
  const rows = html ? [...t.rows] : [...t.querySelectorAll('[role=row]')];
  if (!rows.length) return [];
  const cells = r => html ? [...r.cells] : [...r.querySelectorAll('[role=columnheader],[role=rowheader],[role=cell],[role=gridcell]')];
  let h = rows.findIndex(r => cells(r).some(c => c.tagName === 'TH' || c.getAttribute('role') === 'columnheader'));
  if (h < 0) h = 0;
  const heads = cells(rows[h]).map((c, i) => clean(c.innerText) || ('Cột ' + (i + 1)));
  return rows.slice(h + 1).filter(visible).map(r => {
    const cs = cells(r), o = {};
    heads.forEach((name, i) => { o[name] = cs[i] ? clean(cs[i].innerText) : ''; });
    return o;
  }).filter(o => Object.values(o).some(v => v));
}"""

_JS_MESSAGES = """(root, sel) => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const els = [...root.querySelectorAll(sel)].filter(e => visible(e) && clean(e.innerText));
  const top = els.filter(e => !els.some(o => o !== e && o.contains(e)));
  return [...new Set(top.map(e => clean(e.innerText)))];
}"""

# Trả null khi KHÔNG xác định được chỗ hiện lỗi của ô; '' khi có chỗ hiện lỗi nhưng đang trống.
_JS_FIELD_ERROR = """(el) => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const text = list => list.filter(visible).map(e => clean(e.innerText)).filter(Boolean).join(' ');
  const ids = ((el.getAttribute('aria-describedby') || '') + ' ' + (el.getAttribute('aria-errormessage') || '')).split(/\\s+/).filter(Boolean);
  const linked = ids.map(id => document.getElementById(id)).filter(Boolean);
  if (linked.length) return text(linked);
  let p = el.parentElement;
  for (let i = 0; i < 3 && p; i++, p = p.parentElement) {
    if (p.querySelectorAll('input, select, textarea').length > 1) break;
    const c = [...p.querySelectorAll('[role=alert], [class*=error], [class*=Error], [class*=invalid-feedback], [class*=helper-text]')]
      .filter(x => x !== el && !x.contains(el));
    if (c.length) return text(c);
  }
  return null;
}"""

# Ghi mọi thông báo xuất hiện (kể cả toast chỉ hiện chớp nhoáng) về Python qua hàm `name`.
_JS_WATCH_MESSAGES = """(args) => {
  const [name, sel] = args;
  if (window['__watch_' + name]) return;
  window['__watch_' + name] = true;
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const seen = new WeakMap();
  const scan = () => document.querySelectorAll(sel).forEach(el => {
    const t = clean(el.innerText);
    if (t && seen.get(el) !== t) { seen.set(el, t); window[name](t); }
  });
  new MutationObserver(scan).observe(document, {subtree: true, childList: true, characterData: true});
  scan();
}"""

_JS_WATCH_TEXTS = """(args) => {
  const [name, texts] = args;
  if (window['__watch_' + name]) return;
  window['__watch_' + name] = true;
  const present = new Set();
  const scan = () => {
    const all = (document.body && document.body.innerText) || '';
    for (const t of texts) {
      const now = all.includes(t);
      if (now && !present.has(t)) { present.add(t); window[name](t); }
      if (!now) present.delete(t);
    }
  };
  new MutationObserver(scan).observe(document, {subtree: true, childList: true, characterData: true});
  scan();
}"""

_JS_WATCH_BUTTON = """(el, name) => {
  const id = el.id;
  let target = el, last = '';
  const state = b => ({text: (b.innerText || '').replace(/\\s+/g, ' ').trim(),
                       disabled: !!b.disabled || b.getAttribute('aria-disabled') === 'true'});
  const scan = () => {
    if (id && (!target.isConnected)) target = document.getElementById(id) || target;
    const s = target.isConnected ? state(target) : {text: '(nút không còn trên trang)', disabled: true};
    const key = JSON.stringify(s);
    if (key !== last) { last = key; window[name](s); }
  };
  new MutationObserver(scan).observe(document, {subtree: true, childList: true, characterData: true, attributes: true});
  scan();
}"""

_FIELD_ROLES = ("textbox", "combobox", "spinbutton", "searchbox")
_CLICK_ROLES = ("button", "link", "tab", "menuitem", "menuitemcheckbox", "option", "checkbox", "radio", "switch", "treeitem")
_NEXT_NAMES = re.compile(r"^\s*(Next|Next page|Tiếp|Trang sau|Sau|›|»|>)\s*$", re.I)
_VIEWPORTS = {"mobile": (375, 812), "tablet": (768, 1024), "desktop": (1366, 800)}


def to_number(text, decimal):
    """Đổi chữ số trên trang thành số: `decimal` là dấu thập phân của trang ("," kiểu Việt, "." kiểu Anh), bắt buộc ghi để không đoán sai.
    Ví dụ: `to_number("1.250.000 ₫", decimal=",") == 1250000`"""
    if decimal not in (",", "."):
        raise ValueError("decimal phải là ',' hoặc '.'")
    group = "." if decimal == "," else ","
    raw = re.sub(r"[^\d" + re.escape(decimal) + re.escape(group) + "-]", "", str(text)).replace(group, "").replace(decimal, ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", raw):
        raise PreconditionNotMet(f"Không đọc được số từ '{text}'")
    value = float(raw)
    return int(value) if value.is_integer() else value


def _where(step):
    """Đầu câu lỗi: 'Bước 5' → 'Lỗi ở bước 5: '; giữ nguyên cụm viết hoa cả chữ như 'SAI 1'."""
    if not step:
        return "Lỗi: "
    return "Lỗi ở " + (step if step[:2].isupper() else step[:1].lower() + step[1:]) + ": "


class WebActions:
    """Hàm web cho `ctx`. Lớp Context cung cấp `cfg`, `page_for`, `check_main`, `check_minor`, `_image_prefix`."""

    # == Tìm phần tử ==
    def _root(self, account=None):
        """Nơi tìm phần tử: trang của tài khoản, hoặc chính tab/vùng/iframe được đưa vào."""
        if account is None or isinstance(account, str):
            return self.page_for(account)
        return account

    def _settle(self, account=None):
        """Đợi trang xử lý xong việc do thao tác trước gây ra (như người đợi trang phản hồi) rồi mới thao tác hay nhìn tiếp."""
        watch.wait_ready(self._pg(account))

    def _confirm(self, account=None):
        """Ghi nhận: đã thấy một dấu hiệu dương (chữ hiện, địa chỉ đổi…) sau thao tác thật gần nhất trên trang này."""
        page = self._pg(account)
        self.__dict__.setdefault("_confirmed", {})[id(page)] = watch.action_mark(page)

    def _confirmed_now(self, account=None):
        """Đã có dấu hiệu dương nào xác nhận trang phản hồi thao tác thật gần nhất chưa."""
        page = self._pg(account)
        mark = watch.action_mark(page)
        return bool(mark) and self.__dict__.get("_confirmed", {}).get(id(page)) == mark

    def _pg(self, account=None):
        """Trang (Page) chứa nơi tìm: dùng cho chờ, sự kiện, gọi API."""
        root = self._root(account)
        if hasattr(root, "goto"):
            return root
        if hasattr(root, "owner"):        # FrameLocator (iframe)
            return root.owner.page
        return root.page                  # Locator (vùng)

    def _eval(self, account, js, arg=None):
        root = self._root(account)
        if hasattr(root, "goto"):
            return root.evaluate(f"(a) => ({js})(document.body, a)", arg)
        if hasattr(root, "owner"):
            return root.locator("body").evaluate(js, arg)
        return root.evaluate(js, arg)

    def _find(self, candidates, what, seconds, strict=True):
        page = None
        deadline = time.monotonic() + seconds
        while True:
            for loc in candidates:
                page = page or self._pg(loc)
                visible = loc.filter(visible=True)
                count = visible.count()
                if count == 1 or (count > 1 and not strict):
                    return visible.first
                if count > 1:
                    raise AmbiguousTarget(f"Có {count} {what} đang hiện: không đoán cái nào. Ghi rõ hơn (exact=True), "
                                          "hoặc tìm trong một vùng (account=ctx.row(...), ctx.card(...), ctx.region(...), ctx.dialog())")
            if time.monotonic() >= deadline:
                raise WaitTimeout(f"Không tìm thấy {what} trong {seconds} giây (trang chậm, chữ trên trang đã đổi, hoặc script tìm sai tên)")
            page.wait_for_timeout(250)

    def field(self, label, *, exact=False, seconds=10, account=None):
        """Tìm ô nhập (ô chữ, ô chọn, ô số, ô tìm kiếm) theo nhãn, chữ gợi ý (placeholder) hoặc tên đọc được; trả Locator. Khớp nhiều ô → Không kết luận.
        Script test không gọi thẳng hàm của Locator: dùng `ctx.fill("Email", …)`, `ctx.field_type(…)`… (lệnh đối chiếu chặn)."""
        root = self._root(account)
        cands = [root.get_by_label(label, exact=exact), root.get_by_placeholder(label, exact=exact)]
        cands += [root.get_by_role(role, name=label, exact=exact) for role in _FIELD_ROLES]
        cands.append(root.get_by_test_id(label))   # mã test dev gắn (data-testid): khi ô không có nhãn đọc được
        return self._find(cands, f"ô nhập '{label}'", seconds)

    def button(self, name, *, exact=False, seconds=10, account=None):
        """Tìm nút (hoặc liên kết, tab, mục menu, ô chọn) đang hiện theo tên; nút trùng tên đang ẩn bị bỏ qua; nhiều nút cùng tên → Không kết luận. Trả Locator.
        Script test không gọi thẳng hàm của Locator: dùng `ctx.click("Sign out")`, `ctx.button_text(…)` (lệnh đối chiếu chặn)."""
        root = self._root(account)
        cands = [root.get_by_role(role, name=name, exact=exact) for role in _CLICK_ROLES]
        cands.append(root.get_by_test_id(name))   # mã test dev gắn (data-testid): nút chỉ có biểu tượng, không có tên
        return self._find(cands, f"nút '{name}'", seconds)

    def element(self, text, *, exact=False, seconds=10, account=None):
        """Tìm một phần tử đang hiện có chữ `text` (khi không phải ô nhập hay nút). Trả Locator.
        Script test không gọi thẳng hàm của Locator: dùng `ctx.check_text`, `ctx.wait_text` (lệnh đối chiếu chặn)."""
        root = self._root(account)
        return self._find([root.get_by_text(text, exact=exact), root.get_by_test_id(text)], f"chữ '{text}'", seconds)

    def row(self, text, *, seconds=10, account=None):
        """Dòng bảng (đúng một dòng) có chữ `text`; đưa vào `account=` để thao tác trong dòng đó.
        Ví dụ: `ctx.click("Xóa", account=ctx.row("SUN-1049"))`"""
        root = self._root(account)
        return self._find([root.get_by_role("row").filter(has_text=text)], f"dòng có '{text}'", seconds)

    def card(self, text, *, seconds=10, account=None):
        """Thẻ/mục trong danh sách (listitem, article, .card) có chữ `text`; đưa vào `account=` để thao tác trong thẻ đó.
        Ví dụ: `ctx.click("Thêm vào giỏ", account=ctx.card("Yoga Mat"))`"""
        root = self._root(account)
        cands = [root.get_by_role("listitem").filter(has_text=text), root.get_by_role("article").filter(has_text=text),
                 root.locator("[class*=card]").filter(has_text=text)]
        return self._find(cands, f"thẻ có '{text}'", seconds)

    def region(self, name, *, seconds=10, account=None):
        """Vùng có tên (region, form, navigation, group, complementary…) để tìm bên trong.
        Ví dụ: `ctx.click("Tiếp", account=ctx.region("Phân trang"))`"""
        root = self._root(account)
        cands = [root.get_by_role(role, name=name) for role in ("region", "form", "navigation", "group", "complementary", "main", "tabpanel", "list", "table")]
        return self._find(cands, f"vùng '{name}'", seconds)

    def frame(self, selector):
        """Một iframe (bộ chọn, ví dụ 'iframe[title="Khung thanh toán"]'); đưa vào `account=` để thao tác trong iframe.
        Ví dụ: `ctx.fill("Số thẻ", "4242…", account=ctx.frame('iframe[title="Khung thanh toán"]'))`"""
        return self.page_for().frame_locator(selector)

    def page_outline(self, account=None):
        """Cây trợ năng (vai trò, tên, chữ) dạng văn bản ngắn: AI đọc để biết tên ô/nút đúng trước khi viết script. Có cả chữ đang hiện trên trang (có thể có mật khẩu mẫu): chỉ đọc, không ghi ra file, bug hay chat.
        Ví dụ: `print(ctx.page_outline())`"""
        root = self._root(account)
        return (root.locator("body") if hasattr(root, "goto") or hasattr(root, "owner") else root).aria_snapshot()

    # == Thao tác ==
    def click(self, name, *, exact=False, count=1, seconds=10, account=None):
        """Bấm nút/liên kết/tab/mục menu theo tên; không có thì bấm phần tử có chữ đó. `count`: số lần bấm liên tiếp rất nhanh
        như người nhấp đúp/nhấp ba (chỉ đợi trang trước lần bấm đầu). Ví dụ: `ctx.click("Thêm vào giỏ")`, `ctx.click("Sign in", count=3)`"""
        self._settle(account)
        try:
            target = self.button(name, exact=exact, seconds=seconds, account=account)
        except WaitTimeout:
            target = self.element(name, exact=exact, seconds=1, account=account)
        if count > 1:
            target.click(click_count=count, delay=20)
        else:
            target.click()

    def drag(self, source, target, *, seconds=10, account=None):
        """Giữ chuột kéo phần tử `source` thả vào `target`, như người dùng (thẻ sang cột khác, mục lên đầu danh sách, vào vùng thả).
        Tìm cả hai theo tên nút, chữ hiện trên trang, hoặc mã test dev gắn (data-testid). Kéo xong kiểm điều CÓ hiện
        (chữ ở cột mới, thứ tự mới), không kiểm chỗ cũ đã trống.
        Ví dụ: `ctx.drag("Việc A", "Cột Xong")` rồi `ctx.check_text("Việc A: Xong", "Bước 3")`"""
        self._settle(account)
        root = self._root(account)
        found = []
        for name in (source, target):
            cands = [root.get_by_role(role, name=name) for role in _CLICK_ROLES] + [root.get_by_text(name), root.get_by_test_id(name)]
            found.append(self._find(cands, f"phần tử '{name}' để kéo thả", seconds))
        found[0].drag_to(found[1])

    def hover(self, name, *, seconds=10, account=None):
        """Đưa chuột lên nút/phần tử có tên `name` (hiện chú thích, menu khi rê chuột).
        Ví dụ: `ctx.hover("Gợi ý")` rồi `ctx.check_text("Giá đã gồm thuế", "Bước 3")`"""
        self._settle(account)
        try:
            target = self.button(name, seconds=seconds, account=account)
        except WaitTimeout:
            target = self.element(name, seconds=1, account=account)
        target.hover()

    def fill(self, label, value, *, exact=False, seconds=10, account=None):
        """Xóa ô rồi gõ từng phím `value` vào ô có nhãn `label`, như người dùng (ô ngày/giờ/màu thì điền thẳng).
        Ví dụ: `ctx.fill("Email", "khach@vi-du.test")`"""
        type_like_user(self.field(label, exact=exact, seconds=seconds, account=account), value)

    def type_text(self, label, text, *, delay_ms=30, seconds=10, account=None):
        """Gõ từng phím vào ô (khi trang chỉ nhận chữ gõ thật: ô gợi ý, ô có định dạng).
        Ví dụ: `ctx.type_text("Tìm kiếm", "áo")`"""
        self._settle(account)
        self.field(label, seconds=seconds, account=account).press_sequentially(str(text), delay=delay_ms)

    def press(self, label, key, *, seconds=10, account=None):
        """Nhấn phím trong ô có nhãn `label` (Enter, Tab, Escape…).
        Ví dụ: `ctx.press("Mật khẩu", "Enter")`"""
        self._settle(account)
        self.field(label, seconds=seconds, account=account).press(key)

    def fill_date(self, label, value, *, seconds=10, account=None):
        """Điền ngày: ô ngày của trình duyệt (type=date) cần dạng 'YYYY-MM-DD'; ô chữ tự làm thì điền đúng chữ như người dùng gõ.
        Ví dụ: `ctx.fill_date("Ngày giao", "2026-12-20")`"""
        self._settle(account)
        box = self.field(label, seconds=seconds, account=account)
        if box.get_attribute("type") == "date" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
            raise PreconditionNotMet(f"Ô '{label}' là ô ngày của trình duyệt: ghi ngày dạng YYYY-MM-DD, không phải '{value}'")
        type_like_user(box, value)

    def select(self, label, option, *, seconds=10, account=None):
        """Chọn `option` (đúng chữ hiện trên lựa chọn) trong ô chọn: ô <select> thật hoặc danh sách thả xuống tự làm.
        Ví dụ: `ctx.select("Thành phố", "Đà Nẵng")`"""
        self._settle(account)
        box = self.field(label, seconds=seconds, account=account)
        if box.evaluate("e => e.tagName") == "SELECT":
            box.select_option(label=option)
            return
        box.click()
        page = self._pg(account)
        self._find([page.get_by_role("option", name=option, exact=True), page.get_by_role("menuitem", name=option, exact=True)],
                   f"lựa chọn '{option}'", seconds).click()

    def choose_suggestion(self, label, typed, option, *, seconds=10, account=None):
        """Ô gợi ý khi gõ (autocomplete): gõ `typed` rồi bấm gợi ý có đúng chữ `option`.
        Ví dụ: `ctx.choose_suggestion("Thành phố", "Hu", "Huế")`"""
        self._settle(account)
        self.type_text(label, typed, seconds=seconds, account=account)
        page = self._pg(account)
        self._find([page.get_by_role("option", name=option, exact=True), page.get_by_role("menuitem", name=option, exact=True)],
                   f"gợi ý '{option}'", seconds).click()

    def open_menu(self, name, item, *, seconds=10, account=None):
        """Mở menu `name` rồi bấm mục `item` (đúng chữ).
        Ví dụ: `ctx.open_menu("Tài khoản", "Hồ sơ")`"""
        self._settle(account)
        self.click(name, seconds=seconds, account=account)
        page = self._pg(account)
        self._find([page.get_by_role(role, name=item, exact=True) for role in ("menuitem", "menuitemcheckbox", "menuitemradio", "option", "link", "button")],
                   f"mục menu '{item}'", seconds).click()

    def set_checked(self, label, checked=True, *, seconds=10, account=None):
        """Đánh dấu hoặc bỏ dấu ô chọn/nút gạt/nút tròn có nhãn `label`.
        Ví dụ: `ctx.set_checked("Ghi nhớ đăng nhập", False)`"""
        self._settle(account)
        root = self._root(account)
        cands = [root.get_by_role(role, name=label) for role in ("checkbox", "radio", "switch")] + [root.get_by_label(label)]
        self._find(cands, f"ô chọn '{label}'", seconds).set_checked(checked)

    def upload(self, label, files, *, seconds=10, account=None):
        """Chọn tệp cho ô tải tệp có nhãn `label` (một đường dẫn hoặc danh sách). Chỉ dùng tệp mẫu của dự án.
        Ví dụ: `ctx.upload("Ảnh đại diện", "testing/<dự-án>/du-lieu/anh-mau.png")`"""
        self._settle(account)
        root = self._root(account)
        page = self._pg(account)
        deadline = time.monotonic() + seconds
        while True:   # ô tải tệp thường bị ẩn sau nút đẹp nên không lọc 'đang hiện'
            for loc in (root.get_by_label(label), root.locator("input[type=file]")):
                count = loc.count()
                if count == 1:
                    loc.set_input_files(files)
                    return
                if count > 1:
                    raise AmbiguousTarget(f"Có {count} ô tải tệp khớp '{label}': tìm trong một vùng (account=ctx.region(...))")
            if time.monotonic() >= deadline:
                raise WaitTimeout(f"Không tìm thấy ô tải tệp '{label}' trong {seconds} giây")
            page.wait_for_timeout(250)

    def fill_form(self, values, *, seconds=10, account=None):
        """Điền nhiều ô một lần theo {nhãn: giá trị}: chữ/số → gõ từng phím như người dùng; True/False → đánh dấu ô chọn; ô <select> → chọn.
        Ví dụ: `ctx.fill_form({"Họ tên": "Khách Thử", "Thành phố": "Huế", "Đồng ý điều khoản": True})`"""
        for label, value in values.items():
            if isinstance(value, bool):
                self.set_checked(label, value, seconds=seconds, account=account)
                continue
            box = self.field(label, seconds=seconds, account=account)
            if box.evaluate("e => e.tagName") == "SELECT":
                box.select_option(label=str(value))
            else:
                type_like_user(box, value)

    def search(self, text, label=None, *, seconds=10, account=None):
        """Tìm kiếm: điền `text` vào ô tìm kiếm (ô có vai trò searchbox, hoặc ô nhãn `label`), nhấn Enter, chờ trang yên.
        Ví dụ: `ctx.search("áo")` hoặc `ctx.search("SUN-1049", "Mã đơn")`"""
        if label:
            box = self.field(label, seconds=seconds, account=account)
        else:
            root = self._root(account)
            box = self._find([root.get_by_role("searchbox"), root.get_by_placeholder(re.compile("search|tìm", re.I))], "ô tìm kiếm", seconds)
        type_like_user(box, text)
        box.press("Enter")
        self.wait_settled(account=account)

    def sort_by(self, column, *, seconds=10, account=None):
        """Bấm tiêu đề cột `column` của bảng để sắp xếp, rồi chờ trang yên.
        Ví dụ: `ctx.sort_by("Giá")` rồi `ctx.check_sorted("Bước 3: giá tăng dần", ctx.table_column(0, "Giá"), key=…)`"""
        self._settle(account)
        root = self._root(account)
        header = self._find([root.get_by_role("columnheader", name=column)], f"tiêu đề cột '{column}'", seconds)
        inner = header.get_by_role("button")
        (inner.first if inner.count() else header).click()
        self.wait_settled(account=account)

    def next_page(self, *, names=None, seconds=5, account=None):
        """Sang trang sau của danh sách/bảng (nút Next/Tiếp/›/»); trả False khi không còn trang sau (nút ẩn hoặc bị vô hiệu).
        Ví dụ: `while ctx.next_page(account=ctx.region("Phân trang")): …`"""
        self._settle(account)
        root = self._root(account)
        pattern = names or _NEXT_NAMES
        try:
            btn = self._find([root.get_by_role("button", name=pattern), root.get_by_role("link", name=pattern)], "nút trang sau", seconds)
        except WaitTimeout:
            return False
        if not btn.is_enabled() or btn.get_attribute("aria-disabled") == "true":
            return False
        btn.click()
        self.wait_settled(account=account)
        return True

    def handle_dialogs(self, accept=True, prompt_text=None, account=None):
        """Tự trả lời hộp thoại của trình duyệt (alert, confirm, prompt) từ giờ trở đi; trả danh sách chữ trong các hộp thoại đã hiện.
        Ví dụ: `ds = ctx.handle_dialogs(accept=False)` rồi bấm Xóa, kiểm `ds == ["Bạn chắc chắn muốn xóa?"]`"""
        messages = []

        def answer(dialog):
            messages.append(dialog.message)
            if accept:
                dialog.accept(prompt_text) if prompt_text is not None else dialog.accept()
            else:
                dialog.dismiss()

        self._pg(account).on("dialog", answer)
        return messages

    def dialog(self, title=None, *, seconds=10, account=None):
        """Hộp thoại trong trang (modal, role dialog/alertdialog) đang hiện, theo tiêu đề nếu có; đưa vào `account=` để thao tác bên trong.
        Ví dụ: `ctx.click("Đồng ý", account=ctx.dialog("Xác nhận đơn"))`"""
        root = self._root(account)
        cands = [root.get_by_role(role, name=title) if title else root.get_by_role(role) for role in ("dialog", "alertdialog")]
        return self._find(cands, f"hộp thoại '{title or ''}'", seconds)

    def close_dialog(self, *, seconds=5, account=None):
        """Đóng hộp thoại trong trang bằng phím Escape; trả True khi không còn hộp thoại nào đang hiện.
        Ví dụ: `ctx.check_main("Bước 4: Esc đóng hộp thoại", ctx.close_dialog())`"""
        self._settle(account)
        page = self._pg(account)
        page.keyboard.press("Escape")
        deadline = time.monotonic() + seconds
        while page.get_by_role("dialog").filter(visible=True).count() or page.get_by_role("alertdialog").filter(visible=True).count():
            if time.monotonic() >= deadline:
                return False
            page.wait_for_timeout(200)
        return True

    def blur(self, target, account=None):
        """Làm mờ vùng có thông tin nhạy cảm (mật khẩu mẫu, số thẻ…) cho mọi ảnh chụp sau đó; `target` là bộ chọn hoặc Locator. Trả số vùng đã làm mờ.
        Ví dụ: `ctx.blur(ctx.element("Tài khoản mẫu").locator(".."))`"""
        loc = self._root(account).locator(target) if isinstance(target, str) else target
        return loc.evaluate_all("els => { els.forEach(e => e.style.filter = 'blur(8px)'); return els.length; }")

    def set_viewport(self, size="desktop", account=None):
        """Đổi khổ màn hình: 'mobile' (375×812), 'tablet' (768×1024), 'desktop' (1366×800) hoặc (rộng, cao).
        Ví dụ: `ctx.set_viewport("mobile")`"""
        width, height = _VIEWPORTS[size] if isinstance(size, str) else size
        self._pg(account).set_viewport_size({"width": width, "height": height})

    def load_more_by_scroll(self, max_times=10, account=None):
        """Cuộn xuống cuối trang nhiều lần để trang tải thêm (cuộn vô tận); dừng khi trang không dài thêm. Trả số lần đã tải thêm được.
        Ví dụ: `ctx.load_more_by_scroll()` rồi đếm số thẻ"""
        page = self._pg(account)
        loaded = 0
        for _ in range(max_times):
            before = page.evaluate("document.documentElement.scrollHeight")
            # lùi lên một chút rồi xuống cuối: nếu trang đã ở sẵn cuối thì cuộn xuống không phát sự kiện cuộn
            page.evaluate("window.scrollTo(0, Math.max(0, document.documentElement.scrollHeight - innerHeight - 200))")
            page.wait_for_timeout(100)
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            grew = False
            for _ in range(12):   # chờ tối đa khoảng 3 giây cho nội dung mới
                page.wait_for_timeout(250)
                if page.evaluate("document.documentElement.scrollHeight") > before:
                    grew = True
                    break
            if not grew:
                break
            loaded += 1
        return loaded

    def expect_download(self, action, *, allow_download=False, seconds=30, account=None):
        """Làm `action()` và nhận tệp trang tải về; lưu vào evidence/<dự-án>/chay-test/tai-ve/. Cần `allow_download=True` (chỉ khi người dùng cho phép tải tệp).
        Trả {"name": tên tệp, "path": đường dẫn, "size": số byte}.
        Ví dụ: `f = ctx.expect_download(lambda: ctx.click("Xuất Excel"), allow_download=True)`"""
        if not allow_download:
            raise PreconditionNotMet("Từ chối tải tệp: chỉ ghi allow_download=True khi người dùng đã cho phép tải tệp từ hệ thống đang test")
        page = self._pg(account)
        with page.expect_download(timeout=seconds * 1000) as info:
            action()
        download = info.value
        folder = self.cfg.screenshots_dir / "tai-ve"
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"{self._image_prefix}-{download.suggested_filename}"
        download.save_as(str(dest))
        return {"name": download.suggested_filename, "path": str(dest), "size": dest.stat().st_size}

    def expect_popup(self, action, *, seconds=10, account=None):
        """Làm `action()` (bấm liên kết mở tab/cửa sổ mới) và trả tab mới đó (đưa vào `account=` của các hàm khác).
        Ví dụ: `tab = ctx.expect_popup(lambda: ctx.click("Xem hóa đơn"))`"""
        page = self._pg(account)
        with page.expect_popup(timeout=seconds * 1000) as info:
            action()
        popup = info.value
        popup.wait_for_load_state("domcontentloaded")
        return popup

    # == Mở trang và chờ ==
    def open_route(self, route, account=None):
        """Mở một trang trong ứng dụng: '#profile' (đổi phần sau dấu #, ứng dụng một trang) hoặc '/orders' (mở địa chỉ), rồi chờ trang yên.
        Ví dụ: `ctx.open_route("#my-orders")`"""
        page = self._pg(account)
        if route.startswith("#"):
            page.evaluate("h => { location.hash = h; }", route)
        else:
            page.goto(self.cfg.url + route, wait_until="domcontentloaded")
        self.wait_settled(account=account)

    def new_tab(self, path="/", account=None):
        """Mở tab mới cùng phiên đăng nhập với trang của `account`; trả tab đó (đưa vào tham số `account` của các hàm khác).
        Ví dụ: `tab2 = ctx.new_tab("/")` rồi `ctx.click("Sign out", account=tab2)`"""
        tab = self._pg(account).context.new_page()
        tab.goto(self.cfg.url + path, wait_until="domcontentloaded")
        return tab

    def reload(self, account=None):
        """Tải lại trang (như nhấn F5), rồi đợi trang xử lý xong. Ví dụ: `ctx.reload()`"""
        page = self._pg(account)
        self._settle(account)
        page.reload(wait_until="domcontentloaded")
        self.wait_settled(account=account)

    def go_back(self, account=None):
        """Bấm nút Back của trình duyệt, rồi đợi trang xử lý xong. Ví dụ: `ctx.go_back()`"""
        page = self._pg(account)
        self._settle(account)
        page.go_back(wait_until="domcontentloaded")
        self.wait_settled(account=account)

    def current_url(self, account=None):
        """Địa chỉ trang lúc này, sau khi trang xử lý xong việc đang làm. Ví dụ: `ctx.current_url().endswith("#profile")`"""
        self._settle(account)
        return self._pg(account).url

    def wait_settled(self, seconds=30, account=None):
        """Đợi trang xử lý xong mọi việc do thao tác vừa rồi gây ra (yêu cầu mạng, hẹn giờ đặt lúc thao tác), dựa vào sự kiện,
        không dựa vào số giây. Mọi hàm thao tác và hàm đọc/kiểm đã tự đợi; chỉ cần gọi khi script đọc trang bằng cách khác.
        Quá `seconds` mà trang vẫn đang làm dở → Không kết luận (không đi tiếp đoán là đã xong).
        Ví dụ: `ctx.click("Lọc")` rồi `ctx.wait_settled()`"""
        watch.wait_ready(self._pg(account), timeout_ms=seconds * 1000)

    def _text_locator(self, text, match, account):
        root = self._root(account)
        if match == "exact":
            loc = root.get_by_text(text, exact=True)
        elif match == "contains":
            loc = root.get_by_text(re.compile(re.escape(text)))
        elif match == "loose":
            loc = root.get_by_text(text)
        else:
            raise ValueError("match phải là 'exact', 'contains' hoặc 'loose'")
        return loc.filter(visible=True)

    def has_text(self, text, seconds=10, *, match="contains", account=None):
        """Chờ tới khi chữ `text` hiện (tối đa `seconds`); trả True/False, không báo lỗi. `match`: 'contains' (có chứa, phân biệt hoa thường, mặc định), 'exact' (đúng nguyên chữ của phần tử), 'loose' (không phân biệt hoa thường).
        Ví dụ: `ok = ctx.has_text("Email or password is incorrect.")`"""
        self._settle(account)
        try:
            self._text_locator(text, match, account).first.wait_for(state="visible", timeout=seconds * 1000)
        except Exception:  # noqa: BLE001
            return False
        self._confirm(account)
        return True

    def wait_text_gone(self, text, seconds=10, *, match="loose", account=None):
        """Chờ tới khi không còn chữ `text` đang hiện (mặc định không phân biệt hoa thường); trả True/False.
        Ví dụ: `ctx.wait_text_gone("Đang tải…")`"""
        self._settle(account)
        page = self._pg(account)
        loc = self._text_locator(text, match, account)
        deadline = time.monotonic() + seconds
        while loc.count():
            if time.monotonic() >= deadline:
                return False
            page.wait_for_timeout(250)
        return True

    def wait_url(self, pattern, seconds=10, account=None):
        """Chờ địa chỉ trang khớp `pattern` (chữ có trong địa chỉ, hoặc biểu thức chính quy); trả True/False.
        Ví dụ: `ctx.wait_url("/checkout")`"""
        self._settle(account)
        page = self._pg(account)
        regex = pattern if isinstance(pattern, re.Pattern) else re.compile(re.escape(pattern))
        try:
            page.wait_for_url(regex, timeout=seconds * 1000)
        except Exception:  # noqa: BLE001
            return False
        self._confirm(account)
        return True

    # == Đọc trên trang ==
    def field_value(self, label, *, seconds=10, account=None):
        """Chữ đang có trong ô nhập. Ô mật khẩu: dùng `field_length` để không lấy nội dung.
        Ví dụ: `ctx.field_value("Email") == "khach@vi-du.test"`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).input_value()

    def field_length(self, label, *, seconds=10, account=None):
        """Số ký tự trong ô (dùng cho ô mật khẩu: biết còn nội dung mà không đọc nội dung).
        Ví dụ: `ctx.field_length("Mật khẩu") > 0`"""
        self._settle(account)
        return len(self.field(label, seconds=seconds, account=account).input_value())

    def field_type(self, label, *, seconds=10, account=None):
        """Thuộc tính type của ô ('password' khi đang ẩn, 'text' khi bấm Hiện).
        Ví dụ: `ctx.field_type("Mật khẩu") == "password"`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).get_attribute("type")

    def field_attr(self, label, name, *, seconds=10, account=None):
        """Một thuộc tính của ô (maxlength, required, readonly, disabled, min, max…); None nếu không có.
        Ví dụ: `ctx.field_attr("Họ tên", "maxlength") == "50"`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).get_attribute(name)

    def field_style(self, label, prop, *, seconds=10, account=None):
        """Giá trị CSS đang áp lên ô sau khi trang xử lý xong (màu viền, màu nền…), dạng trình duyệt trả: 'rgb(220, 38, 38)'.
        Ví dụ: `ctx.field_style("Email", "border-top-color")`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).evaluate("(e, p) => getComputedStyle(e).getPropertyValue(p)", prop)

    def button_text(self, name, *, exact=False, seconds=10, account=None):
        """Chữ đang hiện trên nút (tìm theo tên đọc được), sau khi trang xử lý xong. Dùng khi chữ trên nút khác tên đọc được,
        ví dụ nút tên "Show password" hiện chữ "Show". Ví dụ: `ctx.button_text("Hide password") == "Hide"`"""
        self._settle(account)
        return self.button(name, exact=exact, seconds=seconds, account=account).inner_text().strip()

    def viewport_size(self, account=None):
        """Kích thước khung nhìn đang dùng, ví dụ {"width": 375, "height": 812} sau `ctx.set_viewport("mobile")`."""
        return self._pg(account).viewport_size

    def bring_to_front(self, account=None):
        """Đưa tab về phía trước (như bấm vào tab đó), rồi đợi trang xử lý xong. Không ghi `account` là tab chính của ca.
        Ví dụ: `ctx.bring_to_front()` sau khi làm việc ở `tab2 = ctx.new_tab("/")`"""
        page = self._pg(account)
        page.bring_to_front()
        self.wait_settled(account=account)

    def field_error(self, label, *, seconds=10, account=None):
        """Chữ báo lỗi gắn với ô (dòng lỗi dưới ô); '' khi có chỗ báo lỗi nhưng đang trống; None khi không xác định được chỗ báo lỗi của ô. Dùng `check_field_error` để kiểm.
        Ví dụ: `ctx.field_error("Email")`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).evaluate(_JS_FIELD_ERROR)

    def field_native_error(self, label, *, seconds=10, account=None):
        """Thông báo kiểm của chính trình duyệt (bong bóng 'Please fill out this field' của ô required/type=email…), chỉ có ý nghĩa sau khi đã bấm gửi form. '' nếu ô hợp lệ.
        Ví dụ: `ctx.field_native_error("Email") != ""`"""
        self._settle(account)
        return self.field(label, seconds=seconds, account=account).evaluate("e => e.validationMessage || ''")

    def is_enabled(self, name, *, seconds=10, account=None):
        """Nút đang bấm được không (False khi bị làm mờ/vô hiệu).
        Ví dụ: `ctx.is_enabled("Đặt hàng")`"""
        self._settle(account)
        return self.button(name, seconds=seconds, account=account).is_enabled()

    def read_table(self, which=0, *, seconds=10, account=None):
        """Đọc bảng đang hiện thành danh sách dòng {tên cột: chữ trong ô}; `which` là số thứ tự bảng (từ 0) hoặc một chữ có trong bảng.
        Ví dụ: `dong = ctx.read_table("Mã đơn")` rồi `dong[0]["Trạng thái"]`"""
        self._settle(account)
        page = self._pg(account)
        deadline = time.monotonic() + seconds
        while True:
            rows = self._eval(account, _JS_TABLE, which)
            if rows is not None:
                return rows
            if time.monotonic() >= deadline:
                raise WaitTimeout(f"Không thấy bảng '{which}' trong {seconds} giây")
            page.wait_for_timeout(250)

    def table_column(self, which, column, *, seconds=10, account=None):
        """Mọi ô của một cột trong bảng (theo thứ tự dòng). Không có cột đó → Không kết luận (kèm tên các cột có thật).
        Ví dụ: `ctx.table_column("Mã đơn", "Trạng thái")`"""
        self._settle(account)
        rows = self.read_table(which, seconds=seconds, account=account)
        if rows and column not in rows[0]:
            raise PreconditionNotMet(f"Bảng không có cột '{column}'. Các cột: {', '.join(rows[0])}")
        return [r[column] for r in rows]

    def read_all_pages(self, which=0, *, max_pages=20, account=None, pager=None):
        """Đọc bảng qua mọi trang (bấm trang sau tới hết); `pager` là vùng chứa nút trang sau nếu trang có nhiều nút cùng tên. Chưa hết mà đã `max_pages` → Không kết luận.
        Ví dụ: `rows = ctx.read_all_pages("Mã đơn", pager=ctx.region("Phân trang"))`"""
        last = self.read_table(which, account=account)
        rows = list(last)
        for _ in range(max_pages - 1):
            if not self.next_page(account=pager if pager is not None else account):
                return rows
            page_rows = self.read_table(which, account=account)
            if page_rows == last:
                raise PreconditionNotMet("Bấm trang sau nhưng bảng không đổi: không chắc đã sang trang")
            rows += page_rows
            last = page_rows
        if self.next_page(account=pager if pager is not None else account):
            raise PreconditionNotMet(f"Đã đọc {max_pages} trang mà vẫn còn trang sau: tăng max_pages hoặc lọc bớt dữ liệu")
        return rows

    def read_messages(self, account=None):
        """Các thông báo đang hiện lúc này (vùng alert/status, toast, snackbar…), mỗi thông báo một chuỗi. Toast chớp nhanh: dùng `watch_messages`.
        Ví dụ: `"Đã lưu" in " ".join(ctx.read_messages())`"""
        self._settle(account)
        return self._eval(account, _JS_MESSAGES, _MESSAGE_SELECTOR)

    def watch_messages(self, account=None):
        """Bắt đầu ghi MỌI thông báo xuất hiện từ giờ (kể cả toast chỉ hiện nửa giây, kể cả sau khi tải lại trang); trả danh sách tự cập nhật.
        Ví dụ: `tb = ctx.watch_messages()` … bấm Đăng xuất … `ctx.check_main("Bước 3: có báo đã đăng xuất", "You have been signed out." in tb)`"""
        page = self._pg(account)
        seen = []
        name = f"__sunnyMsg{id(seen)}"
        page.expose_function(name, lambda text: seen.append(text))
        script = f"({_JS_WATCH_MESSAGES})({json.dumps([name, _MESSAGE_SELECTOR])})"
        page.add_init_script(script)
        page.evaluate(script)
        return seen

    def watch_texts(self, texts, account=None):
        """Bắt đầu ghi mỗi lần một chữ trong `texts` hiện ra trên trang (kể cả chữ chỉ hiện chốc lát như "Đang tải…",
        kể cả sau khi tải lại trang); trả danh sách tự cập nhật, mỗi lần hiện thêm một phần tử. Kiểm bằng `check_seen`.
        Ví dụ: `tw = ctx.watch_texts(["Loading your store…"])` … `ctx.reload()` … `ctx.check_seen("Loading your store…", tw, "Bước 3")`"""
        page = self._pg(account)
        seen = []
        name = f"__sunnyText{id(seen)}"
        page.expose_function(name, lambda text: seen.append(text))
        script = f"({_JS_WATCH_TEXTS})({json.dumps([name, list(texts)])})"
        page.add_init_script(script)
        page.evaluate(script)
        return seen

    def watch_button(self, name, *, exact=False, seconds=10, account=None):
        """Bắt đầu ghi mọi trạng thái của nút `name` từ giờ (chữ trên nút, có bị vô hiệu không), kể cả trạng thái chỉ có chốc lát
        như "Đang lưu…"; trả danh sách tự cập nhật các {"text", "disabled"}. Kiểm chữ bằng `check_seen("…", [s["text"] for s in nut])`.
        Ví dụ: `nut = ctx.watch_button("Sign in")` … bấm … `any(s["disabled"] for s in nut)`"""
        page = self._pg(account)
        target = self.button(name, exact=exact, seconds=seconds, account=account)
        states = []
        fn = f"__sunnyBtn{id(states)}"
        page.expose_function(fn, lambda state: states.append(state))
        target.evaluate(_JS_WATCH_BUTTON, fn)
        return states

    # == Kiểm (ghi ý kiểm vào kết quả ca) ==
    def _record(self, main, title, passed, note="", mark_text=None, account=None, error_note="", expected=None, seen=None):
        page = None
        try:
            page = self._pg(account)
        except Exception:  # noqa: BLE001  (không có trang: ý kiểm không cần ảnh)
            pass
        self._add_check("main" if main else "minor", title, passed, note, mark_text, account if isinstance(account, str) else None,
                        error_note, expected, seen, page=page)
        return bool(passed)

    def check_text(self, text, step="", *, main=True, absent=False, match=None, seconds=5, title=None, error_note=None, account=None,
                   brief=False):
        """Kiểm chữ `text` CÓ hiện (phân biệt hoa thường); tự đặt tên ý, khoanh chữ, câu lỗi. `match`: xem `has_text`. Trả True/False.
        Không kiểm "KHÔNG hiện" (người dùng chốt 2026-12-17): `absent=True` ra Không kết luận; đổi sang điều CÓ hiện thay thế,
        không có thì `ctx.check_manual(...)`.
        Chữ đã hiện sau thao tác rồi tự ẩn trước lúc kiểm: `brief=True` (thông báo chớp nhanh, toast) thì tính là đã hiện;
        không ghi `brief` thì Không kết luận (không biết chữ đó phải hiện lâu hay chỉ chốc lát).
        Ví dụ: `ctx.check_text("Email or password is incorrect.", "Bước 5")`, `ctx.check_text("Đã lưu", "Bước 4", brief=True)`"""
        prefix = f"{step}: " if step else ""
        where = _where(step)
        note = ""
        if absent:
            raise PreconditionNotMet(f"{prefix}script kiểm “KHÔNG hiện {text}” (absent=True): không kiểm điều không hiện vì không bao giờ "
                                     "chắc chắn. Đổi sang điều CÓ hiện thay thế, không có thì ctx.check_manual(...)")
        ok = self.has_text(text, seconds, match=match or "contains", account=account)
        title = title or f"{prefix}hiện “{text}”"
        error_note = error_note if error_note is not None else f"{where}không thấy “{text}”."
        expected, seen = f"hiện “{text}”", (f"có “{text}”" if ok else f"không thấy “{text}” sau {seconds} giây")
        if not ok and self._appeared_then_hid(text, match or "contains", account):
            if not brief:
                raise PreconditionNotMet(f"{title}: “{text}” có hiện sau thao tác vừa rồi nhưng đã tự ẩn trước lúc kiểm. Thông báo "
                                         "chớp nhanh (toast) thì ghi brief=True; chữ phải hiện lâu thì đây có thể là lỗi: xem video rồi quyết định")
            ok = True
            self._confirm(account)
            seen = f"“{text}” đã hiện sau thao tác rồi tự ẩn trước lúc kiểm (thông báo chớp nhanh)"
        if not ok and self.has_text(text, 0.3, match="loose", account=account):
            note = "Có chữ gần giống nhưng khác hoa thường hoặc khác nguyên văn"
            seen += " (có chữ gần giống: khác hoa thường hoặc khác nguyên văn)"
        return self._record(main, title, ok, note=note, mark_text=text, account=account, error_note=error_note, expected=expected, seen=seen)

    def check_manual(self, title, how, *, seen_wrong=None, seen=""):
        """Ý KIỂM TAY: điều test case mong đợi mà máy không kiểm chắc được (thường là điều KHÔNG xảy ra, ví dụ "không gửi yêu cầu").
        Script không tự kết luận ý này: ca ra Không kết luận kèm danh sách ý kiểm tay (không bao giờ ra Đạt khi còn ý kiểm tay).
        `how`: tester xem gì để kết luận. `seen_wrong`: điều SAI máy đã THẤY được (ví dụ có yêu cầu gửi đi); True thì ý này
        thành ý chính Không đạt, vì điều đã thấy thì chắc chắn. `seen`: chữ mô tả điều đã thấy.
        Ví dụ: `ctx.check_manual("Bước 4: không gửi POST /api/auth/login", "xem tab Network trong video", seen_wrong=bool(ds.statuses),
        seen=f"đã gửi {len(ds.statuses)} yêu cầu")`"""
        if seen_wrong:
            return self._record(True, title, False, error_note=f"{title}: máy đã thấy điều sai.", expected=title, seen=seen)
        self._result.manual.append(f"{title} (cách xem: {how})")
        return None

    def check_seen(self, text, watched, step="", *, main=True, seconds=5, title=None, error_note=None, account=None):
        """Kiểm chữ `text` ĐÃ TỪNG hiện (phân biệt hoa thường) trong danh sách đang ghi (`watch_texts`, `watch_messages`, hoặc chữ của
        `watch_button`), kể cả chỉ hiện chốc lát. Đợi trang xử lý xong (tối đa `seconds` nữa nếu chưa thấy). Trả True/False.
        Ví dụ: `ctx.check_seen("You have been signed out.", tb, "Bước 3")`"""
        prefix = f"{step}: " if step else ""
        self._settle(account)
        deadline = time.monotonic() + seconds
        while not any(text in str(w) for w in watched) and time.monotonic() < deadline:
            self._pg(account).wait_for_timeout(100)
        ok = any(text in str(w) for w in watched)
        if ok:
            self._confirm(account)
        shown = "; ".join(dict.fromkeys(str(w) for w in watched))[:300] or "(không ghi được chữ nào)"
        return self._record(main, title or f"{prefix}có lúc hiện “{text}”", ok, mark_text=text, account=account,
                            error_note=error_note if error_note is not None else f"{_where(step)}không lúc nào thấy “{text}”.",
                            expected=f"có lúc hiện “{text}” (kể cả chỉ chốc lát)",
                            seen=(f"đã hiện “{text}”" if ok else f"không lúc nào thấy “{text}”; chữ đã ghi được: {shown}"))

    def _appeared_then_hid(self, text, match, account):
        """Chữ `text` đã hiện trên màn hình kể từ thao tác thật gần nhất (dù giờ đã ẩn)."""
        shown = watch.shown_since_action(self._pg(account))
        if match == "loose":
            return any(text.lower() in s.lower() for s in shown)
        if match == "exact":
            return any(s == text for s in shown)
        return any(text in s for s in shown)

    def check_texts(self, texts, title, *, main=True, match="contains", seconds=5, account=None):
        """Kiểm mọi chữ trong `texts` đều hiện (phân biệt hoa thường); ghi chú chữ nào thiếu. Trả True/False.
        Ví dụ: `ctx.check_texts(["Shop", "My orders", "Bag"], "Bước 4: có đủ mục menu", main=False)`"""
        missing = [t for t in texts if not self.has_text(t, seconds, match=match, account=account)]   # chữ hiện → has_text tự ghi dấu hiệu
        return self._record(main, title, not missing, note=f"Thiếu: {', '.join(missing)}" if missing else "",
                            mark_text=[t for t in texts if t not in missing] or None, account=account,
                            expected="hiện đủ: " + ", ".join(f"“{t}”" for t in texts),
                            seen=("thiếu: " + ", ".join(f"“{t}”" for t in missing)) if missing else "có đủ")

    def check_visible(self, kind, name, title, *, main=True, seconds=5, account=None):
        """Kiểm có một ô nhập (`kind`='field'), nút/tab/liên kết/ô chọn ('button') hoặc chữ ('text') tên `name` đang hiện. Trả True/False.
        Ví dụ: `ctx.check_visible("field", "Mật khẩu", "Bước 2: có ô mật khẩu")`"""
        finders = {"field": self.field, "button": self.button, "text": self.element}
        if kind not in finders:
            raise ValueError("kind phải là 'field', 'button' hoặc 'text'")
        try:
            finders[kind](name, seconds=seconds, account=account)
            ok, note = True, ""
            self._confirm(account)
        except AmbiguousTarget:
            ok, note = True, "Có nhiều phần tử cùng tên đang hiện"
        except WaitTimeout:
            ok, note = False, f"Không thấy {kind} '{name}' sau {seconds} giây"
        return self._record(main, title, ok, note=note, account=account, expected=f"có {kind} “{name}” đang hiện",
                            seen=note or f"có {kind} “{name}”")

    def check_field_error(self, label, expected, step="", *, main=True, seconds=5, account=None):
        """Kiểm dòng lỗi gắn với ô `label` đúng nguyên văn `expected` ('' = không có lỗi). Không gắn được lỗi với ô mà chữ lỗi vẫn hiện chỗ khác → Không kết luận.
        Ví dụ: `ctx.check_field_error("Email", "Vui lòng nhập email.", "Bước 3")`"""
        prefix = f"{step}: " if step else ""
        title = f"{prefix}ô {label} {'không báo lỗi' if not expected else f'báo “{expected}”'}"
        if expected:
            self.has_text(expected, seconds, account=account)
        actual = self.field_error(label, seconds=seconds, account=account)
        if actual is None:
            if not expected:
                return self._record(main, title, True, note="Không thấy chỗ báo lỗi nào gắn với ô", account=account,
                                    expected="ô không báo lỗi", seen="không có chỗ báo lỗi nào gắn với ô")
            if self.has_text(expected, 0.3, account=account):
                raise PreconditionNotMet(f"Thấy chữ “{expected}” trên trang nhưng không xác định được nó thuộc ô '{label}' "
                                         "(trang không gắn lỗi với ô): kiểm bằng check_text hoặc tìm trong vùng của ô")
            actual = ""
        return self._record(main, title, actual == expected, note="" if actual == expected else f"Mong đợi: {expected!r}; thực tế: {actual!r}",
                            mark_text=expected or None, account=account,
                            error_note=f"{_where(step)}ô {label} báo {actual!r}, đáng ra {expected!r}.",
                            expected=f"ô {label} báo {expected!r}" if expected else f"ô {label} không báo lỗi", seen=f"ô {label} báo {actual!r}")

    def check_equal(self, title, actual, expected, *, main=True, mark_text=None, error_note="", account=None):
        """Kiểm `actual == expected` (đúng cả kiểu: '5' khác 5), tự ghi chú 'mong đợi … / thực tế …'. Trả True/False.
        Ví dụ: `ctx.check_equal("Bước 5: ô email giữ chữ vừa nhập", ctx.field_value("Email"), "a@b.test")`"""
        ok = actual == expected and type(actual) is type(expected)
        return self._record(main, title, ok, note="" if ok else f"Mong đợi: {expected!r}; thực tế: {actual!r}",
                            mark_text=mark_text, account=account, error_note=error_note, expected=repr(expected), seen=repr(actual))

    def check_all(self, title, items, predicate, *, main=True, allow_empty=False, describe=repr):
        """Kiểm MỌI phần tử của `items` thỏa `predicate`; ghi chú tới 5 phần tử sai. Danh sách rỗng → Không kết luận (trừ `allow_empty=True`), vì "mọi dòng đều đúng" trên danh sách rỗng là vô nghĩa.
        Ví dụ: `ctx.check_all("Bước 4: mọi kết quả có chữ áo", ctx.table_column(0, "Tên"), lambda t: "áo" in t.lower())`"""
        items = list(items)
        if not items and not allow_empty:
            raise PreconditionNotMet(f"{title}: danh sách rỗng nên không kiểm được (nếu rỗng là đúng thì ghi allow_empty=True)")
        wrong = [describe(x) for x in items if not predicate(x)]
        return self._record(main, title, not wrong, note=f"{len(wrong)}/{len(items)} sai: {'; '.join(wrong[:5])}" if wrong else f"{len(items)} phần tử",
                            expected=f"mọi phần tử đúng điều kiện ({len(items)} phần tử)",
                            seen=f"{len(wrong)}/{len(items)} sai, ví dụ: {'; '.join(wrong[:5])}" if wrong else f"cả {len(items)} phần tử đều đúng")

    def check_sorted(self, title, values, *, key=None, reverse=False, main=True):
        """Kiểm `values` đã sắp xếp (tăng dần, hoặc `reverse=True` giảm dần) theo `key` (ví dụ `lambda t: to_number(t, decimal=",")`). Ít hơn 2 giá trị → Không kết luận.
        Ví dụ: `ctx.check_sorted("Bước 3: tên A→Z", ctx.table_column(0, "Tên"))`"""
        values = list(values)
        if len(values) < 2:
            raise PreconditionNotMet(f"{title}: cần ít nhất 2 giá trị để kiểm thứ tự, đang có {len(values)}")
        keys = [key(v) if key else v for v in values]
        bad = next((i for i in range(1, len(keys)) if (keys[i] > keys[i - 1] if reverse else keys[i] < keys[i - 1])), None)
        return self._record(main, title, bad is None, note="" if bad is None else f"Sai thứ tự ở vị trí {bad}: {values[bad - 1]!r} rồi {values[bad]!r}",
                            expected=f"{len(values)} giá trị xếp {'giảm' if reverse else 'tăng'} dần",
                            seen="đúng thứ tự" if bad is None else f"sai ở vị trí {bad}: {values[bad - 1]!r} rồi {values[bad]!r}")
