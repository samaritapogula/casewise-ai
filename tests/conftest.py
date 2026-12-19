import pytest

from backend import main


@pytest.fixture(autouse=True)
def _no_rate_limit_by_default(monkeypatch):
    """Suites share one test client IP; only test_limits.py exercises the limit."""
    monkeypatch.setattr(main, "RATE_LIMIT_PER_MIN", 10**6)
    main._recent_posts.clear()
