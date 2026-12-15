"""Ecommerce Lite · Login · TC-002: Signing in with the correct email and password opens the store.

Written 2026-12-15. Source: testing/ecommerce-lite/login/test-case.md. The password is read from .env by the library.
"""
CASE_INFO = {"code": "TC-002", "title": "Signing in with the correct email and password opens the store", "accounts": [], "invalidates_sessions": []}


def run(ctx):
    ctx.goto("/")                                           # Step 1
    ctx.wait_text("Sign in to your workspace")
    ctx.sign_in("SHOPPER")                                  # Steps 2 to 3: fill in email and correct password, click Sign in once
    ctx.wait_text("WELCOME, SUNNY")                         # Step 4: wait for the store
    body = ctx.page_text()
    ctx.screenshot("store-after-sign-in")
    ctx.check_main("Step 4: sign-in succeeds (POST /api/auth/login returns 200) and the store opens",
                   "WELCOME, SUNNY" in body.upper(), mark_text="WELCOME",
                   error_note="Error at step 4 (wait a few seconds): the store does not open after clicking Sign in.")
    ctx.check_minor("Step 4: Shop, My orders, Profile and Bag are shown",
                    all(t in body for t in ("Shop", "My orders", "Profile", "Bag")), mark_text=["My orders", "Profile"])
