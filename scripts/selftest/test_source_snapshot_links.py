#!/usr/bin/env python3
"""Self-test: the project index page links every page of a source snapshot (scripts/lay-nguon.py saves
evidence/<project>/tai-lieu/<source>-<key>/<date-time>/noi-dung.md and thay-doi.md), so no page is left unlinked.

    python -X utf8 scripts/selftest/test_source_snapshot_links.py
"""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from test_automation import config, docs_pages  # noqa: E402

FAILED = []


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


def main():
    root = Path(tempfile.mkdtemp(prefix="selftest-snapshot-links-"))
    config.ROOT = root
    try:
        (root / "testing" / "demo").mkdir(parents=True)
        (root / "docs").mkdir()
        for name in docs_pages.GUIDE_PAGES:
            (root / "docs" / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
        docs = root / "evidence" / "demo" / "tai-lieu"
        docs.mkdir(parents=True)
        (docs / "dac-ta.md").write_text("# Đặc tả gửi qua email\n", encoding="utf-8")
        for stamp in ("2026-12-01-090000", "2026-12-18-100000"):
            snap = docs / "jira-ABC-1" / stamp
            snap.mkdir(parents=True)
            (snap / "noi-dung.md").write_text("# ABC-1: Đăng nhập\n\nMô tả.\n", encoding="utf-8")
        (docs / "jira-ABC-1" / "2026-12-18-100000" / "thay-doi.md").write_text("# Khác gì so với bản lưu 2026-12-01-090000\n", encoding="utf-8")
        pages, _ = docs_pages.render_all("demo")
        index = next((text for path, text in pages.items() if Path(path).name == "index.html" and "testing" in Path(path).parts), "")
        for rel in ("tai-lieu/dac-ta.html", "jira-ABC-1/2026-12-01-090000/noi-dung.html", "jira-ABC-1/2026-12-18-100000/noi-dung.html",
                    "jira-ABC-1/2026-12-18-100000/thay-doi.html"):
            check(f"index links {rel}", rel in index, index[-1500:])
        unlinked = [p.relative_to(root).as_posix() for p in docs_pages.UNLINKED.get("demo", [])]
        check("no page of the project is left unlinked", not unlinked, str(unlinked))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
