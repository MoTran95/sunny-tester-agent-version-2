"""One-time offer of the optional extra tests (skill suggest-extra-tests), printed by build_report.py add-run / summary.

Why code and not only a rule in SKILL.md: in the trial of 2026-12-25 the AI made the report and forgot the offer.
A feature is offered once, when every functional test case has passed (skipped ones aside), no bug is open and the user has no
extra-tests file yet. The date is kept in testing/<project>/extra-tests-offered.json so nobody is asked twice.
"""
import json
from datetime import date

from test_automation import bug_page, docs_pages, report


def ready_features(cfg):
    """Features whose functional testing is finished: at least one Đạt, the rest Đạt or Bỏ qua, no open bug."""
    out = []
    for tc in sorted(cfg.project_dir.glob("*/test-case.md")):
        counts = docs_pages._status_counts(tc)
        if not counts.get("Đạt") or set(counts) - {"Đạt", "Bỏ qua"}:
            continue
        bugs = (tc.parent / "bug").glob("BUG-*.md")
        if any(bug_page.read_status(b.read_text(encoding="utf-8"))[0] not in bug_page.CLOSED_STATUSES for b in bugs if not b.name.endswith(".en.md")):
            continue
        out.append(tc.parent.name)
    return out


def offer(cfg):
    """Text to print, or "" when there is nothing to offer. Remembers what was offered."""
    log = cfg.project_dir / "extra-tests-offered.json"
    try:
        offered = json.loads(log.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        offered = {}
    new = [f for f in ready_features(cfg) if f not in offered and not (cfg.project_dir / f"extra-tests-{f}.md").exists()]
    if not new:
        return ""
    offered.update({f: date.today().isoformat() for f in new})
    log.write_text(json.dumps(offered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    names = report.feature_names(cfg.project)
    title = ", ".join(names.get(f, f) for f in new)
    return ("VIỆC CÒN LẠI CHO AI (dòng này chỉ in một lần): chép nguyên đoạn mời này vào cuối câu trả lời: "
            f"\"Test chức năng của {title} đã ổn: không còn ca nào chưa đạt, không còn bug mở. Nếu còn thời gian, mình gợi ý ca test thêm được. "
            "Phần này không bắt buộc, bỏ qua thì báo cáo vẫn như cũ. Bạn chọn một loại: ad-hoc (thử tình huống người dùng thật hay gặp mà test case chưa có; "
            "không cần xin phép, nên làm trước), security (xem người lạ có lấy được dữ liệu không; cần team cho phép), "
            "performance (xem trang có chậm không; cần team cho phép).\" Họ không chọn thì thôi, không nhắc lại.")
