"""Shared helpers for the automated Login cases (Ecommerce Lite). No passwords here.

Rewritten 2026-12-17 to use only library functions, so every action waits for the page to finish like a real user does,
with no waits measured in seconds.
- The page checks the session (GET /api/me) and redraws the form; the library waits for that before typing.
- The "Customer training login" box shows the sample password: every screenshot hides it (`screenshot_hide` in
  auto-config.json), and the password field is always hidden, even after clicking Show.
"""
EMAIL = "shopper@sunny.test"
FORM_TITLE = "Sign in to your workspace"
STORE = "WELCOME, SUNNY"
WRONG_LOGIN = "Email or password is incorrect."
LOGIN_API = "/api/auth/login"


def open_form(ctx):
    """Open the home page while signed out and wait for the sign-in form, with the page done loading."""
    ctx.goto("/")
    ctx.wait_text(FORM_TITLE)
    ctx.wait_settled()


def check_on_form(ctx, step, account=None):
    """On the sign-in form (checks only what IS shown): the form title and the Sign in button."""
    ctx.check_text(FORM_TITLE, step, title=f"{step}: the sign-in form shows", seconds=10, account=account)
    ctx.check_visible("button", "Sign in", f"{step}: the Sign in button shows (still on the form, not in the store)", account=account)


def check_in_store(ctx, step, account=None):
    """In the store (checks only what IS shown): the store greeting and the Sign out button."""
    ctx.check_text(STORE, step, match="loose", seconds=15, title=f"{step}: the store opens and shows {STORE}", account=account)
    ctx.check_visible("button", "Sign out", f"{step}: the Sign out button shows (signed in, off the form)", account=account)
