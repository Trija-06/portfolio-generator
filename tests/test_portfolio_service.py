import json
from types import SimpleNamespace

import pytest

import portfolio_service
from portfolio_service import evaluate_portfolio, extract_keywords, generate_portfolio

RESUME = "Alex Morgan\nalex@example.com\nSkills: Python, SQL\nProject: Sales Dashboard using SQL"

MODEL_JSON = {
    "name": "Alex Morgan",
    "headline": "Data Analyst",
    "summary": "I build dashboards.",
    "contact": {"email": "alex@example.com", "phone": "999-INVENTED"},
    "skills": ["Python", "SQL", "Kubernetes"],  # Kubernetes is not in the resume
    "projects": [{"name": "Sales Dashboard", "description": "d", "technologies": ["SQL"], "impact": ""}],
    "experience": [],
    "education": ["BSc Computer Science"],
    "certifications": [],
    "call_to_action": "Let's connect.",
}


def fake_openai(monkeypatch, payload):
    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        def create(self, **kwargs):
            FakeClient.last = kwargs
            message = SimpleNamespace(content=json.dumps(payload))
            return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    import openai
    monkeypatch.setattr(openai, "OpenAI", FakeClient)
    return FakeClient


def test_extract_keywords_removes_common_words():
    words = extract_keywords("Python and machine learning for the role")
    assert {"python", "learning"} <= words
    assert "and" not in words


def test_requires_resume_and_role():
    with pytest.raises(RuntimeError, match="resume"):
        generate_portfolio({"resume_text": "", "target_role": "Analyst"})
    with pytest.raises(RuntimeError, match="role"):
        generate_portfolio({"resume_text": RESUME, "target_role": ""})


def test_missing_api_key_gives_helpful_error(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        generate_portfolio({"resume_text": RESUME, "target_role": "Analyst"})


def test_unknown_provider(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "nope")
    with pytest.raises(RuntimeError, match="AI_PROVIDER"):
        generate_portfolio({"resume_text": RESUME, "target_role": "Analyst"})


def test_generation_builds_portfolio_and_drops_unsupported_claims(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    client = fake_openai(monkeypatch, MODEL_JSON)
    result = generate_portfolio({
        "resume_text": RESUME,
        "target_role": "Data Analyst",
        "job_description": "Python SQL dashboard reporting",
    })
    content = result["content"]
    assert content["name"] == "Alex Morgan"
    assert content["skills"] == ["Python", "SQL"]          # Kubernetes removed
    assert content["contact"] == {"email": "alex@example.com"}  # invented phone removed
    assert content["generation_mode"] == "groq"
    assert result["evaluation"]["job_match_score"] is not None
    assert client.last["model"] == "llama-3.3-70b-versatile"


def test_evaluation_scores_in_range():
    content = {"name": "A", "summary": "s", "skills": ["Python"], "projects": [],
               "education": [], "experience": []}
    result = evaluate_portfolio({"job_description": "Python SQL"}, content)
    assert 0 <= result["completeness_score"] <= 100
    assert result["job_match_score"] == 50
