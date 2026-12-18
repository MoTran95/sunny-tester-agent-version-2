#!/usr/bin/env python3
"""Self-test for two problems an AI trial found on 2026-12-18:
1. A bug whose affected areas say "Không có: chỉ một chỗ." (the bug template's own wording) made the re-test plan checker fail,
   so the AI had to ask the user to edit the bug before planning a re-test.
2. The summary report's test-plan check showed a 94.7% pass rate as "95%" next to a 95% target and "Chưa đạt".

    python -X utf8 scripts/selftest/test_retest_single_place_and_rate.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from test_automation import khung_en, summary_report  # noqa: E402

FAILED = []
SKILLS = ROOT / ".claude" if (ROOT / ".claude" / "skills").exists() else ROOT / ".agents"
PLAN_CHECKER = SKILLS / "skills" / "lap-ke-hoach-retest" / "scripts" / "kiem-ke-hoach.py"


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


BUG = """# [Đăng nhập] Form hiện ra khi tải lại trang

## Các bước tái hiện
1. Đăng nhập.
2. Tải lại trang.

## Phạm vi ảnh hưởng
{scope}

## Mức độ nghiêm trọng
**Nhỏ.** Form chớp lên.
"""

PLAN = """# Kế hoạch re-test BUG-001

Build có bản sửa: [chưa có số build]

| Mã bug | Bước tái hiện cần làm lại | Biến thể nên thử | Bằng chứng cần lưu | Đạt thì / Không đạt thì |
|---|---|---|---|---|
| BUG-001 | Đăng nhập, tải lại trang 4 lần | 1. Mở tab mới | Ảnh từng lần | Đạt cả 4 lần → Đóng; một lần thấy form → Mở lại kèm build |
"""


def main():
    tmp = Path(tempfile.mkdtemp(prefix="selftest-retest-rate-"))
    try:
        print("1. Re-test plan of a bug with one affected place")
        feat = tmp / "dang-nhap"
        (feat / "bug").mkdir(parents=True)
        (feat / "retest").mkdir()
        (feat / "retest" / "BUG-001-ke-hoach.md").write_text(PLAN, encoding="utf-8")
        for scope, ok, name in (("Không có: chỉ một chỗ.", True, "template wording 'Không có: chỉ một chỗ.' is accepted as the bug's own place"),
                                ("None: only one place.", True, "English template wording is accepted too"),
                                ("", False, "an empty affected-areas section is still refused (ask the user)")):
            (feat / "bug" / "BUG-001.md").write_text(BUG.format(scope=scope), encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", str(PLAN_CHECKER), str(feat / "retest" / "BUG-001-ke-hoach.md")],
                               capture_output=True, text=True, encoding="utf-8")
            check(name, (r.returncode == 0) == ok, r.stdout + r.stderr)

        print("2. Pass rate in the test-plan check is not rounded up to the target")
        (tmp / summary_report.PLAN_INFO).write_text(json.dumps({"ti_le_dat": "95%"}), encoding="utf-8")
        cfg = SimpleNamespace(project_dir=tmp)
        model = {"build": "1.0", "totals": {"pass": 18, "pass_issue": 0, "fail": 1}, "bugs": [], "total_cases": 33, "latest": {},
                 "project": "demo", "date_to": "2026-12-17 10:00:00"}
        rows = {r[0]: r for r in summary_report.plan_check(cfg, model)["rows"]}
        rate = rows["Tỉ lệ test case Đạt tối thiểu"]
        check("18 of 19 shows 94,7% with the counts, verdict Chưa đạt", rate[2] == "94,7% (18/19 ca đã có kết luận)" and rate[3] == "Chưa đạt", str(rate))
        model["totals"] = {"pass": 19, "pass_issue": 0, "fail": 0}
        rate = {r[0]: r for r in summary_report.plan_check(cfg, model)["rows"]}["Tỉ lệ test case Đạt tối thiểu"]
        check("a whole number has no ',0'", rate[2] == "100% (19/19 ca đã có kết luận)" and rate[3] == "Đạt", str(rate))
        english = khung_en.english_text("<td>94,7% (18/19 ca đã có kết luận)</td><td>19/33 test case đã có kết luận</td><td>lượt chạy cuối ngày 2026-12-17</td>")
        check("English pages translate the new figures", "18/19 cases with a verdict" in english and "19/33 test cases with a verdict" in english
              and "last run on 2026-12-17" in english and "ca đã có kết luận" not in english, english)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
