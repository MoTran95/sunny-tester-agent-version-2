"""Tên người viết báo cáo (--author) phải còn sau khi các lệnh khác sinh lại trang.

Trước 2026-12-26: tên chỉ dùng cho đúng lần chạy đó; build_docs.py (chạy cả khi commit) sinh lại trang thì tên quay về người chạy test.
Dùng bản chép của dự án mẫu trong thư mục tạm, không mở trình duyệt. Chạy: python -X utf8 scripts/selftest/test_report_author_kept.py"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
NAME = "Người Viết Thử"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def run(repo, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", timeout=300)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def author_on_page(project):
    lines = (project / "test-summary-report.md").read_text(encoding="utf-8").splitlines()
    return next((x.split("|")[2].strip() for x in lines if x.startswith("| Người viết báo cáo |")), None)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    slug = next((d.name for d in sorted((ROOT / "testing").iterdir()) if any(d.glob("run-results/*.json"))), None)
    if slug is None:
        print("  (bỏ qua: chưa có dự án nào có lượt chạy)\n\nRESULT: ALL OK")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="test-report-author-"))
    try:
        repo = tmp / "kit"
        skip = shutil.ignore_patterns("__pycache__", ".git", ".env", "evidence", "node_modules", ".venv", "*.png", "*.xlsx")
        shutil.copytree(ROOT, repo, ignore=skip)
        (repo / ".du-an-hien-tai").write_text(slug, encoding="utf-8")
        project = repo / "testing" / slug
        (project / "report-authors.json").unlink(missing_ok=True)

        code, out = run(repo, "scripts/build_report.py", "summary")
        default = author_on_page(project)
        check("không đưa tên: lấy người chạy lượt mới nhất", code == 0 and default and default != NAME, out[-500:])
        check("không đưa tên thì không tạo file lưu tên", not (project / "report-authors.json").exists())

        code, out = run(repo, "scripts/build_report.py", "summary", "--author", NAME)
        check("đưa tên: báo cáo ghi đúng tên", code == 0 and author_on_page(project) == NAME, out[-500:])
        run(repo, "scripts/build_docs.py", "--all")
        check("build_docs.py sinh lại mọi trang: tên còn nguyên", author_on_page(project) == NAME, str(author_on_page(project)))
        code, out = run(repo, "scripts/build_docs.py", "--all", "--check")
        check("build_docs.py --check: mọi trang khớp", code == 0, out[-500:])
        run(repo, "scripts/build_report.py", "summary")
        check("làm lại báo cáo không kèm tên: tên còn nguyên", author_on_page(project) == NAME, str(author_on_page(project)))
        run(repo, "scripts/build_report.py", "summary", "--author", "   ")
        check("đưa tên trống: giữ tên đã lưu", author_on_page(project) == NAME, str(author_on_page(project)))

        saved = project / "report-authors.json"
        data = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
        saved.write_text(json.dumps({"build khác": n for n in data.values()}, ensure_ascii=False), encoding="utf-8")
        run(repo, "scripts/build_docs.py", "--all")
        check("tên của build khác không dùng cho build này", author_on_page(project) == default, str(author_on_page(project)))
        saved.write_text("[hỏng", encoding="utf-8")
        code, out = run(repo, "scripts/build_report.py", "summary")
        check("file lưu tên bị hỏng: vẫn làm được báo cáo", code == 0 and author_on_page(project) == default, out[-500:])
    except Exception as ex:  # noqa: BLE001  a crash is a failure
        check("bài kiểm chạy hết", False, f"{type(ex).__name__}: {ex}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
