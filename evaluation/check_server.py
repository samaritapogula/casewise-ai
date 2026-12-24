"""Score a running CaseWise server, including its Gemini step, on a labelled case file.

    python -m evaluation.check_server http://localhost:8000 cases_scope.json

Uses one Gemini call per case, plus retries when Gemini is busy. The pause keeps it under 20 requests a minute.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path


def ask(server: str, text: str) -> dict:
    request = urllib.request.Request(
        server.rstrip("/") + "/api/analyze", headers={"Content-Type": "application/json"},
        data=json.dumps({"messages": [{"role": "user", "content": text}]}).encode("utf-8"))
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def ask_until_gemini_answers(server: str, text: str) -> dict:
    """Ask again while Gemini is busy, so the score is about its instructions, not its uptime."""
    for wait in (15, 30, 30, 60, 60, 0):
        result = ask(server, text)
        if result["summary"]["ai_extracted_case"] or result["needs_lawyer"]:
            break
        if wait:
            print(f"Gemini is busy, asking again in {wait} seconds...", file=sys.stderr)
        time.sleep(wait)
    return result


def main(server: str, filename: str) -> None:
    scores = {"supported": [0, 0], "other": [0, 0]}
    without_ai = []
    for case in json.loads((Path(__file__).parent / filename).read_text(encoding="utf-8")):
        result = ask_until_gemini_answers(server, case["text"])
        got = result["summary"]["category"]
        score = scores["other" if case["category"] == "other" else "supported"]
        score[0] += got == case["category"]
        score[1] += 1
        if got != case["category"]:
            print(f"MISS {case['id']}: {got} (expected {case['category']})", flush=True)
        if not result["summary"]["ai_extracted_case"]:
            without_ai.append(case["id"])
        time.sleep(3.5)
    for name, (right, total) in scores.items():
        print(f"{name}: {right}/{total}")
    print("Answered without Gemini:", ", ".join(without_ai) or "none")


if __name__ == "__main__":
    main(*sys.argv[1:])
