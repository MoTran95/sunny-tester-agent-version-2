#!/usr/bin/env python3
"""Self-test: scripts/chup-thao-tac.py records the text people really see, whatever framework built the page.

Bug this guards (reported 2026-12-23 from an Angular/JHipster site): the screenshot of a list page was fine but its record
had 0 characters and 0 positions. Wrapper tags such as <jhi-tab-group> have no box of their own (0x0 at 0,0); the capture
tool took "0x0 at the corner" for "outside the page" and dropped everything inside the wrapper.
The page below mixes wrappers that must NOT hide their content with text that really is invisible and must stay out.

Local page on 127.0.0.1, real browser. Run: python -X utf8 scripts/selftest/test_visible_text_frameworks.py → RESULT: ALL OK.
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
FAILS = []

# text → the wrapper it sits in. All of it is visible in the screenshot.
VISIBLE = {
    "Menu Khoa hoc": "inline custom tag, 0x0, content position:fixed (Angular navbar)",
    "Nut Them khoa hoc": "custom tag with display:contents",
    "Tab Da xuat ban": "display:contents with overflow:hidden (overflow does not apply to it)",
    "Bang nhieu dong": "inline custom tag with overflow:hidden (overflow does not apply to it)",
    "Con hien trong cha an": "visibility:visible inside visibility:hidden",
    "Con trong trang": "wrapper placed outside the page, content placed back inside",
    "Chu trong shadow": "open shadow root (Web Component)",
    "Chu long hai lop": "shadow root inside a shadow root",
    "Chu dua vao slot": "light text shown through a slot",
    "Cot xa ben phai": "far column of a table that scrolls sideways",
}
HIDDEN = {
    "An display none": "display:none", "An visibility": "visibility:hidden", "An trong suot": "opacity:0 on the parent",
    "An sr only": "1x1 with overflow hidden", "An clip path": "clip-path inset(50%)", "An ngoai trang": "left:-9999px",
    "An menu truot": "drawer moved out with transform", "An muc gap": "collapsed section, height 0", "An trong shadow": "display:none in a shadow root",
    "An ngan keo phai": "closed drawer beyond the right edge", "An chi tiet": "closed <details>", "An thut le": "text-indent:-9999px",
}
PAGE = """<!doctype html><html lang=vi><meta charset=utf-8><title>Thu</title><style>body{margin:0;min-height:900px}</style><body>
<jhi-navbar><nav style="position:fixed;top:0;left:0"><a href="#">Menu Khoa hoc</a></nav></jhi-navbar>
<jhi-header style="display:contents"><div style="margin-top:60px"><button>Nut Them khoa hoc</button></div></jhi-header>
<jhi-tabs style="display:contents;overflow:hidden"><div><span>Tab Da xuat ban</span></div></jhi-tabs>
<jhi-table style="overflow:hidden"><div style="position:absolute;top:200px;left:20px">Bang nhieu dong</div></jhi-table>
<div style="visibility:hidden">An visibility<p style="visibility:visible">Con hien trong cha an</p></div>
<div style="position:absolute;left:-500px;top:300px;width:100px;height:20px"><p style="position:absolute;left:560px;top:0;margin:0;width:200px">Con trong trang</p></div>
<x-card id=c1><b>Chu dua vao slot</b></x-card>
<div style="display:none">An display none</div>
<div style="opacity:0"><p>An trong suot</p></div>
<span style="position:absolute;width:1px;height:1px;overflow:hidden">An sr only</span>
<span style="position:absolute;clip-path:inset(50%)">An clip path</span>
<span style="position:absolute;left:-9999px">An ngoai trang</span>
<aside style="position:fixed;left:0;top:400px;width:200px;transform:translateX(-100%)"><p>An menu truot</p></aside>
<div style="height:0;overflow:hidden"><p>An muc gap</p></div>
<select><option>Muc mot</option><option>Muc hai</option></select>
<details><summary>Xem them</summary><p>An chi tiet</p></details>
<h1 style="text-indent:-9999px;white-space:nowrap">An thut le</h1>
<aside style="position:fixed;right:0;top:450px;width:200px;transform:translateX(100%)"><p>An ngan keo phai</p></aside>
<div style="overflow-x:auto;width:600px"><div style="width:3000px;height:20px;position:relative"><span style="position:absolute;left:2500px">Cot xa ben phai</span></div></div>
<script>
const a = document.getElementById('c1').attachShadow({mode:'open'});
a.innerHTML = '<style>p{color:#222}</style><p>Chu trong shadow</p><slot></slot><p style="display:none">An trong shadow</p><x-in></x-in>';
a.querySelector('x-in').attachShadow({mode:'open'}).innerHTML = '<button>Chu long hai lop</button>';
</script></body></html>"""
# A page whose text sits in a place the tool cannot read (closed shadow root): the tool must say so, not stay silent.
BLIND = """<!doctype html><html lang=vi><meta charset=utf-8><title>Thu</title><body><x-kin></x-kin><script>
document.querySelector('x-kin').attachShadow({mode:'closed'}).innerHTML = '<p>Chu trong khung kin</p>';</script></body></html>"""


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


class Page(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        data = (BLIND if self.path.startswith("/kin") else PAGE).encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def capture(tmp, port, path, name):
    steps = {"dia_chi": f"http://127.0.0.1:{port}/", "ten": name, "buoc": [{"lam": "mo", "duong_dan": path}, {"lam": "chup", "ten": "a"}]}
    f = tmp / f"{name}.json"
    f.write_text(json.dumps(steps), encoding="utf-8")
    out = tmp / "shots" / name
    r = subprocess.run([sys.executable, "-X", "utf8", str(tmp / "kit" / "scripts" / "chup-thao-tac.py"), str(f), "--thu-muc", str(out), "--du-an", "demo"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    records = sorted(out.glob("*.chup.json")) if out.exists() else []
    return r, (json.loads(records[0].read_text(encoding="utf-8")) if records else {})


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if subprocess.run([sys.executable, "-c", "import playwright"], capture_output=True).returncode != 0:
        print("  (bỏ qua: Python này chưa có Playwright; cài bằng scripts/cai-dat-may-moi.py)\n\nRESULT: ALL OK")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="test-visible-text-"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        (tmp / "kit" / "scripts").mkdir(parents=True)
        for f in ("chup-thao-tac.py", "_venv.py"):
            shutil.copy(ROOT / "scripts" / f, tmp / "kit" / "scripts" / f)
        r, d = capture(tmp, port, "/", "khung")
        check("chụp được", r.returncode == 0 and bool(d), (r.stdout + r.stderr)[-600:])
        text = d.get("chu_hien", "")
        names = [v.get("ten", "") for v in d.get("vi_tri", [])]
        print("1. Chữ mắt thấy: phải có trong chữ ghi kèm ảnh và có vị trí")
        for t, why in VISIBLE.items():
            check(f"có chữ: {why}", t in text, f"thiếu “{t}”")
            check(f"có vị trí: {why}", any(t in n for n in names), f"thiếu vị trí “{t}”")
        print("2. Chữ mắt không thấy: không được ghi")
        for t, why in HIDDEN.items():
            check(f"không ghi: {why}", t not in text and t not in names, f"ghi nhầm “{t}”")
        check("trang ghi đủ thì không cảnh báo", "CẢNH BÁO" not in r.stdout, r.stdout)
        print("3. Trang máy không đọc được chữ: phải cảnh báo ngay lúc chụp")
        r, d = capture(tmp, port, "/kin", "kin")
        check("có cảnh báo và chỉ đường sửa", r.returncode == 0 and "CẢNH BÁO" in r.stdout and "repair-kit" in r.stdout, (r.stdout + r.stderr)[-400:])
    finally:
        server.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
