"""Ecommerce Lite · Login · TC-005: Clicking Sign out returns to the sign-in form and says the user has signed out.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md.
Signs in through the form (not the saved session): after signing out the email field keeps the email just typed (SRS re-captured
2026-12-17, screenshot 41). Signing out may end the server session, so the runner still deletes the saved session after the case.
No passwords here.
"""
from login_common import EMAIL, STORE, check_on_form, open_form

CASE_INFO = {
    "code": "TC-005",
    "title": "Clicking Sign out returns to the sign-in form and says the user has signed out",
    "accounts": [],
    "invalidates_sessions": ["SHOPPER"],
}


def run(ctx):
    open_form(ctx)                                          # Steps 1 and 2: sign in through the form like a user
    ctx.sign_in("SHOPPER")
    ctx.wait_text(STORE)
    ctx.wait_settled()
    msgs = ctx.watch_texts(["You have been signed out."])
    result = ctx.expect_api("POST", "/api/auth/logout", lambda: ctx.click("Sign out"))   # Step 3
    ctx.check_seen("You have been signed out.", msgs, "Step 3", title="Step 3: the message You have been signed out. shows")
    check_on_form(ctx, "Step 4")                            # Step 4: look at the screen and the Network tab
    ctx.screenshot("after-sign-out")
    ctx.check_texts(["Email address", "Password"], "Step 4: the Email address and Password labels show")
    ctx.check_equal("Step 4: the email field still holds the email just used to sign in", ctx.field_value("Login email"), EMAIL)
    ctx.check_equal("Step 4: the password field is empty (number of characters)", ctx.field_length("Login password"), 0)
    ctx.check_status("Step 4: Network shows POST /api/auth/logout returning 200", result, 200)
    ctx.check_status("Step 4: after signing out /api/me returns 401", ctx.api_get("/api/me"), 401, main=False)
