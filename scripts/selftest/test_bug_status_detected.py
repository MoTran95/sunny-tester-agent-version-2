#!/usr/bin/env python3
"""Self-test: bug statuses Từ chối / Trùng / Hoãn (ISTQB CTFL 4.0.1 section 5.5: rejected, duplicate, deferred), the optional
`## Phát hiện` section, the related-cases list for a re-test, and which statuses still count as an open bug.

    python -X utf8 scripts/selftest/test_bug_status_detected.py
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from test_automation import bug_page, ngon_ngu  # noqa: E402

FAILED = []
SKILLS = ROOT / ".claude" if (ROOT / ".claude" / "skills").exists() else ROOT / ".agents"
CHECKER = SKILLS / "skills" / "tao-bug-report" / "scripts" / "kiem-tra-bug.py"
SET_STATUS = SKILLS / "skills" / "lap-ke-hoach-retest" / "scripts" / "dat-trang-thai-bug.py"
RELATED = SKILLS / "skills" / "lap-ke-hoach-retest" / "scripts" / "ca-can-chay-lai.py"
SUMMARY = SKILLS / "skills" / "lap-ke-hoach-retest" / "scripts" / "tong-hop-retest.py"


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


def run(script, *args, cwd=None):
    r = subprocess.run([sys.executable, "-X", "utf8", str(script), *map(str, args)], capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    return r.returncode, r.stdout + r.stderr


BUG = """# [Đặt lịch] Nút Xác nhận vẫn bật khi chưa chọn giờ

## Test case liên quan
TC-002 (Nút Xác nhận bị tắt khi chưa chọn giờ).
{detected}
## Môi trường
- Hệ thống: bản thử, địa chỉ `https://example.test/`
- Trình duyệt: Chrome 126 trên Windows 11
- Số build: 2.4.1

## Điều kiện trước
- Đã đăng nhập

## Các bước tái hiện
1. Vào màn hình "Đặt lịch".
2. Không chọn giờ, bấm "Xác nhận".

## Kết quả mong đợi
Nút "Xác nhận" bị tắt cho đến khi chọn giờ hẹn.

## Kết quả thực tế
Ở bước 2, nút "Xác nhận" sáng và bấm được, hệ thống hiện "Đặt lịch thành công" với cột Giờ để trống.

## Phạm vi ảnh hưởng
Không có: chỉ một chỗ.

## Ảnh hưởng nghiệp vụ
Lịch hẹn không có giờ.

## Mức độ nghiêm trọng
**Lớn.** Lưu được lịch không có giờ.

## Mức độ ưu tiên đề xuất
**Cao** (Đề xuất; team hoặc PO sẽ chốt.)

## Tần suất
Luôn xảy ra (2/2 lần thử).

## Đính kèm cần có
- [ ] Ảnh màn hình bước 2 — `Cần bổ sung`

## Câu hỏi còn mở
- (Không có)

## Thông tin đã gắn nhãn Giả định (cần kiểm lại)
(Không có)
{status}"""

DETECTED = "\n## Phát hiện\n- Ngày: 2026-12-18 14:05 (+07:00)\n- Người báo: Lan (tester)\n- Lúc đang: chạy lượt smoke số 5 trên build 2.4.1\n"


def main():
    tmp = Path(tempfile.mkdtemp(prefix="selftest-bug-status-"))
    try:
        print("1. Bug checker: new statuses and the optional Phát hiện section")
        bug = tmp / "BUG-001.md"
        cases = [
            ("old bug without Phát hiện and without a status still passes", "", "", True),
            ("bug with a full Phát hiện section passes", DETECTED, "", True),
            ("Phát hiện with only one line is rejected", "\n## Phát hiện\n- Ngày: 2026-12-18\n", "", False),
            ("Trùng with the original bug code passes", "", "\n## Trạng thái\n**Trùng.** Ngày 2026-12-18, build 2.4.1. Trùng với BUG-002.\n", True),
            ("Trùng without the original bug code is rejected", "", "\n## Trạng thái\n**Trùng.** Ngày 2026-12-18, build 2.4.1.\n", False),
            ("Từ chối with a reason passes", "", "\n## Trạng thái\n**Từ chối.** Ngày 2026-12-18. BA xác nhận nút được bật, test case viết sai.\n", True),
            ("Từ chối without a reason is rejected", "", "\n## Trạng thái\n**Từ chối.** Ngày 2026-12-18.\n", False),
            ("Hoãn with a reason passes", "", "\n## Trạng thái\n**Hoãn.** Ngày 2026-12-18. PO chốt để sửa ở bản 3.0.\n", True),
            ("an unknown status is rejected", "", "\n## Trạng thái\n**Xong.** Ngày 2026-12-18.\n", False),
        ]
        for name, detected, status, ok in cases:
            bug.write_text(BUG.format(detected=detected, status=status), encoding="utf-8")
            code, out = run(CHECKER, bug)
            check(name, (code == 0) == ok, out)

        print("2. Setting a status")
        bug.write_text(BUG.format(detected=DETECTED, status=""), encoding="utf-8")
        code, out = run(SET_STATUS, bug, "--trang-thai", "Trùng", "--ghi")
        check("Trùng without --trung is refused", code == 1 and "--trung" in out, out)
        code, out = run(SET_STATUS, bug, "--trang-thai", "Từ chối", "--ghi-chu", "sai", "--ghi")
        check("Từ chối without a real reason is refused", code == 1, out)
        code, out = run(SET_STATUS, bug, "--trang-thai", "Trùng", "--trung", "BUG-002", "--build", "2.4.1", "--ghi")
        text = bug.read_text(encoding="utf-8")
        check("Trùng is written with the original bug code", code == 0 and "**Trùng.**" in text and "Trùng với BUG-002" in text, out)
        code, out = run(CHECKER, bug)
        check("the written Trùng status passes the bug checker", code == 0, out)
        code, out = run(SET_STATUS, bug, "--trang-thai", "Hoãn", "--ghi-chu", "PO chốt để sửa ở bản 3.0", "--ghi")
        check("Hoãn replaces the status in place", code == 0 and bug.read_text(encoding="utf-8").count("## Trạng thái") == 1
              and "**Hoãn.**" in bug.read_text(encoding="utf-8"), out)

        print("3. Meaning of the statuses everywhere")
        check("bug page knows every status with a colour", all(s in bug_page.BUG_STATUSES for s in ("Mở", "Chờ re-test", "Mở lại", "Đóng", "Hoãn", "Từ chối", "Trùng")))
        check("closed statuses are Đóng, Từ chối, Trùng (Hoãn still counts as open)", set(bug_page.CLOSED_STATUSES) == {"Đóng", "Từ chối", "Trùng"})
        check("English labels for the new statuses", (ngon_ngu.label("Từ chối", True), ngon_ngu.label("Trùng", True), ngon_ngu.label("Hoãn", True))
              == ("Rejected", "Duplicate", "Deferred"))
        spec = importlib.util.spec_from_file_location("tong_hop", SUMMARY)
        tong_hop = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tong_hop)
        check("re-test overview: rejected and duplicate bugs need no re-test", "không cần re-test" in tong_hop.next_step(None, None, "Chưa re-test", "Từ chối")
              and "không cần re-test" in tong_hop.next_step(None, None, "Chưa re-test", "Trùng"))
        check("re-test overview: deferred bug waits for a later build", "bản sau" in tong_hop.next_step(None, None, "Chưa re-test", "Hoãn"))

        print("4. Cases to run again when re-testing a bug")
        root = tmp / "kit"
        scripts = root / ".claude" / "skills" / "lap-ke-hoach-retest" / "scripts"
        scripts.mkdir(parents=True)
        shutil.copy2(RELATED, scripts / "ca-can-chay-lai.py")
        feat = root / "testing" / "demo" / "dat-lich"
        (feat / "bug").mkdir(parents=True)
        (feat / "auto").mkdir()
        other = root / "testing" / "demo" / "lich-cua-toi" / "auto"
        other.mkdir(parents=True)
        (feat / "bug" / "BUG-001.md").write_text(BUG.format(detected="", status=""), encoding="utf-8")
        (feat / "auto" / "tc-002.py").write_text("", encoding="utf-8")
        (feat / "auto" / "retest-bug-001.py").write_text("", encoding="utf-8")
        head = "| Mã | Tình huống | Kết quả thực tế | Trạng thái |\n|---|---|---|---|\n"
        (feat / "test-case.md").write_text(head + '| <a id="tc-002"></a>TC-002 | Nút tắt | Nút bật ([BUG-001](bug/BUG-001.md)) | Không đạt |\n'
                                           '| <a id="tc-003"></a>TC-003 | Khác | | Đạt |\n', encoding="utf-8")
        (other.parent / "test-case.md").write_text(head + '| <a id="tc-007"></a>TC-007 | Xem lịch | Chưa test được vì [BUG-001](../dat-lich/bug/BUG-001.md) | Bị chặn |\n',
                                                   encoding="utf-8")
        (other / "tc-007.py").write_text("", encoding="utf-8")
        code, out = run(scripts / "ca-can-chay-lai.py", feat / "bug" / "BUG-001.md")
        check("lists the original failing case and the case blocked by the bug, not unrelated cases",
              code == 0 and "dat-lich/TC-002" in out and "lich-cua-toi/TC-007: đang Bị chặn vì bug" in out and "TC-003" not in out, out)
        check("prints one run_tests command with the re-test script and both cases",
              "--case-id dat-lich/retest-bug-001 --case-id dat-lich/tc-002 --case-id lich-cua-toi/tc-007" in out and "--fail-if-any" in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
