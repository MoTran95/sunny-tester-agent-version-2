#!/usr/bin/env python3
"""Self-test: the wrong-login counter counts only what can lock an account (Sunny 2026-12-17, every project).

Rule: only an email / username that exists (a test account in .env) + a wrong password counts towards the lockout cap.
A non-existent email, a badly formed email or an empty field does not count, however many times. Exception: the server
answers 429 (blocked by machine / network address) → stop every further login attempt.

No browser, no network: the login form sending is replaced by a stub that answers a chosen status code.
Run: python -X utf8 scripts/selftest/test_lockout_counter.py → prints RESULT: ALL OK when it passes.
"""
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from test_automation import config, context, failure_counter, session  # noqa: E402

FAILS = []
PROJECT = "selftest-lockout-counter"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def make_ctx(cap=3, block_minutes=5, lockout=True):
    login = {"lockout": lockout, "max_consecutive_failures": cap, "block_minutes": block_minutes,
             "session_check_api": "/api/me", "session_minutes": 30}
    data = {"env_prefix": "STL", "default_url": "http://127.0.0.1/", "login": login}
    env = {"STL_KH01_USER": "shopper@demo.test", "STL_KH01_PASSWORD": "fake-pass-1"}
    cfg = config.Config(PROJECT, data, env)
    cfg.max_consecutive_failures, cfg.block_minutes, cfg.lockout = cap, block_minutes, lockout   # whatever Config parsed
    failure_counter.reset(cfg)
    ctx = object.__new__(context.Context)
    ctx.cfg = cfg
    ctx._result = SimpleNamespace(notes=[])
    ctx._failures_used = 0
    ctx._failure_budget = 50
    ctx.page_for = lambda key="": None
    return ctx


ANSWER = [401]


def fake_send(page, cfg, username, password, via="button", wait_ms=0):
    return session.LoginSend(outcome="answered", statuses=list(ANSWER), sent_count=1, notes=[])


def wrong(ctx, username):
    """One deliberate wrong login. Returns None when sent, or the refusal text."""
    try:
        ctx.submit_login(username, "wrong-pass", expect_success=False)
        return None
    except context.PreconditionNotMet as ex:
        return str(ex)


def count(ctx):
    return failure_counter.read(ctx.cfg).get("consecutive_failures", 0)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    real_send = session.send_login_form
    session.send_login_form = fake_send
    try:
        print("1. Email không tồn tại, email sai dạng, ô trống: không đếm (trần 3)")
        ctx = make_ctx(cap=3)
        refused = [wrong(ctx, u) for u in ["khongco@demo.test"] * 5 + ["abc", "abc@", ""]]
        check("8 lần sai bằng email không tồn tại / sai dạng / trống đều được gửi", all(r is None for r in refused), str(refused))
        check("bộ đếm vẫn là 0", count(ctx) == 0, f"bộ đếm = {count(ctx)}")

        print("2. Email có thật + mật khẩu sai: đếm, tới trần thì dừng")
        r1, r2, r3 = wrong(ctx, "shopper@demo.test"), wrong(ctx, " SHOPPER@demo.test "), wrong(ctx, "shopper@demo.test")
        check("3 lần đầu được gửi (viết hoa, thừa dấu cách vẫn là tài khoản có thật)", (r1, r2, r3) == (None, None, None), str((r1, r2, r3)))
        check("bộ đếm = 3", count(ctx) == 3, f"bộ đếm = {count(ctx)}")
        r4 = wrong(ctx, "shopper@demo.test")
        check("lần thứ 4 bị từ chối (vượt trần 3)", r4 is not None and "trần" in r4, str(r4))
        check("email không tồn tại vẫn thử được khi tài khoản thật đã chạm trần", wrong(ctx, "khongco@demo.test") is None)

        print("3. Chưa khai hệ thống có khóa không")
        ctx = make_ctx(cap=None, lockout=None)
        check("email không tồn tại: vẫn được thử (không thể khóa tài khoản nào)", wrong(ctx, "khongco@demo.test") is None)
        r = wrong(ctx, "shopper@demo.test")
        check("email có thật: từ chối và hỏi người test trước", r is not None and "chưa biết hệ thống có khóa" in r, str(r))

        print("4. Máy chủ trả 429 (chặn theo máy): dừng mọi lần gửi sai")
        ctx = make_ctx(cap=3)
        ANSWER[:] = [429]
        wrong(ctx, "khongco@demo.test")
        ANSWER[:] = [401]
        r = wrong(ctx, "khongco@demo.test")
        check("sau 429, cả email không tồn tại cũng bị dừng", r is not None, str(r))
    except Exception as ex:  # noqa: BLE001  a crash is a failure
        check("bài kiểm chạy hết", False, f"{type(ex).__name__}: {ex}")
    finally:
        session.send_login_form = real_send
        shutil.rmtree(config.ROOT / ".phien-dang-nhap" / PROJECT, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
