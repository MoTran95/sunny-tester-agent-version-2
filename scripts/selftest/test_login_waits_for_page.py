"""Lệnh đăng nhập phải đợi trang khởi động xong rồi mới gõ.

Có trang hỏi máy chủ "đang đăng nhập chưa" lúc mới mở, nhận trả lời thì xóa ô mật khẩu. Gõ trước lúc đó thì bấm Sign in
khi ô đã trống, trang không gửi gì (gặp thật 2026-12-25, lúc được lúc không). Chạy: python -X utf8 scripts/selftest/test_login_waits_for_page.py"""
import contextlib
import io
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright  # noqa: E402

from test_automation import session  # noqa: E402

PAGE = """<!doctype html><title>t</title><form id=f><label>Email <input id=u></label>
<label>Password <input id=p type=password></label><button>Sign in</button><p id=m role=alert></p></form><script>
let started = false;   // gõ trước khi khởi động xong thì luôn mất mật khẩu (trang thật: lúc mất lúc không)
fetch('/api/me').then(r => r.json()).then(() => { p.value = ''; started = true; });
document.getElementById('f').onsubmit = async e => { e.preventDefault();
  if (!started) p.value = '';
  if (!p.value) { m.textContent = 'Enter your password.'; return; }
  const r = await fetch('/api/auth/login', {method: 'POST', body: '{}'}); if (r.status === 200) f.remove(); };
</script>"""
logins = []


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def do_GET(self):
        if self.path == "/api/me":
            if logins:
                return self._send(200, json.dumps({"role": "CUSTOMER"}))
            time.sleep(1)   # máy chủ trả lời chậm hơn tốc độ gõ của script
            return self._send(401, "{}")
        return self._send(200, PAGE, "text/html")

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        logins.append(1)
        self._send(200, "{}")

    def log_message(self, *args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        cfg = SimpleNamespace(url=f"http://127.0.0.1:{server.server_port}", sessions_dir=Path(tmp), login_api="/api/auth/login",
                              session_check_api="/api/me", session_minutes=30, id_labels=["Email"], button_labels=["Sign in"],
                              get_credentials=lambda code: ("tester@example.com", "not-a-real-password"))
        with sync_playwright() as p, contextlib.redirect_stdout(out):
            code, _, _ = session.login(p, cfg, "SHOPPER")
        saved = (Path(tmp) / "SHOPPER.json").exists()
    server.shutdown()
    ok = code == 0 and saved and len(logins) == 1
    print(("  OK   " if ok else "  FAIL ") + "login waits until the page has finished starting, then signs in once")
    if not ok:
        print(f"code={code} saved={saved} logins={len(logins)}\n{out.getvalue()}")
    print("RESULT: " + ("ALL OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
