#!/usr/bin/env python3
"""Self-test: every one of the 12 skills has its own readiness list, and every missing item tells the user why and what to paste.

Sunny (2026-12-18): when a user is missing something or did a step wrong, the AI must say in the chat what is missing,
why the skill needs it, where to get it, and give one sentence to paste. Before this, only the two exploration skills
checked anything; the other 9 ran with nothing checked. The test builds throw-away project folders (no browser, no .env of
this repo) and checks the skill-specific items only (the common machine checks are covered by test_check_ready.py).
Run: python -X utf8 scripts/selftest/test_check_ready_skills.py → RESULT: ALL OK.
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
SKILLS = ["srs-from-website", "feature-exploration-report", "phan-tich-requirement", "tao-checklist-test-case", "tao-test-plan",
          "tao-smoke-test", "de-xuat-regression", "chay-test-tu-dong", "tao-bug-report", "lap-ke-hoach-retest",
          "tao-test-summary-report", "suggest-extra-tests"]


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def load(root):
    spec = importlib.util.spec_from_file_location("check_ready", ROOT / "scripts" / "check-ready.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.ROOT = root                       # the checks read the project from here
    m._python_with = lambda module: sys.executable          # pretend Playwright/Pillow are installed: not what this test is about
    m.check_browser = lambda: m.Item("ok", "Trình duyệt")
    return m


def own_items(m, skill):
    """Skill-specific items only (not COMMON)."""
    _, own = m.SKILLS[skill]
    return [fn() for fn in own]


def project(root, with_files=()):
    (root / ".du-an-hien-tai").write_text("demo", encoding="utf-8")
    for rel, text in with_files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        empty = Path(d) / "empty"
        empty.mkdir()
        project(empty)
        m = load(empty)
        for s in SKILLS:
            check(f"{s}: có danh sách yêu cầu riêng", s in m.SKILLS, "chưa khai báo: skill chạy mà không kiểm gì")
        # dự án trống: skill nào cần đầu vào thì phải báo THIẾU hoặc LƯU Ý, kèm vì sao và câu để dán
        need_missing = {"tao-checklist-test-case": "SRS", "tao-smoke-test": "test case", "de-xuat-regression": "test case",
                        "chay-test-tu-dong": "test case", "tao-test-summary-report": "lượt chạy",
                        "suggest-extra-tests": "test case"}
        for s, what in need_missing.items():
            if s not in m.SKILLS:
                continue
            bad = [it for it in own_items(m, s) if it.status == "missing" and what.lower() in (it.name + it.detail).lower()]
            check(f"{s}: dự án chưa có {what} thì báo THIẾU", bool(bad),
                  str([(i.status, i.name) for i in own_items(m, s)]))
        for s in SKILLS:
            if s not in m.SKILLS:
                continue
            for it in own_items(m, s):
                if it.status != "ok":
                    check(f"{s} / {it.name}: có 'vì sao cần' và câu để dán", bool(it.why) and bool(it.prompt), f"why={it.why!r}")
        # Sunny dặn 2026-12-18: thiếu SRS thì nói rõ vì sao phải có SRS (mã cố định, requirement đổi thì biết ca nào test lại)
        for s in ("tao-checklist-test-case", "phan-tich-requirement"):
            if s not in m.SKILLS:
                continue
            srs_items = [it for it in own_items(m, s) if it.status != "ok"]
            check(f"{s}: thiếu SRS thì giải thích vì sao cần SRS", any("mã cố định" in it.why and "requirement đổi" in it.why
                                                                   for it in srs_items), str([it.why for it in srs_items]))
            check(f"{s}: thiếu SRS thì nói lấy requirement ở đâu", any(getattr(it, "how", "") for it in srs_items))
        # chạy test tự động: lý do nói theo việc chạy test (không phải lời của khám phá), kèm lấy ở đâu
        if "chay-test-tu-dong" in m.SKILLS:
            for it in own_items(m, "chay-test-tu-dong"):
                if it.status != "ok":
                    check(f"chay-test-tu-dong / {it.name}: lý do theo việc chạy test, có 'lấy ở đâu'",
                          "chụp ảnh cần biết" not in it.why and bool(getattr(it, "how", "")), f"why={it.why!r} how={getattr(it, 'how', '')!r}")
        # dự án đủ đầu vào: các mục đó thành ĐỦ
        full = Path(d) / "full"
        full.mkdir()
        project(full, [
            ("memories/modules/demo/overview.md", "# demo"),
            ("srs/demo/dang-nhap.md", "# SRS"),
            ("testing/demo/dang-nhap/test-case.md", "| Mã |"),
            ("testing/demo/dang-nhap/bug/BUG-001.md", "# bug"),
            ("testing/demo/run-results/smoke.json", "{}"),
            ("testing/demo/auto-config.json", json.dumps({"default_url": "https://staging.example.test", "env_prefix": "SHOP"})),
            (".env", "SHOP_KH01_USER=a@example.test\nSHOP_KH01_PASSWORD=x\n"),
        ])
        m = load(full)
        for s in SKILLS:
            if s not in m.SKILLS:
                continue
            missing = [it.name for it in own_items(m, s) if it.status == "missing"]
            check(f"{s}: dự án đủ đầu vào thì không báo THIẾU", not missing, str(missing))
        # tiền tố .env lấy từ auto-config.json (env_prefix), như lệnh lưu tài khoản; trước đây chỉ đoán theo tên dự án
        acc = m.check_test_account()
        check("tài khoản test: đọc đúng tiền tố env_prefix của dự án", acc.status == "ok", f"{acc.status}: {acc.detail}")
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
