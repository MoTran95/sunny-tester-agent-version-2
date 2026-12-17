# Test cases (with checklist) — Login (Ecommerce Lite)

| | |
|---|---|
| Created on | 2026-12-15 |
| System | Ecommerce Lite, staging https://staging-ecommerce-lite.vercel.app/. Scope: sign in, keep the session, sign out |
| Source | Observed SRS draft for Login (written from the running system, not yet confirmed by the BA) |
| Status | Not run on the system yet |

**Accounts and passwords.** Use the `SHOPPER` account (Customer role). The correct password is not written in this document: click `Use customer` on the page to fill it in. The wrong password is a made-up string.

<!-- BANG-TC:BAT-DAU (bảng test case; tiêu đề cột là cố định để script đọc) -->
| ID | Scenario | Priority | Technique | Preconditions | Steps | Test data | Expected result | Source | Actual result | Status | Author | Automation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <a id="tc-001"></a>TC-001 | The sign-in form appears when the home page is opened while signed out | High | Use case | - Signed out: use a new private window | 1. Open https://staging-ecommerce-lite.vercel.app/ in a private window.<br>2. Look at the screen. | Address: `/` (home page) | Step 2: shows `WELCOME BACK`, `Sign in to your workspace`, the `Sign in` and `Create account` tabs, the `Email address` field, the `Password` field with the `Show` button, the `Forgot password?` link, `Remember me on this device`, the `Sign in` button; the `Customer training login` box with the `Use customer` button; it stays on the sign-in form and does not go straight to the store. | In the documents: opening the home page while signed out shows the sign-in screen (SRS draft, S01-AC01). |   | Not run | Mo Tran | None |
| <a id="tc-002"></a>TC-002 | Signing in with the correct email and password opens the store | High | Use case | - Signed out (private window)<br>- Use the `SHOPPER` account; `Remember me` is not ticked | 1. Open https://staging-ecommerce-lite.vercel.app/ and open F12, Network tab.<br>2. Click `Use customer` (the page fills in the email and password).<br>3. Click `Sign in`.<br>4. Wait a few seconds, look at the screen and the Network tab. | Email: `shopper@sunny.test` (filled in by `Use customer`)<br>Password: filled in by `Use customer`, not written here | Step 3: the button changes to `Signing in…`.<br>Step 4: the store opens with `Shop`, `My orders`, `Profile`, `Bag` and the greeting `WELCOME, SUNNY`; Network shows `POST /api/auth/login` returning 200. | In the documents: signing in with the sample account opens the Sunny Store (SRS draft, S01-AC04). |   | Not run | Mo Tran | None |
| <a id="tc-003"></a>TC-003 | `Email or password is incorrect.` appears when the email is correct but the password is wrong | High | EP | - Signed out<br>- The email `shopper@sunny.test` has an account; the password typed is a wrong string | 1. Open https://staging-ecommerce-lite.vercel.app/ and open F12, Network tab.<br>2. In the email field type `shopper@sunny.test`.<br>3. In the password field type `Wrong@Pass1`.<br>4. Press Enter.<br>5. Look at the screen and the Network tab. | Email: `shopper@sunny.test`<br>Password: `Wrong@Pass1` (made-up, wrong) | Step 5: Network shows `POST /api/auth/login` returning 401; `Email or password is incorrect.` shows; the form stays; the password field keeps what was typed. | In the documents: a wrong password shows the same message as an unknown email and does not say which field is wrong (SRS draft, S01-AC06). |   | Not run | Mo Tran | None |
| <a id="tc-004"></a>TC-004 | The user stays signed in and returns to the store after reloading the page | High | State transition | - Signed in as `SHOPPER` and on the store page | 1. Open https://staging-ecommerce-lite.vercel.app/, click `Use customer`, click `Sign in`, wait for the store.<br>2. Reload the page (F5).<br>3. Look at the screen. | Account: `SHOPPER` | Step 3: the sign-in form does not appear; `Loading your store…` shows, then the store opens again. | In the documents: reloading the page while signed in keeps the user signed in (SRS draft, S03-AC01). |   | Not run | Mo Tran | None |
| <a id="tc-005"></a>TC-005 | Clicking Sign out returns to the sign-in form and says the user has signed out | High | Use case | - Signed in as `SHOPPER` and on the store page | 1. Open https://staging-ecommerce-lite.vercel.app/ and open F12, Network tab.<br>2. Click `Use customer`, click `Sign in`, wait for the store.<br>3. Click `Sign out` on the store bar.<br>4. Look at the screen and the Network tab. | Account: `SHOPPER` | Step 3: the message `You have been signed out.` appears.<br>Step 4: the sign-in form is back (`Sign in to your workspace`); the `Email address` field still holds the email just used to sign in; the `Password` field is empty; Network shows `POST /api/auth/logout` returning 200. | In the documents: clicking Sign out shows a signed-out message and returns to the sign-in form (SRS draft, S03-AC02). |   | Not run | Mo Tran | None |
<!-- BANG-TC:KET-THUC -->

## Questions for BA
None.

## Self-check
- 5 test cases: High 5, Medium 0, Low 0. Run `kiem-tra-tc.py` for the full check.
