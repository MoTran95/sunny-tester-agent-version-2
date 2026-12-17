"""Ecommerce Lite · Login · TC-004: The user stays signed in and returns to the store after reloading the page.

Written 2026-12-15; rewritten 2026-12-17 with library functions only (waits for the page like a real user, no waits in
seconds, every check records what was expected and what was seen). Source: testing/ecommerce-lite/login/test-case.md.
Uses the saved SHOPPER session (auto_login.py). No passwords here.
"""
from login_common import FORM_TITLE, STORE, check_in_store

CASE_INFO = {
    "code": "TC-004",
    "title": "The user stays signed in and returns to the store after reloading the page",
    "accounts": ["SHOPPER"],
}


def run(ctx):
    ctx.goto("/")                                           # Step 1: already signed in with the saved session
    ctx.wait_text(STORE)
    seen = ctx.watch_texts(["Loading your store…", FORM_TITLE])
    ctx.reload()                                            # Step 2: reload the page (F5)
    check_in_store(ctx, "Step 3")                           # Step 3: look at the screen
    ctx.screenshot("store-after-reload")
    order = " → ".join(seen) or "(neither of the two watched texts showed)"
    ctx.check_main("Step 3: the sign-in form does not appear at any moment during the reload", FORM_TITLE not in seen,
                   expected="the sign-in form never shows; Loading your store… shows, then the store opens",
                   seen=f"texts that showed after the reload, in order: {order}, then the store opened")
    ctx.check_seen("Loading your store…", seen, "Step 3", main=False, title="Step 3: Loading your store… shows before the store opens")
    ctx.check_status("Step 3: /api/me returns 200 (still signed in)", ctx.api_get("/api/me"), 200, main=False)
