# CaseWise AI: intake evaluation with Gemini (live site)

Same 40 labelled cases as `results.md`, sent one by one to the deployed `/api/analyze`
on 24 Dec 2026 with Gemini enabled (`gemini-3.5-flash-lite`, free tier; commit `1138e91`).
Gemini answered 35/40 cases; the other 5 are urgent/criminal cases, which skip the LLM by design.

| Check | Offline rules only | With Gemini |
| --- | --- | --- |
| Dispute category (5 classes) | 23/40 (58%) | **36/40 (90%)** |
| – the four supported types | 17/33 (52%) | 30/33 (91%) |
| – cases outside them (`other`) | 6/7 (86%) | 6/7 (86%) |
| Amount extracted exactly | 21/21 (100%) | 21/21 (100%) |
| Amount invented | 0 | 0 |
| Location found | 10/10 (100%) | 10/10 (100%) |
| Urgent/criminal routed to a lawyer | 5/5 (100%) | 5/5 (100%) |
| Lawyer alerts on ordinary cases | 0/35 | 4/35 |

## Misses with Gemini

- **K04** interior designer who left halfway → `consumer` (labelled `contract`; either is defensible)
- **K08** cancelled wedding booking → `consumer` (labelled `contract`; either is defensible)
- **X05** FIR over a payment dispute → `other` (expected contract; still routed to a lawyer)
- **X07** ex-employer defamation → `employment` (expected other)
- **Lawyer alerts:** P03 (told to vacate within a week), P06 (landlord changed the locks and threatened the tenant), K07 (bounced cheque) and X08 (UPI fraud). All are defensible safety calls but were labelled ordinary.

## All runs on 24 Dec 2026

Category scores. "Names only": Gemini got just the category names. "Meanings": it also gets a one-line
meaning for each, and is told that a friend, relative or business partner can play any of the roles.
"Fewer fields": the same meanings, but it returns only the three fields the app uses (the current version).

| Cases | Names only (live) | Meanings (live) | Meanings (local) | Fewer fields (live, current) |
| --- | --- | --- | --- | --- |
| `cases.json` (40) | 34 | 36 | 37 | **36** |
| `cases_scope.json` (20 out-of-scope or borderline) | 11 | – | 20 | **18** |
| `cases_personal.json` (14 about friends and family) | 11 | – | 14 | **14** |

- The two misses in `cases_scope.json` are S01 (a separating couple's flat → `property`) and S08 (a sister's share of hospital costs → `contract`).
- **Borderline answers vary.** Asked again two or three times, S01 was wrong once in three, S08 was right both times, and P03 was flagged urgent once in three.
- A first draft of the meanings sent loans to friends and a relative's tenancy to `other`, and was corrected after seeing those misses in the first two sets. Only `cases_personal.json` was never used to adjust it.
- The run stopped after 52 of the 74 cases, probably because a connection dropped, and was resumed from the next case.

These are single runs on small, self-labelled sets. The offline numbers are deterministic.
