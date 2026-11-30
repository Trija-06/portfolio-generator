"""Streamlit user interface for the AI Portfolio Builder."""

import html
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from portfolio_service import generate_portfolio
from resume_parser import extract_resume_text

load_dotenv()

st.set_page_config(
    page_title="AI Portfolio Builder",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# A small CSS layer makes the app feel like a product without a separate frontend.
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .block-container { max-width: 1380px; padding-top: 2rem; padding-bottom: 2rem; }
      .hero { padding: 1.7rem 0 1.3rem; }
      .eyebrow { color: #1b7657; letter-spacing: 2px; font-size: .72rem; font-weight: 800; }
      .hero h1 { font-family: Manrope, sans-serif; font-size: clamp(2.2rem, 4vw, 3.6rem); line-height: 1.1; letter-spacing: -1.5px; }
      .hero h1 span { color: #1b7657; }
      .muted { color: #68746d; }
      .metric-card { padding: 1rem; border: 1px solid #dfe7e1; border-radius: 14px; background: #fff; }
      .metric-label { color: #68746d; font-size: .8rem; }
      .metric-value { font-family: Manrope, sans-serif; font-size: 2rem; font-weight: 800; }
      .portfolio-hero { padding: 2rem; background: #153d2f; color: white; border-radius: 14px 14px 0 0; }
      .portfolio-hero h2 { color: white; font-family: Manrope, sans-serif; font-size: 2rem; }
      .portfolio-hero p { color: #e2efe6; }
      .portfolio-section { padding: 1.3rem 1.5rem; border: 1px solid #dfe7e1; border-top: 0; background: white; }
      .skill-pill { display: inline-block; margin: .2rem .3rem .2rem 0; padding: .35rem .7rem; border: 1px solid #dfe7e1; border-radius: 30px; background: #f7faf7; font-size: .85rem; }
      div[data-testid="stForm"] { border: 1px solid #dfe7e1; border-radius: 14px; padding: 1.2rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


def safe(value: str) -> str:
    """Escape text before placing it into HTML."""
    return html.escape(str(value or ""))


def contact_line(content: dict) -> str:
    """Join the contact details found in the resume into one line."""
    return "  ·  ".join(v for v in (content.get("contact") or {}).values() if v)


def build_portfolio_html(content: dict, name: str) -> str:
    """Create a standalone HTML file from generated portfolio content."""
    skills_html = "".join(
        f'<span class="skill">{safe(skill)}</span>'
        for skill in content.get("skills", [])
    )
    projects_html = ""
    for project in content.get("projects", []):
        technologies = ", ".join(project.get("technologies", []))
        projects_html += (
            f"<article><h3>{safe(project.get('name', 'Project'))}</h3>"
            f"<p>{safe(project.get('description', ''))}</p>"
            f"<p><b>Technologies:</b> {safe(technologies)}</p>"
            f"<p><b>Impact:</b> {safe(project.get('impact', 'Not specified'))}</p></article>"
        )
    if not projects_html:
        projects_html = "<p>Projects will be added here.</p>"

    def list_html(items: list[str]) -> str:
        if not items:
            return "<p>Not added yet.</p>"
        return "<ul>" + "".join(f"<li>{safe(item)}</li>" for item in items) + "</ul>"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe(name)} — Portfolio</title>
<style>
body{{margin:0;font:16px/1.7 Arial,sans-serif;color:#17211d;background:#fff}}
.hero{{padding:55px 9%;background:#153d2f;color:#fff}}.hero h1{{font-size:42px;color:#fff}}
.hero p{{max-width:850px;color:#e2efe6}}main{{max-width:1000px;margin:auto}}
section{{padding:25px 9%;border-bottom:1px solid #dfe7e1}}
h2{{color:#1b7657}}article{{padding:12px 0;border-bottom:1px solid #edf1ed}}
.skill{{display:inline-block;border:1px solid #dfe7e1;border-radius:20px;padding:5px 12px;margin:4px}}
</style></head><body><header class="hero">
<p>PERSONAL PORTFOLIO</p><h1>{safe(name or "Your Name")}</h1>
<h2 style="color:#a9ddbd">{safe(content.get("headline", ""))}</h2>
<p>{safe(content.get("summary", ""))}</p><p>{safe(content.get("call_to_action", ""))}</p>
<p>{safe(contact_line(content))}</p>
</header><main>
<section><h2>Skills</h2>{skills_html or "No skills added yet."}</section>
<section><h2>Projects</h2>{projects_html}</section>
<section><h2>Experience</h2>{list_html(content.get("experience", []))}</section>
<section><h2>Education</h2>{list_html(content.get("education", []))}</section>
<section><h2>Certifications</h2>{list_html(content.get("certifications", []))}</section>
</main></body></html>"""



def render_portfolio_preview(content: dict, name: str) -> None:
    """Render the entire preview as one self-contained HTML document."""
    skills_html = "".join(
        f'<span class="skill-pill">{safe(skill)}</span>'
        for skill in content.get("skills", [])
    ) or '<p class="muted">No skills added yet.</p>'

    project_cards = []
    for project in content.get("projects", []):
        technologies = ", ".join(project.get("technologies", []))
        impact_html = (
            f'<p class="meta"><b>Impact:</b> {safe(project.get("impact", ""))}</p>'
            if project.get("impact") else ""
        )
        technologies_html = (
            f'<p class="meta"><b>Technologies:</b> {safe(technologies)}</p>'
            if technologies else ""
        )
        project_cards.append(
            f'<article class="project-card">'
            f'<h4>{safe(project.get("name", "Project"))}</h4>'
            f'<p>{safe(project.get("description", ""))}</p>'
            f'{technologies_html}{impact_html}</article>'
        )
    projects_html = "".join(project_cards) or '<p class="muted">Add a project to show it here.</p>'

    def section_list(title: str, key: str) -> str:
        items = content.get(key, [])
        body = (
            "".join(f"<li>{safe(item)}</li>" for item in items)
            if items else '<li class="muted">Not added yet.</li>'
        )
        return f'<section class="section"><h3>{title}</h3><ul>{body}</ul></section>'

    preview_html = f"""
    <div class="portfolio-shell">
      <header class="portfolio-hero">
        <p class="eyebrow">PERSONAL PORTFOLIO</p>
        <h2>{safe(name or "Your Name")}</h2>
        <p class="headline">{safe(content.get("headline", ""))}</p>
        <p class="summary">{safe(content.get("summary", ""))}</p>
        <p class="cta">{safe(content.get("call_to_action", ""))}</p>
        <p class="cta">{safe(contact_line(content))}</p>
      </header>
      <section class="section"><h3>Skills</h3><div class="skills">{skills_html}</div></section>
      <section class="section"><h3>Selected projects</h3>{projects_html}</section>
      {section_list("Experience", "experience")}
      {section_list("Education", "education")}
      {section_list("Certifications", "certifications")}
    </div>
    """

    st.markdown(
        """
        <style>
        .portfolio-shell {
          background: #ffffff !important;
          color: #17211d !important;
          border: 1px solid #dfe7e1;
          border-radius: 14px;
          overflow: hidden;
          font-family: Arial, sans-serif;
        }
        .portfolio-shell * { box-sizing: border-box; }
        .portfolio-shell .portfolio-hero {
          display: block;
          background: #153d2f !important;
          color: #ffffff !important;
          padding: 28px 26px;
        }
        .portfolio-shell .eyebrow {
          color: #a9ddbd !important;
          font-size: 11px;
          font-weight: 800;
          letter-spacing: 2px;
          margin: 0 0 18px;
        }
        .portfolio-shell .portfolio-hero h2 {
          color: #ffffff !important;
          font-size: 30px;
          line-height: 1.2;
          margin: 0 0 14px;
        }
        .portfolio-shell .portfolio-hero p {
          color: #e2efe6 !important;
          line-height: 1.65;
        }
        .portfolio-shell .portfolio-hero .headline {
          color: #ffffff !important;
          font-weight: 700;
          margin-bottom: 12px;
        }
        .portfolio-shell .portfolio-hero .cta { margin-bottom: 0; }
        .portfolio-shell .section {
          display: block;
          background: #ffffff !important;
          color: #17211d !important;
          padding: 22px 25px;
          border-top: 1px solid #e5ebe6;
        }
        .portfolio-shell .section h3 {
          color: #1b7657 !important;
          background: transparent !important;
          font-size: 18px;
          margin: 0 0 14px;
        }
        .portfolio-shell .section p,
        .portfolio-shell .section li {
          color: #4d5b52 !important;
          line-height: 1.65;
          font-size: 13px;
        }
        .portfolio-shell .section ul { padding-left: 20px; margin-bottom: 0; }
        .portfolio-shell .skills { display: flex; flex-wrap: wrap; gap: 7px; }
        .portfolio-shell .skill-pill {
          display: inline-block;
          color: #14563f !important;
          background: #eaf5ee !important;
          border: 1px solid #d1e8d8;
          border-radius: 20px;
          padding: 6px 10px;
          font-size: 12px;
        }
        .portfolio-shell .project-card {
          background: #f8faf8 !important;
          border: 1px solid #e4ebe5;
          border-radius: 10px;
          padding: 14px;
          margin: 10px 0;
        }
        .portfolio-shell .project-card h4 {
          color: #17211d !important;
          font-size: 14px;
          margin: 0 0 7px;
        }
        .portfolio-shell .project-card p { margin: 5px 0; }
        .portfolio-shell .project-card .meta { font-size: 11px; }
        .portfolio-shell .muted { color: #68746d !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(preview_html, unsafe_allow_html=True)



st.markdown(
    """
    <div class="hero">
      <p class="eyebrow">GENAI PROJECT · PORTFOLIO INTELLIGENCE</p>
      <h1>Your resume in. Your <span>portfolio</span> out.</h1>
      <p class="muted">Upload your resume, say which role you want, paste the job description. That's all.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("About this app")
    st.write("Built with Python and Streamlit. A free hosted GenAI model (Groq by default) reads your resume and writes the portfolio.")
    st.caption("The job-match percentage is a keyword-overlap estimate, not a hiring prediction.")

left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Your inputs")
    uploaded_resume = st.file_uploader("1 · Upload resume (PDF, DOCX or TXT)", type=["txt", "pdf", "docx"])
    extracted = ""
    if uploaded_resume is not None:
        try:
            if uploaded_resume.size > 5 * 1024 * 1024:
                st.error("Resume file must be 5 MB or smaller.")
            else:
                extracted = extract_resume_text(uploaded_resume.name, uploaded_resume.getvalue())
                if extracted:
                    st.success(f"Read {uploaded_resume.name}. You can edit the text below.")
                else:
                    st.warning("No text found. This may be a scanned PDF - paste the text below instead.")
        except ValueError as error:
            st.error(str(error))
        except Exception:
            st.error("Could not read this file. Try a text-based PDF, DOCX, or TXT.")

    with st.form("portfolio_form"):
        # Keying by the uploaded file makes the box refresh when a new file is chosen.
        resume_text = st.text_area(
            "Resume text (or paste it here)",
            value=extracted,
            key=f"resume_text_{uploaded_resume.file_id if uploaded_resume else 'none'}",
            height=220,
        )
        target_role = st.text_input("2 · Job role you are applying for", placeholder="e.g. Machine Learning Engineer")
        job_description = st.text_area(
            "3 · Job description",
            placeholder="Paste the job description here.",
            height=200,
        )
        submitted = st.form_submit_button("Generate my portfolio →", type="primary", use_container_width=True)

with right:
    st.subheader("Your results")
    if submitted:
        profile = {
            "resume_text": resume_text,
            "target_role": target_role,
            "job_description": job_description,
        }
        with st.spinner("Reading your resume and building your portfolio..."):
            try:
                st.session_state["portfolio_result"] = generate_portfolio(profile)
                st.session_state["generation_error"] = None
            except RuntimeError as error:
                st.session_state["generation_error"] = str(error)

    result = st.session_state.get("portfolio_result")
    generation_error = st.session_state.get("generation_error")

    if generation_error:
        st.error(generation_error)
    elif not result:
        st.info("Add your resume, role and job description, then click **Generate my portfolio**.")
    else:
        content = result["content"]
        evaluation = result["evaluation"]
        provider_name = (content.get("generation_mode") or "GenAI").upper()
        model_name = content.get("generation_model", "")
        st.caption(f"Generated with {provider_name}" + (f" · {model_name}" if model_name else ""))

        score_col1, score_col2 = st.columns(2)
        with score_col1:
            st.metric("Portfolio completeness", f'{evaluation["completeness_score"]}%')
            st.progress(evaluation["completeness_score"] / 100)
        with score_col2:
            match_score = evaluation["job_match_score"]
            st.metric("Job keyword match", "N/A" if match_score is None else f"{match_score}%")
            st.progress((match_score or 0) / 100)

        st.subheader("Improvement suggestions")
        for suggestion in evaluation["suggestions"]:
            st.markdown(f"- {suggestion}")

        if evaluation["matched_keywords"]:
            st.caption("Matched keywords: " + ", ".join(evaluation["matched_keywords"]))
        st.caption(evaluation["score_note"])

        st.divider()
        st.subheader("Portfolio preview")
        render_portfolio_preview(content, content.get("name", ""))

        st.download_button(
            "Download portfolio as HTML",
            data=build_portfolio_html(content, content.get("name", "")),
            file_name="my-portfolio.html",
            mime="text/html",
            use_container_width=True,
        )

st.divider()
st.caption("Built for learning. Review generated copy and verify every claim before publishing.")
