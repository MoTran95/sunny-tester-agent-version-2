#!/usr/bin/env python3
"""Cài môi trường chạy test tự động và đọc Office/PDF cho MÁY MỚI (làm một lần). Chạy được trên Windows, macOS và Linux.

Chạy từ thư mục repo:
    Windows:      python scripts/cai-dat-may-moi.py
    macOS/Linux:  python3 scripts/cai-dat-may-moi.py

Việc làm:
- tạo venv `.venv` trong repo (không commit, không đụng Python hệ thống) bằng Python 3.10–3.14
  (MarkItDown chưa hỗ trợ 3.15 trở lên: máy chỉ có bản mới hơn thì script tự tìm bản cũ hơn qua `py` hoặc `python3.1x`);
- cài thư viện trong scripts/requirements-tu-dong.txt (Playwright, MarkItDown, Pillow, fonttools, brotli; cần mạng, vài phút);
- bật hook git sinh lại trang HTML (`core.hooksPath .githooks`) và `core.longpaths` cho repo này, đặt quyền chạy cho hook.
KHÔNG tải ffmpeg hay trình duyệt, KHÔNG sửa cấu hình git toàn máy. Chạy lại nhiều lần được (không làm hỏng gì).
"""
import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IS_WINDOWS = platform.system() == "Windows"
PYTHON_CMD = "python" if IS_WINDOWS else "python3"


def venv_python():
    return ROOT / ".venv" / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")


PY_MIN, PY_MAX = (3, 10), (3, 14)   # MarkItDown 0.1.9 yêu cầu Python >=3.10,<3.15


def python_version(cmd):
    """(major, minor) của một lệnh Python, hoặc None nếu không chạy được."""
    try:
        out = subprocess.run(cmd + ["-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    try:
        major, minor = out.stdout.split()[:2]
        return int(major), int(minor)
    except ValueError:
        return None


def is_supported(ver):
    return ver is not None and PY_MIN <= ver <= PY_MAX


def find_supported_python():
    """Lệnh Python 3.10–3.14 để tạo venv: Python đang chạy nếu hợp lệ, không thì tìm bản khác trên máy."""
    if is_supported(sys.version_info[:2]):
        return [sys.executable]
    python_candidates = []
    for minor in range(PY_MAX[1], PY_MIN[1] - 1, -1):
        if IS_WINDOWS and shutil.which("py"):
            python_candidates.append(["py", f"-3.{minor}"])
        exe = shutil.which(f"python3.{minor}")
        if exe:
            python_candidates.append([exe])
    for cmd in python_candidates:
        if is_supported(python_version(cmd)):
            return cmd
    return None


def run(args, **kwargs):
    print("  $", " ".join(str(a) for a in args))
    return subprocess.run([str(a) for a in args], cwd=ROOT, **kwargs)


def chrome_or_edge_found():
    candidates = []
    if IS_WINDOWS:
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
            if base:
                candidates += [Path(base, "Google/Chrome/Application/chrome.exe"), Path(base, "Microsoft/Edge/Application/msedge.exe")]
    elif platform.system() == "Darwin":
        candidates += [Path("/Applications/Google Chrome.app"), Path("/Applications/Microsoft Edge.app"),
                       Path.home() / "Applications/Google Chrome.app"]
    return any(c.exists() for c in candidates) or any(shutil.which(n) for n in ("google-chrome", "google-chrome-stable", "chromium", "microsoft-edge"))


def main():
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return 0
    python_for_venv = find_supported_python()
    if python_for_venv is None:
        print(f"Python đang chạy là {sys.version.split()[0]}. Thư viện đọc file Office/PDF (MarkItDown) cần Python 3.10 đến 3.14,"
              " và script không tìm thấy bản nào như vậy trên máy.")
        print("Cách sửa: cài thêm Python 3.14 (hoặc 3.13) từ python.org, KHÔNG cần gỡ bản đang có,"
              " rồi chạy lại lệnh này. Windows: khi cài, tick \"Add python.exe to PATH\" và giữ \"py launcher\".")
        return 1
    venv_version = python_version(python_for_venv)
    venv_python_name = " ".join(python_for_venv) if python_for_venv != [sys.executable] else f"Python {sys.version.split()[0]}"
    print(f"1. Tạo venv .venv ({platform.system()}, {venv_python_name}, bản {venv_version[0]}.{venv_version[1]})")
    if venv_python().exists() and not is_supported(python_version([str(venv_python())])):
        print("  .venv cũ dùng Python không hợp (cần 3.10–3.14): xóa để tạo lại")
        shutil.rmtree(ROOT / ".venv")
    if not venv_python().exists():
        if run(python_for_venv + ["-m", "venv", ".venv"]).returncode != 0:
            print("Không tạo được venv. Linux có thể cần: sudo apt install python3-venv")
            return 1
    print("2. Cài thư viện (cần mạng, vài phút)")
    for args in ([venv_python(), "-m", "pip", "install", "--upgrade", "pip"],
                 [venv_python(), "-m", "pip", "install", "-r", "scripts/requirements-tu-dong.txt"]):
        if run(args).returncode != 0:
            print("Cài thư viện lỗi. Đọc dòng ERROR phía trên: \"No matching distribution\" hay \"Requires-Python\" là do phiên bản,"
                  " gửi nguyên đoạn lỗi cho người hỗ trợ; lỗi kết nối (timeout, connection) thì chạy lại khi có mạng.")
            return 1
    print("3. Cấu hình git cho repo này")
    if (ROOT / ".git").exists() and shutil.which("git"):
        run(["git", "config", "core.hooksPath", ".githooks"])
        run(["git", "config", "core.longpaths", "true"])
        hook = ROOT / ".githooks" / "pre-commit"
        if hook.exists() and not IS_WINDOWS:
            hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)   # macOS/Linux cần quyền chạy mới kích hoạt hook
    else:
        print("  (không thấy thư mục .git hoặc lệnh git: bỏ qua)")
    print()
    print("Xong. Kiểm tra máy: " + PYTHON_CMD + " -X utf8 scripts/kiem-tra-may-moi.py")
    if not chrome_or_edge_found():
        print("LƯU Ý: không thấy Chrome hoặc Edge. Cài Chrome, hoặc (~150 MB, hỏi người dùng trước): "
              + str(venv_python().relative_to(ROOT)).replace(os.sep, "/") + " -m playwright install chromium")
    print("Video ca lỗi (tùy chọn, ~1,6 MiB, cần mạng): " + str(venv_python().relative_to(ROOT)).replace(os.sep, "/") + " -m playwright install ffmpeg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
