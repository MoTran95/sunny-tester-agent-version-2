"""Ecommerce Lite · Login · TC-003: `Email or password is incorrect.` appears when the email is correct but the password is wrong.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md.
Types a wrong password EXACTLY once, using the made-up string from the test case; the library counts it in the wrong-attempt counter.
No real passwords here.
"""
from login_common import EMAIL, LOGIN_API, WRONG_LOGIN, check_on_form, open_form

FAKE_PASSWORD = "Wrong@Pass1"   # made-up string written in the test case, not a real password

CASE_INFO = {
    "code": "TC-003",
    "title": "Email or password is incorrect. appears when the email is correct but the password is wrong",
    "accounts": [],
    "ready_account": "SHOPPER",
    "wrong_attempts": 1,
}


def run(ctx):
    open_form(ctx)                                          # Step 1
    calls = ctx.watch_api("POST", LOGIN_API)
    # Steps 2 to 4: correct email, wrong password (made-up string), press Enter; the library sends it exactly once
    ctx.submit_login(EMAIL, FAKE_PASSWORD, expect_success=False, via="enter_in_password")
    ctx.check_text(WRONG_LOGIN, "Step 5")                   # Step 5: look at the screen and the Network tab
    ctx.screenshot("wrong-password")
    ctx.check_equal("Step 5: Network shows POST /api/auth/login returning 401", calls.statuses, [401])
    check_on_form(ctx, "Step 5")
    ctx.check_equal("Step 5: the password field keeps what was typed (number of characters)",
                    ctx.field_length("Login password"), len(FAKE_PASSWORD))
