"""Đối tượng `ctx` đưa cho hàm `run(ctx)` của từng script test case.

Script test case KHÔNG thấy mật khẩu: dùng phiên đã lưu, hoặc `ctx.sign_in(account)` (thư viện đọc `.env`, điền form, bấm Đăng nhập đúng một lần).
"""
import re
import time
from pathlib import Path

from . import failure_counter, session, watch
from .api import ApiActions
from .errors import PreconditionNotMet, SessionExpired, WaitTimeout  # noqa: F401  (runner và script cũ nhập từ đây)
from .results import Check
from .web import WebActions


def _as_list(v):
    return [] if not v else [v] if isinstance(v, str) else list(v)


# Vẽ khung đỏ quanh từng đoạn chữ (theo vị trí thật trên màn hình), trả về [(chữ, có thấy không)]
_JS_MARK = """(items) => {
  const out = [];
  for (const [t, color] of items) {
    const green = color === "green";
    const line = green ? "#1B8F3A" : "#E5252A", fill = green ? "rgba(27,143,58,.16)" : "rgba(229,37,42,.16)";
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let n, found = false;
    while ((n = walker.nextNode())) {
      const i = n.nodeValue.indexOf(t);
      if (i < 0) continue;
      const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + t.length);
      const b = r.getBoundingClientRect();
      if (b.width === 0 && b.height === 0) continue;
      const d = document.createElement('div'); d.className = '__loi__';
      d.style.cssText = 'position:fixed;left:' + (b.left - 5) + 'px;top:' + (b.top - 4) + 'px;width:' + (b.width + 10) + 'px;height:' + (b.height + 8) +
        'px;border:3px solid ' + line + ';border-radius:6px;background:' + fill + ';box-shadow:0 0 0 2px rgba(255,255,255,.75);z-index:2147483647;pointer-events:none';
      const tag = document.createElement('div'); tag.className = '__loi__';
      tag.textContent = green ? 'ĐẠT' : 'LỖI';
      tag.style.cssText = 'position:fixed;left:' + (b.left - 5) + 'px;top:' + (b.top - 24 < 2 ? b.bottom + 7 : b.top - 24) + 'px;background:' + line + ';color:#fff;font:700 11px/1 sans-serif;padding:3px 6px;border-radius:4px;z-index:2147483647;pointer-events:none';
      document.body.appendChild(d); document.body.appendChild(tag); found = true; break;
    }
    out.push([t, found]);
  }
  return out;
}"""


def _vary_password(password, variant):
    if variant == "as_is":
        return password
    if variant == "trailing_space":
        return password + " "
    if variant == "swap_letter_case":
        for i, ch in enumerate(password):
            if ch.isalpha():
                return password[:i] + ch.swapcase() + password[i + 1:]
        raise PreconditionNotMet("Mật khẩu đúng không có chữ cái nào để đổi hoa/thường")
    raise ValueError(f"variant không hợp lệ: {variant}")


# Ô mật khẩu theo mọi dấu hiệu, vì nút "Hiện mật khẩu" đổi type thành text mà ô vẫn chứa mật khẩu.
_SECRET_INPUTS = ("input[type=password], input[autocomplete$=password i], input[id*=password i], input[name*=password i], "
                  "input[aria-label*=password i], input[aria-label*=\"mật khẩu\" i], input[placeholder*=password i], "
                  "input[placeholder*=\"mật khẩu\" i]")

class Context(WebActions, ApiActions):
    """`ctx` của script ca: phần lõi ở đây (đăng nhập, mở trang, chụp ảnh, ghi ý kiểm); hàm web ở `web.py`, hàm API ở `api.py`."""
    _warned_no_ffmpeg = False

    def __init__(self, cfg, browser, info, case_results, image_prefix):
        self.cfg = cfg
        self._browser = browser
        self._info = info
        self._result = case_results
        self._image_prefix = image_prefix
        self._pages = {}
        self._accounts = [t.upper() for t in info.get("accounts", [])]
        self._failure_budget = info.get("wrong_attempts", 0)   # số lần cố ý nhập sai ca này được phép
        self._failures_used = 0
        self._record_video = info.get("record_video", True)
        self._video_dir = cfg.screenshots_dir / "video-tmp" / image_prefix
        self._videos = []
        self._record_trace = info.get("record_trace", True)
        self._trace_dir = cfg.screenshots_dir / "trace-tmp" / image_prefix
        self._traces = []
        self._secret_typed = False   # ca đã gõ mật khẩu thật: trace ghi lại chữ đã gõ nên không giữ trace
        self._responses = []   # phản hồi fetch/xhr trong ca, đọc tên trường và kiểu ở _collect_apis()

    # --- trang theo tài khoản ---
    def page_for(self, account=None):
        """Trang của tài khoản `ma` (mặc định tài khoản đầu tiên; không có tài khoản = chưa đăng nhập)."""
        account = (account or (self._accounts[0] if self._accounts else "")).upper()
        if account in self._pages:
            return self._pages[account]
        options = {"viewport": {"width": 1366, "height": 800}}
        if self._record_video:
            options["record_video_dir"] = str(self._video_dir)
            options["record_video_size"] = {"width": 1366, "height": 800}
        if account:
            if account not in self._accounts:
                raise ValueError(f"Tài khoản {account} chưa khai trong CASE_INFO['tai_khoan']")
            f = session.session_file(self.cfg, account)
            if not f.exists():
                raise SessionExpired(f"Chưa có phiên đã lưu của {account}")
            options["storage_state"] = str(f)
        context = self._browser.new_context(**options)
        watch.install(context)
        if account and not session.is_session_valid(self.cfg, context):
            context.close()
            raise SessionExpired(f"Phiên của {account} đã hết hạn")
        try:
            page = context.new_page()
        except Exception as error:  # noqa: BLE001
            if not (self._record_video and "ffmpeg" in str(error).lower()):
                raise
            # chưa cài ffmpeg của Playwright: chạy tiếp không quay video (cài: python -m playwright install ffmpeg)
            context.close()
            self._record_video = False
            options.pop("record_video_dir", None)
            options.pop("record_video_size", None)
            context = self._browser.new_context(**options)
            watch.install(context)
            page = context.new_page()
            if not Context._warned_no_ffmpeg:
                Context._warned_no_ffmpeg = True
                print("  (chưa cài ffmpeg cho Playwright nên không quay video; cài bằng: python -m playwright install ffmpeg)")
        if self._record_trace:
            try:   # ghi từng bước (ảnh, DOM, mạng) để xem lại ca lỗi bằng Trace Viewer; ca Đạt thì bỏ
                page.context.tracing.start(screenshots=True, snapshots=True)
            except Exception as error:  # noqa: BLE001
                print(f"  (không ghi được trace: {type(error).__name__}: {error})")
                self._record_trace = False
        self._pages[account] = page
        page.on("response", lambda r: self._responses.append(r) if r.request.resource_type in ("fetch", "xhr") else None)
        if self._record_video:
            self._videos.append((account, page.video))
        return page

    @property
    def page(self):
        return self.page_for()

    def sign_in(self, account, page_key=""):
        """Điền form đăng nhập bằng tài khoản test trong `.env` rồi bấm ĐÚNG MỘT LẦN, trên trang chưa đăng nhập `page_key`
        (mặc định trang ẩn danh của ca). Trang phải đang hiện form. Không thành công → không kết luận ca (điều kiện trước sai).

        Script ca không thấy mật khẩu. Đăng nhập đúng đưa bộ đếm sai về 0; đăng nhập sai chỉ xảy ra khi `.env` sai.
        """
        if self.cfg.login_mode == "manual":
            raise PreconditionNotMet("Dự án đăng nhập tay (login.mode = manual): người test chạy auto_login.py --manual trước, ca dùng phiên đã lưu (khai accounts)")
        username, password = self.cfg.get_credentials(account)
        self._secret_typed = True
        ok, description = session.login_once(self.page_for(page_key), self.cfg, username, password, notes=self._result.notes)
        if not ok:
            raise PreconditionNotMet(f"Đăng nhập {account} không thành công ({description})")

    def verify_account_ready(self, account):
        """Mở đầu ca có nhập sai: đăng nhập ĐÚNG một lần trên trang riêng (rồi đóng) để chắc tài khoản dùng được và chưa bị chặn.
        KHÔNG đưa bộ đếm sai về 0 (quan sát 2026-11-19). Bị chặn theo ghi nhận hoặc đăng nhập không được → không kết luận ca.
        Runner tự gọi khi CASE_INFO có `ready_account`."""
        if self._failure_budget and self.cfg.max_consecutive_failures is None and getattr(self.cfg, "lockout", None) is not False:
            raise PreconditionNotMet("Ca có nhập sai nhưng " + failure_counter.NO_CAP)
        blocked = failure_counter.block_message(self.cfg)
        if blocked:
            raise PreconditionNotMet(blocked[0].upper() + blocked[1:] + ": chờ rồi chạy lại")
        username, password = self.cfg.get_credentials(account)
        context = self._browser.new_context()
        watch.install(context)
        try:
            page = context.new_page()
            page.goto(self.cfg.url + "/", wait_until="domcontentloaded")
            ok, description = session.login_once(page, self.cfg, username, password, notes=self._result.notes)
        finally:
            context.close()
        if not ok:
            raise PreconditionNotMet(f"Không đăng nhập đúng được {account} để bắt đầu ca ({description})")

    def submit_login(self, username, password="", *, expect_success, password_of=None, variant="as_is", via="button", page_key=""):
        """Gửi form đăng nhập ĐÚNG MỘT LẦN trên trang `page_key` (đang hiện form) và trả mã máy chủ trả về (None nếu không có yêu cầu nào).

        - `username`: chữ gõ vào ô tên đăng nhập, đúng nguyên văn (có thể để trống, có khoảng trắng, chữ thường…).
        - Mật khẩu: `password` là chữ giả gõ nguyên văn; hoặc `password_of="NV01"` lấy mật khẩu đúng trong `.env` (script không thấy)
          kèm `variant`: "as_is" | "swap_letter_case" (đổi hoa/thường một chữ cái) | "trailing_space" (thêm một dấu cách cuối).
        - `via`: "button" | "enter_in_id" | "enter_in_password".
        - `expect_success=False`: lần cố ý nhập sai. Thư viện từ chối (không kết luận ca) khi vượt trần liên tiếp của bộ đếm,
          đang bị chặn, hoặc vượt `wrong_attempts` khai trong CASE_INFO.
        - Làm như tester: đợi trang sẵn sàng, gõ, bấm một lần; không gõ lại, không chặn hay sửa yêu cầu của trang.
          Điều thấy được (trang xóa/đổi chữ đã gõ, thông báo trang hiện, trang gửi nhiều lần) ghi vào lưu ý của ca.
          Trang đã gửi mà chưa thấy trả lời: Không kết luận, không đoán mã trả về.
        Mật khẩu không bao giờ được in ra.
        """
        # Chỉ tài khoản có thật + mật khẩu sai mới làm khóa tài khoản (Sunny chốt 2026-12-17): email không tồn tại, sai dạng,
        # ô trống không đếm và không bị trần chặn. Đang bị chặn theo máy (429) thì dừng mọi lần cố ý nhập sai.
        counts = self.cfg.is_test_account(username)
        if not expect_success:
            blocked = failure_counter.block_message(self.cfg)
            if blocked:
                raise PreconditionNotMet(f"Dừng, không cố ý nhập sai thêm: {blocked}")
            reason = failure_counter.refusal_reason(self.cfg) if counts else None
            if reason:
                raise PreconditionNotMet(f"Dừng, không cố ý nhập sai thêm: {reason}")
            if counts and self._failures_used >= self._failure_budget:
                raise PreconditionNotMet(f"Dừng: ca chỉ khai được nhập sai {self._failure_budget} lần (CASE_INFO wrong_attempts)")
        if password_of:
            self._secret_typed = True
            _, password = self.cfg.get_credentials(password_of)
            password = _vary_password(password, variant)
        page = self.page_for(page_key)
        cfg = self.cfg
        sent = session.send_login_form(page, cfg, username, password, via=via, wait_ms=10_000)
        for note in sent.notes:
            if note not in self._result.notes:
                self._result.notes.append(note)
        for code in sent.statuses:
            failure_counter.record(cfg, code, counts=counts)
            if code in (400, 401) and counts:
                self._failures_used += 1
        if sent.outcome == "no_answer":
            raise PreconditionNotMet(sent.notes[-1])
        status = sent.status   # None: trang không gửi gì; điều trang hiện/làm nằm trong lưu ý của ca
        return status

    def _collect_watch(self):
        """Đưa điều người canh thấy trên các trang của ca (trang tự xóa/đổi chữ đã gõ, vẽ lại form) vào lưu ý kết quả ca.
        Runner gọi trước khi đóng trang."""
        for page in list(self._pages.values()):
            for note in watch.notes_from(watch.take_events(page)):
                if note not in self._result.notes:
                    self._result.notes.append(note)

    def _collect_apis(self, limit=40):
        """Ghi vào kết quả ca các API trang đã gọi (mỗi phương thức + đường dẫn một lần): mã trả về, tên trường và kiểu JSON.
        Không ghi giá trị, không ghi API ngoài dự án. Runner gọi trước khi đóng trang."""
        from urllib.parse import urlparse

        from .explore import _short_url, json_shape, mask
        hosts = {urlparse(self.cfg.url).netloc, urlparse(self.cfg.api_url).netloc}
        seen = set()
        for r in self._responses:
            if urlparse(r.url).netloc not in hosts:
                continue
            url = mask(_short_url(r.url, urlparse(self.cfg.url).netloc))
            key = (r.request.method, url)
            if key in seen or len(seen) >= limit:
                continue
            seen.add(key)
            shape = None
            if "json" in (r.headers.get("content-type") or "") and r.status < 300:
                try:
                    shape = [f"{path}: {kind}" for path, kind in json_shape(r.json())]
                except Exception:  # noqa: BLE001
                    shape = None
            self._result.apis.append({"method": r.request.method, "url": url, "status": r.status, "shape": shape})

    def line(self):
        for key, pg in self._pages.items():
            if self._record_trace:
                tmp = self._trace_dir / f"{key.lower() or 'chua-dang-nhap'}.zip"
                try:
                    self._trace_dir.mkdir(parents=True, exist_ok=True)
                    pg.context.tracing.stop(path=str(tmp))
                    self._traces.append((key, tmp))
                except Exception:  # noqa: BLE001
                    pass
            try:
                pg.context.close()  # đóng context thì file video mới được ghi xong
            except Exception:  # noqa: BLE001
                pass

    def finalize_videos(self, keep):
        """Sau khi đóng trang: giữ video (chuyển sang evidence/<dự-án>/chay-test/video/) nếu `keep`, ngược lại xóa."""
        import shutil

        for account, video in self._videos:
            try:
                src = Path(video.path())
            except Exception:  # noqa: BLE001
                continue
            if not src.exists():
                continue
            if keep:
                dest_dir = self.cfg.screenshots_dir / "video"
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / f"{self._image_prefix}{('-' + account.lower()) if account else ''}-{time.strftime('%Y%m%d-%H%M%S')}.webm"
                shutil.move(str(src), str(dest))
                self._result.videos.append(str(dest.relative_to(self.cfg.screenshots_dir.parents[2])).replace(chr(92), "/"))
            else:
                src.unlink(missing_ok=True)
        try:
            self._video_dir.rmdir()
            self._video_dir.parent.rmdir()
        except OSError:
            pass

    def finalize_traces(self, keep):
        """Sau khi đóng trang: giữ trace (evidence/<dự-án>/chay-test/trace/, không vào git) nếu `keep`, ngược lại xóa.
        Ca đã gõ mật khẩu thật (sign_in, password_of) thì không giữ: trace ghi lại chữ đã gõ và yêu cầu gửi đi."""
        import shutil

        kept = []
        for account, src in self._traces:
            if not src.exists():
                continue
            if keep and not self._secret_typed:
                dest_dir = self.cfg.screenshots_dir / "trace"
                dest_dir.mkdir(parents=True, exist_ok=True)
                dest = dest_dir / f"{self._image_prefix}{('-' + account.lower()) if account else ''}-{time.strftime('%Y%m%d-%H%M%S')}.zip"
                shutil.move(str(src), str(dest))
                kept.append(str(dest.relative_to(self.cfg.screenshots_dir.parents[2])).replace(chr(92), "/"))
            else:
                src.unlink(missing_ok=True)
        for rel in kept:
            self._result.notes.append(f"Trace từng bước của ca (chỉ trên máy này, không vào git): {rel}. "
                                      f"Mở xem: python -m playwright show-trace {rel}")
        if keep and self._secret_typed and self._traces:
            self._result.notes.append("Không giữ trace vì ca có gõ mật khẩu thật (trace ghi lại chữ đã gõ): xem ảnh và video")
        try:
            self._trace_dir.rmdir()
            self._trace_dir.parent.rmdir()
        except OSError:
            pass

    # --- dữ liệu ca tạo ra ---
    def unique_value(self, prefix="auto"):
        """Giá trị mới mỗi lần chạy, nhìn vào biết ca nào tạo: `<prefix>_<mã ca>_<ngày giờ>_<4 ký tự ngẫu nhiên>`.
        Dùng cho tên, mã của dữ liệu ca tạo ra (đăng ký, tạo đơn), chỉ khi người dùng đã cho phép tạo dữ liệu thật.
        Giá trị được ghi vào lưu ý của ca để người test tìm và dọn sau.
        Ví dụ: `ten = ctx.unique_value("khach")` → `khach_tc005_20261218143005_a1b2`"""
        import secrets

        code = re.sub(r"[^a-z0-9]", "", str(self._info.get("code", "")).lower()) or "ca"
        value = f"{prefix}_{code}_{time.strftime('%Y%m%d%H%M%S')}_{secrets.token_hex(2)}"
        self._result.notes.append(f"Ca tạo giá trị mới: {value} (dọn dữ liệu này sau nếu cần)")
        return value

    def unique_email(self, prefix="auto", domain=None):
        """Email mới mỗi lần chạy, nhìn vào biết ca nào tạo. Tên miền: `domain`, hoặc `email_domain` trong auto-data.json,
        mặc định `example.com` (tên miền dành riêng cho ví dụ, không gửi tới ai thật).
        Ví dụ: `ctx.fill("Email", ctx.unique_email("dangky"))` → `dangky.tc005.20261218143005.a1b2@example.com`"""
        domain = domain or self.cfg.test_data.get("email_domain") or "example.com"
        return self.unique_value(prefix).replace("_", ".") + "@" + domain

    # --- thao tác ---
    def goto(self, path="/", account=None):
        """Mở địa chỉ `path` tính từ địa chỉ gốc của dự án.
        Ví dụ: `ctx.goto("/")`"""
        self.page_for(account).goto(self.cfg.url + path, wait_until="domcontentloaded")

    def wait_text(self, plain, account=None, timeout_ms=20_000):
        """Chờ chữ hiện trên trang (trang hay ở 'Đang tải…' vài giây). Quá hạn → WaitTimeout (ca ra Không kết luận)."""
        try:
            self.page_for(account).get_by_text(plain).first.wait_for(state="visible", timeout=timeout_ms)
        except Exception as error:  # noqa: BLE001
            raise WaitTimeout(f"Chờ chữ '{plain}' quá {timeout_ms // 1000} giây ({type(error).__name__})") from error
        self._confirm(account)

    def poll_until(self, fn, seconds=15, account=None):
        """Gọi ham() mỗi 0,5 giây tới khi trả giá trị đúng (hoặc hết `giay`); trả giá trị cuối cùng.

        Dùng cho dữ liệu hiện sau vài giây (số phiên bản ở chân trang, khuyến nghị cập nhật sau khi lưu…).
        Hết giờ KHÔNG ném lỗi: script tự quyết định đó là Không đạt hay không kết luận.
        """
        value = None
        for _ in range(int(seconds * 2) + 1):
            value = fn()
            if value:
                return value
            self.page_for(account).wait_for_timeout(500)
        return value

    def page_text(self, account=None):
        """Toàn bộ chữ đang hiện trên trang (một chuỗi)."""
        return self.page_for(account).inner_text("body")

    def screenshot(self, title="man-hinh", account=None, hide=None):
        """Chụp ảnh bằng chứng của trang. `hide`: bộ chọn hoặc Locator (một hay danh sách) bị che bằng ô màu trong ảnh này.
        Ví dụ: `ctx.screenshot("sau-dang-nhap", hide="#demo-password")`"""
        self.cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
        f = self.cfg.screenshots_dir / f"{self._image_prefix}-{title}-{time.strftime('%Y%m%d-%H%M%S')}.png"
        page = self._pg(account)
        extra = [page.locator(t) if isinstance(t, str) else t for t in _as_list(hide)] if hide is not None else []
        page.screenshot(path=str(f), mask=self._masks(page) + extra)
        path = str(f.relative_to(self.cfg.screenshots_dir.parents[2]))
        self._result.images.append(path)
        return path

    # --- dữ liệu test và điều kiện trước ---
    def test_data(self, key):
        """Giá trị từ `testing/<dự-án>/auto-data.json` (ví dụ id hồ sơ nháp). Thiếu/rỗng → không kết luận."""
        value = self.cfg.test_data.get(key)
        if not value:
            raise PreconditionNotMet(
                f"Chưa điền '{key}' trong testing/{self.cfg.project}/auto-data.json (xem docs/chay-test-tu-dong.md)"
            )
        return value

    def precondition(self, title, passed):
        """Kiểm điều kiện trước. Sai → KHÔNG kết luận ca (không phải Không đạt)."""
        if not passed:
            raise PreconditionNotMet(f"Điều kiện trước chưa đúng: {title}")

    # --- kiểm tra ---
    def _masks(self, page):
        """Vùng luôn che trong ảnh: ô mật khẩu (kể cả lúc đang bấm Hiện mật khẩu, type đã đổi thành text) và các vùng dự án khai
        ở `screenshot_hide`."""
        return [page.locator(_SECRET_INPUTS)] + [page.locator(sel) for sel in self.cfg.screenshot_hide]

    def check_main(self, title, passed, note="", mark_text=None, account=None, error_note="", expected=None, seen=None):
        """Ý chính: sai là Không đạt. `mark_text`: chữ trên trang (hoặc danh sách chữ) sẽ được TÔ ĐỎ trong ảnh bằng chứng khi ý này sai.
        `error_note`: câu mô tả lỗi ở bước nào, in dưới ảnh đó (ví dụ "Lỗi ở bước 5: thanh điều hướng hiện chữ DEFAULT, đáng ra không có").
        `expected`, `seen`: mong đợi gì và thấy gì (các hàm check_* tự ghi; tự viết check_main thì nên ghi, để người đọc kết quả
        tự đối chiếu được). Ý sai thì chụp ảnh trang ngay lúc đó."""
        self._add_check("main", title, passed, note, mark_text, account, error_note, expected, seen)

    def check_minor(self, title, passed, note="", mark_text=None, account=None, error_note="", expected=None, seen=None):
        """Ý phụ: sai chỉ ghi nhận, kết luận 'Đạt kèm ý phụ sai'. Tham số như check_main."""
        self._add_check("minor", title, passed, note, mark_text, account, error_note, expected, seen)

    def _add_check(self, kind, title, passed, note, mark_text, account, error_note, expected, seen, page=None):
        check = Check(kind, title, bool(passed), note, _as_list(mark_text), (account or "").upper(), error_note,
                      "" if expected is None else str(expected), "" if seen is None else str(seen))
        self._result.checks.append(check)
        if not check.passed:
            check.image = self._failure_image(page if page is not None else self._pages.get(check.account or self._default_key()))

    def _default_key(self):
        return (self._accounts[0] if self._accounts else "").upper()

    def _failure_image(self, page):
        """Chụp trang ngay lúc một ý kiểm sai (trước khi script làm bước sau). Không có trang (ý kiểm API) thì không chụp."""
        if page is None or page.is_closed():
            return ""
        try:
            self.cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
            n = sum(1 for k in self._result.checks if not k.passed)
            f = self.cfg.screenshots_dir / f"{self._image_prefix}-khong-dat-{n}-{time.strftime('%Y%m%d-%H%M%S')}.png"
            page.screenshot(path=str(f), mask=self._masks(page))
            return str(f.relative_to(self.cfg.screenshots_dir.parents[2]))
        except Exception as error:  # noqa: BLE001  (không chụp được thì vẫn giữ kết luận, ghi rõ)
            return f"(không chụp được: {type(error).__name__})"

    def capture_error_screenshots(self):
        """Chụp ảnh có khung quanh chữ đã kiểm (chỉ ý có khai `mark_text`), gọi sau khi script chạy xong:
        - `-loi.png`: chỉ khung ĐỎ quanh chữ của các ý SAI (kèm câu mô tả lỗi), dùng làm ảnh cho bug;
        - `-kiem.png`: khung XANH quanh chữ của các ý ĐẠT và khung đỏ quanh ý sai, để người xem biết đã kiểm chỗ nào. Chỉ chụp khi có ít nhất một khung xanh.
        Chữ không còn thấy trên trang lúc này (ví dụ chữ ở bước trước) thì bỏ qua."""
        failed, caption, all_marks = {}, {}, {}
        for k in self._result.checks:
            if not k.mark_text:
                continue
            for t in k.mark_text:
                all_marks.setdefault(k.account, []).append((t, k.passed))
            if not k.passed:
                failed.setdefault(k.account, []).extend(k.mark_text)
                if k.error_note:
                    caption.setdefault(k.account, []).append(k.error_note)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for account, plain in failed.items():
            pg = self.page_for(account or None)
            seen = pg.evaluate(_JS_MARK, [[t, "red"] for t in dict.fromkeys(plain)])
            if not any(found for _, found in seen):
                continue  # không tìm thấy chữ trên trang: không chụp ảnh sai chỗ
            self.cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
            f = self.cfg.screenshots_dir / f"{self._image_prefix}-loi{('-' + account.lower()) if account else ''}-{stamp}.png"
            pg.screenshot(path=str(f), mask=self._masks(pg))
            pg.evaluate("() => document.querySelectorAll('.__loi__').forEach(e => e.remove())")
            path = str(f.relative_to(self.cfg.screenshots_dir.parents[2]))
            self._result.error_images.append(path)
            if caption.get(account):
                self._result.error_image_captions[path] = " ".join(dict.fromkeys(caption[account]))
        for account, marks in all_marks.items():
            if not any(passed for _, passed in marks):
                continue
            pg = self.page_for(account or None)
            items = [[t, "green" if passed else "red"] for t, passed in dict.fromkeys(marks)]
            seen = dict(pg.evaluate(_JS_MARK, items))
            if not any(seen.get(t) for (t, passed) in dict.fromkeys(marks) if passed):
                pg.evaluate("() => document.querySelectorAll('.__loi__').forEach(e => e.remove())")
                continue
            self.cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
            f = self.cfg.screenshots_dir / f"{self._image_prefix}-kiem{('-' + account.lower()) if account else ''}-{stamp}.png"
            pg.screenshot(path=str(f), mask=self._masks(pg))
            pg.evaluate("() => document.querySelectorAll('.__loi__').forEach(e => e.remove())")
            self._result.images.append(str(f.relative_to(self.cfg.screenshots_dir.parents[2])))
