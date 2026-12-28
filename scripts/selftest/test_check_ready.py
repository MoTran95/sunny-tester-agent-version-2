#!/usr/bin/env python3
"""Self-test for scripts/check-ready.py: a missing requirement must never look ready, and every blocking item must come
with a sentence the tester can paste to the AI.

Builds throw-away repos in a temp folder (git init, no network, no browser). Run:
    python -X utf8 scripts/selftest/test_check_ready.py   → prints RESULT: ALL OK when it passes.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = "feature-exploration-report"
FAILS = []
GOOD_HOOK = {"hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": [
    {"type": "command", "command": "sh \"$CLAUDE_PROJECT_DIR/scripts/hook-kiem.sh\"", "onFailure": "block"}]}]}}


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


AG_HOOKS = {"kiem-su-that": {"PreToolUse": [{"matcher": "write_file|edit_file|run_command", "hooks": [
    {"type": "command", "command": "python -X utf8 scripts/hook-kiem.py", "timeout": 120}]}]}}


def make_repo(tmp, project=None, tester=None, url=None, settings=GOOD_HOOK, antigravity=False):
    repo = Path(tempfile.mkdtemp(dir=tmp))
    (repo / "scripts").mkdir()
    for f in ("check-ready.py", "kit_source.py", "_venv.py", "hook-kiem.py", "hook-kiem.sh"):
        shutil.copy(ROOT / "scripts" / f, repo / "scripts" / f)
    if antigravity:   # Antigravity build: hooks in .agents/hooks.json, no .claude/
        (repo / ".agents").mkdir()
        (repo / ".agents" / "hooks.json").write_text(json.dumps(AG_HOOKS), encoding="utf-8")
        settings = None
    else:
        (repo / ".claude").mkdir()
    if settings is not None:
        (repo / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    if project:
        (repo / ".du-an-hien-tai").write_text(project, encoding="utf-8")
        (repo / "memories" / "modules" / project).mkdir(parents=True)
        (repo / "memories" / "modules" / project / "overview.md").write_text("# x\n", encoding="utf-8")
        if url is not None:
            (repo / "testing" / project).mkdir(parents=True)
            (repo / "testing" / project / "auto-config.json").write_text(json.dumps({"default_url": url}), encoding="utf-8")
    if tester:
        (repo / ".nguoi-test").write_text(tester, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def run(repo, skill=SKILL):
    r = subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "check-ready.py"), skill],
                       capture_output=True, text=True, encoding="utf-8", timeout=180)
    return r.returncode, r.stdout + r.stderr


def line_of(out, label, name):
    return next((l for l in out.splitlines() if l.strip().startswith(label) and name in l), "")


def every_missing_has_prompt(out):
    lines = out.splitlines()
    for i, l in enumerate(lines):
        if l.strip().startswith("THIẾU"):
            block = []
            for nxt in lines[i + 1:]:
                if not nxt.startswith("           "):
                    break
                block.append(nxt)
            if not any("Dán câu này cho AI" in b for b in block):
                return l.strip()
    return ""


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        print("1. Fresh machine: nothing chosen yet")
        code, out = run(make_repo(tmp))
        check("not ready → exit code 1", code == 1, f"exit {code}")
        check("says CHƯA SẴN SÀNG and tells the AI to stop", "CHƯA SẴN SÀNG" in out and "DỪNG" in out, out[-300:])
        check("project missing is reported", line_of(out, "THIẾU", "Dự án đang làm") != "", out)
        check("tester name missing is reported", line_of(out, "THIẾU", "Tên người test") != "", out)
        check("every THIẾU item has a paste-ready sentence", every_missing_has_prompt(out) == "", every_missing_has_prompt(out))
        check("the sentence tells the AI to re-run the check for this skill", f"check-ready.py {SKILL}" in out, out)

        print("2. Project chosen, address still the placeholder written by tao-du-an.py")
        code, out = run(make_repo(tmp, "shop", "Tester A", "<địa chỉ hệ thống đang test, phải có nhãn môi trường thử>"))
        check("placeholder address is not accepted", line_of(out, "THIẾU", "Địa chỉ trang web") != "", out)
        check("project and tester name now pass", line_of(out, "ĐỦ", "Dự án đang làm") != "" and line_of(out, "ĐỦ", "Tên người test") != "", out)

        print("3. Real address")
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/"))
        check("real address passes", line_of(out, "ĐỦ", "Địa chỉ trang web") != "", out)

        print("3b. Test account (Sunny 2026-12-17: exploring must include the logged-in part, so no account = THIẾU)")
        repo = make_repo(tmp, "shop", "Tester A", "https://staging.example.test/")
        code, out = run(repo)
        check("no account in .env is THIẾU, not LƯU Ý", line_of(out, "THIẾU", "Tài khoản test") != "", out[-500:])
        check("not ready without an account", code == 1, f"exit {code}")
        (repo / ".env").write_text("SHOP_KH01_USER=a@example.test\nSHOP_KH01_PASSWORD=fake-pass-1\n", encoding="utf-8")
        code, out = run(repo)
        check("account in .env passes", line_of(out, "ĐỦ", "Tài khoản test") != "", out[-500:])
        code, out = run(repo, "srs-from-website")
        check("srs-from-website (exploring a new feature) is declared: same checks, never 'not declared'",
              "chưa có danh sách yêu cầu riêng" not in out and line_of(out, "ĐỦ", "Tài khoản test") != "", out[-500:])

        code, out = run(repo, "phan-tich-requirement")
        code, out = run(repo, "tao-checklist-test-case")
        check("tao-checklist-test-case is declared", "chưa có danh sách yêu cầu riêng" not in out, out[-300:])
        code, out = run(repo, "phan-tich-requirement")
        check("phan-tich-requirement is declared and needs no browser or account", "chưa có danh sách yêu cầu riêng" not in out
              and "Tài khoản test" not in out and "Playwright" not in out, out[-400:])

        print("4. Hook declared with an interpreter this machine does not have (Mac without `python`)")
        bad = {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "python-not-on-this-machine -X utf8 scripts/hook-kiem.py"}]}]}}
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/", settings=bad))
        check("broken hook command is THIẾU, not ĐỦ", line_of(out, "THIẾU", "Bộ kiểm tự động") != "", out)
        check("not ready overall", code == 1, f"exit {code}")

        print("5. Hook works but has no onFailure: block")
        soft = {"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": f"\"{sys.executable}\" -X utf8 scripts/hook-kiem.py"}]}]}}
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/", settings=soft))
        check("missing onFailure: block is reported", line_of(out, "LƯU Ý", "Bộ kiểm tự động") != "", out)

        print("6. No hook declared at all")
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/", settings={}))
        check("no hook is THIẾU", line_of(out, "THIẾU", "Bộ kiểm tự động") != "", out)

        print("7. Skill without a requirement list (made-up name: all 11 real skills are declared since 2026-12-18)")
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/"), "skill-not-declared")
        check("never reports ready (exit 2 or 1)", code in (1, 2), f"exit {code}")
        check("says the list is not declared yet", "chưa có danh sách yêu cầu riêng" in out, out)

        print("9. Antigravity build (.agents/hooks.json, no .claude/)")
        code, out = run(make_repo(tmp, "shop", "Tester A", "https://staging.example.test/", antigravity=True))
        hook_line = next((l for l in out.splitlines() if "Bộ kiểm tự động" in l), "")
        check("hook item is checked as Antigravity, not Claude Code", "Antigravity" in hook_line, hook_line or out[-400:])
        python_ok = subprocess.run(["python", "-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"],
                                   capture_output=True).returncode == 0 if shutil.which("python") else False
        no_python = "không có Python 3.10+ tên `python`" in hook_line
        check("Python check of the Antigravity hook matches this machine (`python` is a real Python 3.10+ or not)",
              no_python != python_ok, f"python ok={python_ok}: {hook_line}")
        check("a fresh folder whose hook never ran is not reported as ready", not hook_line.strip().startswith("ĐỦ"), hook_line)

        print("8. A check that crashes must count as missing")
        repo = make_repo(tmp, "shop", "Tester A", "https://staging.example.test/")
        spec = importlib.util.spec_from_file_location("check_ready_mod", repo / "scripts" / "check-ready.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        def boom():
            raise RuntimeError("broken check")
        mod.COMMON = [boom]
        mod.SKILLS[SKILL] = ("x", [])
        items = mod.check(SKILL)
        check("crashing check → missing", len(items) == 1 and items[0].status == "missing", [i.status for i in items])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    print("RESULT: ALL OK" if not FAILS else f"RESULT: {len(FAILS)} FAIL: " + "; ".join(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
