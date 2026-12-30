# Testing and known limitations

## Automated tests

`python -m pytest` runs 22 tests, and all pass. They use temporary databases and a mock CRM on a local port, so they need no internet access.

## Documented test cases

| # | Test | Steps | Expected | Result |
|---|---|---|---|---|
| 1 | Lead reaches the CRM | Start the mock CRM and send a valid form | Lead is stored, marked `sent` and visible in the CRM | Pass |
| 2 | CRM outage | Stop the CRM, send a form, start the CRM, run `sync` | Visitor sees success. Lead goes from `waiting` to `sent`, with one copy in the CRM | Pass |
| 3 | Forged webhook | Send a lead with the wrong secret | CRM answers 401 and stores nothing. Lead stays `waiting` | Pass |
| 4 | Invalid form | Enter `leah` as the email and choose no service | Both fields are explained, other answers are kept and nothing is stored | Pass |
| 5 | Spam | Fill in the hidden field, or send six forms in ten minutes | Hidden field: nothing stored. Sixth form: refused | Pass |
| 6 | Structured data | Compare the FAQ markup with the visible FAQ | Text matches exactly | Pass |
| 7 | Responsive layout | Load at 375, 820 and 1280 pixels wide | No sideways scrolling | Pass |

Tests 1 to 6 are automated. Tests 1, 2, 4 and 7 were also run in a real Chromium browser, where the screenshots were taken.

## Known limitations

| Limitation | Why | Proposed solution |
|---|---|---|
| The CRM is a mock | No paid services were required | Point `LEAD_WEBHOOK_URL` at a CRM, Zapier or n8n |
| The Google Sheets script is untested against a live account | It needs a Google deployment | Follow the steps in the file, then send a test lead |
| The chatbot matches keywords only | Keeps the demo free and predictable | Connect an AI model that is limited to approved content |
| Waiting leads are sent only when someone runs `sync` | Keeps the project small | Schedule `sync` every few minutes |
| The rate limit is held in memory | Fine for one server process | Store it in Redis or the database |
| There is no page for viewing leads | Leads belong in the CRM | Use `manage.py leads`, or connect the Task 01 dashboard |
| Tested in Chromium only, with no screen reader test | Time | Test in Safari, Firefox, NVDA and VoiceOver |
| Privacy notice is sample text | It needs a lawyer and real company details | Legal review before launch |
| No search volumes in the SEO plan | They need a Google Ads account | Check in Keyword Planner |

## Security

CSRF token, server-side validation, parameterised SQL, automatic HTML escaping, a content security policy, signed webhooks and secrets kept in `.env`, which Git ignores. Exported cells that start with `=`, `+`, `-` or `@` are neutralised so they can't run as spreadsheet formulas.
