# CaseWise AI: intake evaluation with Gemini (live site)

Same 40 labelled cases as `results.md`, sent one by one to the deployed `/api/analyze`
on 24 Dec 2026 with Gemini enabled (`gemini-3.5-flash-lite`, free tier; commit `b11c441`).
Gemini proposed a case file for 35/40 cases. The other 5 are the urgent/criminal cases,
which skip the LLM by design.

| Check | Offline rules only | With Gemini |
| --- | --- | --- |
| Dispute category (5 classes) | 23/40 (58%) | **34/40 (85%)** |
| – the four supported types | 17/33 (52%) | 32/33 (97%) |
| – cases outside them (`other`) | 6/7 (86%) | 2/7 (29%) |
| Amount extracted exactly | 19/19 (100%) | 19/19 (100%) |
| Amount invented | 0 | 0 |
| Location found | 10/10 (100%) | 10/10 (100%) |
| Urgent/criminal routed to a lawyer | 5/5 (100%) | 5/5 (100%) |
| Lawyer alerts on ordinary cases | 0/35 | 2/35 |

## Misses with Gemini

- **X01, X02, X03** neighbour's tree, family land division, housing-society fees → `property` (labelled `other`; arguably property-related, so the label is debatable)
- **X07** ex-employer defamation → `employment` (expected other)
- **X08** hacked UPI transfer → `consumer` (expected other)
- **X05** FIR over a payment dispute → `other` (expected contract; still routed to a lawyer)
- **Lawyer alerts:** P06 (landlord changed the locks and threatened the tenant) flagged urgent; X08 (UPI fraud) flagged criminal. Both are defensible safety calls but were labelled ordinary.

## What this shows

- **Main weakness:** Gemini never answered `other`. It placed all 5 out-of-scope cases it saw into a supported type.
- **Compared with 19 Dec 2026 (32/40, 80%):** C04 (gym refund) and E07 (gratuity) were `other` then and are correct now. Gemini itself answered them differently; no code change explains it. Expect the score to move by a few cases between runs.

This is a single run on a small, self-labelled set. The offline numbers are deterministic.
