# Smoke test — Ecommerce Lite

| | |
|---|---|
| Created on | 2026-12-15 |
| Author | Mo Tran |
| System | Ecommerce Lite, staging https://staging-ecommerce-lite.vercel.app/ |
| Target time (guide, not strict) | **about 10 minutes** |
| Case source | Only existing test cases: [Login](login/test-case.md) (5 cases) |
| Release note | **None yet** |

| # | Smoke case | Source case ID | Part | Why chosen | Estimated time | Automate? |
|---|---|---|---|---|---|---|
| 1 | The sign-in form appears when the home page is opened while signed out | [Login · TC-001](login/test-case.md#tc-001) | Fixed | If broken there is no way into the system and every other test is blocked | 1 min | Yes |
| 2 | `Email or password is incorrect.` appears when the email is correct but the password is wrong | [Login · TC-003](login/test-case.md#tc-003) | Fixed | If broken a wrong password may get in, or the user gets no message | 1 min | Yes |
| 3 | Signing in with the correct email and password opens the store | [Login · TC-002](login/test-case.md#tc-002) | Fixed | If broken nobody can reach the store | 1 min | Yes |
| 4 | The user stays signed in and returns to the store after reloading the page | [Login · TC-004](login/test-case.md#tc-004) | Fixed | If broken the session is lost on every reload | 1 min | Yes |
| 5 | Clicking Sign out returns to the sign-in form and says the user has signed out | [Login · TC-005](login/test-case.md#tc-005) | Fixed | If broken the session cannot be ended or the account switched | 1 min | Yes |
