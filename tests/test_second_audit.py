"""Problems found in the 24 December 2026 audit; each test failed before its fix."""
import io
import json
import urllib.error

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend import workflow
from backend.case_builder import QUESTIONS, build_case
from backend.engine import analyze, find_amounts, make_draft
from backend.legal_plan import build_legal_plan
from backend.main import app

client = TestClient(app)
FORM = {"counterparty": "Ravi Kumar", "location": "Pune", "event_date": "5 May 2026",
        "desired_resolution": "Return the deposit", "facts_narrative": "My landlord kept my deposit."}
CHAT = "My landlord kept my deposit of Rs 20,000."
DANGER = "He threatened to kill me and I have a court hearing tomorrow."


def user(text):
    return {"role": "user", "content": text}


def bot(text):
    return {"role": "assistant", "content": text}


def value(case, field):
    return case["facts"][field]["value"]


def missing(case):
    return [item["key"] for item in case["missing"]]


def answer(field, reply, first="Someone sold me a broken phone and refused a refund."):
    return build_case([user(first), bot(QUESTIONS[field]), user(reply)])


@pytest.fixture
def gemini(monkeypatch):
    """Pretend Gemini is configured and returns the given fields."""
    monkeypatch.setenv("GEMINI_API_KEY", "test")

    def reply(**fields):
        monkeypatch.setattr(workflow, "_gemini_json", lambda *a, **k: {
            "category": "contract", "story_english": "The user reports a problem.", "risk_flag": "none", **fields})
    return reply


# 1. Gemini's answer
def test_a_section_number_does_not_remove_the_danger_warning(gemini):
    gemini(risk_flag="criminal", story_english="The user got a notice under Section 138.")
    data = client.post("/api/analyze", json={"messages": [user("A cheque I gave my supplier bounced.")]}).json()
    assert data["needs_lawyer"]
    assert "138" not in json.dumps(data["summary"]["ai_extracted_case"])


@pytest.mark.parametrize("odd", [{"category": ["x"]}, {"risk_flag": ["x"]}, {"story_english": {"a": 1}}])
def test_odd_gemini_answers_do_not_crash(gemini, odd):
    gemini(**odd)
    assert client.post("/api/analyze", json={"messages": [user("He owes me money.")]}).status_code == 200


# 2. Danger words typed outside the chat
@pytest.mark.parametrize("field", ["facts_narrative", "prior_contact", "received_communication"])
def test_danger_typed_in_the_letter_form_stops_the_letter(field):
    body = {"messages": [user(CHAT)], "confirmed": True, "profile": {**FORM, field: DANGER}}
    for path in ("/api/draft-preview", "/api/draft"):
        assert client.post(path, json=body).status_code == 422


def test_danger_typed_into_the_finished_letter_stops_the_pdf():
    body = {"messages": [user(CHAT)], "confirmed": True, "profile": FORM, "edited_draft": "Dear Ravi. " + DANGER}
    assert client.post("/api/draft", json=body).status_code == 422


@pytest.mark.parametrize("edit", [
    {"story_override": DANGER}, {"case_overrides": {"key_event": DANGER}}, {"context_overrides": {"x": DANGER}},
    {"timeline_edits": [{"event": DANGER}]}, {"profile": {"desired_resolution": DANGER}}])
def test_danger_typed_in_the_case_file_is_flagged(edit):
    assert client.post("/api/case-file", json={"messages": [user(CHAT)], **edit}).json()["risk_flag"] != "none"


def test_danger_in_the_practice_argument_is_refused():
    assert client.post("/api/practice", json={"messages": [user(CHAT)], "argument": DANGER}).status_code == 422


@pytest.mark.parametrize("kind", ["request", "notice", "complaint", "reply", "application"])
def test_the_letters_own_wording_is_not_seen_as_danger(kind):
    draft = make_draft([user(CHAT)], FORM, confirmed=True, document_type=kind)
    body = {"messages": [user(CHAT)], "confirmed": True, "profile": FORM, "document_type": kind, "edited_draft": draft}
    assert client.post("/api/draft", json=body).status_code == 200


# 5. Loans, unpaid rent, and never asking for the problem twice
@pytest.mark.parametrize("text, category, code", [
    ("I lent my friend Ravi 30,000 rupees and he has not returned it.", "contract", "loan"),
    ("My cousin borrowed Rs 60,000 and signed a paper to repay it by June.", "contract", "loan"),
    ("My brother rents my flat and has not paid me rent since August.", "property", "unpaid_rent"),
    ("My tenant owes me four months of unpaid rent.", "property", "unpaid_rent"),
    ("My landlord kept my deposit after I paid all the rent.", "property", "rental_deposit"),
    ("The client has not paid my invoice.", "contract", "unpaid_invoice")])
def test_common_problems_have_a_name(text, category, code):
    case = build_case([user(text)], category=category)
    assert case["subtype"]["code"] == code
    assert code in [option[0] for option in case["subtype_options"]]


def test_the_problem_question_is_not_repeated_after_a_reply():
    messages = [user("We had an arrangement and he let me down."), bot(QUESTIONS["subtype"]), user("he broke his word")]
    case = build_case(messages, category="contract", asked_fields=list(QUESTIONS))
    assert case["next_question"]["field"] != "subtype"
    assert "subtype" not in build_legal_plan(case)["stage"]["missing_essentials"]


# 6. Dates people really give
@pytest.mark.parametrize("reply, expected", [
    ("March 2026", "March 2026"), ("It was in Sept 2025", "September 2025"), ("12 May 1998", "12 May 1998"),
    ("12/05/1998", "12 May 1998"), ("about 3 months ago", "3 months ago"), ("two years ago", "two years ago"),
    ("last year", "last year")])
def test_usual_date_answers_are_accepted(reply, expected):
    case = answer("event_date", reply)
    assert value(case, "event_date") == expected
    assert "event_date" not in missing(case)


@pytest.mark.parametrize("first, expected", [("12 May", "12 May 1998"), ("sometime in March", "March 1998")])
def test_a_missing_year_is_asked_for_and_accepted(first, expected):
    messages = [user("My landlord refused to return my deposit."), bot(QUESTIONS["event_date"]), user(first)]
    question = build_case(messages)["next_question"]
    assert question["field"] == "event_date" and "year" in question["text"]
    assert value(build_case(messages + [bot(question["text"]), user("in 1998")]), "event_date") == expected


def test_the_word_may_is_not_a_month():
    assert value(answer("event_date", "It may have been a while back"), "event_date") == ""


def test_a_relative_date_in_a_letter_asks_for_the_real_one():
    draft = make_draft([user(CHAT)], {**FORM, "event_date": "yesterday"}, confirmed=True)
    assert "yesterday [write the actual date]" in draft


# 7. "I don't know" is not a name
@pytest.mark.parametrize("reply", ["I don't know", "I don’t know", "n/a", "don't know his name", "No idea"])
def test_not_knowing_the_other_party_is_not_a_name(reply):
    case = answer("counterparty", reply)
    assert value(case, "counterparty") == ""
    assert "counterparty" in missing(case) and "counterparty" in case["unknown_fields"]


@pytest.mark.parametrize("reply", ["I don't know, maybe Ravi Kumar", "I don't remember but it is Ravi Kumar"])
def test_a_guess_after_i_dont_know_is_kept(reply):
    assert value(answer("counterparty", reply), "counterparty") == reply


def test_a_letter_is_never_addressed_to_i_dont_know():
    draft = make_draft([user(CHAT)], {**FORM, "counterparty": "I don't know"}, confirmed=True)
    assert "To: [Other party's name]" in draft and "I don't know" not in draft


def test_no_money_in_dispute_is_still_an_answer():
    assert "amount" not in missing(answer("amount", "n/a"))


# 9. Gemini is busy
class Reply(io.BytesIO):
    pass


@pytest.mark.parametrize("code, calls", [(503, 2), (400, 1)])
def test_gemini_is_asked_once_more_only_when_busy(monkeypatch, code, calls):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(workflow.time, "sleep", lambda _: None)
    asked = []

    def urlopen(request, timeout):
        asked.append(1)
        if len(asked) == 1:
            raise urllib.error.HTTPError("https://x", code, "error", {}, io.BytesIO(b"{}"))
        text = json.dumps({"category": "contract"})
        return Reply(json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]}).encode())
    monkeypatch.setattr(workflow.urllib.request, "urlopen", urlopen)
    result = workflow._gemini_json("x", {})
    assert len(asked) == calls
    assert result == ({"category": "contract"} if code == 503 else None)


# 10. Outside the four kinds of dispute
def test_people_are_told_when_gemini_says_their_problem_is_outside(gemini):
    gemini(category="other")
    data = client.post("/api/analyze", json={"messages": [user("My cousin is spreading rumours about me.")]}).json()
    assert "outside" in data["scope_note"]


def test_the_keyword_rules_alone_do_not_say_a_problem_is_outside():
    data = client.post("/api/analyze", json={"messages": [user("The airline has not given my money back.")]}).json()
    assert data["scope_note"] == ""


# 11. Edits and later messages
def test_later_messages_are_added_to_an_edited_case():
    messages = [user("I paid Rs 20,000 deposit on 1 March 2026."), bot("ok"),
                user("He refused to return it on 5 May 2026. I have a receipt.")]
    edits = {"timeline_edits": [{"id": "a", "event": "I paid the deposit in cash", "date": "1 March 2026"}],
             "evidence_edits": [], "story_override": "My own words."}
    body = {"messages": messages, **edits, "edits_seen": 1}
    case = client.post("/api/case-file", json=body).json()
    assert [row["event"] for row in case["timeline"]] == ["I paid the deposit in cash", "He refused to return it on 5 May 2026"]
    assert [row["type"] for row in case["evidence"]] == ["Receipt"]
    assert case["narrative"]["text"] == "My own words. He refused to return it on 5 May 2026. I have a receipt."
    again = client.post("/api/case-file", json={**body, "edits_seen": 3}).json()
    assert len(again["timeline"]) == 1 and again["evidence"] == [] and again["narrative"]["text"] == "My own words."


# 12. Letters the PDF font cannot print
@pytest.mark.parametrize("path, body", [
    ("/api/draft", {"confirmed": True, "profile": {**FORM, "counterparty": "रवि कुमार"}}),
    ("/api/draft-preview", {"confirmed": True, "profile": {**FORM, "counterparty": "రవి"}}),
    ("/api/case-export", {"reviewed": True, "story_override": "रवि kept my deposit."}),
    ("/api/legal-plan/export", {"plan_reviewed": True, "case_overrides": {"counterparty": "रवि"}})])
def test_other_scripts_are_refused_with_a_reason(path, body):
    response = client.post(path, json={"messages": [user(CHAT)], **body})
    assert response.status_code == 422 and "English letters" in response.json()["detail"]


def test_symbols_do_not_stop_a_pdf():
    body = {"messages": [user(CHAT)], "confirmed": True,
            "profile": {**FORM, "facts_narrative": "José’s café kept my ₹20,000 – all of it 😡"}}
    response = client.post("/api/draft", json=body)
    text = PdfReader(io.BytesIO(response.content)).pages[0].extract_text()
    assert response.status_code == 200 and "José’s café kept my INR 20,000 – all of it" in text and "■" not in text


# 13 to 15. Places, amounts and names
@pytest.mark.parametrize("city", ["Jaipur", "Nagpur", "Indore", "Nashik", "Ahmedabad", "Noida", "Visakhapatnam", "Kochi", "Surat"])
def test_large_cities_are_recognised(city):
    for written in (city, city.lower()):
        assert analyze([user(f"My landlord in {written} kept my deposit.")])["profile_used"]["location"] == city


@pytest.mark.parametrize("text, amounts", [
    ("He owes me 50k.", ["₹50,000"]), ("She borrowed 2 lakhs from me", ["₹2,00,000"]), ("I paid 1.5 lakh", ["₹1,50,000"]),
    ("My 4K TV broke", []), ("I walked 5 k steps", []), ("He has 50k followers", []), ("A 22k gold chain", []),
    ("The gold chain was 22k", []), ("Rs 50k", ["₹50,000"]),
    ("I earn 50k and he owes me Rs 20,000", ["₹20,000", "₹50,000"])])
def test_short_ways_of_writing_money(text, amounts):
    assert find_amounts(text) == amounts


@pytest.mark.parametrize("text, category, name", [
    ("I worked for Rs 500 a day and was not paid.", "employment", ""),
    ("My company HR is not paying my salary.", "employment", ""),
    ("My landlord Is not returning my deposit.", "property", ""),
    ("I worked at Bangalore for two years.", "employment", ""),
    ("I ordered shoes online from Delhi and they are damaged.", "consumer", ""),
    ("I worked at Bangalore Medical Stores.", "employment", "Bangalore Medical Stores"),
    ("I work at TCS in Pune.", "employment", "TCS")])
def test_ordinary_words_are_not_the_other_party(text, category, name):
    assert analyze([user(text)], None, category)["profile_used"]["counterparty"] == name


# 17. Saying there was no danger
@pytest.mark.parametrize("text, flagged", [
    ("There was no violence, he just kept my deposit.", False),
    ("No one was arrested. My salary is unpaid.", False),
    ("I am not going to court tomorrow, I just want my refund.", False),
    ("There was no violence until he hit me yesterday.", True),
    ("The police have not arrested him yet.", True),
    ("No arrest was made after he attacked me.", True),
    ("He did not stop beating me.", True)])
def test_saying_there_was_no_danger(text, flagged):
    assert analyze([user(text)])["needs_lawyer"] is flagged


# 20. The form and the checker agree
@pytest.mark.parametrize("kind, optional", [("complaint", {"recipient_name", "office_action"}), ("application", {"recipient_name"})])
def test_optional_fields_are_not_counted_as_missing(kind, optional):
    data = client.post("/api/document-intelligence", json={"messages": [user(CHAT)], "document_type": kind}).json()
    assert not optional & {row["key"] for row in data["questions"] if row["required"]}
