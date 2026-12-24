"""One regression test per bug found in the December 2026 audit."""
import pytest
from fastapi.testclient import TestClient

from backend import main, workflow
from backend.case_builder import QUESTIONS, build_case
from backend.case_enrichment import EVENT_DATE_FOLLOWUP_PREFIX
from backend.engine import analyze, draft_narrative, make_draft

client = TestClient(main.app)
PROFILE = {"counterparty": "Ravi Kumar", "location": "Pune", "event_date": "1 May 2026",
           "desired_resolution": "Return the deposit"}


def user(text):
    return {"role": "user", "content": text}


def bot(text):
    return {"role": "assistant", "content": text}


def suggestion(category="property", risk_flag="none"):
    return {"category": category, "story_english": "The user reports a dispute.", "risk_flag": risk_flag}


@pytest.fixture
def gemini(monkeypatch):
    """Set what Gemini proposes; None means the call failed."""
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-key")
    return lambda proposal: monkeypatch.setattr(main, "extract_case", lambda messages: proposal)


# 1. Dangerous cases must reach a lawyer.
@pytest.mark.parametrize("text", [
    "My court hearing is tomorrow.",
    "Tomorrow I have to appear in court.",
    "My landlord is throwing me out tomorrow.",
    "He threatened to kill me if I ask for the money.",
    "He says he will hurt me if I come back.",
    "The landlord beat me when I asked for my deposit.",
    "My husband hits me and took my house papers.",
    "Police have filed an FIR against me.",
    "I received a summons from the court.",
    "My landlord locked me out and I am on the street.",
    "My boss sexually harassed me and stopped my salary.",
    "I lost everything and I want to end my life.",
])
def test_dangerous_situations_are_sent_to_a_lawyer(text):
    assert analyze([user(text)])["needs_lawyer"]


@pytest.mark.parametrize("text", [
    "The site locked me out of my account and kept my refund.",
    "This delay will hurt my business and the client has not paid.",
    "I paid the first instalment and the warranty is still valid.",
    "The seller threatened to cancel my order.",
    "The seller hit us with extra fees.",
    "The price rise hit me hard.",
])
def test_ordinary_disputes_are_not_flagged(text):
    assert not analyze([user(text)])["needs_lawyer"]


def test_gemini_warning_survives_a_failed_gemini_call(gemini):
    messages = [user("The owner is scaring my family and kept my deposit.")]
    gemini(suggestion(risk_flag="criminal"))
    first = client.post("/api/analyze", json={"messages": messages}).json()
    gemini(None)
    second = client.post("/api/analyze", json={
        "messages": messages, "ai_suggestion": first["summary"]["ai_extracted_case"]}).json()
    assert second["needs_lawyer"]
    assert second["summary"]["ai_extracted_case"]["risk_flag"] == "criminal"


def test_gemini_warning_survives_a_calmer_gemini_answer(gemini):
    gemini(suggestion(risk_flag="none"))
    data = client.post("/api/analyze", json={
        "messages": [user("The owner kept my deposit.")], "ai_suggestion": suggestion(risk_flag="urgent")}).json()
    assert data["needs_lawyer"] and data["case_file"]["risk_flag"] == "urgent_or_criminal"


@pytest.mark.parametrize("path", ["/api/draft-preview", "/api/draft", "/api/practice"])
def test_flagged_cases_cannot_use_drafts_or_practice(path):
    response = client.post(path, json={
        "messages": [user("The owner kept my deposit.")], "profile": PROFILE, "confirmed": True,
        "argument": "He should return my deposit.", "ai_suggestion": suggestion(risk_flag="criminal")})
    assert response.status_code == 422


def test_gemini_always_sees_the_first_message(monkeypatch):
    seen = {}
    monkeypatch.setattr(workflow, "_gemini_json",
                        lambda instruction, payload, max_tokens=800: seen.update(payload))
    workflow.extract_case([user(f"message {n}") for n in range(12)])
    assert seen["statements"][0] == "message 0"
    assert seen["statements"][-1] == "message 11" and len(seen["statements"]) == 8


# 2. Indian money formats.
@pytest.mark.parametrize("text, expected", [
    ("He owes me Rs 2 lakh.", "₹2,00,000"),
    ("He owes me ₹1.5 lakhs.", "₹1,50,000"),
    ("He owes me Rs 3 crore.", "₹3,00,00,000"),
    ("He owes me Rs. 40k", "₹40,000"),
    ("He owes me Rs 2 lakh 50 thousand.", "₹2,50,000"),
    ("He owes me Rs 2 lakh 50,000 in total.", "₹2,50,000"),
    ("I paid Rs 2 lakh 15 days ago.", "₹2,00,000"),
    ("He owes me 25,000 rupees.", "₹25,000"),
    ("He owes me 25000/- only.", "₹25000"),
    ("In 2025 Rs 40,000 was paid.", "₹40,000"),
    ("I paid Rs 10,000, then he left.", "₹10,000"),
    ("I rented it for 3 years 5000 people can confirm.", ""),
])
def test_amount_formats(text, expected):
    assert analyze([user(text)])["profile_used"]["amount"] == expected


@pytest.mark.parametrize("reply, expected", [
    ("25000", "₹25000"), ("about 25,000", "₹25,000"), ("2 lakh", "₹2,00,000"),
    ("20k", "₹20,000"), ("3 months of rent", ""),
])
def test_plain_number_answers_the_amount_question(reply, expected):
    case = build_case([user("My landlord has not returned my deposit."), bot(QUESTIONS["amount"]), user(reply)])
    assert case["facts"]["amount"]["value"] == expected


def test_same_amount_in_two_formats_is_not_a_conflict():
    case = build_case([user("My landlord kept my deposit of Rs 2 lakh. It was ₹2,00,000.")], {"amount": "2 lakh"})
    assert case["issues"] == []


# 3. The user's story must not lose facts.
@pytest.mark.parametrize("fact", [
    "When I vacated the flat, the landlord refused to return my deposit.",
    "Where I live, the landlord cut the water supply.",
    "Do note that I paid all rent on time.",
])
def test_sentences_starting_with_question_words_are_kept(fact):
    assert fact in draft_narrative([user(fact + " I have the agreement.")])


@pytest.mark.parametrize("message, kept", [
    ("My landlord refuses to return my deposit, what can I do?", "My landlord refuses to return my deposit"),
    ("My landlord who lives in Pune kept my deposit can he do that?", "My landlord who lives in Pune kept my deposit"),
    ("please help my landlord kept my deposit of 50000 and he is not answering my calls since june and i have the agreement",) * 2,
    ("Thanks to the builder I lost Rs 5,00,000.", "Thanks to the builder I lost INR 5,00,000."),
])
def test_facts_mixed_with_a_question_or_request_are_kept(message, kept):
    assert draft_narrative([user(message.replace("Rs ", "Rs. "))]) == kept


@pytest.mark.parametrize("question", [
    "Can he keep my deposit?", "What should I do", "When did he move out?", "Where can I complain?",
    "Please help me.", "Thank you so much!",
])
def test_real_questions_are_still_left_out(question):
    assert draft_narrative([user("I paid rent on time. " + question)]) == "I paid rent on time."


def test_long_dictated_story_is_not_cut():
    story = "i rented a flat and paid on time " * 50 + "and he refused because of painting charges"
    assert draft_narrative([user(story)]) == story


def test_confirmed_text_is_used_exactly_as_written():
    confirmed = "When I left on 3 June, he refused to pay. Is what he told my family true? I doubt it."
    draft = make_draft([user("My landlord kept my deposit.")], {**PROFILE, "facts_narrative": confirmed}, confirmed=True)
    assert confirmed in draft


# 4. Long conversations.
def test_a_full_interview_does_not_hit_the_message_limit():
    messages = [bot("Hello")]
    for number in range(20):
        messages.append(user(f"My landlord kept my deposit, detail {number}."))
        response = client.post("/api/analyze", json={"messages": messages})
        assert response.status_code == 200
        messages.append(bot(response.json()["assistant_message"]))


# 5. Date formats.
@pytest.mark.parametrize("reply", [
    "5th March 2026", "5th of March 2026", "March 5th, 2026", "05/03/26", "5.3.2026", "5-3-2026",
])
def test_common_date_formats_answer_the_date_question(reply):
    question = EVENT_DATE_FOLLOWUP_PREFIX + "My landlord refused to return my deposit? If you do not know, say 'not known'."
    case = build_case([user("My landlord refused to return my deposit."), bot(question), user(reply)])
    assert case["facts"]["event_date"]["value"] == "5 March 2026"


def test_sept_abbreviation():
    case = build_case([user("My landlord refused to return my deposit on 5 Sept 2026.")])
    assert case["facts"]["event_date"]["value"] == "5 September 2026"


def test_dotted_date_of_another_event_is_not_used():
    question = EVENT_DATE_FOLLOWUP_PREFIX + "My landlord refused to return my deposit? If you do not know, say 'not known'."
    case = build_case([user("My landlord refused to return my deposit."), bot(question),
                       user("On 5.3.2026 I complained to the society")])
    assert case["facts"]["event_date"]["value"] == ""


def test_date_typed_in_the_form_counts_as_complete():
    case = build_case([user("My landlord refused to return my deposit.")], {"event_date": "5th March 2026"})
    assert "event_date" not in {item["key"] for item in case["missing"]}


# 6 and 8. Visitor limit.
def test_fake_forwarded_address_does_not_bypass_the_limit(monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT_PER_MIN", 3)
    body = {"messages": [user("My landlord kept my deposit.")]}
    codes = [client.post("/api/case-file", json=body, headers={
        "cf-connecting-ip": "9.9.9.9", "x-forwarded-for": f"1.1.1.{n}, 9.9.9.9"}).status_code for n in range(4)]
    assert codes == [200, 200, 200, 429]


def test_idle_visitors_are_forgotten(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(main.time, "monotonic", lambda: now[0])
    body = {"messages": [user("My landlord kept my deposit.")]}
    client.post("/api/case-file", json=body, headers={"x-forwarded-for": "1.1.1.1"})
    now[0] += 61
    client.post("/api/case-file", json=body, headers={"x-forwarded-for": "2.2.2.2"})
    assert set(main._recent_posts) == {"2.2.2.2"}


def test_very_large_requests_are_refused():
    body = {"messages": [user("My landlord kept my deposit.")], "profile": {"location": "x" * 1_100_000}}
    assert client.post("/api/case-file", json=body).status_code == 413


# 7 and 10. One case type everywhere.
def test_letter_uses_the_same_case_type_as_the_case_file():
    response = client.post("/api/draft-preview", json={
        "messages": [user("The airline cancelled my flight and refuses to give my money back.")],
        "profile": PROFILE, "confirmed": True, "ai_suggestion": suggestion("consumer")})
    assert "Consumer complaint" in response.json()["draft"]


def test_unsupported_case_is_not_forced_into_a_category(gemini):
    gemini(suggestion("other"))
    messages = [user("I want a divorce and my husband will not leave the house.")]
    data = client.post("/api/analyze", json={"messages": messages}).json()
    rebuilt = client.post("/api/case-file", json={"messages": messages, "ai_suggestion": suggestion("other")}).json()
    assert data["case_file"]["category"] == rebuilt["category"] == "other"


def test_unusable_gemini_category_falls_back_to_the_rules(monkeypatch):
    monkeypatch.setattr(workflow, "_gemini_json",
                        lambda *args, **kwargs: {"category": "nonsense", "story_english": "The user reports."})
    assert workflow.extract_case([user("My landlord kept my deposit.")])["category"] is None


def test_gemini_is_told_what_each_category_means(monkeypatch):
    seen = {}
    monkeypatch.setattr(workflow, "_gemini_json",
                        lambda instruction, payload, max_tokens=800: seen.update(text=instruction))
    workflow.extract_case([user("My landlord kept my deposit.")])
    assert all(f"{category}: " in seen["text"] for category in workflow.CATEGORIES)
    assert "friend, relative or business partner" in seen["text"]  # They were all sorted as "other" once.
