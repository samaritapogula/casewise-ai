from fastapi.testclient import TestClient

from backend import llm, main


def test_api_posts_are_rate_limited_per_visitor(monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT_PER_MIN", 3)
    main._recent_posts.clear()
    client = TestClient(main.app)
    body = {"messages": [{"role": "user", "content": "My landlord kept my deposit of Rs 10,000."}]}
    codes = [client.post("/api/analyze", json=body, headers={"x-forwarded-for": "1.2.3.4"}).status_code for _ in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    # A different visitor is unaffected, and GET endpoints are never limited.
    assert client.post("/api/analyze", json=body, headers={"x-forwarded-for": "5.6.7.8"}).status_code == 200
    assert client.get("/api/health").status_code == 200
    main._recent_posts.clear()


def test_gemini_daily_cap_blocks_extra_calls(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_DAILY_CAP", 2)
    monkeypatch.setitem(llm._budget, "day", "")
    assert [llm.take_gemini_budget() for _ in range(3)] == [True, True, False]
