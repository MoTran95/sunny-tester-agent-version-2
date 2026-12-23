#!/usr/bin/env python3
"""Self-test: every time the hook stops the AI, its message also tells the AI how to report it to the user in the chat.

Sunny (2026-12-17): when something fails, the customer must understand it in the chat and get a sentence to paste for the AI,
with no separate help page. Rule 10 of plain-writing.md says so, but it is only read at the start of a turn; the hook message is
what the AI reads at the moment of the error. Each stop (Claude Code and Antigravity; before an edit, after an edit, when saying
done, when the hook itself fails) must carry: plain words (what, why, how it is fixed) and the paste sentence format.
Throw-away state, no browser. Run: python -X utf8 scripts/selftest/test_hook_user_message.py → RESULT: ALL OK.
"""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
NEED = ("lời thường", "CHƯA TỪNG BIẾT CODE", "Bạn dán câu này cho mình")


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def load():
    spec = importlib.util.spec_from_file_location("hook_check", ROOT / "scripts" / "hook-kiem.py")
    hk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hk)
    state = {}
    hk.doc_dau = lambda: state
    hk.ghi_dau = lambda d: None
    hk.kiem_tep = lambda rel: ["LỖI srs/x.md dòng 3: chữ không có trên ảnh chụp"]
    hk.kiem_da_doi = lambda tep=None: ["LỖI srs/x.md dòng 3: chữ không có trên ảnh chụp"]
    return hk


def run(hk, payload, blocked_edit=None):
    hk.chan_sua = (lambda tep, lenh: blocked_edit) if blocked_edit is not None else (lambda tep, lenh: "")
    out = io.StringIO()
    sys.stdin = io.StringIO(json.dumps(payload))
    with contextlib.redirect_stdout(out):
        try:
            hk.main()
        except SystemExit:
            pass
    sys.stdin = sys.__stdin__
    return out.getvalue()


def reason(text):
    d = json.loads(text) if text.strip() else {}
    return d.get("reason") or d.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cc = lambda ev, **kw: {"hook_event_name": ev, "tool_name": "Edit", "tool_input": {"file_path": "srs/x.md"}, **kw}
    ag = lambda ev, **kw: {"hookEventName": ev, "toolCall": {"name": "write_file", "args": {"Path": "srs/x.md"}}, **kw}
    cases = [
        ("Claude Code: chặn sửa bộ kiểm", cc("PreToolUse"), "Không được sửa bộ kiểm (scripts/kiem-x.py)."),
        ("Antigravity: chặn sửa bộ kiểm", ag("PreToolUse"), "Không được sửa bộ kiểm (scripts/kiem-x.py)."),
        ("Claude Code: lỗi ngay sau khi sửa tệp", cc("PostToolUse"), None),
        ("Claude Code: còn lỗi khi báo xong", cc("Stop"), None),
        ("Antigravity: còn lỗi khi báo xong", ag("Stop"), None),
        ("Claude Code: còn lỗi khi báo xong lần hai", cc("Stop", stop_hook_active=True), None),
    ]
    for name, payload, blocked in cases:
        r = reason(run(load(), payload, blocked))
        check(f"{name}: lời chặn dặn báo khách bằng lời thường, kèm câu dán", all(x in r for x in NEED),
              f"thiếu {[x for x in NEED if x not in r]} trong: {r[:160]!r}")
    hk = load()
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        try:
            hk.chan_vi_hook_loi(RuntimeError("thiếu thư viện"))
        except SystemExit:
            pass
    r = reason(out.getvalue())
    check("hook tự lỗi: có câu dán viết sẵn cho khách", "Bạn dán câu này cho mình" in r, r[:160])
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
