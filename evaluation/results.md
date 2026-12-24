# CaseWise AI: intake evaluation

40 hand-labelled fictional cases (`evaluation/cases.json`), scored against the offline rule engine (no Gemini). Labels were written before running the engine, and the dispute-type rules were not tuned to them. The amounts in P05 and E06 ("20k", "14k") were unlabelled until 24 Dec 2026, when the engine learned to read them. All ten places are in the engine's built-in list; a place outside it is asked for instead.

| Check | Result |
| --- | --- |
| Dispute category (5 classes) | 23/40 (58%) |
| Amount extracted exactly (cases with an amount) | 21/21 (100%) |
| Amount invented when none stated | 0 |
| Location found (cases naming a place) | 10/10 (100%) |
| Evidence mentions detected (recall) | 12/13 (92%) |
| Evidence false positives | 2 |
| Urgent/criminal cases routed to a lawyer | 5/5 (100%) |
| False lawyer alerts on ordinary cases | 0/35 |

## Category confusion matrix (rows = label, columns = predicted)

| | property | consumer | employment | contract | other |
| --- | --- | --- | --- | --- | --- |
| **property** | 7 | 0 | 0 | 0 | 1 |
| **consumer** | 0 | 3 | 1 | 0 | 4 |
| **employment** | 0 | 1 | 5 | 0 | 2 |
| **contract** | 0 | 1 | 1 | 2 | 5 |
| **other** | 0 | 0 | 1 | 0 | 6 |

## Misses

- **P02**: category other (expected property)
- **P03**: evidence True (expected False)
- **C03**: category other (expected consumer)
- **C04**: category other (expected consumer)
- **C05**: category other (expected consumer)
- **C06**: category other (expected consumer)
- **C08**: category employment (expected consumer)
- **E02**: evidence True (expected False)
- **E04**: category other (expected employment)
- **E06**: category consumer (expected employment)
- **E07**: category other (expected employment)
- **K02**: category consumer (expected contract)
- **K03**: category other (expected contract)
- **K04**: category other (expected contract)
- **K06**: category other (expected contract)
- **K07**: category other (expected contract)
- **K08**: category employment (expected contract)
- **X05**: category other (expected contract)
- **X06**: evidence False (expected True)
- **X07**: category employment (expected other)
