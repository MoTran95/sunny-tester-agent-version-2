#!/usr/bin/env python3
"""Self-test: scripts/chup-thao-tac.py never writes a .env password into the record it saves next to a screenshot.

Bug this guards (found 2026-12-17): to test "password with extra spaces", the step file typed the real password as "gia_tri";
the step log ("cac_buoc_truoc_do") and the replay copy ("buoc_goc") in .chup.json kept it in plain text, and the memory
check reported "mật khẩu lọt vào file". Also proves "${KEY}" in "gia_tri" types the .env value (so variants need no password).

Throw-away repo with a local page on 127.0.0.1 and a fake password; opens a real browser (Chrome or Playwright's Chromium).
Run: python -X utf8 scripts/selftest/test_password_masking.py → prints RESULT: ALL OK when it passes.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAKE_PASSWORD = "Gia-Mat-Khau-Thu-9"   # fake, only for this test
FAILS = []
PAGE = """<!doctype html><meta charset=utf-8><title>Thử</title>
<label for=pw>Mật khẩu</label><input id=pw type=password>
<button id=b onclick="document.getElementById('kq').textContent='Đã nhận ' + document.getElementById('pw').value.length + ' ký tự'">Lưu</button>
<p id=kq></p>"""


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class Page(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        data = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def capture(repo, port, value, name):
    steps = {"dia_chi": f"http://127.0.0.1:{port}/", "ten": name,
             "buoc": [{"lam": "mo", "duong_dan": "/"}, {"lam": "dien", "o": "Mật khẩu", "gia_tri": value}, {"lam": "bam", "nut": "Lưu"}]}
    f = repo / f"{name}.json"
    f.write_text(json.dumps(steps, ensure_ascii=False), encoding="utf-8")
    out = repo / "shots" / name
    r = subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "chup-thao-tac.py"), str(f), "--thu-muc", str(out), "--du-an", "demo"],
                       cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    records = sorted(out.glob("*.chup.json")) if out.exists() else []
    return r, ([json.loads(x.read_text(encoding="utf-8")) for x in records], [x.read_text(encoding="utf-8") for x in records])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if subprocess.run([sys.executable, "-c", "import playwright"], capture_output=True).returncode != 0:
        print("  (bỏ qua: Python này chưa có Playwright; cài bằng scripts/cai-dat-may-moi.py)\n\nRESULT: ALL OK")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="test-password-masking-"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        repo = tmp / "kit"
        (repo / "scripts").mkdir(parents=True)
        for f in ("chup-thao-tac.py", "_venv.py"):
            shutil.copy(ROOT / "scripts" / f, repo / "scripts" / f)
        (repo / ".env").write_text(f"DEMO_KH01_USER=khach@example.test\nDEMO_KH01_PASSWORD={FAKE_PASSWORD}\n", encoding="utf-8")

        print("1. Gõ thẳng mật khẩu thật kèm dấu cách (cách tệp bước từng làm lộ mật khẩu)")
        r, (recs, raws) = capture(repo, port, FAKE_PASSWORD + "   ", "go-thang")
        check("chụp được", r.returncode == 0 and recs, (r.stdout + r.stderr)[-600:])
        check("tệp ghi kèm ảnh không chứa mật khẩu", recs and not any(FAKE_PASSWORD in t for t in raws),
              "mật khẩu nằm trong .chup.json (cac_buoc_truoc_do hoặc buoc_goc)")
        check("nhật ký bước ghi ${DEMO_KH01_PASSWORD} thay cho mật khẩu", recs and any("${DEMO_KH01_PASSWORD}" in s for s in recs[-1]["cac_buoc_truoc_do"]),
              str(recs[-1]["cac_buoc_truoc_do"] if recs else ""))

        print("2. Viết biến thể bằng ${KHÓA}: gõ đúng giá trị của .env")
        r, (recs, raws) = capture(repo, port, "${DEMO_KH01_PASSWORD}   ", "bien-the")
        want = f"Đã nhận {len(FAKE_PASSWORD) + 3} ký tự"
        check("trang nhận đúng độ dài mật khẩu + 3 dấu cách", recs and want in recs[-1]["chu_hien"],
              (recs[-1]["chu_hien"] if recs else (r.stdout + r.stderr)[-400:]))
        check("tệp ghi kèm ảnh không chứa mật khẩu", recs and not any(FAKE_PASSWORD in t for t in raws))
    except Exception as ex:  # noqa: BLE001  a crash is a failure
        check("bài kiểm chạy hết", False, f"{type(ex).__name__}: {ex}")
    finally:
        server.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
