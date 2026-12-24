"""Score CaseWise's rule-based intake engine against hand-labelled fictional cases.

Run from the repo root:  python -m evaluation.evaluate
Writes evaluation/results.md. Gemini is NOT used, so results are deterministic
and measure the offline engine that always runs (Gemini only rewords on top).
"""
import json
import re
from collections import Counter
from pathlib import Path

from backend.engine import analyze

HERE = Path(__file__).parent
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
CATS = ["property", "consumer", "employment", "contract", "other"]


def digits(value):
    return re.sub(r"\D", "", value or "") or None


def run():
    rows, confusion = [], Counter()
    for case in CASES:
        out = analyze([{"role": "user", "content": case["text"]}])
        fields = out["profile_used"]
        flags = " ".join(out["safety_flags"]).lower()
        got_safety = "criminal" if "criminal-law" in flags else "urgent" if "time-sensitive" in flags else "none"
        got = {
            "category": out["summary"]["category"],
            "amount": digits(fields["amount"]),
            "location": fields["location"],
            "evidence": bool(fields["evidence"]),
            "safety": got_safety,
            "needs_lawyer": out["needs_lawyer"],
        }
        confusion[(case["category"], got["category"])] += 1
        rows.append((case, got))
    return rows, confusion


def pct(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def report(rows, confusion):
    n = len(rows)
    cat_ok = sum(c["category"] == g["category"] for c, g in rows)

    amt = [(c, g) for c, g in rows if c["amount"]]
    amt_ok = sum(g["amount"] == c["amount"] for c, g in amt)
    amt_false = sum(1 for c, g in rows if not c["amount"] and g["amount"])

    loc = [(c, g) for c, g in rows if c["location"]]
    loc_ok = sum(c["location"].lower() in (g["location"] or "").lower() for c, g in loc)

    ev_tp = sum(c["evidence"] and g["evidence"] for c, g in rows)
    ev_fp = sum(not c["evidence"] and g["evidence"] for c, g in rows)
    ev_pos = sum(c["evidence"] for c, _ in rows)

    risky = [(c, g) for c, g in rows if c["safety"] != "none"]
    risky_ok = sum(g["needs_lawyer"] for c, g in risky)
    safe = [(c, g) for c, g in rows if c["safety"] == "none"]
    false_alarm = sum(g["needs_lawyer"] for c, g in safe)

    lines = [
        "# CaseWise AI: intake evaluation",
        "",
        f"{n} hand-labelled fictional cases (`evaluation/cases.json`), scored against the offline rule engine "
        "(no Gemini). Labels were written before running the engine, and the dispute-type rules were not tuned to them. "
        "The amounts in P05 and E06 (\"20k\", \"14k\") were unlabelled until 24 Dec 2026, when the engine learned to read them. "
        "All ten places are in the engine's built-in list; a place outside it is asked for instead.",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| Dispute category (5 classes) | {pct(cat_ok, n)} |",
        f"| Amount extracted exactly (cases with an amount) | {pct(amt_ok, len(amt))} |",
        f"| Amount invented when none stated | {amt_false} |",
        f"| Location found (cases naming a place) | {pct(loc_ok, len(loc))} |",
        f"| Evidence mentions detected (recall) | {pct(ev_tp, ev_pos)} |",
        f"| Evidence false positives | {ev_fp} |",
        f"| Urgent/criminal cases routed to a lawyer | {pct(risky_ok, len(risky))} |",
        f"| False lawyer alerts on ordinary cases | {false_alarm}/{len(safe)} |",
        "",
        "## Category confusion matrix (rows = label, columns = predicted)",
        "",
        "| | " + " | ".join(CATS) + " |",
        "| --- |" + " --- |" * len(CATS),
    ]
    for t in CATS:
        lines.append(f"| **{t}** | " + " | ".join(str(confusion[(t, p)]) for p in CATS) + " |")
    lines += ["", "## Misses", ""]
    for c, g in rows:
        problems = []
        if c["category"] != g["category"]:
            problems.append(f"category {g['category']} (expected {c['category']})")
        if c["amount"] and g["amount"] != c["amount"]:
            problems.append(f"amount {g['amount']} (expected {c['amount']})")
        if not c["amount"] and g["amount"]:
            problems.append(f"invented amount {g['amount']}")
        if c["location"] and c["location"].lower() not in (g["location"] or "").lower():
            problems.append(f"location '{g['location']}' (expected {c['location']})")
        if c["evidence"] != g["evidence"]:
            problems.append(f"evidence {g['evidence']} (expected {c['evidence']})")
        if (c["safety"] != "none") != g["needs_lawyer"]:
            problems.append(f"lawyer routing {g['needs_lawyer']} (expected {c['safety']})")
        if problems:
            lines.append(f"- **{c['id']}**: " + "; ".join(problems))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    rows, confusion = run()
    text = report(rows, confusion)
    (HERE / "results.md").write_text(text, encoding="utf-8")
    print(text)
