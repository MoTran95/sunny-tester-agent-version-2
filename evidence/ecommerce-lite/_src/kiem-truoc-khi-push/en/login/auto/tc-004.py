"""Ecommerce Lite · Login · TC-004: The user stays signed in and returns to the store after reloading the page.

Written 2026-12-15. Source: testing/ecommerce-lite/login/test-case.md. Uses the saved SHOPPER session.
"""
CASE_INFO = {"code": "TC-004", "title": "The user stays signed in and returns to the store after reloading the page", "accounts": ["SHOPPER"]}


def run(ctx):
    ctx.goto("/")                                           # Step 1: already signed in with the saved session
    ctx.wait_text("WELCOME, SUNNY")
    ctx.page.reload(wait_until="domcontentloaded")          # Step 2: reload the page
    ctx.wait_text("WELCOME, SUNNY")                         # Step 3: wait for the store again
    body = ctx.page_text()
    ctx.screenshot("store-after-reload")
    form_visible = ctx.page.get_by_label("Login email").first.is_visible()
    me = ctx.page.evaluate("fetch('/api/me').then(r => r.status)")
    ctx.check_main("Step 3: the sign-in form does not appear and the store opens again after reloading",
                   (not form_visible) and "WELCOME, SUNNY" in body.upper(), mark_text="WELCOME",
                   error_note="Error at step 3 (reload): the sign-in form came back; the user should still be signed in.")
    ctx.check_minor("Step 3: /api/me returns 200", me == 200, note=f"Status code: {me}")
