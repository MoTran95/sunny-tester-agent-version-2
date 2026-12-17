"""Ecommerce Lite · Login · TC-001: The sign-in form appears when the home page is opened while signed out.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md. No passwords here.
"""
from login_common import FORM_TITLE, open_form

CASE_INFO = {
    "code": "TC-001",
    "title": "The sign-in form appears when the home page is opened while signed out",
    "accounts": [],
}


def run(ctx):
    open_form(ctx)                                          # Step 1: open the page while signed out
    ctx.screenshot("sign-in-form")                          # Step 2: look at the screen
    ctx.check_visible("field", "Login email", "Step 2: the email field shows")
    ctx.check_visible("field", "Login password", "Step 2: the password field shows")
    ctx.check_visible("button", "Sign in", "Step 2: the Sign in button shows")
    ctx.check_text(FORM_TITLE, "Step 2", title="Step 2: still on the sign-in form (does not go straight to the store)")
    for kind, name in (("button", "Create account"), ("button", "Remember me on this device"), ("button", "Show password"),
                       ("button", "Forgot password?")):
        ctx.check_visible(kind, name, f"Step 2: {name} shows")
    # SRS re-captured 2026-12-17: every text on the first screen is written down
    ctx.check_text("WELCOME BACK", "Step 2", match="loose", title="Step 2: WELCOME BACK shows")
    ctx.check_text("Customer training login", "Step 2", title="Step 2: the Customer training login box shows")
    ctx.check_visible("button", "Use customer", "Step 2: the Use customer button shows")
    ctx.check_texts(["Email address", "Password"], "Step 2: the Email address and Password labels show")
