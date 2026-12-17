"""Ecommerce Lite · Login · TC-002: Signing in with the correct email and password opens the store.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md.
Clicks Use customer so the page fills in the fields, then clicks Sign in once, as the test case says. No passwords here.
"""
from login_common import LOGIN_API, check_in_store, open_form

CASE_INFO = {
    "code": "TC-002",
    "title": "Signing in with the correct email and password opens the store",
    "accounts": [],
    "invalidates_sessions": [],
}


def run(ctx):
    open_form(ctx)                                          # Step 1
    calls = ctx.watch_api("POST", LOGIN_API)
    ctx.click("Use customer")                               # Step 2: the page fills in the email and password
    button = ctx.watch_button("Sign in")
    ctx.click("Sign in")                                    # Step 3: click Sign in once
    ctx.check_seen("Signing in…", [s["text"] for s in button], "Step 3", title="Step 3: the button changes to Signing in…")
    check_in_store(ctx, "Step 4")                           # Step 4: wait a few seconds, look at the screen
    ctx.screenshot("store-after-sign-in")
    ctx.check_texts(["Shop", "My orders", "Profile", "Bag"], "Step 4: Shop, My orders, Profile and Bag show")
    ctx.check_equal("Step 4: Network shows exactly one POST /api/auth/login returning 200", calls.statuses, [200])
