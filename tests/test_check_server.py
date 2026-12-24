import pytest

from evaluation import check_server


def answer(ai, needs_lawyer=False):
    return {"summary": {"category": "other", "ai_extracted_case": ai}, "needs_lawyer": needs_lawyer}


@pytest.mark.parametrize("answers, calls", [
    ([answer(None), answer(None), answer({"category": "other"})], 3),  # Gemini was busy twice.
    ([answer(None, needs_lawyer=True)], 1),  # Urgent cases skip Gemini on purpose.
    ([answer(None)] * 6, 6),  # Gives up in the end.
])
def test_a_case_is_asked_again_only_when_gemini_was_busy(monkeypatch, answers, calls):
    asked = []
    monkeypatch.setattr(check_server, "ask", lambda *_: asked.append(1) or answers[len(asked) - 1])
    monkeypatch.setattr(check_server.time, "sleep", lambda _: None)
    assert check_server.ask_until_gemini_answers("http://x", "story") == answers[-1]
    assert len(asked) == calls
