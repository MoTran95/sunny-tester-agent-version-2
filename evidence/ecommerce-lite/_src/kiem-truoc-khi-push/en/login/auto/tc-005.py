"""Ecommerce Lite · Login · TC-005: Clicking Sign out returns to the sign-in form and says the user has signed out.

Written 2026-12-15. Source: testing/ecommerce-lite/login/test-case.md. Ends the saved SHOPPER session.
"""
CASE_INFO = {"code": "TC-005", "title": "Clicking Sign out returns to the sign-in form and says the user has signed out",
             "accounts": ["SHOPPER"], "invalidates_sessions": ["SHOPPER"]}

BLUR_SAMPLE_LOGIN = """() => {
  for (const b of document.querySelectorAll('button')) {
    if (!/^Use customer$/i.test(b.textContent.trim())) continue;
    let e = b.parentElement;
    while (e && !(e.innerText.includes('Customer training login') && !e.innerText.includes('Email address'))) e = e.parentElement;
    if (e) e.style.filter = 'blur(8px)';
  }
}"""


def run(ctx):
    page = ctx.page
    ctx.goto("/")                                           # Step 1: already signed in with the saved session
    ctx.wait_text("WELCOME, SUNNY")
    buttons = [b for b in page.get_by_role("button", name="Sign out").all() if b.is_visible()]
    ctx.precondition("a visible Sign out button", len(buttons) > 0)
    # Step 3: click Sign out and keep the status code of the logout request
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.rstrip("/").endswith("/api/auth/logout"), timeout=10_000) as info:
        buttons[0].click()
    logout_status = info.value.status
    try:
        ctx.wait_text("You have been signed out.", timeout_ms=10_000)
        toast_shown = True
    except Exception:  # noqa: BLE001
        toast_shown = False
    ctx.wait_text("Sign in to your workspace")
    page.evaluate(BLUR_SAMPLE_LOGIN)
    body = ctx.page_text()
    ctx.screenshot("after-sign-out")                        # Step 4
    email = page.get_by_label("Login email").first.input_value()
    password = page.locator("input[type=password]").first.input_value()
    me = page.evaluate("fetch('/api/me').then(r => r.status)")
    ctx.check_main("Step 4: back to the sign-in form with empty email and password fields",
                   "Sign in to your workspace" in body and email == "" and password == "", mark_text="Sign in to your workspace",
                   error_note="Error at step 4: the sign-in form is not back or a field still has content.")
    ctx.check_main("Step 4: POST /api/auth/logout returns 200", logout_status == 200, note=f"Status code: {logout_status}")
    ctx.check_minor("Step 4: after signing out /api/me returns 401", me == 401, note=f"Status code: {me}")
    ctx.check_minor("Step 3: the message You have been signed out. appears", toast_shown, mark_text="You have been signed out.")
