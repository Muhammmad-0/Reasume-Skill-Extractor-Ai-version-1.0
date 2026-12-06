"""
app.py
Streamlit interface for the AI Resume Skill Extractor.
Run with:  python -m streamlit run app.py
"""

import pandas as pd
import streamlit as st

import ui_components as ui
from experience import career_level, compare_experience, find_experience, format_months
from job_matcher import match_skills
from resume_parser import ResumeError, read_resume
from scoring import calculate_resume_score, get_grade
from skill_extractor import (build_alias_map, build_domain_map, detect_fields,
                             find_skill_mentions, load_model, load_skills_database,
                             model_exists, skills_from_mentions)

st.set_page_config(page_title="AI Resume Skill Extractor", page_icon="📄", layout="wide")


@st.cache_resource  # load the trained model only once
def load_resources():
    skills_db = load_skills_database()
    return load_model(), build_alias_map(skills_db), build_domain_map(skills_db)


def show(html):
    """Display an HTML block built by ui_components (resume text is escaped there)."""
    st.markdown(html, unsafe_allow_html=True)


def safe_cell(value):
    """Stop spreadsheet programs from running a cell that starts with = + - @."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def analyze(uploaded_file, job_text):
    """Read the resume, run the AI, and return everything the screen needs."""
    resume_text = read_resume(uploaded_file.name, uploaded_file.getvalue())
    model, alias_map, domain_of = load_resources()

    resume_mentions = find_skill_mentions(resume_text, model, alias_map)
    candidate = skills_from_mentions(resume_mentions)
    candidate_exp = find_experience(resume_text, resume_mentions)

    job_mentions = find_skill_mentions(job_text, model, alias_map) if job_text.strip() else []
    required = skills_from_mentions(job_mentions)
    required_exp = (find_experience(job_text, job_mentions) if job_mentions
                    else {"per_skill": {}, "overall": None})

    technical, soft = candidate["technical"], candidate["soft"]
    all_skills = technical + soft
    all_required = required["technical"] + required["soft"]
    match = match_skills(all_skills, all_required) if all_required else None

    checks = compare_experience(set(all_skills), candidate_exp, required_exp)
    return {
        # Only the results are kept for the screen. The resume text is NOT stored.
        "filename": uploaded_file.name[:60],
        "technical": technical, "soft": soft,
        "match": match,
        "job_given": bool(job_text.strip()),
        "score": calculate_resume_score(technical, soft, match["percentage"] if match else None),
        "fields": detect_fields(all_skills, domain_of),
        "exp_rows": [(skill, format_months(months)) for skill, months in
                     sorted(candidate_exp["per_skill"].items(), key=lambda kv: -kv[1])],
        "overall_text": format_months(candidate_exp["overall"]) if candidate_exp["overall"] else None,
        "level": career_level(candidate_exp["overall"], candidate_exp["per_skill"]),
        "checks": [(c["skill"], format_months(c["required"]), format_months(c["have"]), c["status"])
                   for c in checks],
        "exp_per_skill": candidate_exp["per_skill"],
    }


def skills_table(r, domain_of):
    rows = []
    for category, skills in (("Technical", r["technical"]), ("Soft", r["soft"])):
        for skill in skills:
            months = r["exp_per_skill"].get(skill)
            rows.append({"Skill": safe_cell(skill), "Category": category,
                         "Field": domain_of.get(skill, ""),
                         "Experience": format_months(months) if months else ""})
    return pd.DataFrame(rows, columns=["Skill", "Category", "Field", "Experience"])


def render_results(r, domain_of):
    show(ui.done_bar_html(r["filename"], r["level"]))
    tab_overview, tab_skills, tab_experience, tab_job = st.tabs(
        ["📊 Overview", "🧠 Skills", "⏱️ Experience", "🎯 Job Match"])
    score, match = r["score"], r["match"]
    total = len(r["technical"]) + len(r["soft"])

    with tab_overview:
        c1, c2, c3 = st.columns([1, 1, 1.4], gap="large")
        with c1:
            show(ui.ring_html(score["score"], "Resume Score", score["label"], score["color"],
                              "out of 100", celebrate=score["score"] >= 80))
        with c2:
            if match:
                label, color = get_grade(match["percentage"])
                show(ui.ring_html(match["percentage"], "Job Match", label, color, "match"))
            else:
                reason = ("No known skills were found in the job description." if r["job_given"]
                          else "Add a job description to see how well this resume matches it.")
                show(ui.card_html("Job Match", f'<div class="muted">{reason}</div>'))
        with c3:
            show(ui.breakdown_html(score["breakdown"]))
        st.write("")
        s1, s2, s3 = st.columns(3, gap="large")
        with s1:
            show(ui.stat_card_html(total, "Total skills found", "🧠", "#EEF2FF"))
        with s2:
            show(ui.stat_card_html(len(r["technical"]), "Technical skills", "💻", "#E7EEFF"))
        with s3:
            show(ui.stat_card_html(len(r["soft"]), "Soft skills", "🤝", "#F0E8FF"))
        if r["fields"]:
            show(ui.section_title_html("Fields Detected"))
            show(ui.card_html("Where this candidate's skills belong", ui.fields_html(r["fields"])))

    with tab_skills:
        if total == 0:
            st.info("No known skills were found in this resume.")
        k1, k2 = st.columns(2, gap="large")
        with k1:
            show(ui.card_html("Technical Skills", ui.chips_html(r["technical"], "tech", domain_of=domain_of)))
        with k2:
            show(ui.card_html("Soft Skills", ui.chips_html(r["soft"], "soft")))
        if total:
            table = skills_table(r, domain_of)
            st.write("")
            with st.expander("View all skills as a table"):
                st.dataframe(table, hide_index=True)
            st.download_button("⬇️ Download skills (CSV)", table.to_csv(index=False).encode("utf-8"),
                               file_name="skills.csv", mime="text/csv")

    with tab_experience:
        show(ui.experience_html(r["exp_rows"], r["overall_text"], r["level"]))
        if r["checks"]:
            st.write("")
            show(ui.experience_check_html(r["checks"]))

    with tab_job:
        if match:
            m1, m2 = st.columns(2, gap="large")
            with m1:
                show(ui.card_html("✅ Matched Skills",
                                  ui.chips_html(match["matched"], "matched", "No matches yet.", domain_of)))
            with m2:
                show(ui.card_html("❌ Missing Skills",
                                  ui.chips_html(match["missing"], "missing", "Nothing missing!")))
            if match["missing"]:
                show(ui.tip_html("Learn or add these skills to improve the match: "
                                 + ", ".join(match["missing"]) + "."))
        else:
            reason = ("No known skills were found in the job description." if r["job_given"]
                      else "Paste a job description on the first screen and analyze again to see matched and missing skills.")
            show(ui.card_html("Job Match", f'<div class="muted">{reason}</div>'))


# ====================== page ======================
db = load_skills_database()
show(ui.css_html())
show(ui.hero_html(len(db["technical_skills"]) + len(db["soft_skills"]), len(db.get("domains", {}))))

# The AI model must be trained once before the app can be used.
if not model_exists():
    st.error("The AI model has not been trained yet. Open a terminal in the "
             "project folder and run:  python train_model.py")
    st.stop()

domain_of = build_domain_map(db)

# ---------- Inputs ----------
st.write("")
left, right = st.columns(2, gap="large")
with left:
    with st.container(border=True, key="upload_box"):
        show(ui.section_title_html("1. Upload Resume"))
        uploaded_file = st.file_uploader("PDF or DOCX, maximum 5 MB", type=["pdf", "docx"])
with right:
    with st.container(border=True, key="job_box"):
        show(ui.section_title_html("2. Job Requirements"))
        job_text = st.text_area(
            "Paste the job description or requirements (optional)",
            height=135, max_chars=10000,
            placeholder="Example: We need a shopkeeper with 3 years of experience in "
                        "inventory management, cash handling and good communication.")

st.write("")
_, middle, _ = st.columns([1, 1, 1])
with middle:
    analyze_clicked = st.button("🔍 Analyze Resume", type="primary")

# ---------- Run the analysis ----------
if analyze_clicked:
    if uploaded_file is None:
        st.warning("Please upload a resume first.")
    else:
        loading = st.empty()
        loading.markdown(ui.skeleton_html(), unsafe_allow_html=True)
        try:
            st.session_state["results"] = analyze(uploaded_file, job_text)
            loading.empty()
        except ResumeError as error:
            loading.empty()
            st.session_state.pop("results", None)
            st.error(str(error))  # safe, friendly message
        except Exception:
            # Never show a stack trace to the user
            loading.empty()
            st.session_state.pop("results", None)
            st.error("An unexpected error occurred. Please try a different file.")

# ---------- Show results (they stay on screen when you click other things) ----------
results = st.session_state.get("results")
if results:
    render_results(results, domain_of)
    st.write("")
    _, middle, _ = st.columns([1, 1, 1])
    with middle:
        if st.button("↺ Clear results"):
            st.session_state.pop("results", None)
            st.rerun()
else:
    show(ui.section_title_html("How it works"))
    show(ui.how_it_works_html())

show(ui.footer_html())
