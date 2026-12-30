# Task 02: AI automation landing page and lead generation strategy

A responsive landing page for AI automation services in the UK, with lead storage and a CRM webhook, plus the business development work.

![Landing page](screenshots/01-hero.png)

## Where everything is

| Requirement | Location |
|---|---|
| Landing page source | `landing/` |
| Lead integration: database, webhook, mock CRM, Google Sheets script | `landing/leads.py`, `integrations/` |
| Lead spreadsheet, five UK businesses | `business-development/lead-generation.xlsx` |
| Sales email | `business-development/sales-email.md` |
| Telesales script | `business-development/telesales-script.md` |
| Price objection response | `business-development/price-objection-response.md` |
| SEO and AEO strategy | `business-development/seo-aeo-strategy.md` |
| AI tools, prompts and approach | `AI_USAGE.md` |
| Tests and known limitations | `TESTING.md` |
| Screenshots | `screenshots/` |

## Run it

You need Python 3.10 or newer (tested on 3.13).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py init
```

Then open two terminals, with the virtual environment active in both:

```bash
python integrations/mock_crm.py  # mock CRM at http://127.0.0.1:8002
python manage.py run             # landing page at http://127.0.0.1:8001
```

Send the form on the landing page, then reload the mock CRM to see the lead.

| Command | What it does |
|---|---|
| `python manage.py leads` | Lists stored leads and whether each reached the CRM |
| `python manage.py sync` | Sends leads that are still waiting |
| `python manage.py export` | Writes `leads.csv` |
| `python -m pytest` | Runs the tests |

## How a lead travels

1. The server validates the form. Browser checks are only a convenience.
2. The lead is saved in SQLite **before** anything else, so an outage can't lose it.
3. It is sent as JSON to `LEAD_WEBHOOK_URL`, signed with HMAC-SHA256 so the receiver can check where it came from.
4. If that fails, the visitor still sees success and the lead stays marked `waiting`. `manage.py sync` sends it later.
5. The receiver ignores a lead ID it already holds, so retries never create duplicates.

To try the outage, stop the mock CRM, send a lead, run `leads`, start the CRM again and run `sync`.

**Using a real service:** set `LEAD_WEBHOOK_URL` in `.env` to a Zapier or n8n webhook that replies with `{"ok": true}`. For Google Sheets, follow the steps in `integrations/google_sheets.gs`.

## Design choices

- **The hero makes the case with arithmetic, not invented statistics.** A week has 168 hours. The grid shows how many your team covers, and visitors can enter their own opening hours.
- **One source for the FAQ.** `landing/content.py` feeds the visible answers, the structured data and the chatbot demo.
- **Mocks are labelled.** The page says that the chatbot demo is a keyword match with no AI model behind it.
- **No third-party requests.** Fonts are hosted locally (Fira Sans, SIL Open Font Licence), and there are no trackers, so no cookie banner is needed.
