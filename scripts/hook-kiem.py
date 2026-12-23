#!/usr/bin/env python3
"""Hook tự chạy bộ kiểm, không phụ thuộc AI có nhớ chạy hay không. Dùng chung cho Claude Code và Antigravity.

Khai ở `.claude/settings.json` (Claude Code) và `.agents/hooks.json` (Antigravity). Phần mềm gọi script này, đưa JSON vào stdin:
  - Trước khi AI sửa tệp / chạy lệnh (PreToolUse): CHẶN mọi thao tác sửa bộ kiểm (danh sách BO_KIEM trong
    scripts/kiem-bang-chung-srs.py, check-srs.py, hook này và tệp khai hook).
  - Sau khi AI sửa một tệp (PostToolUse): chạy bộ kiểm của đúng tệp đó; có lỗi thì đưa lỗi lại cho AI (Claude Code).
  - Khi AI định dừng (Stop): kiểm mọi tệp đã đổi trong lần làm này (theo git, hoặc sửa trong 12 giờ qua);
    còn lỗi thì không cho dừng, đưa lỗi lại cho AI làm tiếp (một lần; lần sau vẫn còn lỗi thì cho dừng và in lỗi).
  - Mỗi lần chạy ghi dấu vào .hook-da-chay.json (máy ghi, AI không sửa). Từ dấu này biết hook nào KHÔNG chạy trên máy
    (Antigravity trên Windows có báo lỗi Stop/PostToolUse không chạy): trang tổng quan và check-srs báo cho người dùng kèm
    cách khắc phục (trang_thai_hook). PostToolUse không chạy thì PreToolUse của thao tác kế tiếp kiểm tệp vừa sửa thay.
CHẶN KHI CHÍNH HOOK LỖI (người dùng chốt 2026-12-17: quy tắc phải được thực thi, không "báo lỗi mà vẫn chạy"): đọc dữ liệu
không được, bộ kiểm hỏng, thiếu thư viện… thì chặn thao tác (mã thoát 2 + lý do bằng lời thường), không để AI làm tiếp.
Stop còn lỗi thì chặn mãi tới khi sửa hết (không cho qua lần hai).

Chạy tay để xem kết quả kiểm như hook (kèm tình trạng hook): python -X utf8 scripts/hook-kiem.py --kiem-tat-ca
Kiểm mọi tệp (trước khi push, GitHub): python -X utf8 scripts/hook-kiem.py --kiem-toan-bo
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEP_KHAI = [".claude/settings.json", ".agents/hooks.json", "scripts/hook-kiem.py", "scripts/hook-kiem.sh"]


def nap(ten, duong):
    spec = importlib.util.spec_from_file_location(ten, duong)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def kbc():
    return nap("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")


def bo_kiem():
    return sorted(set(kbc().danh_sach_bo_kiem(ROOT)) | set(TEP_KHAI))


def tuong_doi(p):
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except Exception:
        return str(p).replace("\\", "/")


# ---- bộ kiểm cho từng loại tệp: trả danh sách lỗi ----
def kiem_srs(rel):
    cs = next(ROOT.glob(".*/skills/srs-from-website/scripts/check-srs.py"), None)
    if not cs:
        return [f"LỖI không thấy check-srs.py (skill srs-from-website) để kiểm {rel}"]
    r = subprocess.run([sys.executable, "-X", "utf8", str(cs), str(ROOT / rel)], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(ROOT))
    loi = [x.strip() for x in r.stdout.splitlines() if x.strip().startswith("LỖI")]
    if r.returncode not in (0, 1) or (r.returncode == 1 and not loi):   # check-srs tự hỏng: không coi là "không lỗi"
        cuoi = (r.stderr.strip().splitlines() or ["(không có thông báo)"])[-1]
        loi.append(f"LỖI check-srs không chạy được cho {rel} (mã {r.returncode}): {cuoi}")
    return loi


def kiem_kham_pha(rel):
    """evidence/<dự-án>/features/<tính-năng>/...: nhật ký, báo cáo khám phá, su-that.json → kiểm cả SRS của tính năng."""
    m = re.match(r"evidence/([^/]+)/features/([^/]+)/", rel)
    if not m:
        return []
    dung = []
    try:   # nguồn báo cáo / sơ đồ vừa đổi: máy tự dựng lại trang báo cáo, không để trang cũ lệch nguồn
        dung = [x for x in kbc().dung_lai_bao_cao(ROOT / "evidence" / m.group(1) / "features" / m.group(2)) if x.startswith("LỖI")]
    except Exception as e:  # noqa: BLE001
        dung = [f"LỖI không dựng lại được báo cáo khám phá: {type(e).__name__}: {e}"]
    srs = f"srs/{m.group(1)}/{m.group(2)}.md"
    if (ROOT / srs).exists():
        return dung + kiem_srs(srs)
    k = kbc()
    thu_muc = ROOT / "evidence" / m.group(1) / "features" / m.group(2)
    loi = k.kiem_ngoai_srs(thu_muc)
    for src in sorted((thu_muc / "_src").glob("*.src.html")):
        loi += k.kiem_bao_cao(src, thu_muc / "screenshots", bat_buoc=any((thu_muc / "screenshots").glob("*.chup.json")))
    return dung + ["LỖI " + x for x in loi]


def kiem_khac(rel):
    """Bộ kiểm sự thật của các skill khác (bug, test case, báo cáo, sơ đồ): scripts/kiem-su-that.py nếu có."""
    f = ROOT / "scripts" / "kiem-su-that.py"
    if not f.exists():
        return []
    return ["LỖI " + x for x in nap("kst", f).kiem_tep(ROOT, rel)]


def kiem_script_test(rel):
    """testing/<dự-án>/<tính-năng>/auto/tc-*.py và tệp dùng chung cùng thư mục: quy tắc viết script (doi-chieu-script.py)."""
    dc = nap("doi_chieu", ROOT / "scripts" / "doi-chieu-script.py")
    thu_muc = (ROOT / rel).parent
    tep = [ROOT / rel] if Path(rel).name.startswith("tc-") else sorted(thu_muc.glob("tc-*.py"))
    return ["LỖI " + f"{t.name}: {x}" for t in tep for x in dc.check_file(t)]


BANG = [
    (re.compile(r"^testing/[^/]+/[^/]+/auto/[^/]+\.py$"), kiem_script_test),
    (re.compile(r"^srs/[^/]+/[^/_][^/]*\.md$"), kiem_srs),
    (re.compile(r"^evidence/[^/]+/features/[^/]+/(bao-cao\.md|su-that\.json|_src/.+\.src\.html|_src/so-do/.+\.json)$"), kiem_kham_pha),
    (re.compile(r"^(testing|evidence)/.+\.(md|json)$"), kiem_khac),
]


def kiem_tep(rel):
    loi = []
    for mau, ham in BANG:
        if mau.match(rel):
            try:
                loi += ham(rel)
            except Exception as e:  # noqa: BLE001
                loi.append(f"LỖI bộ kiểm không chạy được cho {rel}: {type(e).__name__}: {e}")
    return loi


def tep_da_doi():
    """Tệp sửa trong 12 giờ qua (và, nếu là bản git, khác với bản đã commit): việc cũ đã xong không làm phiền lần này."""
    moc = time.time() - 12 * 3600
    gan = {p.relative_to(ROOT).as_posix() for g in ("srs", "evidence", "testing") if (ROOT / g).exists()
           for p in (ROOT / g).rglob("*") if p.is_file() and p.stat().st_mtime > moc}
    r = subprocess.run(["git", "-c", "core.quotePath=false", "-C", str(ROOT), "status", "--porcelain", "-uall", "-z"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode == 0:   # -z: tên tệp tiếng Việt/khoảng trắng không bị đóng ngoặc, không lọt khỏi bộ kiểm
        doi = {x[3:] for x in r.stdout.split("\0") if len(x) > 3}
        gan &= doi
    return sorted(gan)


def tat_ca_tep():
    """Mọi tệp srs/, evidence/, testing/ (kiểm toàn bộ: trước khi push, trên GitHub)."""
    return sorted(p.relative_to(ROOT).as_posix() for g in ("srs", "evidence", "testing") if (ROOT / g).exists()
                  for p in (ROOT / g).rglob("*") if p.is_file())


def kiem_da_doi(tep=None):
    loi = []
    da = set()
    for rel in (tep_da_doi() if tep is None else tep):
        for x in kiem_tep(rel):
            if x not in da:
                da.add(x)
                loi.append(f"{rel}: {x}")
    return loi


# ---- đọc dữ liệu hook của từng phần mềm ----
# Mỗi lần hook chặn, AI đọc lời chặn đúng lúc có lỗi: dặn luôn cách báo người dùng trong khung chat (Sunny chốt 2026-12-17:
# khách phải hiểu lỗi ngay trong chat và có câu để dán nhờ AI sửa, không cần trang hướng dẫn riêng). Bài tự kiểm:
# scripts/selftest/test_hook_user_message.py.
BAO_NGUOI_DUNG = ("\n\nKhi trả lời người dùng về lỗi này: họ CHƯA TỪNG BIẾT CODE. Viết bằng lời thường, không chép nguyên các dòng trên, không tên "
                  "tệp, tên hàm, số dòng, từ lập trình: (1) họ thấy chuyện gì, (2) vì sao, có thể so sánh với việc đời thường, (3) bạn đã "
                  "sửa thế nào, kiểm lại đúng hay sai, (4) họ cần làm gì hay không cần làm gì. Việc người dùng "
                  "phải tự làm (cho phép, đưa tài khoản, cài thêm, cập nhật bộ kit, chạy lệnh ở terminal) thì kèm đúng một câu để dán: "
                  "Bạn dán câu này cho mình: \"<câu nhờ AI làm việc đó>\". Việc bạn tự làm được thì làm luôn, không đẩy cho người dùng.")


def cho_nguoi_dung(ly_do):
    """Lời chặn gửi AI + phần dặn cách báo người dùng trong chat."""
    return ly_do + BAO_NGUOI_DUNG


def doc_vao(d):
    """→ (phần mềm, sự kiện, tên công cụ, đường dẫn tệp, dòng lệnh, đang tiếp tục sau Stop?)"""
    if "toolCall" in d or "hookEventName" in d:   # Antigravity
        tc = d.get("toolCall") or {}
        a = tc.get("args") or {}
        return ("ag", d.get("hookEventName", ""), tc.get("name", ""), a.get("Path") or a.get("TargetFile") or "",
                a.get("CommandLine", ""), bool(d.get("continuationActive")))
    ti = d.get("tool_input") or {}
    return ("cc", d.get("hook_event_name", ""), d.get("tool_name", ""), ti.get("file_path") or ti.get("notebook_path") or "",
            ti.get("command", ""), bool(d.get("stop_hook_active")))


# Gặp lỗi của chính bộ kit: AI tự sửa trên máy người dùng theo quy trình có kiểm, không bảo họ gửi lỗi cho người làm bộ kit
# (Sunny chốt 2026-12-23). Bài tự kiểm: scripts/selftest/test_repair_kit.py.
SUA_BO_KIT = ("Bộ kit sai thật (không phải nội dung mình viết sai) thì tự sửa trên máy này theo memories/conventions/kit-repair.md: "
              "scripts/repair-kit.py start → sửa bản chép → check → người dùng tự đồng ý. Không bảo người dùng gửi lỗi cho người làm bộ kit.")
APPLY = re.compile(r"repair-kit(\.py)?\b.*\bapply\b|approve-repair\.", re.S)

GHI = re.compile(r"(>|\bsed\s+-i|\bperl\s+-i|\btee\b|\bcp\b|\bmv\b|\brm\b|\bdel\b|\bcopy\b|\bmove\b|\bSet-Content\b|\bOut-File\b|"
                 r"\bAdd-Content\b|\bRemove-Item\b|\bgit\s+(checkout|restore|rm|mv|apply|commit|stash)|write_text|open\([^)]*['\"][wa])", re.I)


# tệp DO MÁY GHI (chụp, chạy lại, kết quả chạy test): chỉ script được ghi, AI không sửa tay
MAY_GHI = re.compile(r"(/\.kit-repairs\.json|/\.kit-repair/[^/]+/result\.json|/\.kit-repair/applied/.+|/loi-nguoi-test\.json|/evidence/.+(?<!\.src)\.html|\.hook-da-chay\.json|\.chup\.json|/chay-lai\.json|/run-results/[^/]+\.json|/chay-test/result-[^/]+\.json)$")
MAY_GHI_LENH = re.compile(r"\.kit-repairs\.json|\.kit-repair/(applied|[^/\s]+/result)|loi-nguoi-test\.json|\.hook-da-chay|\.chup\.json|chay-lai\.json|run-results|result-\d{8}-\d{6}\.json")


def chan_sua(tep, lenh):
    bk = bo_kiem()
    if tep and tuong_doi(tep) in bk:
        return f"Không được sửa thẳng bộ kiểm ({tuong_doi(tep)}). {SUA_BO_KIT}"
    if tep and MAY_GHI.search("/" + tuong_doi(tep)):
        return (f"{tuong_doi(tep)} do máy ghi (chụp, chạy lại, chạy test): không sửa tay. Kết quả sai thì chạy lại bằng script; "
                f"cần ghi chú thì ghi ở chỗ khác (bug, kết luận), không đổi điều máy ghi.")
    if lenh and APPLY.search(lenh):
        return ("Bước apply là lời đồng ý của người dùng, AI không chạy thay. Giải thích bản sửa cho người chưa biết code, rồi mở thư mục "
                "bản sửa và mời họ bấm đúp tệp approve-repair (mẫu lời: memories/conventions/kit-repair.md bước 6).")
    if lenh and MAY_GHI_LENH.search(lenh.replace("\\", "/")) and GHI.search(lenh.replace("\\", "/")):
        return "Lệnh này có thể sửa tệp do máy ghi (.chup.json, chay-lai.json, run-results, result-*.json): không sửa tay."
    if lenh:
        chuan = lenh.replace("\\", "/")
        dinh = [x for x in bk if x in chuan or Path(x).name in chuan]
        # chỉ gộp hay bỏ đầu ra (2>&1, 2>/dev/null, 2>$null, >nul) không ghi vào tệp nào: không tính là sửa (2026-12-17:
        # "python scripts/su-that-srs.py --help 2>&1 | head" từng bị chặn nhầm; bài tự kiểm test_hook_read_checker.py)
        bo_chuyen = re.sub(r"\d?>&\d|\d?>\s*(?:/dev/null|\$null|nul)\b", " ", chuan, flags=re.I)
        if dinh and GHI.search(bo_chuyen):
            return f"Lệnh này có thể sửa bộ kiểm ({', '.join(dinh)}). Không được sửa thẳng bộ kiểm. {SUA_BO_KIT}"
    return ""


# ---- dấu hook đã chạy: biết hook nào không chạy trên máy này để báo người dùng ----
DAU = ROOT / ".hook-da-chay.json"


def doc_dau():
    try:
        return json.loads(DAU.read_text(encoding="utf-8"))
    except Exception:
        return {}


def ghi_dau(d):
    try:
        DAU.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def phan_mem_khai():
    """Phần mềm mà thư mục này khai hook: 'ag' (.agents/hooks.json) hoặc 'cc' (.claude/settings.json có hooks)."""
    if (ROOT / ".agents" / "hooks.json").exists():
        return "ag", ROOT / ".agents" / "hooks.json"
    f = ROOT / ".claude" / "settings.json"
    try:
        if "hook-kiem" in f.read_text(encoding="utf-8"):
            return "cc", f
    except Exception:
        pass
    return None, None


def tep_lam_viec_da_doi(moc):
    """Tệp srs/evidence/testing do người dùng/AI tạo hoặc sửa (theo git; không phải git thì sửa sau mốc)."""
    r = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "-uall", "--", "srs", "evidence", "testing"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode == 0:
        return [x[3:] for x in r.stdout.splitlines() if len(x) > 3]
    return [p for g in ("srs", "evidence", "testing") if (ROOT / g).exists()
            for p in (ROOT / g).rglob("*") if p.is_file() and p.stat().st_mtime > moc + 60]


def trang_thai_hook():
    """Danh sách câu báo người dùng khi hook không chạy (rỗng = ổn hoặc chưa đủ dữ kiện để nói)."""
    pm, f_khai = phan_mem_khai()
    if not pm:
        return []
    ten = "Antigravity" if pm == "ag" else "Claude Code"
    d = doc_dau().get(pm, {})
    sua_bang = ("cập nhật Antigravity lên bản mới nhất (trang chính thức antigravity.google), đóng hẳn rồi mở lại thư mục "
                "toolkit" if pm == "ag" else "mở lại thư mục toolkit trong Claude Code và đồng ý khi được hỏi có tin thư mục này không")
    tam = ("Trong lúc chưa sửa được, cuối mỗi việc nhờ AI: \"Chạy python -X utf8 scripts/hook-kiem.py --kiem-tat-ca, "
           "sửa hết lỗi rồi mới báo xong, chép dòng kết quả cuối cho mình xem.\"")
    if not d:
        if tep_lam_viec_da_doi(f_khai.stat().st_mtime):
            return [f"HOOK CHƯA CHẠY LẦN NÀO trên máy này: AI đã làm việc trong thư mục nhưng {ten} chưa gọi bộ kiểm tự động, "
                    f"nên AI có thể ghi sai mà không bị chặn. Cách sửa: {sua_bang}. {tam}"]
        return []
    bao = []
    if d.get("so_lan_sua", 0) >= 1 and not d.get("PostToolUse"):
        bao.append(f"Hook PostToolUse của {ten} không chạy trên máy này: AI không được báo lỗi ngay sau khi sửa tệp (bộ kiểm "
                   f"báo thay ở thao tác kế tiếp). Cách sửa: {sua_bang}.")
    if d.get("PreToolUse") and not d.get("Stop") and time.time() - d.get("lan_dau", time.time()) > 1800:
        bao.append(f"Hook Stop của {ten} không chạy trên máy này: AI có thể báo xong khi bộ kiểm còn lỗi. Cách sửa: {sua_bang}. {tam}")
    return bao


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--kiem-toan-bo" in sys.argv:   # mọi tệp, không theo git hay thời gian sửa (trước khi push, trên GitHub)
        loi = kiem_da_doi(tat_ca_tep())
        print("\n".join(loi))
        print(f"Kết quả kiểm toàn bộ tệp: {len(loi)} lỗi")
        sys.exit(1 if loi else 0)
    if "--kiem-tat-ca" in sys.argv:
        for x in trang_thai_hook():
            print("NHẮC " + x)
        loi = kiem_da_doi()
        print("\n".join(loi))
        print(f"Kết quả kiểm tất cả tệp đã đổi: {len(loi)} lỗi")
        sys.exit(1 if loi else 0)
    d = json.loads(sys.stdin.read() or "{}")   # đọc không được: lỗi, chặn (xem cuối tệp)
    pm, su_kien, cong_cu, tep, lenh, tiep = doc_vao(d)
    tat_ca_dau = doc_dau()
    dau = tat_ca_dau.setdefault(pm, {})
    bay_gio = time.time()
    dau.setdefault("lan_dau", bay_gio)
    if su_kien:
        dau[su_kien] = bay_gio
    if su_kien == "PreToolUse":
        ly_do = ""
        cho = dau.pop("cho_kiem", None)
        if cho and dau.get("PostToolUse", 0) < cho["luc"]:   # PostToolUse không chạy sau lần sửa trước: kiểm thay ở đây
            loi = kiem_tep(cho["tep"])
            ma_loi = hashlib.sha1("\n".join(loi).encode("utf-8")).hexdigest()
            if loi and dau.get("da_bao") != ma_loi:
                dau["da_bao"] = ma_loi
                ly_do = (f"Bộ kiểm báo lỗi ở tệp vừa sửa ({cho['tep']}); sửa hết rồi mới làm tiếp hay báo xong "
                         f"(lấy đúng điều máy ghi, không sửa bộ kiểm):\n" + "\n".join(loi[:40]))
        if tep:
            dau["so_lan_sua"] = dau.get("so_lan_sua", 0) + 1
            dau["cho_kiem"] = {"tep": tuong_doi(tep), "luc": bay_gio}
        ghi_dau(tat_ca_dau)
        ly_do = chan_sua(tep, lenh) or ly_do
        if ly_do:
            ly_do = cho_nguoi_dung(ly_do)
            print(json.dumps({"decision": "deny", "reason": ly_do} if pm == "ag" else
                             {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": ly_do}}, ensure_ascii=False))
        return
    if su_kien == "PostToolUse":
        dau.pop("cho_kiem", None)
    ghi_dau(tat_ca_dau)
    if su_kien == "PostToolUse" and tep:
        loi = kiem_tep(tuong_doi(tep))
        if loi and pm == "cc":
            print(json.dumps({"decision": "block", "reason": cho_nguoi_dung("Bộ kiểm báo lỗi ở tệp vừa sửa, sửa hết rồi mới báo xong:\n"
                              + "\n".join(loi[:40]))}, ensure_ascii=False))
        return
    if su_kien == "Stop":
        loi = kiem_da_doi()
        if not loi:
            return
        thong_bao = ("Chưa được báo xong: bộ kiểm còn lỗi ở các tệp đã đổi. Sửa theo từng dòng (không sửa bộ kiểm, không viết "
                     "lại chữ cho khớp mà lấy đúng điều máy ghi):\n" + "\n".join(loi[:40]))
        if tiep:   # đã chặn rồi mà vẫn còn lỗi: vẫn chặn (không cho qua lần hai), nhắc cách báo người dùng
            thong_bao += ("\nNếu không tự sửa được (thiếu thư viện…): viết cho người dùng bằng lời thường lỗi gì, cần họ làm gì; "
                          "KHÔNG sửa thẳng bộ kiểm, KHÔNG viết lại chữ cho qua. " + SUA_BO_KIT)
        print(json.dumps({"decision": "continue" if pm == "ag" else "block", "reason": cho_nguoi_dung(thong_bao)}, ensure_ascii=False))


def chan_vi_hook_loi(e):
    """Chính hook lỗi: CHẶN (mã 2), nói bằng lời thường cho AI chuyển lại người dùng."""
    ly_do = (f"Bộ kiểm tự động không chạy được ({type(e).__name__}: {e}), nên thao tác bị chặn để không có gì sai lọt qua. "
             "Báo người dùng bằng lời thường: máy đang thiếu thứ bộ kiểm cần nên mọi thao tác bị dừng, và kèm câu để dán: "
             "Bạn dán câu này cho mình: \"Chạy python -X utf8 scripts/kiem-tra-may-moi.py (Mac: python3), cài giúp mình những gì máy "
             "còn thiếu, rồi báo mình kết quả từng mục\". Không sửa bộ kiểm để cho qua.")
    print(ly_do, file=sys.stderr)
    print(json.dumps({"decision": "deny", "reason": ly_do}, ensure_ascii=False))   # Antigravity đọc JSON; Claude Code đọc mã 2
    sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:  # noqa: BLE001
        chan_vi_hook_loi(e)
    sys.exit(0)
