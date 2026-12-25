#!/usr/bin/env python3
"""Self-test for the skill suggest-extra-tests: the template passes, and each way of inventing a test is caught.

Run: python -X utf8 scripts/selftest/test_extra_tests.py → RESULT: ALL OK.
"""
import importlib.util
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = next(p for p in (ROOT / ".claude" / "skills" / "suggest-extra-tests", ROOT / ".agents" / "skills" / "suggest-extra-tests")
             if p.exists())
FAILS = []

spec = importlib.util.spec_from_file_location("validate_extra_tests", SKILL / "scripts" / "validate-extra-tests.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def check_overview(template):
    """The overview page shows every suggested test in the card of its feature; a feature without the file shows nothing."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from test_automation import config, docs_pages
    old = config.ROOT
    with tempfile.TemporaryDirectory() as d:
        config.ROOT = Path(d)
        try:
            t = config.ROOT / "testing" / "demo"
            for name in ("dat-hang", "gio-hang"):
                (t / name).mkdir(parents=True)
                (t / name / "test-case.md").write_text("# Test case\n", encoding="utf-8")
            (t / "auto-config.json").write_text("{}", encoding="utf-8")
            docs_pages.sync("demo")
            before = (t / "index.html").read_text(encoding="utf-8")
            check("trang tổng: chưa chọn test thêm thì không hiện gì", "test thêm" not in before)
            (t / "extra-tests-dat-hang.md").write_text(template, encoding="utf-8")
            docs_pages.sync("demo")
            index = (t / "index.html").read_text(encoding="utf-8")
            card, other = index.split('id="tn-dat-hang"')[1].split('id="tn-gio-hang"')
            check("trang tổng: thẻ tính năng hiện đủ 3 ca, có link tới từng dòng",
                  all(f">EX-{n:02d}</a>" in card for n in (1, 2, 3)) and 'href="extra-tests-dat-hang.html#L' in card, card[-900:])
            check("trang tổng: nói rõ chưa chạy, số ca chờ trả lời", "3 ca, tùy chọn" in card and "chưa chạy" in card and "2 ca còn câu hỏi" in card)
            check("trang tổng: không hiện ở tính năng khác", "EX-01" not in other)
            page = (t / "extra-tests-dat-hang.html").read_text(encoding="utf-8")
            line = card.split("extra-tests-dat-hang.html#")[2].split('"')[0]
            check("link từ trang tổng tới đúng dòng có thật", f'id="{line}"' in page, line)
            check("trang gợi ý: nút Trang tổng quay về đúng thẻ tính năng", 'href="index.html#tn-dat-hang"' in page)
            check("sinh lại lần hai không đổi gì", docs_pages.sync("demo", write=False)[0] == [])
        finally:
            config.ROOT = old


def check_offer():
    """build_report.py offers the extra tests once per feature, only when functional testing is really finished."""
    import extra_tests_offer
    from test_automation import config
    old = config.ROOT
    head = "# Test case\n\n| Mã | Tình huống | Trạng thái |\n|---|---|---|\n"
    with tempfile.TemporaryDirectory() as d:
        config.ROOT = Path(d)
        try:
            t = config.ROOT / "testing" / "demo"
            (t / "dat-hang" / "bug").mkdir(parents=True)
            (t / "auto-config.json").write_text("{}", encoding="utf-8")
            tc, bug = t / "dat-hang" / "test-case.md", t / "dat-hang" / "bug" / "BUG-001.md"
            cfg = config.load_for_docs("demo")

            def cases(*statuses):
                tc.write_text(head + "".join(f'| <a id="tc-{n:03d}"></a>TC-{n:03d} | x | {s} |\n' for n, s in enumerate(statuses, 1)), encoding="utf-8")
                return extra_tests_offer.offer(cfg)

            for status in ("Chưa chạy", "Không đạt", "Bị chặn"):
                check(f"mời test thêm: còn ca {status} thì không mời", cases("Đạt", status) == "")
            bug.write_text("# Lỗi\n", encoding="utf-8")
            check("mời test thêm: còn bug chưa đóng thì không mời", cases("Đạt", "Đạt") == "")
            bug.write_text("# Lỗi\n\n## Trạng thái\n**Hoãn.**\n", encoding="utf-8")
            check("mời test thêm: bug Hoãn vẫn là còn mở, không mời", cases("Đạt", "Đạt") == "")
            bug.write_text("# Lỗi\n\n## Trạng thái\n**Đóng.** Build 2\n", encoding="utf-8")
            check("mời test thêm: mọi ca Đạt, bug đã đóng thì mời", "gợi ý ca test thêm" in cases("Đạt", "Bỏ qua"))
            check("mời test thêm: không mời lần hai", cases("Đạt", "Đạt") == "")
            (t / "extra-tests-offered.json").unlink()
            (t / "extra-tests-dat-hang.md").write_text("# x\n", encoding="utf-8")
            check("mời test thêm: đã có file gợi ý thì không mời", cases("Đạt") == "")
        finally:
            config.ROOT = old


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    template = (SKILL / "assets" / "extra-tests-template.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        srs = root / "srs" / "du-an-mau" / "dat-hang.md"
        srs.parent.mkdir(parents=True)
        srs.write_text('| <a id="order-s01-ac01"></a>`ORDER-S01-AC01` |\n| <a id="order-s02-ac01"></a>`ORDER-S02-AC01` |\n', encoding="utf-8")
        page = root / "testing" / "du-an-mau" / "extra-tests-dat-hang.md"
        page.parent.mkdir(parents=True)

        def errors(text):
            page.write_text(text, encoding="utf-8")
            return tool.validate(page)[0]

        def caught(name, old, new, expect):
            assert template.count(old) >= 1, old
            found = errors(template.replace(old, new, 1))
            check(name, any(expect in e for e in found), str(found))

        check("khuôn mẫu, link có thật: 0 lỗi", errors(template) == [], str(errors(template)))
        caught("nguồn không có trong danh mục", "WSTG-ATHZ-04", "WSTG-ABCD-99", "chưa ghi nguồn nào")
        caught("nguồn của loại khác", "WSTG-ATHZ-04", "ISTQB CTFL 4.4.1 (logic)", "loại khác")
        caught("mã requirement không có thật", "#order-s02-ac01", "#order-s09-ac09", "link requirement hỏng")
        caught("không gắn requirement", "[SRS, S02-AC01](../../srs/du-an-mau/dat-hang.md#order-s02-ac01)", "SRS", "chưa có link tới dòng requirement")
        caught("chỗ chưa rõ mà không có câu hỏi", "2. **EX-03:**", "2. Câu này", "chưa có câu hỏi")
        caught("hỏi về ca không có trong bảng", "**EX-02:**", "**EX-02, EX-09:**", "bảng không có ca này")
        caught("tự đặt số giây", "Thời gian chờ và số người: CẦN XÁC NHẬN.", "Chờ không quá 3 giây.", "không nói số lấy từ đâu")
        caught("security thiếu xin phép", "Team cho phép; chỉ dùng", "Chỉ dùng", "Team cho phép")
        caught("tạo tải thiếu nhắc công cụ", "; cần công cụ tạo tải và người có kinh nghiệm", "", "cần công cụ")
        caught("nhập sai thiếu cảnh báo khóa", "1. Đăng nhập tài khoản test A,", "1. Nhập sai mật khẩu, rồi", "khóa tài khoản")
        wrong = template.replace("1. Đăng nhập tài khoản test A,", "1. Nhập sai mật khẩu một lần, rồi", 1)
        found = errors(wrong.replace("Team cho phép; chỉ dùng", "Team cho phép; có thể khóa tài khoản, hỏi trước số lần được thử; chỉ dùng", 1))
        check("ca nhập sai có đủ lời nhắc thì không báo lỗi", found == [], str(found))
        many = wrong.replace("Nhập sai mật khẩu một lần", "Nhập sai mật khẩu, làm mỗi kiểu 3 lần").replace("Team cho phép; chỉ dùng", "Team cho phép; có thể khóa tài khoản, hỏi trước số lần được thử; chỉ dùng", 1)
        check("nhập sai nhiều lần khi team chưa cho số thì báo lỗi", any("chỉ thử một lần" in x for x in errors(many)))
        found = errors(many.replace("hỏi trước số lần được thử;", "hỏi trước số lần được thử (team đã cho 5 lần);", 1))
        check("nhập sai nhiều lần khi team đã cho số thì qua", found == [], str(found))
        config_file = page.parent / "auto-config.json"
        before_config = config_file.read_bytes() if config_file.exists() else None
        free = many.replace("Team cho phép; có thể khóa tài khoản, hỏi trước số lần được thử;", "Team cho phép; hệ thống không khóa tài khoản;", 1)
        config_file.write_text('{"login": {"lockout": false}}', encoding="utf-8")
        found = errors(free)
        check("dự án đã chốt lockout = false: nhập sai nhiều lần, ghi không khóa đều được", found == [], str(found))
        check("lockout = false không áp cho OTP", any("hỏi trước số lần" in x for x in errors(free.replace("Nhập sai mật khẩu", "Nhập sai OTP"))))
        config_file.write_text('{"login": {"lockout": null}}', encoding="utf-8")
        check("lockout chưa chốt: ghi không khóa thì báo lỗi", any("lockout" in x for x in errors(free)))
        config_file.unlink() if before_config is None else config_file.write_bytes(before_config)
        caught("thêm cột kết quả chạy", "| Trước khi thử |\n", "| Trước khi thử | Trạng thái |\n", "9 cột")
        caught("nói như đã chạy", "chưa ca nào được chạy", "đã chạy", "chỉ gợi ý")
        row = next(x for x in template.splitlines() if x.startswith("| EX-01"))
        def rows(numbers, risk):
            cells = row.split(" | ")
            return "\n".join(" | ".join([cells[0].replace("EX-01", f"EX-{n:02d}"), cells[1], f"{cells[2]} ({n})", risk(n), *cells[4:]]) for n in numbers)
        many = [1, *range(4, 24)]
        found = errors(template.replace(row, rows(many, lambda n: f"Rủi ro riêng số {n}")))
        check("21 ca một loại, mỗi ca một rủi ro riêng: không giới hạn số ca", found == [], str(found))
        found = errors(template.replace(row, rows([1, 4], lambda n: "Cùng một rủi ro")))
        check("hai ca cùng một rủi ro", any("Rủi ro giống hệt EX-01" in e for e in found), str(found))
        found = errors(template.replace(row, rows([1], lambda n: "")))
        check("ca không nói rủi ro", any("cột Rủi ro đang trống" in e for e in found), str(found))
        low_first = rows([1], lambda n: "a").replace("| Cao |", "| Thấp |") + "\n" + rows([4], lambda n: "b")
        found = errors(template.replace(row, low_first))
        check("ca ưu tiên thấp xếp trên ca ưu tiên cao", any("phải xếp trên" in e for e in found), str(found))
        with_source = template.replace("Thời gian chờ và số người: CẦN XÁC NHẬN.", "Chờ không quá 3 giây (team đưa).").replace("2. **EX-03:**", "2. Câu này")
        check("số có nguồn thì không báo lỗi", errors(with_source) == [], str(errors(with_source)))
    check_overview(template)
    check_offer()
    print("RESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAILED"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
