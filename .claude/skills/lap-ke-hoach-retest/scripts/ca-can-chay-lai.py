#!/usr/bin/env python3
"""Liệt kê các ca cần chạy lại khi re-test một bug: test case gốc đã Không đạt vì bug (mục `Test case liên quan` của bug)
và mọi test case đang ghi bug đó ở dòng của mình (Không đạt, Bị chặn, Đạt kèm lỗi đã biết). Theo ISTQB CTFL 4.0.1 mục 2.2.3:
test lại (confirmation testing) gồm chạy lại mọi test đã trượt vì lỗi đó, không chỉ các bước tái hiện. Chỉ đọc, không sửa.

    python -X utf8 .claude/skills/lap-ke-hoach-retest/scripts/ca-can-chay-lai.py testing/<dự-án>/<tính-năng>/bug/BUG-001.md

In ra từng ca (đã có script tự động hay chưa) và lệnh run_tests.py chạy chung với script re-test của bug trong một lượt.
"""
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[4]
ROW = re.compile(r'^\|\s*<a id="(tc-\d+)"></a>')


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    bug = Path(sys.argv[1]).resolve()
    try:
        slug, feature = bug.relative_to(ROOT / "testing").parts[:2]
    except ValueError:
        print("File bug phải nằm trong testing/<dự-án>/<tính-năng>/bug/")
        return 1
    code = bug.stem
    text = bug.read_text(encoding="utf-8")
    related = re.search(r"^## (?:Test case liên quan|Related test case)\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    cases = {}   # (tính năng, tc-xxx) -> lý do
    for tc in re.findall(r"\bTC-(\d+)\b", related.group(1) if related else ""):
        cases[(feature, f"tc-{int(tc):03d}")] = "test case gốc của bug"
    for tc_file in sorted((ROOT / "testing" / slug).glob("*/test-case.md")):
        for line in tc_file.read_text(encoding="utf-8").splitlines():
            m = ROW.match(line)
            if m and re.search(rf"\b{re.escape(code)}\b", line):
                why = ("đang Bị chặn vì bug" if "Bị chặn" in line else "đang ghi Đạt kèm lỗi đã biết" if "lỗi đã biết" in line
                       else "đang ghi Không đạt vì bug" if "Không đạt" in line else "dòng test case nhắc bug")
                cases.setdefault((tc_file.parent.name, m.group(1)), why)
    retest = ROOT / "testing" / slug / feature / "auto" / f"retest-{code.lower()}.py"
    print(f"Ca cần chạy lại khi re-test {code} (dự án {slug}):")
    if not cases:
        print("  (không có test case nào gắn với bug: chỉ chạy script re-test)")
    ids = [f"{feature}/retest-{code.lower()}"] if retest.exists() else []
    for (feat, tc), why in sorted(cases.items()):
        has = (ROOT / "testing" / slug / feat / "auto" / f"{tc}.py").exists()
        print(f"  - {feat}/{tc.upper()}: {why}; " + ("có script tự động" if has else "CHƯA có script: chạy tay hoặc viết script trước"))
        if has:
            ids.append(f"{feat}/{tc}")
    if not retest.exists():
        print(f"  (chưa có script re-test {retest.relative_to(ROOT).as_posix()}: viết theo SKILL.md mục 'Khi người dùng bảo chạy re-test')")
    if ids:
        print("Lệnh chạy chung một lượt (thêm --repeat N --fail-if-any nếu bug lúc có lúc không):")
        print("  python -X utf8 scripts/run_tests.py " + " ".join(f"--case-id {x}" for x in ids) + " --bug-build <build lúc tạo bug>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
