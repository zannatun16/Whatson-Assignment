# Task 01: AI-powered business enquiry management system

Customers send enquiries through a form. Staff log in to search, filter and update them, generate a reply with AI, then edit and approve it. Built with Python (Flask), SQLite and hand-written CSS.

![Reviewing an AI draft](screenshots/09-approved-reply.png)

## Run it

You need Python 3.10 or newer (tested on 3.13).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py init            # creates .env and asks you to choose an admin password
python manage.py seed            # adds 12 synthetic enquiries
python manage.py run
```

- Enquiry form: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/login (username `admin`, with the password you chose)

Run the tests with `python -m pytest`.

## Requirements

| Requirement | Where |
|---|---|
| Form: name, email, company, service, message | `enquiries/public.py`, `templates/form.html` |
| Database | SQLite, `enquiries/schema.sql` |
| Dashboard, list, search, filters, details, status updates | `enquiries/admin.py` |
| AI reply generation | `enquiries/ai_service.py` |
| Review and edit before use | `save_reply` in `enquiries/admin.py` |
| Validation | `enquiries/validation.py` |
| Error handling | `AIError` in `ai_service.py`, error pages in `__init__.py` |
| Responsive design | `static/css/style.css` |
| Protecting sensitive settings | `.env` (ignored by Git), `security.py` |

Also included: `AI_USAGE.md` (tools and prompts), `TESTING.md` (test cases and limitations) and `screenshots/`.

## The AI reply

The default is a **mock** that needs no key or internet access. It picks sentences by service and by topics it finds in the message, and the interface labels it as a mock. To use a live model, edit `.env` and restart:

| `AI_PROVIDER` | Works with | Also set |
|---|---|---|
| `mock` | Built-in templates | Nothing |
| `anthropic` | Claude | `AI_API_KEY`, `AI_MODEL` |
| `openai_compatible` | OpenAI, Gemini, Ollama and similar | `AI_BASE_URL`, `AI_MODEL`, and `AI_API_KEY` if needed |

Safeguards, whichever is used:

- **A person always decides.** Replies are saved as drafts. The app never sends email.
- **No invented facts.** Prices and dates are left as gaps such as `[price range]`. The app refuses to approve a reply while a gap remains.
- **Edits are protected.** Generating again needs a tick to confirm if the reply was edited or approved.
- **Less personal data is shared.** Email address, surname and company name are not added to the AI request.
- **Hostile messages are contained.** The enquiry is sent as JSON data, and the instructions tell the model not to obey it.
- **Failure is handled.** If the AI service is down, the reason is shown and a built-in template is offered.

## Security

- Admin password stored as a hash, and login blocked for 15 minutes after five failures
- CSRF token on every form, and HttpOnly, SameSite session cookies
- Parameterised SQL and automatic HTML escaping
- Content security policy that blocks inline and third-party scripts
- Hidden field and rate limit against spam (five enquiries in ten minutes from one address)
- API key read from `.env` only. The settings page shows whether a key exists, never its value

## Structure

```
manage.py            set-up, sample data and server
enquiries/
  __init__.py        application factory and error pages
  public.py          enquiry form
  auth.py            login and logout
  admin.py           dashboard, enquiries, replies, settings
  ai_service.py      prompt, live providers and mock
  validation.py      form rules
  security.py        CSRF, login check, rate limits, headers
  db.py, schema.sql  database
tests/               44 automated tests
```
