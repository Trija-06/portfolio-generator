"""Portfolio generation and evaluation.

The user supplies only three things: resume text, a target role and a job
description. The GenAI model reads the resume and builds the whole portfolio
(name, summary, skills, projects, experience, education...). Keep this module
independent of Streamlit so it is easy to test and reuse.
"""

import json
import os
import re
from typing import Any

# Every provider here speaks the OpenAI chat API, so one client works for all.
# Groq is the default: free tier, no credit card, very fast.
PROVIDERS = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
        "default_model": "llama-3.3-70b-versatile",
        "signup": "https://console.groq.com/keys",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-2.5-flash",
        "signup": "https://aistudio.google.com/apikey",
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "key_env": None,
        "model_env": "OLLAMA_MODEL",
        "default_model": "llama3.2",
        "signup": None,
    },
}

# Free tiers limit tokens per minute, so very long inputs are trimmed.
MAX_RESUME_CHARS = 12000
MAX_JD_CHARS = 5000

STOP_WORDS = {
    "and", "the", "with", "for", "from", "that", "this", "your", "you", "are",
    "was", "were", "will", "have", "has", "had", "into", "using", "use", "our",
    "their", "they", "them", "job", "role", "work", "experience", "skills",
    "ability", "good", "about", "who", "what", "when", "where", "how",
    "a", "an", "to", "of", "in", "on", "at", "by", "as", "or", "is", "be",
}

SYSTEM_PROMPT = """
You build a professional portfolio from a candidate's resume, tailored to a
target role and job description.

Rules:
- Use ONLY facts found in the resume. Never invent employers, dates, awards,
  credentials, numbers, projects or results. Leave a field empty if the resume
  does not contain it.
- Tailor wording and ordering to the target role and job description: put the
  most relevant skills and projects first and use the job's terminology only
  where the resume truly supports it.
- Write the summary in the first person, 2-3 sentences, no hype.

Return ONLY valid JSON with exactly these keys:
name (string, the candidate's name from the resume),
headline (string),
summary (string),
contact (object with optional email, phone, linkedin, github, location strings),
skills (array of strings),
projects (array of objects: name, description, technologies array, impact string),
experience (array of strings, e.g. "Role, Company, dates: one-line achievement"),
education (array of strings),
certifications (array of strings),
call_to_action (string).
"""


def split_items(value: Any) -> list[str]:
    """Split comma/newline-separated text into a list without blank items."""
    if isinstance(value, list):
        items = value
    else:
        items = re.split(r"[,\n;]+", str(value or ""))
    return [str(item).strip() for item in items if str(item).strip()]


def extract_keywords(text: str) -> set[str]:
    """Get useful words for a simple job-description comparison."""
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}", (text or "").lower())
    return {
        word.strip(".-")
        for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def _get_provider() -> tuple[str, dict[str, Any]]:
    name = os.getenv("AI_PROVIDER", "groq").strip().lower()
    if name not in PROVIDERS:
        raise RuntimeError(
            f"AI_PROVIDER must be one of: {', '.join(PROVIDERS)}. Got '{name}'."
        )
    return name, PROVIDERS[name]


def _call_model(profile: dict[str, Any]) -> dict[str, Any]:
    """Ask the configured OpenAI-compatible provider to build the portfolio JSON."""
    from openai import OpenAI

    name, cfg = _get_provider()
    api_key = "ollama"
    if cfg["key_env"]:
        api_key = os.getenv(cfg["key_env"], "").strip()
        if not api_key:
            raise RuntimeError(
                f"{cfg['key_env']} is missing. Get a free key at {cfg['signup']} "
                "and put it in your .env file."
            )
    model = os.getenv(cfg["model_env"], "").strip() or cfg["default_model"]

    user_message = (
        f"TARGET ROLE:\n{profile['target_role']}\n\n"
        f"JOB DESCRIPTION:\n{profile['job_description'][:MAX_JD_CHARS]}\n\n"
        f"RESUME:\n{profile['resume_text'][:MAX_RESUME_CHARS]}"
    )
    client = OpenAI(api_key=api_key, base_url=cfg["base_url"], timeout=60, max_retries=1)
    response = client.chat.completions.create(
        model=model,
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )
    content = json.loads(response.choices[0].message.content or "{}")
    if not isinstance(content, dict):
        raise ValueError("The model returned JSON in an unexpected format.")
    content["generation_mode"] = name
    content["generation_model"] = model
    return content


def _clean_content(raw: dict[str, Any], resume_text: str) -> dict[str, Any]:
    """Normalise the model output and drop skills that are not in the resume."""
    resume_lower = resume_text.lower()

    skills = [s for s in split_items(raw.get("skills")) if s.lower() in resume_lower]

    projects = []
    for index, project in enumerate(raw.get("projects") or [], start=1):
        if isinstance(project, str):
            project = {"name": project}
        if not isinstance(project, dict):
            continue
        pname = str(project.get("name") or f"Project {index}").strip()
        projects.append({
            "name": pname,
            "description": str(project.get("description") or "").strip(),
            "technologies": split_items(project.get("technologies")),
            "impact": str(project.get("impact") or "").strip(),
        })

    contact = raw.get("contact") if isinstance(raw.get("contact"), dict) else {}
    contact = {
        key: str(value).strip()
        for key, value in contact.items()
        if value and str(value).strip() and str(value).strip().lower() in resume_lower
    }

    return {
        "name": str(raw.get("name") or "").strip(),
        "headline": str(raw.get("headline") or "").strip(),
        "summary": str(raw.get("summary") or "").strip(),
        "contact": contact,
        "skills": skills,
        "projects": projects,
        "experience": split_items(raw.get("experience")),
        "education": split_items(raw.get("education")),
        "certifications": split_items(raw.get("certifications")),
        "call_to_action": str(raw.get("call_to_action") or "").strip(),
        "generation_mode": raw.get("generation_mode", ""),
        "generation_model": raw.get("generation_model", ""),
    }


def evaluate_portfolio(
    profile: dict[str, Any], content: dict[str, Any]
) -> dict[str, Any]:
    """Calculate transparent completeness and job keyword-overlap scores."""
    checks = {
        "Name found in resume": bool((content.get("name") or "").strip()),
        "Professional summary": bool((content.get("summary") or "").strip()),
        "At least one skill": bool(content.get("skills")),
        "At least one project": bool(content.get("projects")),
        "Education found": bool(content.get("education")),
        "Experience found": bool(content.get("experience")),
    }
    completeness = round(sum(checks.values()) / len(checks) * 100)

    project_text = " ".join(
        f"{project.get('name', '')} {project.get('description', '')} "
        f"{' '.join(project.get('technologies', []))}"
        for project in content.get("projects", [])
    )
    portfolio_text = " ".join([
        content.get("headline", ""),
        content.get("summary", ""),
        " ".join(content.get("skills", [])),
        project_text,
        " ".join(content.get("experience", [])),
    ])

    job_keywords = extract_keywords(profile.get("job_description", ""))
    portfolio_keywords = extract_keywords(portfolio_text)
    matched = sorted(job_keywords & portfolio_keywords)
    missing = sorted(job_keywords - portfolio_keywords)
    match_score = (
        round(len(matched) / len(job_keywords) * 100) if job_keywords else None
    )

    suggestions = []
    if not content.get("projects"):
        suggestions.append("Your resume shows no projects. Add at least one with its problem, approach and result.")
    elif not any(project.get("impact") for project in content.get("projects", [])):
        suggestions.append("Add a truthful, measurable result to your projects on your resume.")
    if not content.get("experience"):
        suggestions.append("No experience found. Add internships, volunteering or freelance work if you have any.")
    if not content.get("education"):
        suggestions.append("Add your degree or relevant education to your resume.")
    if job_keywords and missing:
        suggestions.append(
            "Job-description terms missing from your portfolio (add evidence only if truthful): "
            + ", ".join(missing[:8]) + "."
        )
    suggestions.append("Proofread all generated content and verify every claim before publishing.")

    return {
        "completeness_score": completeness,
        "job_match_score": match_score,
        "matched_keywords": matched[:20],
        "missing_keywords": missing[:20],
        "checks": checks,
        "suggestions": suggestions,
        "score_note": (
            "Keyword overlap is a rough estimate, not a hiring prediction or "
            "a measure of candidate quality."
        ),
    }


def generate_portfolio(profile: dict[str, Any]) -> dict[str, Any]:
    """Build a portfolio from resume_text, target_role and job_description.

    Raises RuntimeError with a friendly message on any configuration or
    provider failure.
    """
    profile = {
        "resume_text": (profile.get("resume_text") or "").strip(),
        "target_role": (profile.get("target_role") or "").strip(),
        "job_description": (profile.get("job_description") or "").strip(),
    }
    if not profile["resume_text"]:
        raise RuntimeError("Please upload or paste your resume first.")
    if not profile["target_role"]:
        raise RuntimeError("Please enter the job role you are applying for.")

    name, cfg = _get_provider()
    try:
        raw = _call_model(profile)
    except RuntimeError:
        raise
    except Exception as error:
        if name == "ollama":
            hint = "Start Ollama and run `ollama pull llama3.2`."
        else:
            hint = (
                f"Check {cfg['key_env']} in .env, your internet connection, and "
                "that you have not hit the free-tier rate limit (wait a minute and retry)."
            )
        raise RuntimeError(f"The {name} request failed. {hint} Details: {error}") from error

    content = _clean_content(raw, profile["resume_text"])
    return {
        "content": content,
        "evaluation": evaluate_portfolio(profile, content),
        "profile": profile,
    }
