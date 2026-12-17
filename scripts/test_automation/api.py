"""Hàm API dùng chung cho script ca: gọi API (bằng phiên của trang, không đăng nhập, hoặc token), theo dõi yêu cầu trang gửi đi,
kiểm mã trả về, JSON, kiểu dữ liệu, header.

Gắn vào `ctx` (lớp Context kế thừa ApiActions). Gọi qua `page.request` của Playwright nên tự mang cookie đăng nhập của trang.
An toàn (quy tắc của bộ kit):
- Chỉ gọi tới địa chỉ test của dự án (`<TIỀN_TỐ>_URL`, hoặc `<TIỀN_TỐ>_API_URL` / `api_url` trong auto-config.json khi API ở địa chỉ riêng).
- POST/PUT/PATCH/DELETE có thể tạo, sửa, xóa dữ liệu: bị từ chối (ca ra Không kết luận) trừ khi script ghi `allow_write=True`,
  chỉ ghi khi người dùng đã cho phép rõ, hoặc API chỉ đọc dù dùng POST (tìm kiếm, lọc, đăng nhập lấy token).
- Không in token, cookie, mật khẩu ra kết quả.
Đúng-sai: trường không có trong JSON là sai (không coi như None); danh sách rỗng khi kiểm "mọi phần tử" → Không kết luận.
"""
import json as _json
import re
import time
from urllib.parse import urlparse

from .errors import PreconditionNotMet

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
MISSING = object()   # giá trị "không có trường này" (khác với null của JSON)

_FORMATS = {
    "email": re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+"),
    "uuid": re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"),
    "iso-date": re.compile(r"\d{4}-\d{2}-\d{2}"),
    "iso-datetime": re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?"),
    "url": re.compile(r"https?://\S+"),
}


def json_value(data, path, default=None):
    """Lấy giá trị trong JSON theo đường dẫn chấm: 'user.email', 'items.0.id', 'items.-1.id'. Không có thì trả `default`.
    Ví dụ: `json_value(kq.json, "user.role")`"""
    cur = data
    for part in str(path).split("."):
        if isinstance(cur, list) and re.fullmatch(r"-?\d+", part) and -len(cur) <= int(part) < len(cur):
            cur = cur[int(part)]
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def json_values(data, path):
    """Mọi giá trị khớp đường dẫn có dấu `*` (mọi phần tử của danh sách): 'items.*.price'. Thiếu trường ở phần tử nào thì phần tử đó cho MISSING.
    Ví dụ: `json_values(kq.json, "items.*.id")`"""
    parts = str(path).split(".")
    if "*" not in parts:
        return [json_value(data, path, MISSING)]
    i = parts.index("*")
    head = json_value(data, ".".join(parts[:i]), MISSING) if i else data
    if not isinstance(head, list):
        return [MISSING]
    rest = ".".join(parts[i + 1:])
    out = []
    for item in head:
        out += json_values(item, rest) if rest else [item]
    return out


def _type_ok(value, expected):
    if isinstance(expected, tuple):
        return any(_type_ok(value, e) for e in expected)
    if value is MISSING:
        return False
    if expected is None:
        return value is None
    if isinstance(expected, str):
        if expected == "non-empty":
            return value not in (None, "", [], {})
        return isinstance(value, str) and bool(_FORMATS[expected].fullmatch(value))
    if expected is int:
        return type(value) is int
    if expected is float:
        return type(value) is float
    return type(value) is expected


def _type_name(expected):
    if isinstance(expected, tuple):
        return " hoặc ".join(_type_name(e) for e in expected)
    return "null" if expected is None else expected if isinstance(expected, str) else expected.__name__


def _show(value):
    return "(không có trường)" if value is MISSING else repr(value)


class ApiResult:
    """Kết quả một lần gọi API: `status`, `ok` (2xx), `json` (None nếu không phải JSON), `text`, `headers`, `ms`, `get('a.b')`."""

    def __init__(self, method, url, status, headers, text, ms):
        self.method, self.url, self.status, self.text, self.ms = method, url, status, text, ms
        self.headers = {k.lower(): v for k, v in headers.items()}

    @property
    def ok(self):
        return 200 <= self.status < 300

    @property
    def json(self):
        try:
            return _json.loads(self.text)
        except (TypeError, ValueError):
            return None

    def get(self, path, default=None):
        return json_value(self.json, path, default)

    def summary(self):
        tail = f" ({self.ms} ms)" if self.ms is not None else ""
        return f"{self.method} {urlparse(self.url).path} → {self.status}{tail}"

    __repr__ = summary


class ApiCall:
    """Một yêu cầu trang đã gửi (ghi bởi `watch_api`): `method`, `url`, `status`."""

    def __init__(self, method, url, status):
        self.method, self.url, self.status = method, url, status

    def __repr__(self):
        return f"{self.method} {urlparse(self.url).path} → {self.status}"


class ApiWatch(list):
    """Danh sách ApiCall tự thêm khi trang gửi yêu cầu khớp; `.statuses` là danh sách mã trả về."""

    @property
    def statuses(self):
        return [c.status for c in self]


def _matches(url, path):
    if isinstance(path, re.Pattern):
        return bool(path.search(url))
    return urlparse(url).path.rstrip("/").endswith(path.split("?")[0].rstrip("/"))


def _response_text(response):
    try:
        return response.text()
    except Exception:  # noqa: BLE001  (nội dung nhị phân)
        return ""


class ApiActions:
    """Hàm API cho `ctx`. Lớp Context cung cấp `cfg`, `_browser`, `_pg`, `check_main`, `check_minor`."""

    # == Gọi API ==
    def _api_url(self, path):
        allowed = {urlparse(self.cfg.url).netloc, urlparse(self.cfg.api_url).netloc}
        if re.match(r"^https?://", path):
            if urlparse(path).netloc not in allowed:
                raise PreconditionNotMet(f"Không gọi {path}: chỉ gọi API trên địa chỉ test của dự án ({', '.join(sorted(allowed))})")
            return path
        return self.cfg.api_url + ("" if path.startswith("/") else "/") + path

    def set_api_headers(self, headers):
        """Header gửi kèm mọi lần gọi API sau đó trong ca (ví dụ token). Giá trị không bao giờ được in ra.
        Ví dụ: `ctx.set_api_headers({"Authorization": "Bearer " + token})`"""
        if not hasattr(self, "_api_headers"):
            self._api_headers = {}
        self._api_headers.update(headers)

    def api(self, method, path, *, json=None, form=None, multipart=None, params=None, headers=None, allow_write=False,
            anonymous=False, seconds=30, account=None):
        """Gọi API; trả ApiResult, không ném lỗi khi mã 4xx/5xx. Mặc định dùng phiên đăng nhập của trang `account` (cookie tự gửi kèm);
        `anonymous=True`: gọi như người chưa đăng nhập (không cookie, không header chung).
        Ví dụ: `kq = ctx.api("GET", "/api/orders", params={"page": 1})`"""
        method = method.upper()
        if method in WRITE_METHODS and not allow_write:
            raise PreconditionNotMet(
                f"Từ chối gọi {method} {path}: có thể tạo/sửa/xóa dữ liệu. Chỉ ghi allow_write=True khi người dùng đã cho phép rõ, "
                "hoặc API này chỉ đọc dù dùng POST (tìm kiếm, lọc, lấy token)")
        url = self._api_url(path)
        all_headers = {} if anonymous else dict(getattr(self, "_api_headers", {}))
        all_headers.update(headers or {})
        options = {"method": method, "timeout": seconds * 1000, "fail_on_status_code": False}
        for key, value in (("data", json), ("form", form), ("multipart", multipart), ("params", params), ("headers", all_headers)):
            if value:
                options[key] = value
        if json is not None:
            options["data"] = json
        start = time.perf_counter()
        if anonymous:
            context = self._browser.new_context()
            try:
                response = context.request.fetch(url, **options)
                text = _response_text(response)
                status, final_url, response_headers = response.status, response.url, dict(response.headers)
            finally:
                context.close()
        else:
            response = self._pg(account).request.fetch(url, **options)
            text = _response_text(response)
            status, final_url, response_headers = response.status, response.url, dict(response.headers)
        return ApiResult(method, final_url, status, response_headers, text, round((time.perf_counter() - start) * 1000))

    def api_get(self, path, *, params=None, headers=None, anonymous=False, seconds=30, account=None):
        """GET một API (chỉ đọc), trả ApiResult.
        Ví dụ: `me = ctx.api_get("/api/me")` rồi `me.status`, `me.get("user.email")`"""
        return self.api("GET", path, params=params, headers=headers, anonymous=anonymous, seconds=seconds, account=account)

    def api_post(self, path, json=None, *, allow_write=False, headers=None, anonymous=False, seconds=30, account=None):
        """POST JSON tới một API; cần `allow_write=True` (xem quy tắc an toàn đầu file).
        Ví dụ: `ctx.api_post("/api/search", {"q": "áo"}, allow_write=True)`"""
        return self.api("POST", path, json=json, headers=headers, allow_write=allow_write, anonymous=anonymous, seconds=seconds, account=account)

    def api_put(self, path, json=None, *, allow_write=False, headers=None, seconds=30, account=None):
        """PUT JSON (thay cả bản ghi); cần `allow_write=True`.
        Ví dụ: `ctx.api_put("/api/profile", {"name": "Khách Thử"}, allow_write=True)`"""
        return self.api("PUT", path, json=json, headers=headers, allow_write=allow_write, seconds=seconds, account=account)

    def api_patch(self, path, json=None, *, allow_write=False, headers=None, seconds=30, account=None):
        """PATCH JSON (sửa một phần bản ghi); cần `allow_write=True`.
        Ví dụ: `ctx.api_patch("/api/profile", {"phone": "0900000000"}, allow_write=True)`"""
        return self.api("PATCH", path, json=json, headers=headers, allow_write=allow_write, seconds=seconds, account=account)

    def api_delete(self, path, *, allow_write=False, headers=None, seconds=30, account=None):
        """DELETE một bản ghi; cần `allow_write=True` (chỉ xóa dữ liệu do chính ca tạo ra).
        Ví dụ: `ctx.api_delete("/api/cart/items/12", allow_write=True)`"""
        return self.api("DELETE", path, headers=headers, allow_write=allow_write, seconds=seconds, account=account)

    def api_get_all(self, path, *, items="items", page_param="page", first_page=1, params=None, max_pages=20, account=None):
        """GET qua mọi trang của API có phân trang (`?page=1,2,…`) tới khi trang trả danh sách rỗng; trả mọi phần tử. Mã khác 200 hoặc quá `max_pages` → Không kết luận.
        Ví dụ: `ds = ctx.api_get_all("/api/products", items="items")`"""
        out = []
        for number in range(first_page, first_page + max_pages):
            result = self.api_get(path, params={**(params or {}), page_param: number}, account=account)
            if result.status != 200:
                raise PreconditionNotMet(f"Đọc trang {number} của {path} nhận mã {result.status}")
            chunk = result.get(items, MISSING)
            if not isinstance(chunk, list):
                raise PreconditionNotMet(f"{path} không có danh sách '{items}' trong JSON")
            if not chunk:
                return out
            out += chunk
        raise PreconditionNotMet(f"Đã đọc {max_pages} trang của {path} mà chưa hết: tăng max_pages")

    def local_storage(self, key, account=None):
        """Đọc một giá trị trong localStorage của trang (ví dụ token khi ứng dụng không dùng cookie). Không in giá trị ra.
        Ví dụ: `ctx.set_api_headers({"Authorization": "Bearer " + ctx.local_storage("token")})`"""
        return self._pg(account).evaluate("k => localStorage.getItem(k)", key)

    # == Theo dõi yêu cầu của trang ==
    def watch_api(self, method, path, account=None):
        """Bắt đầu ghi mọi yêu cầu trang gửi tới API khớp (`method` None = mọi phương thức; `path` là đuôi đường dẫn hoặc re.compile). Trả ApiWatch tự cập nhật.
        Ví dụ: `ds = ctx.watch_api("POST", "/api/auth/login")` … rồi `ds.statuses == [401]`"""
        calls = ApiWatch()
        want = method.upper() if method else None

        def record(response):
            if (want is None or response.request.method == want) and _matches(response.url, path):
                calls.append(ApiCall(response.request.method, response.url, response.status))

        self._pg(account).on("response", record)
        return calls

    def expect_api(self, method, path, action, seconds=10, account=None):
        """Làm `action()` (bấm nút…) và chờ yêu cầu API khớp mà trang gửi ra; trả ApiResult, hoặc None nếu trang không gửi yêu cầu nào.
        Ví dụ: `kq = ctx.expect_api("POST", "/api/auth/logout", lambda: ctx.click("Sign out"))`"""
        from playwright.sync_api import TimeoutError as PlaywrightTimeout

        want = method.upper() if method else None
        page = self._pg(account)
        done = False
        start = time.perf_counter()
        try:
            with page.expect_response(lambda r: (want is None or r.request.method == want) and _matches(r.url, path),
                                      timeout=seconds * 1000) as info:
                action()
                done = True
        except PlaywrightTimeout:
            if not done:
                raise
            return None
        response = info.value
        return ApiResult(response.request.method, response.url, response.status, dict(response.headers), _response_text(response),
                         round((time.perf_counter() - start) * 1000))

    # == Kiểm API ==
    def _api_record(self, main, title, ok, note, error_note="", expected=None, seen=None):
        (self.check_main if main else self.check_minor)(title, ok, note=note, error_note=error_note, expected=expected,
                                                        seen=note if seen is None else seen)
        return ok

    def check_status(self, title, result, expected=200, *, main=True, error_note=""):
        """Kiểm mã trả về của ApiResult (`expected` là một mã hoặc danh sách mã chấp nhận). Trả True/False.
        Ví dụ: `ctx.check_status("Bước 4: Customer gọi /api/dashboard bị từ chối", kq, 403)`"""
        accepted = (expected,) if isinstance(expected, int) else tuple(expected)
        if result is None:
            return self._api_record(main, title, False, "Trang không gửi yêu cầu nào khớp", error_note, expected=f"mã {expected}")
        return self._api_record(main, title, result.status in accepted, result.summary(), error_note, expected=f"mã {expected}")

    def check_json(self, title, result, expected, *, main=True, error_note=""):
        """Kiểm các trường JSON theo {đường dẫn chấm: mong đợi}; mong đợi là giá trị (so đúng cả kiểu), re.compile (khớp trọn chữ) hoặc hàm trả True/False. Trường không có là sai. Trả True/False.
        Ví dụ: `ctx.check_json("Bước 4: đúng người dùng", me, {"user.role": "Customer", "user.email": re.compile(r".+@sunny\\.test")})`"""
        if result is None:
            return self._api_record(main, title, False, "Trang không gửi yêu cầu nào khớp", error_note)
        data = result.json
        if data is None:
            return self._api_record(main, title, False, f"Nội dung trả về không phải JSON ({result.summary()})", error_note)
        wrong = []
        for path, want in expected.items():
            got = json_value(data, path, MISSING)
            if isinstance(want, type):
                raise ValueError(f"check_json: '{path}' ghi kiểu {want.__name__}; kiểm kiểu thì dùng check_types")
            if isinstance(want, re.Pattern):
                ok = isinstance(got, str) and bool(want.fullmatch(got))
            elif callable(want):
                ok = got is not MISSING and bool(want(got))
            else:
                ok = got is not MISSING and got == want and type(got) is type(want)
            if not ok:
                wrong.append(f"{path}: mong đợi {getattr(want, 'pattern', want)!r}, thực tế {_show(got)}")
        return self._api_record(main, title, not wrong, "; ".join(wrong), error_note,
                                expected="; ".join(f"{k} = {getattr(v, 'pattern', v)!r}" for k, v in expected.items()),
                                seen="; ".join(wrong) or "mọi trường đúng")

    def check_types(self, title, result, expected, *, main=True, error_note=""):
        """Kiểm kiểu dữ liệu từng trường (hợp đồng API) theo {đường dẫn: kiểu}; kiểu là str/int/float/bool/list/dict/None, một bộ (int, float),
        hoặc chữ 'email', 'uuid', 'iso-date', 'iso-datetime', 'url', 'non-empty'. Đường dẫn có `*` kiểm mọi phần tử; danh sách rỗng → Không kết luận.
        Ví dụ: `ctx.check_types("Bước 3: đúng kiểu", kq, {"items.*.id": int, "items.*.price": (int, float), "items.*.createdAt": "iso-datetime"})`"""
        if result is None or result.json is None:
            return self._api_record(main, title, False, "Không có JSON để kiểm", error_note)
        wrong = []
        for path, want in expected.items():
            values = json_values(result.json, path)
            if not values:
                raise PreconditionNotMet(f"{title}: '{path}' là danh sách rỗng nên không kiểm được kiểu")
            bad = [v for v in values if not _type_ok(v, want)]
            if bad:
                wrong.append(f"{path}: mong đợi {_type_name(want)}, có {len(bad)}/{len(values)} sai, ví dụ {_show(bad[0])}")
        return self._api_record(main, title, not wrong, "; ".join(wrong), error_note,
                                expected="; ".join(f"{k}: {_type_name(v)}" for k, v in expected.items()), seen="; ".join(wrong) or "mọi trường đúng kiểu")

    def check_header(self, title, result, name, expected, *, main=True, error_note=""):
        """Kiểm một header của câu trả lời: `expected` là chữ (đúng nguyên văn) hoặc re.compile (tìm trong giá trị). Không có header là sai.
        Ví dụ: `ctx.check_header("Bước 3: trả JSON", kq, "content-type", re.compile(r"^application/json"))`"""
        if result is None:
            return self._api_record(main, title, False, "Trang không gửi yêu cầu nào khớp", error_note)
        got = result.headers.get(name.lower())
        ok = got is not None and (bool(expected.search(got)) if isinstance(expected, re.Pattern) else got == expected)
        return self._api_record(main, title, ok, "" if ok else f"{name}: mong đợi {getattr(expected, 'pattern', expected)!r}, thực tế {got!r}", error_note,
                                expected=f"{name}: {getattr(expected, 'pattern', expected)!r}", seen=f"{name}: {got!r}")
