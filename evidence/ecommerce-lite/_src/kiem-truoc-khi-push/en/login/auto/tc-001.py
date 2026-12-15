"""Ecommerce Lite · Login · TC-001: The sign-in form appears when the home page is opened while signed out.

Written 2026-12-15. Source: testing/ecommerce-lite/login/test-case.md. No passwords here.
The "Customer training login" box shows the sample password, so it is blurred before each screenshot.
"""
CASE_INFO = {"code": "TC-001", "title": "The sign-in form appears when the home page is opened while signed out", "accounts": []}

BLUR_SAMPLE_LOGIN = """() => {
  for (const b of document.querySelectorAll('button')) {
    if (!/^Use customer$/i.test(b.textContent.trim())) continue;
    let e = b.parentElement;
    while (e && !(e.innerText.includes('Customer training login') && !e.innerText.includes('Email address'))) e = e.parentElement;
    if (e) e.style.filter = 'blur(8px)';
  }
}"""


def run(ctx):
    ctx.goto("/")                                           # Step 1: open the page while signed out
    ctx.wait_text("Sign in to your workspace")
    ctx.page.evaluate(BLUR_SAMPLE_LOGIN)
    body = ctx.page_text()
    ctx.screenshot("sign-in-form")                          # Step 2: look at the screen
    ctx.check_main("Step 2: the sign-in form shows the email field, the password field and the Sign in button",
                   all(t in body for t in ("Email address", "Password", "Sign in")), mark_text="Sign in to your workspace")
    ctx.check_main("Step 2: it does not go straight to the store", "WELCOME, SUNNY" not in body.upper())
    ctx.check_minor("Step 2: there are the Sign in and Create account tabs, Remember me, the Show button and the Forgot password? link",
                    all(t in body for t in ("Create account", "Remember me on this device", "Show", "Forgot password?")),
                    mark_text=["Create account", "Forgot password?"])
