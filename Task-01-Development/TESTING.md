# Testing and known limitations

## Automated tests

`python -m pytest` runs 44 tests, and all pass. The live AI providers are tested against a small local server that imitates their responses, so no key is needed.

## Documented test cases

| # | Test | Steps | Expected | Result |
|---|---|---|---|---|
| 1 | Valid enquiry | Fill in every field and send | Reference shown. Stored as Pending | Pass |
| 2 | Invalid enquiry | Enter `leah@`, no service and no message | Three fields explained, other answers kept, nothing stored | Pass |
| 3 | Edit and approve | Generate a reply to a price question, approve it, fill in `[price range]`, approve again | First approval refused. Second succeeds and is logged | Pass |
| 4 | Edits are kept | Edit a draft, then generate without ticking "Replace" | Edited text is unchanged | Pass |
| 5 | AI service down | Point the app at an unreachable address and generate | Clear message, nothing stored, template offered | Pass |
| 6 | Search injection | Search for `' OR 1=1 --` and for `%` | No results, no error | Pass |
| 7 | Script in a message | Send `<script>alert(1)</script>` and open it as admin | Shown as text, never run | Pass |
| 8 | Password guessing | Enter five wrong passwords, then the right one | Sixth attempt blocked | Pass |
| 9 | Access without login | Open any admin page or send any admin action | Redirected to login, nothing changes | Pass |
| 10 | Phone layout | Open the form and admin pages at 375 pixels wide | No sideways scrolling | Pass |

Tests 1 to 9 are automated. Tests 1, 2, 3 and 10 were also run in a real Chromium browser, where the screenshots were taken.

## Known limitations

| Limitation | Why | Proposed solution |
|---|---|---|
| Live AI providers haven't been called with a real key | No paid API was required | Add a key to `.env` and compare drafts for the 12 sample enquiries |
| Replies aren't emailed by the app | Avoids sending unreviewed or accidental mail. "Copy reply" and "Open in email app" cover the last step | Add SMTP sending behind the approval step |
| One admin account | Enough for the brief | Add a users table with roles and record who approved each reply |
| Prompt injection is reduced, not eliminated | No prompt can guarantee it | Keep human approval. The AI has no access to tools or other data |
| SQLite and Flask's development server | Simple to run locally | PostgreSQL and Gunicorn behind HTTPS, with `SESSION_COOKIE_SECURE=1` |
| Behind a proxy, all visitors share one rate limit | The app sees only the proxy's address | Configure Werkzeug's `ProxyFix` for the known proxy |
| Tested in Chromium only, with no screen reader test | Time | Test in Safari, Firefox, NVDA and VoiceOver |
| No automatic deletion of old enquiries | Needs a business decision | Agree a retention period and add a scheduled clean-up |
