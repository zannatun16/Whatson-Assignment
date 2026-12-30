# AI tools, prompts and development approach

**Tool used:** Claude (Opus 5.6, in the Claude app). It wrote the first version of the code, copy, research and documents in this folder.

**Why this tool:** one conversation could read the brief, search the web, write the code, run it and look at it in a browser. That meant errors were found by running the page, not by reading it.

## Prompts

The opening prompt was the assessment email and both PDF briefs, with one instruction: *"use python or php, css"*. The brief acted as the specification, so it already stated the requirements, limits and evaluation criteria.

Add any follow-up prompts here: **[to complete]**

## How the work was structured

1. Read the brief and both design previews.
2. Search for businesses, then open their own websites to check each contact detail.
3. Write the content once in `content.py`, then the page around it.
4. Write the lead pipeline so that it saves first and sends second.
5. Write tests, run the page in a browser and fix what looked wrong.

## Mistakes found and corrected

| Problem | How it was found | Correction |
|---|---|---|
| Common SEO advice says FAQ markup earns rich results | Checked current sources | Google ended them on 7 May 2026. The strategy says so and doesn't rely on them |
| "Telesales automation" can suggest AI cold calling | Checked ICO guidance | Automated marketing calls need specific consent, so the page offers incoming calls and requested callbacks only |
| Balgores' web address in a trade directory redirected elsewhere | Opened the link | The spreadsheet uses the current address |
| Slee Blackwell's own page says both eight offices and lists nine | Compared the text with the list | The spreadsheet says "nine offices listed" |
| The browser check typed a chatbot question but never sent it | Looked at the screenshot | The check was clicking the wrong element. It was fixed and run again |

## Verification

Claude ran the 22 automated tests and the browser checks in `TESTING.md`.

**My own review [to complete before submitting]:**

- [ ] I ran the app and tests on my own computer
- [ ] I read the code and can explain how a lead is validated, stored, signed and retried
- [ ] I opened each business website and checked the contact details
- [ ] Changes I made myself: **[list them]**
