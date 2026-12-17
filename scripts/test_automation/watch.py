"""Người canh trong trang và cách gõ như người dùng (dùng chung mọi dự án).

Nguyên tắc (người dùng chốt 2026-12-17: test như người thật, không che lỗi):
- Script chỉ làm thao tác người thật làm được: gõ từng phím, bấm chuột, nhấn phím qua trình duyệt thật.
- Điều code của trang tự làm với ô người dùng đã gõ (xóa, đổi chữ, vẽ lại form) được người canh ghi lại, rồi đưa vào
  lưu ý của kết quả ca. Không điều gì bị nuốt.
- Người canh chạy trong trang, cùng nhịp với code của trang (không có khe thời gian giữa lúc trang làm và lúc ghi).
  Người canh chỉ nhìn và ghi (không chặn, không sửa gì của trang); không ghi giá trị chữ trong ô, chỉ ghi tên ô và việc xảy ra.
- Đợi trang xử lý xong như người đợi trang phản hồi (`wait_ready`), dựa vào sự kiện, không dựa vào số giây:
  * lúc mở trang: trang tải xong, mọi yêu cầu trang gửi lúc khởi động đã có trả lời VÀ code của trang đã xử lý xong
    trả lời đó (kể cả đọc thân trả lời);
  * sau mỗi thao tác thật (bấm, nhấn phím, gõ, chọn): mọi việc cú thao tác đó gây ra đã xong: yêu cầu mạng nó gửi, và hẹn
    giờ trang đặt NGAY trong lúc xử lý thao tác (ví dụ ô tìm kiếm đợi ngừng gõ rồi mới tìm), cùng việc nối tiếp của chúng.
  Việc trang tự làm không do thao tác (tự cập nhật đều đặn, hẹn giờ đặt sau khi nhận trả lời) không làm script đợi.
"""

# Cài trước khi code của trang chạy (context.add_init_script) hoặc vào trang đang mở (page.evaluate). Cài hai lần không sao.
INIT_JS = r"""(() => {
  if (window.__tw) return;
  const KEY = '__tw_events';
  const W = window.__tw = {
    touched: new WeakSet(), lastPress: null, busy: true, pending: 0, inAction: false, actions: 0, id: Math.random().toString(36).slice(2),
    shown: [],
    load() { try { return JSON.parse(sessionStorage.getItem(KEY) || '[]'); } catch (e) { return []; } },
    clear() { try { sessionStorage.removeItem(KEY); } catch (e) {} },
    push(ev) {
      const all = W.load();
      if (all.length < 200) { all.push(ev); try { sessionStorage.setItem(KEY, JSON.stringify(all)); } catch (e) {} }
    },
  };
  const nameOf = el => {
    const lab = el.labels && el.labels[0] ? el.labels[0].innerText.trim() : '';
    return (lab || el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.name || el.id || el.type || '').slice(0, 60);
  };
  document.addEventListener('input', e => { if (e.isTrusted && e.target && 'value' in e.target) W.touched.add(e.target); }, true);
  const press = (e, how) => {
    if (!e.isTrusted) return;
    const t = e.target || {};
    // Ô nhập: chỉ lấy tên ô (không bao giờ lấy chữ trong ô, có thể là mật khẩu). Nút: chữ trên nút.
    const isBox = t.matches && t.matches('input:not([type=button]):not([type=submit]):not([type=reset]),textarea,select');
    if (isBox && how === 'click') return;   // bấm chuột vào ô để gõ: không phải cú bấm gửi
    const label = isBox ? 'Enter trong ô ' + nameOf(t) : (t.innerText || t.value || (t.getAttribute && t.getAttribute('aria-label')) || '');
    W.lastPress = (label + '').replace(/\s+/g, ' ').trim().slice(0, 40) || how;
  };
  document.addEventListener('click', e => press(e, 'click'), true);
  document.addEventListener('keydown', e => { if (e.key === 'Enter') press(e, 'Enter'); }, true);
  for (const C of [HTMLInputElement, HTMLTextAreaElement]) {
    const d = Object.getOwnPropertyDescriptor(C.prototype, 'value');
    Object.defineProperty(C.prototype, 'value', {
      configurable: true, enumerable: d.enumerable,
      get() { return d.get.call(this); },
      set(v) {
        const before = d.get.call(this);
        d.set.call(this, v);
        const after = d.get.call(this);
        if (W.touched.has(this) && before !== after && before !== '')
          W.push({type: after === '' ? 'cleared' : 'changed', field: nameOf(this), after_press: W.lastPress, path: location.pathname});
      },
    });
  }
  const reset0 = HTMLFormElement.prototype.reset;
  HTMLFormElement.prototype.reset = function () {
    const had = [...this.elements].some(e => W.touched.has(e) && e.value);
    reset0.call(this);
    if (had) W.push({type: 'cleared', field: '(cả form, form.reset)', after_press: W.lastPress, path: location.pathname});
  };
  new MutationObserver(list => {
    for (const m of list) for (const n of m.removedNodes) {
      if (n.nodeType !== 1) continue;
      const els = n.matches('input,textarea') ? [n] : [...n.querySelectorAll('input,textarea')];
      for (const el of els) if (W.touched.has(el) && el.value)
        W.push({type: 'removed', field: nameOf(el), after_press: W.lastPress, path: location.pathname});
    }
  }).observe(document, {childList: true, subtree: true});
  // Chữ đã HIỆN RA trên màn hình kể từ thao tác thật gần nhất (kể cả thông báo chớp nhanh rồi tự ẩn): ghi chữ của phần tử
  // vừa thêm, vừa đổi chữ hoặc vừa đổi thuộc tính, nếu lúc đó nó đang được vẽ trên màn hình. Tối đa 300 mục, mỗi mục 300 ký tự.
  const rendered = el => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const note = el => {
    if (!el || el.nodeType !== 1 || W.shown.length >= 300 || !rendered(el)) return;
    const t = (el.textContent || '').replace(/\s+/g, ' ').trim();
    if (t && t.length <= 300 && W.shown[W.shown.length - 1] !== t) W.shown.push(t);
  };
  new MutationObserver(list => {
    for (const m of list) {
      if (m.type === 'childList') m.addedNodes.forEach(n => note(n.nodeType === 1 ? n : n.parentElement));
      else note(m.type === 'characterData' ? m.target.parentElement : m.target);
    }
  }).observe(document, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['class', 'style', 'hidden', 'open']});
  // Đếm việc trang đang dở (lúc khởi động và sau mỗi thao tác thật). Xong một việc thì bớt đếm ở lượt sau (setTimeout 0):
  // khi đó mọi đoạn code trang móc vào trả lời (then, await, đọc thân) đã chạy xong. Việc mở ra trong lúc đang dở cũng được đếm.
  const st0 = window.setTimeout.bind(window), ct0 = window.clearTimeout.bind(window);
  const checkReady = () => { if (W.busy && W.pending === 0 && document.readyState === 'complete') W.busy = false; };
  const begin = () => { if (!W.busy) return () => {}; W.pending++; let done = false;
    return () => { if (done) return; done = true; st0(() => { W.pending--; checkReady(); }, 0); }; };
  window.addEventListener('load', () => st0(checkReady, 0));
  if (document.readyState === 'complete') st0(checkReady, 0);   // cài muộn vào trang đã tải xong
  // Thao tác thật của người dùng: mở một khoảng "đang xử lý" kéo tới hết lượt xử lý sự kiện đó.
  const action = e => {
    if (!e.isTrusted) return;
    W.busy = true; W.pending++; W.inAction = true; W.actions++; W.shown = [];
    st0(() => { W.inAction = false; W.pending--; checkReady(); }, 0);
  };
  for (const ev of ['click', 'keydown', 'input', 'change', 'submit']) document.addEventListener(ev, action, true);
  // Hẹn giờ trang đặt ngay trong lúc xử lý thao tác: đếm tới khi chạy xong (hoặc bị hủy).
  const timers = new Map();
  window.setTimeout = function (fn, ms, ...args) {
    if (!W.inAction || typeof fn !== 'function') return st0(fn, ms, ...args);
    const end = begin();
    const id = st0(function () { timers.delete(id); try { return fn.apply(this, arguments); } finally { end(); } }, ms, ...args);
    timers.set(id, end);
    return id;
  };
  window.clearTimeout = function (id) { const end = timers.get(id); if (end) { timers.delete(id); end(); } return ct0(id); };
  for (const m of ['json', 'text', 'arrayBuffer', 'blob', 'formData']) {
    const r0 = Response.prototype[m];
    if (r0) Response.prototype[m] = function () { const end = begin(); const pr = r0.apply(this, arguments); pr.then(end, end); return pr; };
  }
  const fetch0 = window.fetch;
  window.fetch = function (input, init) {
    const end = begin(); const pr = fetch0.apply(this, arguments); pr.then(end, end); return pr; };
  const send0 = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function () {
    const end = begin(); this.addEventListener('loadend', end); return send0.apply(this, arguments); };
})()"""

# Ô mà trình duyệt không cho gõ từng phím theo cách người dùng thấy (ô ngày, giờ, màu, thanh kéo): điền thẳng.
_FILL_DIRECT_TYPES = {"date", "time", "datetime-local", "month", "week", "color", "range", "file", "hidden"}


def install(context):
    """Cài người canh cho mọi trang mở ra từ `context` (gọi ngay sau khi tạo context)."""
    context.add_init_script(INIT_JS)


_READY_JS = "() => document.readyState === 'complete' && !!window.__tw && !window.__tw.busy"


def wait_ready(page, timeout_ms=30_000):
    """Đợi trang xử lý xong như người đợi trang phản hồi: lúc mở trang và sau mỗi thao tác (xem đầu file).
    Trang chuyển sang trang mới trong lúc đợi thì đợi trang mới sẵn sàng. Trang đã đóng (ví dụ cửa sổ bật lên tự đóng) thì thôi.
    `timeout_ms` chỉ là lúc thôi chờ: quá hạn thì báo Không kết luận, không đoán là đã xong."""
    from .errors import WaitTimeout
    if page.is_closed():
        return
    for _ in range(5):   # mỗi vòng là một lần trang chuyển đi (đếm lần, không phải thời gian)
        try:
            ensure(page)
            page.wait_for_function(_READY_JS, timeout=timeout_ms)
            return
        except Exception as e:  # noqa: BLE001
            text = f"{type(e).__name__}: {e}"[:300]
            if page.is_closed():
                return
            if "Timeout" in text:
                raise WaitTimeout(f"Trang chưa xử lý xong sau {timeout_ms // 1000} giây (còn việc trang đang làm dở: yêu cầu mạng "
                                  "chưa có trả lời hoặc hẹn giờ chưa chạy); chưa kiểm gì để không kết luận sai") from None
            if not any(k in text for k in ("context was destroyed", "navigat", "Execution context")):
                raise
            page.wait_for_load_state("domcontentloaded")
    raise WaitTimeout("Trang chuyển đi liên tục 5 lần trong lúc đợi; chưa kiểm gì để không kết luận sai")


def action_mark(page):
    """Dấu của "thao tác thật gần nhất" trên trang (đổi khi có cú bấm/gõ mới hoặc trang mới). Rỗng nếu không đọc được."""
    try:
        return page.evaluate("() => window.__tw ? window.__tw.id + ':' + window.__tw.actions : ''") or ""
    except Exception:  # noqa: BLE001
        return ""


def ensure(page):
    """Cài người canh vào trang đang mở (trang tạo trước khi cài cho context). Không đổi gì nếu đã có."""
    page.evaluate(INIT_JS)


def type_like_user(box, value):
    """Đợi trang sẵn sàng, rồi xóa ô và gõ từng phím như người dùng (trang nhận đủ sự kiện bàn phím: ô định dạng, đếm ký tự,
    gợi ý, giới hạn độ dài). Ô ngày/giờ/màu/thanh kéo thì điền thẳng vì trình duyệt không cho gõ kiểu chữ."""
    wait_ready(box.page)
    value = str(value)
    kind = (box.get_attribute("type") or "").lower()
    if kind in _FILL_DIRECT_TYPES:
        box.fill(value)
        return
    box.clear()
    if value:
        box.press_sequentially(value)


def take_events(page):
    """Lấy và xóa các điều người canh ghi được trên trang (giữ qua các lần chuyển trang cùng tên miền). Không lỗi nếu trang đã đóng."""
    try:
        return page.evaluate("() => { if (!window.__tw) return []; const a = window.__tw.load(); window.__tw.clear(); return a; }") or []
    except Exception:  # noqa: BLE001  (trang đã đóng hoặc đang chuyển: không có gì để đọc)
        return []


def notes_from(events):
    """Đổi điều người canh ghi thành câu lưu ý cho kết quả ca (gộp câu trùng, kèm số lần)."""
    counts = {}
    for ev in events:
        field = ev.get("field") or "?"
        when = f"sau khi bấm '{ev['after_press']}'" if ev.get("after_press") else "trước khi bấm gì"
        if ev.get("type") == "cleared":
            text = f"Trang tự xóa chữ đã gõ trong ô '{field}' {when}"
        elif ev.get("type") == "changed":
            text = f"Trang tự đổi chữ đã gõ trong ô '{field}' {when}"
        else:
            text = f"Trang vẽ lại form, ô '{field}' đã gõ bị bỏ đi {when}"
        counts[text] = counts.get(text, 0) + 1
    return [t + (f" ({n} lần)" if n > 1 else "") for t, n in counts.items()]


def shown_since_action(page):
    """Các chữ đã hiện ra trên màn hình kể từ thao tác thật gần nhất (kể cả chữ đã tự ẩn)."""
    try:
        return page.evaluate("() => (window.__tw && window.__tw.shown) || []")
    except Exception:  # noqa: BLE001  (trang đang chuyển)
        return []
