"""Streamlit UI.  Run: streamlit run app.py"""
import json
import os

import streamlit as st

from career_gen import llm
from career_gen.export import to_markdown
from career_gen.pipeline import build_analysis, run
from career_gen.resume_parser import extract_text
from career_gen.skills import roles
from career_gen.validator import validate

st.set_page_config(page_title="Career Content Generator", page_icon="🎯", layout="wide")
st.title("🎯 AI Career Content Generator")
st.caption("Summary, skill gaps, learning path and interview prep, generated from one shared analysis so they stay consistent.")

has_key = bool(os.getenv("ANTHROPIC_API_KEY"))

with st.sidebar:
    st.header("Your profile")
    name = st.text_input("Name")
    role = st.selectbox("Target role", roles() + ["Custom role..."])
    custom_skills = None
    if role == "Custom role...":
        role = st.text_input("Custom role title", "Robotics Engineer")
        custom_skills = st.text_input("Skills this role needs (comma-separated)", "python, linux, c++").split(",")
    interests = st.text_input("Academic interests", "machine learning, algorithms")
    goals = st.text_area("Career goals", "Land an AI/ML engineering role at a product company.")
    up = st.file_uploader("Resume (PDF / DOCX / TXT)", type=["pdf", "docx", "txt"])
    skills_text = st.text_area("Skills, coursework, projects", "Python, SQL, discrete mathematics, built an NLP app with Streamlit", height=120)
    use_llm = st.toggle("Use LLM", value=has_key, help="Off = template mode, no API key needed.")
    if use_llm and not has_key:
        st.warning("Set ANTHROPIC_API_KEY first.")
    go = st.button("Generate", type="primary", use_container_width=True)

if go:
    text = skills_text
    if up is not None:
        try:
            text += "\n" + extract_text(up.getvalue(), up.name)
        except Exception as e:
            st.error(f"Could not read resume: {e}")
            st.stop()
    profile = {"name": name, "target_role": role, "interests": interests, "goals": goals}
    analysis = build_analysis(text, role, custom_skills)
    with st.spinner("Generating..."):
        try:
            data, issues = run(profile, analysis, use_llm and has_key)
        except Exception as e:
            st.error(f"Generation failed: {e}")
            st.stop()
    st.session_state.update(profile=profile, analysis=analysis, data=data, issues=issues)

if "data" not in st.session_state:
    st.info("Fill in the sidebar and click Generate.")
    st.stop()

profile, analysis, data = st.session_state.profile, st.session_state.analysis, st.session_state.data
issues = validate(data, analysis, profile["target_role"])

m1, m2, m3 = st.columns(3)
m1.metric("Role match", f"{analysis['score']}%")
m2.metric("Skills matched", len(analysis["matched"]))
m3.metric("Gaps", len(analysis["missing"]))
st.progress(analysis["score"] / 100)
if issues:
    st.warning("Consistency issues: " + "; ".join(issues))
else:
    st.success("Consistent: summary, gap report, learning path and interview prep agree.")


def regen(section: str):
    if not (os.getenv("ANTHROPIC_API_KEY")):
        st.error("Regeneration needs ANTHROPIC_API_KEY.")
        return
    with st.spinner(f"Regenerating {section}..."):
        st.session_state.data = llm.regenerate_section(section, profile, analysis, data)
    st.rerun()


t1, t2, t3, t4 = st.tabs(["Summary", "Skill gaps", "Learning path", "Interview prep"])
with t1:
    st.write(data["summary"])
    st.caption("Matched skills: " + (", ".join(analysis["matched"]) or "none"))
    st.button("Regenerate summary", on_click=regen, args=("summary",))
with t2:
    for g in data["gap_report"]:
        icon = {"High": "🔴", "Medium": "🟠", "Low": "🟡"}.get(g["priority"], "⚪")
        st.markdown(f"{icon} **{g['skill']}** ({g['priority']})  \n{g['why_it_matters']}")
    if not data["gap_report"]:
        st.success("No gaps found for this role.")
    st.button("Regenerate gap report", on_click=regen, args=("gap_report",))
with t3:
    total = sum(p["weeks"] for p in data["learning_path"])
    st.caption(f"Estimated total: ~{total} weeks if done sequentially")
    for i, p in enumerate(data["learning_path"], 1):
        st.markdown(f"**{i}. {p['skill']}**: {p['course']} ({p['provider']}, ~{p['weeks']} wks)  \n🛠 {p['project']}")
    st.button("Regenerate learning path", on_click=regen, args=("learning_path",))
with t4:
    for q in data["interview"]:
        with st.expander(f"{q['question']}  ·  {q['tests_skill']}"):
            st.write(q["sample_answer"])
    st.button("Regenerate interview prep", on_click=regen, args=("interview",))

st.divider()
c1, c2 = st.columns(2)
c1.download_button("Download Markdown", to_markdown(profile, analysis, data), "career_profile.md")
c2.download_button("Download JSON", json.dumps({"profile": profile, "analysis": analysis, "content": data}, indent=2), "career_profile.json")
