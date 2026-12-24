# CaseWise AI: intake evaluation with Gemini (live site)

Same 40 labelled cases as `results.md`, sent one by one to the deployed `/api/analyze`
on 24 Dec 2026 with Gemini enabled (`gemini-3.5-flash-lite`, free tier; commit `2a9675b`).
Gemini proposed a case file for 35/40 cases; the other 5 are urgent/criminal cases, which skip
the LLM by design. Two requests were repeated because Gemini did not answer the first time.

| Check | Offline rules only | With Gemini |
| --- | --- | --- |
| Dispute category (5 classes) | 23/40 (58%) | **36/40 (90%)** |
| – the four supported types | 17/33 (52%) | 31/33 (94%) |
| – cases outside them (`other`) | 6/7 (86%) | 5/7 (71%) |
| Amount extracted exactly | 19/19 (100%) | 19/19 (100%) |
| Amount invented | 0 | 0 |
| Location found | 10/10 (100%) | 10/10 (100%) |
| Urgent/criminal routed to a lawyer | 5/5 (100%) | 5/5 (100%) |
| Lawyer alerts on ordinary cases | 0/35 | 2/35 |

## Misses with Gemini

- **K08** cancelled wedding booking → `consumer` (labelled `contract`; either is defensible)
- **X03** housing-society fees → `property` (labelled `other`; arguably property-related)
- **X05** FIR over a payment dispute → `other` (expected contract; still routed to a lawyer)
- **X07** ex-employer defamation → `employment` (expected other)
- **Lawyer alerts:** P06 (landlord changed the locks and threatened the tenant) flagged urgent; X08 (UPI fraud) flagged criminal. Both are defensible safety calls but were labelled ordinary.

## Before and after telling Gemini what each category means

Gemini used to get only the category names. It now gets a one-line meaning for each, and is told
that a friend, relative or business partner can play any of the roles. Category scores, all on 24 Dec 2026:

| Cases | Before | After |
| --- | --- | --- |
| `cases.json`, live site | 34/40 | 36/40 |
| `cases_scope.json` (20 out-of-scope or borderline cases) | 11/20 | 20/20 |
| `cases_personal.json` (14 cases about friends and family) | 11/14 | 14/14 |

- "Before" was measured on the live site; "after" for the last two sets was measured on a local server with `python -m evaluation.check_server`.
- A first draft of the wording sent loans to friends and a relative's tenancy to `other`, and was corrected after seeing those misses in the first two sets. Only `cases_personal.json` was never used to adjust it.
- The same instructions scored 37/40 on `cases.json` in a local run, so expect the score to move by a few cases.

These are single runs on small, self-labelled sets. The offline numbers are deterministic.
