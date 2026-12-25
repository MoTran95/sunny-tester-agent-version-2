"""Trình duyệt, đăng nhập một lần, lưu và kiểm phiên.

An toàn (memories/pitfalls/dont-trigger-lockouts.md):
- Mỗi lần gọi `dang_nhap` chỉ bấm Đăng nhập ĐÚNG MỘT LẦN, không tự thử lại.
- Không in mật khẩu, không đọc thân yêu cầu đăng nhập, không in giá trị cookie.
- File phiên chứa cookie đăng nhập: nằm ở `.phien-dang-nhap/<dự-án>/` (đã .gitignore).
"""
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

from . import config, failure_counter

MAX_WAIT_MS = 20_000


def launch_browser(p, headless=True):
    """Ưu tiên Chrome, rồi Edge có sẵn trên máy; cuối cùng Chromium của Playwright."""
    error = None
    for channel in ("chrome", "msedge", None):
        try:
            if channel:
                return p.chromium.launch(channel=channel, headless=headless)
            return p.chromium.launch(headless=headless)
        except Exception as e:  # noqa: BLE001
            error = e
    raise RuntimeError(
        "Không mở được Chrome, Edge hay Chromium của Playwright. "
        "Cài Chrome/Edge, hoặc chạy: python -m playwright install chromium\n" + str(error)
    )


def session_file(cfg, account):
    return cfg.sessions_dir / f"{account.upper()}.json"


def age_minutes(cfg, account):
    f = session_file(cfg, account)
    return (time.time() - f.stat().st_mtime) / 60 if f.exists() else None


def delete_session(cfg, account):
    f = session_file(cfg, account)
    if f.exists():
        f.unlink()


def is_session_valid(cfg, context):
    """Phiên trong context còn dùng được không (một yêu cầu GET, không đăng nhập lại)."""
    return context.request.get(cfg.url + cfg.session_check_api).status == 200


def session_status(browser, cfg, account):
    """'ok' | 'missing' | 'expired'."""
    f = session_file(cfg, account)
    if not f.exists():
        return "missing"
    context = browser.new_context(storage_state=str(f))
    try:
        return "ok" if is_session_valid(cfg, context) else "expired"
    finally:
        context.close()




@dataclass
class LoginSend:
    """Điều thấy được sau một lần gõ form đăng nhập và bấm, như tester (người dùng chốt 2026-12-17: tester quan sát và
    ghi lại, không chặn hay sửa gì của hệ thống).
    - "answered": trang đã gửi yêu cầu đăng nhập và máy chủ trả lời; `statuses`: mã của mọi trả lời thấy được.
    - "not_sent": bấm xong, trang không gửi yêu cầu đăng nhập nào (trang tự báo lỗi, xóa ô…: xem `notes`).
    - "no_answer": trang đã gửi nhưng chưa thấy máy chủ trả lời.
    `notes`: mọi điều thấy được để ghi vào kết quả ca (trang xóa/đổi chữ đã gõ, thông báo trang hiện, số lần trang gửi)."""
    outcome: str
    statuses: list = field(default_factory=list)
    sent_count: int = 0
    notes: list = field(default_factory=list)

    @property
    def status(self):
        return self.statuses[0] if self.statuses else None


_JS_PAGE_MESSAGES = """() => {
  const visible = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const sel = '[role=alert],[aria-live],[aria-invalid=true],.error,.invalid-feedback,.field-error,.toast';
  const els = [...document.querySelectorAll(sel)].filter(e => visible(e) && clean(e.innerText));
  return [...new Set(els.map(e => clean(e.innerText).slice(0, 120)))];
}"""


def _page_messages(page):
    try:
        return page.evaluate(_JS_PAGE_MESSAGES) or []
    except Exception:  # noqa: BLE001  (trang đang chuyển: không đọc được)
        return []


def send_login_form(page, cfg, username, password, via="button", wait_ms=MAX_WAIT_MS):
    """Làm như tester: đợi trang sẵn sàng, gõ tên và mật khẩu từng phím, bấm một lần, rồi nhìn và ghi lại điều xảy ra.
    Không gõ lại, không bấm lại, không chặn hay sửa yêu cầu của trang. Trả `LoginSend`.
    `wait_ms` chỉ là lúc thôi chờ trả lời; khi đó không đoán mã trả về.
    `via`: "button" | "enter_in_id" | "enter_in_password"."""
    from . import watch

    login_path = cfg.login_api.rstrip("/")
    sent, answers = [], []

    def is_login(request):
        return request.method == "POST" and urlparse(request.url).path.rstrip("/").endswith(login_path)

    def on_request(request):
        if is_login(request):
            sent.append(request)

    def on_response(response):
        if is_login(response.request):
            answers.append(response.status)

    page.on("request", on_request)
    page.on("response", on_response)
    try:
        password_input = page.locator("input[type=password]").first
        password_input.wait_for(state="visible", timeout=MAX_WAIT_MS)
        id_input = page.get_by_label(re.compile("|".join(re.escape(x) for x in cfg.id_labels), re.I)).first
        watch.type_like_user(id_input, username)
        watch.type_like_user(password_input, password)
        button = page.get_by_role("button", name=re.compile("^(" + "|".join(re.escape(x) for x in cfg.button_labels) + ")$", re.I))
        if via == "enter_in_id":
            id_input.press("Enter")
        elif via == "enter_in_password" or button.count() == 0:
            password_input.press("Enter")
        else:
            button.first.click()
        deadline = time.monotonic() + wait_ms / 1000
        while not answers and time.monotonic() < deadline:
            page.wait_for_timeout(50)
        notes = watch.notes_from(watch.take_events(page))
        if len(sent) > 1:
            notes.append(f"Trang gửi {len(sent)} yêu cầu đăng nhập cho một lần bấm")
        if answers:
            if answers[0] != 200:
                notes += [f"Trang hiện: {m}" for m in _page_messages(page)]
            return LoginSend("answered", list(answers), len(sent), notes)
        notes += [f"Trang hiện: {m}" for m in _page_messages(page)]
        if sent:
            return LoginSend("no_answer", [], len(sent), notes + [
                f"Trang đã gửi yêu cầu đăng nhập nhưng chưa thấy máy chủ trả lời sau {wait_ms // 1000} giây"])
        return LoginSend("not_sent", [], 0, notes + [
            f"Bấm đăng nhập xong, trang không gửi yêu cầu đăng nhập nào trong {wait_ms // 1000} giây"])
    finally:
        page.remove_listener("request", on_request)
        page.remove_listener("response", on_response)


def login_once(page, cfg, username, password, notes=None):
    """Gõ form và đăng nhập như tester (xem `send_login_form`). Trả (thành công, mô tả).
    `notes`: danh sách để thêm điều thấy được (kết quả ca)."""
    sent = send_login_form(page, cfg, username, password)
    if notes is not None:
        notes.extend(x for x in sent.notes if x not in notes)
    for code in sent.statuses:
        failure_counter.record(cfg, code)
    if sent.outcome != "answered":
        return False, sent.notes[-1]
    status_code = sent.status

    if status_code == 200:
        # "hidden" chấp nhận cả ô bị gỡ khỏi trang lẫn ô chỉ bị ẩn (trang một màn đổi giao diện tại chỗ)
        page.locator("input[type=password]").first.wait_for(state="hidden", timeout=MAX_WAIT_MS)
        return True, "200"
    if status_code == 429:
        return False, "429: hệ thống đang chặn tạm vì đăng nhập sai nhiều lần, chờ hết chặn rồi tự thử lại"
    if status_code in (400, 401):
        return False, f"{status_code}: tên đăng nhập hoặc mật khẩu trong .env không đúng, kiểm tra lại .env"
    return False, f"mã trả về bất thường {status_code}"


def manual_login(p, cfg, account, wait_minutes=5):
    """Mở cửa sổ trình duyệt để NGƯỜI TEST tự đăng nhập (SSO, mã xác nhận, captcha…), chờ tới khi `session_check_api` trả 200
    rồi lưu phiên. Thư viện không gõ gì, không đọc mật khẩu, chỉ gửi yêu cầu GET kiểm phiên. Trả mã thoát 0 hoặc 1."""
    account = account.upper()
    cfg.sessions_dir.mkdir(parents=True, exist_ok=True)
    browser = launch_browser(p, headless=False)
    context = browser.new_context(no_viewport=True)
    try:
        page = context.new_page()
        page.goto(cfg.url + "/", wait_until="domcontentloaded")
        print(f"Cửa sổ trình duyệt đã mở. Hãy tự đăng nhập tài khoản {account} (kể cả mã xác nhận). Mình chỉ chờ tối đa {wait_minutes} phút, không gõ gì.")
        deadline = time.time() + wait_minutes * 60
        while time.time() < deadline:
            try:
                if is_session_valid(cfg, context):
                    context.storage_state(path=str(session_file(cfg, account)))
                    print(f"Đã lưu phiên của {account}. Chạy test ngay (phiên chỉ sống khoảng {cfg.session_minutes} phút).")
                    return 0
            except Exception:  # noqa: BLE001
                pass   # trang đang chuyển hướng giữa các bước đăng nhập: thử lại
            page.wait_for_timeout(2000)
        print("Hết thời gian chờ mà chưa thấy đăng nhập xong; chưa lưu phiên.")
        return 1
    finally:
        browser.close()


def login(p, cfg, account, headless=True, reuse=False, keep_open=False):
    """Đăng nhập một tài khoản, lưu phiên. Trả về (mã thoát, trinh_duyet|None, context|None).

    Mã thoát: 0 = xong, 1 = đăng nhập không thành công. Nếu giu_mo=True và thành công thì
    trình duyệt/context được trả về còn mở (người gọi tự đóng).
    """
    from . import watch

    account = account.upper()
    username, password = cfg.get_credentials(account)
    cfg.sessions_dir.mkdir(parents=True, exist_ok=True)
    f = session_file(cfg, account)
    options = {"no_viewport": True} if not headless else {}
    use_saved_session = reuse and f.exists()
    if use_saved_session:
        options["storage_state"] = str(f)

    browser = launch_browser(p, headless)
    context = browser.new_context(**options)
    watch.install(context)   # có mặt từ lúc trang mở: mới biết trang còn việc dở (vài trang xóa ô mật khẩu khi việc đó xong)
    page = context.new_page()
    page.goto(cfg.url + "/", wait_until="domcontentloaded")

    already_logged_in = False
    if use_saved_session:
        already_logged_in = is_session_valid(cfg, context)
        if already_logged_in:
            page.reload(wait_until="domcontentloaded")
            print(f"[{account}] Dùng lại phiên đã lưu.")
        else:
            print(f"[{account}] Phiên đã lưu hết hạn, đăng nhập lại.")

    if not already_logged_in:
        success, description = login_once(page, cfg, username, password)
        if not success:
            print(f"[{account}] Đăng nhập không thành công, dừng (không tự thử lại) — {description}")
            browser.close()
            return 1, None, None
        print(f"[{account}] Đã đăng nhập.")

    me = context.request.get(cfg.url + cfg.session_check_api)
    if me.status != 200:
        print(f"[{account}] Cảnh báo: {cfg.session_check_api} trả về {me.status} sau khi đăng nhập, phiên có thể chưa giữ được.")
    else:
        try:
            role = me.json().get("role")
            if role:
                print(f"[{account}] Vai trò: {role}")
        except Exception:  # noqa: BLE001
            pass
    context.storage_state(path=str(f))
    print(f"[{account}] Đã lưu phiên (hết hạn sau khoảng {cfg.session_minutes} phút).")

    if keep_open:
        return 0, browser, context
    browser.close()
    return 0, None, None
