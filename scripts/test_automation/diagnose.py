"""Nhận dạng lỗi khi chạy ca: đổi lỗi kỹ thuật (Playwright, Python, mạng) thành lời thường, kèm việc làm tiếp.

Người dùng chỉ chat với AI, không đọc code. Mỗi lỗi trả về một `Diagnosis`:
- `kind`: mã loại lỗi (bảng xử lý ở `.claude/skills/chay-test-tu-dong/references/xu-ly-loi.md` theo mã này)
- `cause`: chuyện gì xảy ra, viết cho người không biết code
- `owner`: lỗi nằm ở đâu: script, trang, môi trường, phiên đăng nhập, dữ liệu test, quyền
- `action`: AI làm gì tiếp
- `permission`: AUTO (AI tự làm được, không đụng dữ liệu hay tài khoản), ASK (hỏi người dùng trước), STOP (dừng, không chạy lại)

Nguyên tắc: chẩn đoán chỉ gợi ý việc tiếp, KHÔNG đổi kết luận. Ca lỗi vẫn là `Không kết luận`, không bao giờ tự thành Đạt.
Lỗi chưa có trong bảng → kind "unknown": gom ảnh, log, báo lại; không đoán.
"""
import re
from dataclasses import asdict, dataclass

AUTO = "AI tự làm"
ASK = "Hỏi người dùng trước"
STOP = "Dừng, không chạy lại"


@dataclass
class Diagnosis:
    kind: str
    cause: str
    owner: str
    action: str
    permission: str

    def as_dict(self):
        return asdict(self)

    def lines(self):
        return [f"  Chẩn đoán [{self.kind}]: {self.cause}",
                f"  Lỗi ở: {self.owner}. Việc tiếp ({self.permission}): {self.action}"]


_EXPLORE = "chạy lệnh khám phá trang đó (scripts/explore_page.py) để xem tên ô/nút hiện tại"

# (mã, điều kiện trên "TênLỗi: nội dung", nguyên nhân, lỗi ở đâu, việc tiếp, quyền). Thứ tự quan trọng: dòng trên được xét trước.
_RULES = [
    ("failure_cap", r"vượt trần|Dừng, không cố ý nhập sai|chỉ khai được nhập sai|chưa khai trần nhập sai|bị chặn.*chờ",
     "Ca cố ý nhập sai nhưng bộ đếm đã gần trần khóa tài khoản (hoặc dự án chưa khai trần), nên thư viện dừng để không khóa tài khoản.",
     "giới hạn an toàn", "không chạy lại ca nhập sai; chờ hết thời gian chặn hoặc hỏi người dùng con số trần lấy từ requirement", STOP),
    ("session_expired", r"^SessionExpired|Phiên hết hạn|phiên đã lưu",
     "Phiên đăng nhập đã lưu hết hạn hoặc chưa có.",
     "phiên đăng nhập", "đăng nhập lại bằng scripts/auto_login.py <MÃ> --headless (dự án đăng nhập tay thì nhờ người dùng chạy --manual), rồi chạy lại ca", AUTO),
    ("login_failed", r"Đăng nhập \S+ không thành công|Không đăng nhập đúng được",
     "Đăng nhập bằng tài khoản trong .env không thành công.",
     "tài khoản hoặc môi trường", "không thử lại (tránh khóa tài khoản); báo người dùng kiểm tài khoản trong .env và trang đăng nhập", STOP),
    ("write_not_allowed", r"allow_write|Từ chối gọi (POST|PUT|PATCH|DELETE)",
     "Script muốn gọi API có thể tạo/sửa/xóa dữ liệu, mà chưa được cho phép.",
     "quyền", "hỏi người dùng có cho ca này tạo/sửa dữ liệu trên môi trường test không; đồng ý thì mới thêm allow_write=True", ASK),
    ("download_not_allowed", r"Từ chối tải tệp|allow_download",
     "Script muốn tải tệp từ hệ thống mà chưa được cho phép.",
     "quyền", "hỏi người dùng có cho tải tệp không; đồng ý thì mới thêm allow_download=True", ASK),
    ("outside_project", r"chỉ gọi API trên địa chỉ test",
     "Script gọi tới địa chỉ ngoài dự án đang test, thư viện chặn lại.",
     "script", "sửa script dùng đường dẫn của dự án (bắt đầu bằng /); không gọi địa chỉ ngoài", ASK),
    ("test_data_missing", r"test_data|auto-data\.json|Thiếu dữ liệu test|không có trong dữ liệu test",
     "Ca cần dữ liệu test chưa có trong auto-data.json.",
     "dữ liệu test", "hỏi người dùng giá trị cần dùng (không tự bịa), ghi vào auto-data.json rồi chạy lại", ASK),
    ("ambiguous", r"^AmbiguousTarget|strict mode violation|Có \d+ .*(đang hiện|khớp)",
     "Tên trong script khớp nhiều ô/nút trên trang, thư viện không đoán cái nào.",
     "script", f"{_EXPLORE} (mục Tên trùng), rồi đề xuất sửa script chỉ rõ vùng (ctx.row / ctx.region / ctx.dialog) và hỏi người dùng", ASK),
    ("covered", r"intercepts pointer events|element is not visible|not enabled|outside of the viewport|element is not stable",
     "Ô/nút có trên trang nhưng không bấm được: bị lớp khác che (popup, banner cookie, khung chat), bị ẩn hoặc đang vô hiệu.",
     "trang hoặc script (cần xem)", "xem ảnh lúc lỗi: có popup che thì đề xuất thêm bước đóng nó; nút vô hiệu khi lẽ ra bấm được thì có thể là bug", AUTO),
    ("page_changed", r"detached from the DOM|not attached to the DOM|Execution context was destroyed|frame was detached",
     "Trang vẽ lại đúng lúc script đang bấm hoặc đọc.",
     "trang tải lại giữa chừng", "chạy lại ca một lần; vẫn lỗi thì đề xuất thêm ctx.wait_settled() trước bước đó", AUTO),
    ("browser_missing", r"Executable doesn't exist|playwright install|Không mở được Chrome",
     "Máy chưa có trình duyệt cho Playwright.",
     "máy đang chạy", "chạy: python -m playwright install chromium, rồi chạy lại", AUTO),
    ("browser_closed", r"Target (page, context or browser )?(has been )?closed|Page crashed|Browser has been closed|browser has disconnected",
     "Trình duyệt hoặc trang bị đóng/treo giữa chừng.",
     "máy đang chạy", "chạy lại ca một lần; lặp lại thì đóng bớt chương trình nặng rồi chạy lại", AUTO),
    ("not_found", r"^WaitTimeout|Không tìm thấy|Không thấy bảng|waiting for (locator|get_by|selector)|Locator\.\w+: Timeout",
     "Không thấy ô, nút hoặc chữ script cần trong thời gian chờ: trang chậm, chữ trên trang đã đổi, hoặc thứ đó không còn.",
     "script hoặc trang (cần xem)", f"xem ảnh lúc lỗi; {_EXPLORE}. Tên đổi → đề xuất sửa script; thứ đó biến mất → có thể là bug của trang, báo người dùng kèm ảnh", AUTO),
    ("site_unreachable", r"net::ERR_|ECONNREFUSED|ENOTFOUND|NS_ERROR|getaddrinfo|Connection refused|URLError|timed out|Navigation timeout|Page\.(goto|reload|go_back|go_forward): Timeout",
     "Không mở được địa chỉ đang test: mạng chập chờn, sai địa chỉ, hoặc hệ thống test đang tắt.",
     "môi trường", "kiểm địa chỉ trong .env và mở thử trang; chạy lại một lần sau ít phút; vẫn lỗi thì báo người dùng hệ thống test đang không vào được", AUTO),
    ("selector_invalid", r"is not a valid selector|Unexpected token|Unknown engine|SyntaxError",
     "Script viết sai cú pháp (cách tìm phần tử hoặc câu lệnh Python).",
     "script", "sửa script (ưu tiên hàm ctx theo tên hiện trên trang), chạy thử lại và cho người dùng xem ảnh", ASK),
    ("script_bug", r"^(NameError|AttributeError|TypeError|KeyError|IndexError|ValueError|ImportError|ModuleNotFoundError|ZeroDivisionError|AssertionError)",
     "Script có lỗi lập trình, chưa phải lỗi của hệ thống đang test.",
     "script", "đọc dòng lỗi trong log, sửa script, chạy lại; cho người dùng xem ảnh trước khi tin kết luận", ASK),
    ("precondition", r"^PreconditionNotMet|Điều kiện trước",
     "Điều kiện trước của ca chưa đúng (dữ liệu, trạng thái hồ sơ, danh sách rỗng…).",
     "dữ liệu test hoặc script", "đọc lý do trong kết quả; thiếu dữ liệu thì hỏi người dùng, script kiểm chưa chắc thì đề xuất sửa", ASK),
]
_RULES = [(kind, re.compile(pattern, re.I | re.S), *rest) for kind, pattern, *rest in _RULES]

_RETRY_KINDS = {"page_changed", "browser_closed", "site_unreachable", "session_expired"}


def diagnose(error, case_info=None):
    """`error`: exception (hoặc chuỗi "TênLỗi: nội dung"). `case_info`: CASE_INFO của ca (ca có nhập sai thì không tự chạy lại)."""
    text = error if isinstance(error, str) else f"{type(error).__name__}: {error}"
    for kind, pattern, cause, owner, action, permission in _RULES:
        if pattern.search(text):
            if kind in _RETRY_KINDS and (case_info or {}).get("wrong_attempts"):
                action, permission = action + " — ca này cố ý nhập sai: hỏi người dùng trước khi chạy lại (tránh chạm trần khóa tài khoản)", ASK
            return Diagnosis(kind, cause, owner, action, permission)
    return Diagnosis("unknown", "Lỗi chưa có trong bảng nhận dạng.", "chưa rõ",
                     "không đoán: gửi người dùng dòng lỗi, ảnh lúc lỗi và log; nếu Playwright vừa đổi bản thì chạy bài tự kiểm "
                     "(scripts/selftest/run_selftest.py). Ca giữ Không kết luận", ASK)


def playwright_version():
    try:
        from importlib.metadata import version
        return version("playwright")
    except Exception:  # noqa: BLE001
        return None


def version_warning(root):
    """Bản Playwright đang cài chưa qua bài tự kiểm trên máy này → câu nhắc; đã qua → None."""
    current = playwright_version()
    f = root / ".playwright-da-kiem"
    checked = f.read_text(encoding="utf-8").strip() if f.exists() else ""
    if current and current != checked:
        return (f"LƯU Ý: Playwright {current} chưa qua bài tự kiểm trên máy này" + (f" (bản đã kiểm: {checked})" if checked else "")
                + ". AI chạy: python -X utf8 scripts/selftest/run_selftest.py — ALL OK thì dùng tiếp; có FAIL thì báo người dùng trước khi tin kết quả.")
    return None


def mark_version_checked(root):
    current = playwright_version()
    if current:
        (root / ".playwright-da-kiem").write_text(current + "\n", encoding="utf-8")
