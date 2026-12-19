# CaseWise AI: intake evaluation with Gemini (live site)

Same 40 labelled cases as `results.md`, sent one by one to the deployed `/api/analyze`
on 19 Dec 2026 with Gemini enabled (`gemini-3.5-flash-lite`, free tier). Gemini proposed a
case file for 33/40 cases; the rest are urgent/criminal cases that skip the LLM by design.

| Check | Offline rules only | With Gemini |
| --- | --- | --- |
| Dispute category (5 classes) | 23/40 (58%) | **32/40 (80%)** |
| Amount extracted exactly | 19/19 (100%) | 19/19 (100%) |
| Amount invented | 0 | 0 |
| Location found | 10/10 (100%) | 10/10 (100%) |
| Urgent/criminal routed to a lawyer | 5/5 (100%) | 5/5 (100%) |
| Lawyer alerts on ordinary cases | 0/35 | 2/35 |

## Misses with Gemini

- **C04** gym shut down without refund → `other` (expected consumer)
- **E07** unpaid gratuity → `other` (expected employment)
- **X05** FIR over a payment dispute → `other` (expected contract; still routed to a lawyer)
- **X01, X02, X03** neighbour's tree, family land division, housing-society fees → `property` (labelled `other`; arguably property-related, so the label is debatable)
- **X07** ex-employer defamation → `employment` (expected other)
- **X08** hacked UPI transfer → `consumer` (expected other)
- **Lawyer alerts:** P06 (landlord changed the locks and threatened the tenant) flagged urgent; X08 (UPI fraud) flagged criminal. Both are defensible safety calls but were labelled ordinary.

Results depend on the model version and can change between runs; the offline numbers are deterministic.
