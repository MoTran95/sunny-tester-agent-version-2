#!/usr/bin/env python3
"""Check that this machine has everything a skill needs BEFORE the skill starts, and say so in plain words.

Why: a skill that silently runs without its tools produces wrong output (no screenshots, text copied from page code
instead of the screen, a report with no pictures). This script never fixes anything itself. For every missing item it
prints what is missing, why the skill needs it, and one ready-to-paste sentence the tester can give the AI to fix it.

Run from the repo root (Windows: python, Mac: python3):
    python -X utf8 scripts/check-ready.py feature-exploration-report
    python -X utf8 scripts/check-ready.py --list

Exit code: 0 = ready, 1 = something is missing (the AI must stop and show the list to the tester),
2 = the skill has no requirement list yet (only common checks ran; result is not a guarantee).
Prints no value from .env. Writes no file. Other scripts can import check(skill) and refuse to run when not ready.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import _venv  # noqa: E402

PY = "python" if sys.platform == "win32" else "python3"
RECHECK = f"rồi chạy lại {PY} -X utf8 scripts/check-ready.py {{skill}} và chép kết quả cho mình xem."
SETUP_PROMPT = ("Cài máy cho bộ kit giúp mình: làm đúng mục \"Việc của AI khi cài qua chat\" trong docs/cai-dat-may-moi.md "
                "(lệnh nào cần cài thêm phần mềm thì hỏi mình trước), " + RECHECK)


class Item:
    """One requirement. status: ok | missing | warn. A 'missing' item blocks the skill; 'warn' does not."""

    def __init__(self, status, name, detail="", why="", prompt=""):
        self.status, self.name, self.detail, self.why, self.prompt = status, name, detail, why, prompt


def _run(args, timeout=30):
    try:
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=ROOT)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def _git(*args, timeout=30):
    return _run(["git", "-C", str(ROOT), *args], timeout=timeout)


def _python_ok(cmd):
    """True when `cmd` is a real Python 3.10+ (the fake Microsoft Store 'python' fails this)."""
    code, _ = _run([cmd, "-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"], timeout=20)
    return code == 0


def _python_with(module):
    """Path of a Python (this one or a repo venv) that can import `module`, else None."""
    try:
        __import__(module)
        return sys.executable
    except ImportError:
        pass
    for py in _venv.venv_pythons():
        code, _ = _run([str(py), "-c", f"import {module}"], timeout=30)
        if code == 0:
            return str(py)
    return None


def _project():
    f = ROOT / ".du-an-hien-tai"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


# ---------------------------------------------------------------- individual checks
def check_python():
    v = sys.version_info
    if v < (3, 10):
        return Item("missing", "Python 3.10 trở lên", f"máy đang dùng Python {v.major}.{v.minor}",
                    "mọi script của bộ kit cần Python 3.10+", SETUP_PROMPT)
    if v >= (3, 15):
        return Item("warn", "Python", f"Python {v.major}.{v.minor}: script chạy được, MarkItDown (đọc Word/PDF) chưa hỗ trợ",
                    "chỉ ảnh hưởng việc đọc file Office/PDF", SETUP_PROMPT)
    return Item("ok", "Python", f"{v.major}.{v.minor}.{v.micro}")


def check_git_clone():
    code, _ = _git("rev-parse", "--is-inside-work-tree")
    if code != 0:
        return Item("missing", "Bộ kit tải bằng git clone", "thư mục này không phải bản git (có thể tải file zip)",
                    "không có git thì không biết bộ kiểm có bị sửa không và không cập nhật được bản mới",
                    "Bộ kit của mình không phải bản git. Hướng dẫn mình tải lại bằng git clone theo docs/cai-dat-may-moi.md, "
                    "giữ lại các thư mục srs, testing, evidence, memories của mình, " + RECHECK)
    return Item("ok", "Bộ kit là bản git")


def check_kit_up_to_date():
    code, upstream = _git("rev-parse", "--abbrev-ref", "@{u}")
    if code != 0:
        return Item("warn", "Bản bộ kit mới nhất", "nhánh chưa nối với GitHub nên không so được",
                    "bản cũ có thể thiếu các bộ kiểm chặn lỗi", "")
    remote = upstream.strip().split("/", 1)[0]
    fetched, out = _git("fetch", "--quiet", remote, timeout=40)
    if fetched != 0:
        return Item("warn", "Bản bộ kit mới nhất", "không tải được thông tin từ GitHub (mất mạng?), chưa so được",
                    "bản cũ có thể thiếu các bộ kiểm chặn lỗi", "")
    _, behind = _git("rev-list", "--count", "HEAD..@{u}")
    behind = int(behind.strip() or 0) if behind.strip().isdigit() else 0
    if behind:
        return Item("missing", "Bản bộ kit mới nhất", f"máy này cũ hơn bản trên GitHub {behind} lần cập nhật",
                    "bản cũ thiếu các bản sửa và bộ kiểm mới, AI có thể ghi sai mà không bị chặn",
                    "Cập nhật bộ kit lên bản mới nhất trên GitHub bằng git pull. Nếu git báo xung đột hoặc có tệp mình đã sửa "
                    "thì dừng lại hỏi mình, không xóa gì, " + RECHECK)
    return Item("ok", "Bản bộ kit mới nhất", "khớp GitHub")


def check_project():
    slug = _project()
    if not slug:
        return Item("missing", "Dự án đang làm (.du-an-hien-tai)", "chưa chọn dự án trên máy này",
                    "ảnh, nhật ký, báo cáo phải lưu vào đúng thư mục của một dự án",
                    "Mình muốn chọn dự án để làm. Liệt kê các dự án có trong memories/project/overview.md cho mình chọn, "
                    "hoặc tạo dự án mới tên <tên dự án> bằng scripts/tao-du-an.py, " + RECHECK)
    if not (ROOT / "memories" / "modules" / slug / "overview.md").exists():
        return Item("missing", "Dự án đang làm", f"dự án '{slug}' chưa được tạo đủ (thiếu memories/modules/{slug}/overview.md)",
                    "skill đọc thông tin dự án từ thư mục này",
                    f"Tạo dự án {slug} bằng scripts/tao-du-an.py theo memories/conventions/nhieu-du-an.md, " + RECHECK)
    return Item("ok", "Dự án đang làm", slug)


def check_tester_name():
    f = ROOT / ".nguoi-test"
    if f.exists() and f.read_text(encoding="utf-8").strip():
        return Item("ok", "Tên người test (.nguoi-test)")
    return Item("missing", "Tên người test (.nguoi-test)", "chưa có",
                "báo cáo ghi ai là người khám phá; không được tự điền tên người khác",
                "Tên mình là <tên của bạn>. Ghi đúng tên này vào tệp .nguoi-test ở gốc repo, " + RECHECK)


def check_project_url():
    slug = _project()
    if not slug:
        return Item("missing", "Địa chỉ trang web cần test", "chưa chọn dự án nên chưa biết địa chỉ",
                    "script chụp ảnh cần biết mở trang nào", "Chọn dự án trước (mục \"Dự án đang làm\" ở trên), " + RECHECK)
    cfg = ROOT / "testing" / slug / "auto-config.json"
    url = ""
    try:
        url = str(json.loads(cfg.read_text(encoding="utf-8")).get("default_url", ""))
    except (OSError, ValueError):
        pass
    if url.startswith(("http://", "https://")):
        return Item("ok", "Địa chỉ trang web cần test", url)
    return Item("missing", "Địa chỉ trang web cần test", f"testing/{slug}/auto-config.json chưa có default_url",
                "script chụp ảnh cần biết mở trang nào",
                f"Địa chỉ trang web cần test của dự án {slug} là <dán địa chỉ, phải là môi trường thử như staging/dev/test>. "
                f"Ghi vào mục default_url của testing/{slug}/auto-config.json, " + RECHECK)


def check_playwright():
    if _python_with("playwright"):
        return Item("ok", "Playwright (máy tự chụp ảnh và ghi chữ trên màn hình)")
    return Item("missing", "Playwright", "chưa cài (chưa có .venv của repo chứa Playwright)",
                "ảnh bằng chứng chỉ được tính khi chụp bằng scripts/chup-thao-tac.py, script này cần Playwright; "
                "thiếu nó AI sẽ đọc mã trang và ghi sai thông báo", SETUP_PROMPT)


def check_browser():
    """chup-thao-tac.py opens Google Chrome first, then Playwright's own Chromium. Edge alone is NOT used by it."""
    chrome = [os.path.join(b, "Google", "Chrome", "Application", "chrome.exe")
              for b in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")) if b]
    chrome += ["/Applications/Google Chrome.app", os.path.expanduser("~/Applications/Google Chrome.app")]
    if any(os.path.exists(p) for p in chrome) or any(shutil.which(n) for n in ("google-chrome", "google-chrome-stable")):
        return Item("ok", "Trình duyệt cho máy chụp", "Google Chrome")
    home = os.path.expanduser("~")
    base = os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or (
        os.path.join(os.environ.get("LOCALAPPDATA", home), "ms-playwright") if sys.platform == "win32"
        else os.path.join(home, "Library", "Caches", "ms-playwright") if sys.platform == "darwin"
        else os.path.join(home, ".cache", "ms-playwright"))
    if os.path.isdir(base) and any(n.startswith("chromium") for n in os.listdir(base)):
        return Item("ok", "Trình duyệt cho máy chụp", "Chromium của Playwright")
    return Item("missing", "Trình duyệt cho máy chụp", "không có Google Chrome và chưa tải Chromium của Playwright",
                "script chụp ảnh mở Chrome, không có thì mở Chromium của Playwright (Edge không dùng được)",
                "Máy mình chưa có trình duyệt cho Playwright. Cài Google Chrome giúp mình, hoặc tải Chromium cho Playwright "
                "bằng Python của .venv (khoảng 150 MB, hỏi mình trước khi tải), " + RECHECK)


def check_pillow():
    if _python_with("PIL"):
        return Item("ok", "Pillow (dựng ảnh trong báo cáo)")
    return Item("missing", "Pillow", "chưa cài", "build-embed.py cần Pillow để nhúng ảnh vào báo cáo khám phá", SETUP_PROMPT)


def check_hook():
    """The automatic checker only protects the tester when the AI app really runs it. Checks the interpreter the declared
    hook command needs (side-effect free: does not call the hook, so its run stamps stay true) and the hook run stamps."""
    ag = (ROOT / ".agents" / "hooks.json").exists()
    app = "Antigravity" if ag else "Claude Code"
    fix = ("Bộ kiểm tự động của bộ kit không chạy được trên máy mình. Làm mục \"Việc của AI khi cài qua chat\" trong "
           "docs/cai-dat-may-moi.md để cài Python 3.10+ (hỏi mình trước khi cài), " + RECHECK)
    if ag:   # Antigravity runs the command through cmd.exe (Windows) or sh (Mac): `python` itself must be a real Python
        if not _python_ok("python"):
            return Item("missing", f"Bộ kiểm tự động ({app})", "lệnh hook gọi `python` nhưng máy không có Python 3.10+ tên `python`",
                        "Antigravity bỏ qua hook bị lỗi và để AI làm tiếp, nên mọi lỗi sẽ lọt qua mà không ai biết", fix)
    else:    # Claude Code: read the command really declared in .claude/settings.json, do not assume
        try:
            hooks = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
            declared = hooks["PreToolUse"][0]["hooks"][0]
            command = declared["command"].strip()
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            return Item("missing", f"Bộ kiểm tự động ({app})", ".claude/settings.json không khai hook PreToolUse",
                        "không có hook thì không gì chặn AI ghi sai", "Cập nhật bộ kit lên bản mới nhất bằng git pull, " + RECHECK)
        if command.startswith("sh "):   # sh scripts/hook-kiem.sh tries .venv python, python3, python, py
            sh = shutil.which("sh") or next((p for p in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files (x86)\Git\bin\sh.exe")
                                             if os.path.exists(p)), None)
            if not sh:
                return Item("missing", f"Bộ kiểm tự động ({app})", "không thấy sh (Git Bash)",
                            "hook của Claude Code chạy qua sh; thiếu sh thì mọi thao tác sửa tệp bị chặn", fix)
            if not any(p.exists() and _python_ok(str(p)) for p in _venv.venv_pythons()) and \
                    not any(_python_ok(c) for c in ("python3", "python", "py")):
                return Item("missing", f"Bộ kiểm tự động ({app})", "hook không tìm được Python 3.10+",
                            "không có Python thì hook chặn mọi thao tác", fix)
        else:   # e.g. `python -X utf8 ...`: that exact interpreter name must be a real Python on this machine
            interpreter = command.split()[0].strip('"')
            if not _python_ok(interpreter):
                return Item("missing", f"Bộ kiểm tự động ({app})", f"lệnh hook gọi `{interpreter}` nhưng máy không có Python 3.10+ tên đó",
                            "Claude Code coi hook lỗi là lỗi không chặn và để AI làm tiếp, nên lỗi lọt qua mà không ai biết",
                            "Bộ kiểm tự động không chạy được trên máy mình. Cập nhật bộ kit lên bản mới nhất bằng git pull "
                            "(bản mới gọi hook qua sh và tự tìm Python), nếu vẫn thiếu thì cài Python theo "
                            "docs/cai-dat-may-moi.md (hỏi mình trước khi cài), " + RECHECK)
            if declared.get("onFailure") != "block":
                return Item("warn", f"Bộ kiểm tự động ({app})",
                            "hook chưa đặt onFailure: block, nên nếu hook hỏng thì AI vẫn làm tiếp",
                            "theo tài liệu Claude Code, hook lỗi mặc định không chặn", "Cập nhật bộ kit lên bản mới nhất bằng git pull, " + RECHECK)
    try:
        spec = importlib.util.spec_from_file_location("hook_kiem", ROOT / "scripts" / "hook-kiem.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        reports = mod.trang_thai_hook()
    except Exception as e:  # noqa: BLE001
        return Item("missing", f"Bộ kiểm tự động ({app})", f"không đọc được tình trạng hook ({e})", "", fix)
    if reports:
        return Item("missing", f"Bộ kiểm tự động ({app})", " ".join(reports),
                    "hook không chạy thì AI ghi sai mà không bị chặn", "")
    return Item("ok", f"Bộ kiểm tự động ({app})", "có Python để chạy, chưa thấy dấu hiệu hook bị bỏ qua")


def check_test_account():
    slug = _project()
    prefix = slug.upper().replace("-", "_") + "_"
    keys = []
    env = ROOT / ".env"
    if slug and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            if k.strip().startswith(prefix) and k.strip().endswith("_USER") and v.strip():
                keys.append(k.strip())
    if keys:
        return Item("ok", "Tài khoản test (.env)", f"{len(keys)} tài khoản (không in giá trị)")
    # Sunny chốt 2026-12-17: khám phá phải có cả phần sau khi đăng nhập (như bản 20/11 đã duyệt), nên thiếu tài khoản là THIẾU
    return Item("missing", "Tài khoản test (.env)", "chưa có",
                "báo cáo khám phá phải có cả phần sau khi đăng nhập; chưa có tài khoản thì không khám phá",
                "Thêm tài khoản test cho dự án theo mục \"Tài khoản test\" trong memories/conventions/nhieu-du-an.md "
                "(hỏi mình tên đăng nhập và mật khẩu, không ghi mật khẩu vào đâu khác ngoài .env), " + RECHECK)


COMMON = [check_python, check_git_clone, check_kit_up_to_date, check_project, check_tester_name, check_hook]

# What each skill needs on top of COMMON. A skill not listed here is reported as "not declared yet" (exit 2), never as ready.
SKILLS = {
    "feature-exploration-report": ("Báo cáo khám phá tính năng",
                                   [check_project_url, check_playwright, check_browser, check_pillow, check_test_account]),
    # khám phá tính năng mới: cùng đồ nghề, vì skill này khám phá rồi gọi feature-exploration-report dựng báo cáo
    "srs-from-website": ("Khám phá tính năng, viết SRS",
                         [check_project_url, check_playwright, check_browser, check_pillow, check_test_account]),
    # chỉ đọc SRS / tài liệu và ghi tệp: không cần trình duyệt hay tài khoản (Sunny duyệt tiêu chí 2026-12-17)
    "phan-tich-requirement": ("Phân tích requirement", []),
    "tao-checklist-test-case": ("Viết checklist và test case", []),   # đọc SRS, ghi tệp; không cần trình duyệt hay tài khoản
}


def check(skill):
    """List of Item for a skill (COMMON + the skill's own). Raises KeyError for a skill without a requirement list."""
    _, own = SKILLS[skill]
    out = []
    for fn in COMMON + own:
        try:
            out.append(fn())
        except Exception as e:  # noqa: BLE001  a broken check must never look like "ready"
            out.append(Item("missing", fn.__name__, f"bước kiểm bị lỗi: {e}", "", ""))
    return out


def report(skill, items):
    title = SKILLS[skill][0] if skill in SKILLS else skill
    print(f"Kiểm sẵn sàng cho skill {skill} ({title})")
    label = {"ok": "ĐỦ   ", "warn": "LƯU Ý", "missing": "THIẾU"}
    for it in items:
        print(f"  {label[it.status]}  {it.name}" + (f": {it.detail}" if it.detail else ""))
        if it.status != "ok":
            if it.why:
                print(f"           Vì sao cần: {it.why}")
            if it.prompt:
                print(f"           Dán câu này cho AI: \"{it.prompt.format(skill=skill)}\"")
    missing = [it for it in items if it.status == "missing"]
    if missing:
        print(f"KẾT LUẬN: CHƯA SẴN SÀNG, thiếu {len(missing)} mục. AI DỪNG Ở ĐÂY: gửi nguyên danh sách THIẾU ở trên "
              "(kèm câu để dán) cho người test, không làm tiếp skill, không tự tìm cách khác thay thế.")
        return 1
    print("KẾT LUẬN: SẴN SÀNG.")
    return 0


def main(argv):
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 1
    if argv[0] == "--list":
        for k, (t, _) in SKILLS.items():
            print(f"{k}: {t}")
        return 0
    skill = argv[0]
    if skill not in SKILLS:
        items = []
        for fn in COMMON:
            items.append(fn())
        code = report(skill, items)
        print(f"CHÚ Ý: skill {skill} chưa có danh sách yêu cầu riêng trong scripts/check-ready.py, mới kiểm phần chung. "
              "Đây chưa phải bảo đảm skill chạy được.")
        return code or 2
    return report(skill, check(skill))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
