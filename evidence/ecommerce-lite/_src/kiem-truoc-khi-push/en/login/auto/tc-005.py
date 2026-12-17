"""Ecommerce Lite · Login · TC-005: Clicking Sign out returns to the sign-in form and says the user has signed out.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md.
Uses the saved SHOPPER session; signing out ends the server session, so the runner deletes the saved session after the case.
No passwords here.
"""
from login_common import STORE, check_on_form

CASE_INFO = {
    "code": "TC-005",
    "title": "Clicking Sign out returns to the sign-in form and says the user has signed out",
    "accounts": ["SHOPPER"],
    "invalidates_sessions": ["SHOPPER"],
}


def run(ctx):
    ctx.goto("/")                                           # Steps 1 and 2: already signed in with the saved session
    ctx.wait_text(STORE)
    msgs = ctx.watch_texts(["You have been signed out."])
    result = ctx.expect_api("POST", "/api/auth/logout", lambda: ctx.click("Sign out"))   # Step 3
    ctx.check_seen("You have been signed out.", msgs, "Step 3", title="Step 3: the message You have been signed out. shows")
    check_on_form(ctx, "Step 4")                            # Step 4: look at the screen and the Network tab
    ctx.screenshot("after-sign-out")
    ctx.check_equal("Step 4: the email field is empty", ctx.field_value("Login email"), "")
    ctx.check_equal("Step 4: the password field is empty (number of characters)", ctx.field_length("Login password"), 0)
    ctx.check_status("Step 4: Network shows POST /api/auth/logout returning 200", result, 200)
    ctx.check_status("Step 4: after signing out /api/me returns 401", ctx.api_get("/api/me"), 401, main=False)
