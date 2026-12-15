"""Ecommerce Lite · Login · TC-003: `Email or password is incorrect.` appears when the email is correct but the password is wrong.

Written 2026-12-15. Source: testing/ecommerce-lite/login/test-case.md. One deliberate wrong password (made-up string).
The page checks the session (GET /api/me) and redraws the form; typing before that clears the password field, so wait first.
"""
CASE_INFO = {"code": "TC-003", "title": "Email or password is incorrect. appears when the email is correct but the password is wrong",
             "accounts": [], "ready_account": "SHOPPER", "wrong_attempts": 1}

BLUR_SAMPLE_LOGIN = """() => {
  for (const b of document.querySelectorAll('button')) {
    if (!/^Use customer$/i.test(b.textContent.trim())) continue;
    let e = b.parentElement;
    while (e && !(e.innerText.includes('Customer training login') && !e.innerText.includes('Email address'))) e = e.parentElement;
    if (e) e.style.filter = 'blur(8px)';
  }
}"""


def run(ctx):
    ctx.goto("/")                                           # Step 1
    ctx.wait_text("Sign in to your workspace")
    ctx.page.wait_for_load_state("networkidle")
    ctx.page.wait_for_timeout(1500)
    # Steps 2 to 4: correct email, wrong password, press Enter; the library submits exactly once
    status = ctx.submit_login("shopper@sunny.test", "Wrong@Pass1", expect_success=False, via="enter_in_password")
    ctx.poll_until(lambda: "Email or password is incorrect." in ctx.page_text(), seconds=10)
    body = ctx.page_text()
    lengths = []
    for _ in range(4):                                      # length of the password field over time (content is not printed)
        lengths.append(len(ctx.page.locator("input[type=password]").first.input_value()))
        ctx.page.wait_for_timeout(1000)
    ctx.page.evaluate(BLUR_SAMPLE_LOGIN)
    ctx.screenshot("wrong-password")                        # Step 5
    ctx.check_main("Step 5: POST /api/auth/login returns 401", status == 401, note=f"Status code: {status}")
    ctx.check_main("Step 5: Email or password is incorrect. is shown", "Email or password is incorrect." in body,
                   mark_text="Email or password is incorrect.",
                   error_note="Error at step 5 (press Enter): the message Email or password is incorrect. does not appear.")
    ctx.check_main("Step 5: the sign-in form stays", "Sign in to your workspace" in body)
    ctx.check_minor("Step 5: the password field keeps what was typed", lengths[-1] > 0,
                    note=f"Password field length after 0, 1, 2, 3 seconds: {lengths}")
