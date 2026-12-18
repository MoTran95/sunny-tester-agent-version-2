#!/usr/bin/env python3
"""Self-test: test-id lookup, drag and drop, unique test data, trace kept only for failed cases (never after a real
password), and --repeat marking a flip-flopping case as no verdict. Runs against the fake local app in a temp project.

    python -X utf8 scripts/selftest/test_trace_repeat_testid_drag.py
"""
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import _venv  # noqa: E402

_venv.ensure_playwright()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import socket  # noqa: E402
import threading  # noqa: E402

import fake_server  # noqa: E402
from test_automation import config, results, runner  # noqa: E402

FAILED = []


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


# The dev team of this fake app tags elements with data-qa (set in auto-config.json as test_id_attribute).
KIT_PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Kéo thả</title></head><body>
<h1>Phòng kéo thả</h1>
<button data-qa="save-btn" onclick="document.getElementById('st').textContent='Đã lưu'">✓</button>
<input data-qa="note-box">
<div id="card" draggable="true" style="width:140px;height:40px;background:#eee">Việc A</div>
<div id="drop" style="width:220px;height:90px;border:1px solid #333;margin-top:20px">Thả vào đây</div>
<p id="st"></p><p id="dr"></p>
<script>
const card = document.getElementById('card'), drop = document.getElementById('drop');
card.addEventListener('dragstart', e => e.dataTransfer.setData('text/plain', 'a'));
drop.addEventListener('dragover', e => e.preventDefault());
drop.addEventListener('drop', e => { e.preventDefault(); document.getElementById('dr').textContent = 'Việc A: Xong'; });
</script></body></html>"""

FLIP = {"n": 0}


class KitHandler(fake_server.Handler):
    def do_GET(self):
        if self.path.startswith("/kit"):
            self._send(200, KIT_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/flip"):   # odd loads say one thing, even loads another: a flaky page
            FLIP["n"] += 1
            word = "Lần lẻ" if FLIP["n"] % 2 else "Lần chẵn"
            self._send(200, f"<!doctype html><meta charset='utf-8'><title>Lật</title><h1>{word}</h1>".encode("utf-8"),
                       "text/html; charset=utf-8")
        else:
            super().do_GET()


def start_server():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = ThreadingHTTPServer(("127.0.0.1", port), KitHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{port}"


CASES = {
    "tc-001": ('{"code": "TC-001", "title": "find by dev test id", "accounts": []}', """
    ctx.goto("/kit"); ctx.check_text("Phòng kéo thả", "Bước 1")
    ctx.click("save-btn", seconds=3)
    ctx.check_text("Đã lưu", "Bước 2")
    ctx.fill("note-box", "ghi chú", seconds=3)
    ctx.check_equal("Bước 3: ô theo mã test nhận chữ", ctx.field_value("note-box"), "ghi chú")
"""),
    "tc-002": ('{"code": "TC-002", "title": "drag and drop", "accounts": []}', """
    ctx.goto("/kit"); ctx.check_text("Phòng kéo thả", "Bước 1")
    ctx.drag("Việc A", "Thả vào đây", seconds=3)
    ctx.check_text("Việc A: Xong", "Bước 2")
"""),
    "tc-003": ('{"code": "TC-003", "title": "unique test data", "accounts": []}', """
    v = ctx.unique_value("khach")
    e = ctx.unique_email("dangky")
    ctx.check_main("Bước 1: giá trị mới có mã ca, ngày giờ, đuôi ngẫu nhiên", re.fullmatch(r"khach_tc003_\\d{14}_[0-9a-f]{4}", v) is not None,
                   expected="khach_tc003_<14 số>_<4 ký tự>", seen=v)
    ctx.check_main("Bước 2: email mới dùng tên miền của dự án", re.fullmatch(r"dangky\\.tc003\\.\\d{14}\\.[0-9a-f]{4}@vi-du\\.test", e) is not None,
                   expected="dangky.tc003.<14 số>.<4 ký tự>@vi-du.test", seen=e)
    ctx.check_main("Bước 3: hai lần gọi ra hai giá trị khác nhau", ctx.unique_value("khach") != v, expected="khác nhau", seen="so hai giá trị")
"""),
    "tc-004": ('{"code": "TC-004", "title": "failed case keeps a trace", "accounts": []}', """
    ctx.goto("/kit"); ctx.check_text("Phòng kéo thả", "Bước 1")
    ctx.check_main("Bước 2: điều sai", "Chữ không có trên trang" in ctx.page_text(), expected="có chữ", seen="không có")
"""),
    "tc-005": ('{"code": "TC-005", "title": "passed case keeps no trace", "accounts": []}', """
    ctx.goto("/kit"); ctx.check_text("Phòng kéo thả", "Bước 1")
"""),
    "tc-006": ('{"code": "TC-006", "title": "failed case that typed the real password keeps no trace", "accounts": []}', """
    ctx.goto("/"); ctx.sign_in("P1")
    ctx.check_text("Danh sách việc", "Bước 1")
    ctx.check_main("Bước 2: điều sai", "Chữ không có trên trang" in ctx.page_text(), expected="có chữ", seen="không có")
"""),
    "tc-007": ('{"code": "TC-007", "title": "flaky page", "accounts": []}', """
    ctx.goto("/flip"); ctx.check_text("Lần lẻ", "Bước 1")
"""),
}


def build_project(root, base_url):
    project = root / "testing" / "demo"
    (project / "feature" / "auto").mkdir(parents=True)
    (root / ".env").write_text(f"FAKE_URL={base_url}\nFAKE_P1_USER=P1\nFAKE_P1_PASSWORD=fake-pass-1\n", encoding="utf-8")
    (project / "auto-config.json").write_text(json.dumps({
        "env_prefix": "FAKE", "default_url": "http://127.0.0.1:1", "test_id_attribute": "data-qa",
        "login": {"id_labels": ["Tên đăng nhập"], "button_labels": ["Đăng nhập"], "login_api": "/api/auth/sign-in",
                  "session_check_api": "/api/me", "session_minutes": 10, "max_consecutive_failures": 9, "block_minutes": 5}},
        ensure_ascii=False), encoding="utf-8")
    (project / "auto-data.json").write_text(json.dumps({"version": "9.9.9", "email_domain": "vi-du.test"}), encoding="utf-8")
    rows = []
    for name, (info, body) in sorted(CASES.items()):
        (project / "feature" / "auto" / f"{name}.py").write_text(f"import re\n\nCASE_INFO = {info}\n\n\ndef run(ctx):{body}", encoding="utf-8")
        rows.append(f'| <a id="{name}"></a>{name.upper()} | Situation | High | pre | 1. Open page<br>2. Look | data | | src | | Not run | me | None |')
    (project / "feature" / "test-case.md").write_text(
        "| Mã | Tình huống | Ưu tiên | Điều kiện trước | Các bước | Dữ liệu test | Kết quả mong đợi | Nguồn | Kết quả thực tế | Trạng thái | Người viết | Tự động hóa |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")


def run(argv):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            code = runner.main(["--project", "demo"] + argv)
    except SystemExit as error:   # old runner without the option: argparse exits
        code = error.code
    return code, buf.getvalue()


def latest_results(cfg):
    files = sorted(cfg.screenshots_dir.glob("result-*.json"), key=lambda f: f.stat().st_mtime)
    if not files:
        return {}
    data = json.loads(files[-1].read_text(encoding="utf-8"))
    return {r["case_id"].split("/")[-1]: r for r in data["results"]}


def main():
    server, base_url = start_server()
    root = Path(tempfile.mkdtemp(prefix="selftest-trace-"))
    config.ROOT = root
    try:
        build_project(root, base_url)
        cfg = config.load("demo")
        print("1. Test id, drag, unique data, trace")
        code, out = run([a for n in ("tc-001", "tc-002", "tc-003", "tc-004", "tc-005", "tc-006") for a in ("--case-id", f"feature/{n}")])
        by = latest_results(cfg)
        verdict = {k: v["verdict"] for k, v in by.items()}
        check("config reads test_id_attribute", getattr(cfg, "test_id_attribute", None) == "data-qa")
        check("click and fill find elements by the dev test id (data-qa)", verdict.get("tc-001") == results.PASS,
              str(by.get("tc-001", {}).get("reason")))
        check("drag moves the card onto the drop zone", verdict.get("tc-002") == results.PASS, str(by.get("tc-002", {}).get("reason")))
        check("unique_value / unique_email give traceable, fresh values", verdict.get("tc-003") == results.PASS,
              str(by.get("tc-003", {}).get("reason")) + str([c for c in by.get("tc-003", {}).get("checks", []) if not c["passed"]]))
        check("unique values are written into the case notes so the tester can clean up",
              any("khach_tc003_" in n for n in by.get("tc-003", {}).get("notes", [])), str(by.get("tc-003", {}).get("notes")))
        check("failed case: verdict Không đạt", verdict.get("tc-004") == results.FAIL)
        trace_dir = cfg.screenshots_dir / "trace"
        zips = sorted(trace_dir.glob("*.zip")) if trace_dir.exists() else []
        names = [z.name for z in zips]
        check("failed case keeps exactly one trace", sum(n.startswith("feature-tc-004") for n in names) == 1, str(names))
        check("trace note tells how to open it", any("show-trace" in n and "trace/" in n for n in by.get("tc-004", {}).get("notes", [])),
              str(by.get("tc-004", {}).get("notes")))
        tc004 = next((z for z in zips if z.name.startswith("feature-tc-004")), None)
        check("kept trace is a real Playwright trace", bool(tc004) and zipfile.is_zipfile(tc004)
              and any(x.endswith(".trace") for x in zipfile.ZipFile(tc004).namelist()), str(tc004))
        check("passed case keeps no trace", not any(n.startswith("feature-tc-005") for n in names), str(names))
        check("case that typed the real password keeps no trace", verdict.get("tc-006") == results.FAIL
              and not any(n.startswith("feature-tc-006") for n in names), str(names))
        check("…and says why", any("Không giữ trace" in n for n in by.get("tc-006", {}).get("notes", [])), str(by.get("tc-006", {}).get("notes")))
        leaked = [z.name for z in zips if b"fake-pass-1" in b"".join(zipfile.ZipFile(z).read(x) for x in zipfile.ZipFile(z).namelist())]
        check("no kept trace contains the password", not leaked, str(leaked))
        check("temporary trace folder is cleaned up", not (cfg.screenshots_dir / "trace-tmp").exists())
        check(".gitignore keeps traces out of git", "evidence/**/trace/" in (HERE.parents[1] / ".gitignore").read_text(encoding="utf-8"))

        print("2. --repeat")
        code, out = run(["--case-id", "feature/tc-007", "--repeat", "2"])
        by = latest_results(cfg)
        r7 = by.get("tc-007", {})
        check("flip-flopping case over 2 runs is Không kết luận", code != 2 and r7.get("verdict") == results.NO_VERDICT, f"exit {code}: {r7.get('verdict')}")
        check("…and the reason lists each run's verdict", "không ổn định" in r7.get("reason", "") and "Đạt" in r7.get("reason", ""), r7.get("reason", ""))
        check("result file holds the case once, not once per run", list(by) == ["tc-007"], str(list(by)))
        code, out = run(["--case-id", "feature/tc-005", "--repeat", "2"])
        r5 = latest_results(cfg).get("tc-005", {})
        check("stable case over 2 runs stays Đạt with a stability note",
              r5.get("verdict") == results.PASS and any("Ổn định: 2 lần" in n for n in r5.get("notes", [])), str(r5.get("notes")))
        code, out = run(["--case-id", "feature/tc-007", "--repeat", "2", "--fail-if-any"])
        r7 = latest_results(cfg).get("tc-007", {})
        check("re-test of an intermittent bug (--fail-if-any): one failing run out of 2 makes the case Không đạt",
              r7.get("verdict") == results.FAIL and any("1/2 lần" in n for n in r7.get("notes", [])), f"{r7.get('verdict')}: {r7.get('notes')}")
        code, out = run(["--case-id", "feature/tc-005", "--repeat", "2", "--fail-if-any"])
        r5 = latest_results(cfg).get("tc-005", {})
        check("--fail-if-any keeps a case that passes every time as Đạt", r5.get("verdict") == results.PASS, str(r5.get("verdict")))
        code, out = run(["--case-id", "feature/tc-005", "--fail-if-any"])
        check("--fail-if-any without --repeat is refused", code == 2, f"exit {code}")
        code, out = run(["--smoke", "--record-run", "--repeat", "2"])
        check("--record-run together with --repeat is refused", code == results.EXIT_CONFIG, f"exit {code}")

        print("3. Explore lists dev test ids")
        from test_automation import explore
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = explore.main(["--project", "demo", "/kit", "--no-login", "--fast"])
        text = buf.getvalue()
        check("explore shows the data-qa ids with the call to use", code == 0 and "`save-btn`" in text and "`note-box`" in text
              and 'ctx.click("save-btn"' in text and 'ctx.fill("note-box"' in text, text[-800:])
    finally:
        server.shutdown()
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
