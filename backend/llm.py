"""Swappable optional LLM adapter; never the legal authority source.

No key = clearly labelled guided-demo mode. API errors degrade gracefully.
"""
import threading
import time
import os
from pathlib import Path
from dotenv import load_dotenv

# Load the developer-owned local secret file; never commit it to GitHub.
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env", override=False)

GEMINI_DAILY_CAP = int(os.getenv("CASEWISE_GEMINI_DAILY_CAP", "200"))
_budget = {"day": "", "used": 0}
_budget_lock = threading.Lock()


def take_gemini_budget() -> bool:
    """Count one Gemini call against a daily cap so a public demo cannot run up a bill.

    Over the cap, callers return None and the app keeps working on its offline rules.
    shortcut: in-memory per process, resets on restart; use Redis/DB if running several instances.
    """
    today = time.strftime("%Y-%m-%d")
    with _budget_lock:
        if _budget["day"] != today:
            _budget.update(day=today, used=0)
        if _budget["used"] >= GEMINI_DAILY_CAP:
            return False
        _budget["used"] += 1
        return True


def is_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip())
