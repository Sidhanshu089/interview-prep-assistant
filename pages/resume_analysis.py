"""
pages/resume_analysis.py
Step 1: Upload resume → extract text → identify skills → show profile.
"""

import streamlit as st
from utils.resume_analyzer import analyze_resume, extract_text
from utils.question_generator import generate_technical_questions, get_hr_questions
from utils.database import create_session, save_questions
from utils.session import reset_session


def render():
    st.markdown("## 📄 Resume Analysis")
    st.markdown("Upload your resume to receive a personalized interview preparation experience.")

    # ── Already analyzed ───────────────────────────────────────────────────────
    if st.session_state.get("resume_analyzed"):
        _show_profile()
        st.markdown("---")
        if st.button("🔄 Analyze a different resume", type="secondary"):
            reset_session()
            st.rerun()
        return

    # ── Upload form ────────────────────────────────────────────────────────────
    tab_upload, tab_paste = st.tabs(["📁 Upload File", "📝 Paste Text"])

    with tab_upload:
        uploaded = st.file_uploader(
            "Drop your resume here",
            type=["pdf", "docx", "txt"],
            help="Supports PDF, DOCX, and plain text files",
        )
        if uploaded:
            with st.spinner("Reading file..."):
                try:
                    text = extract_text(uploaded)
                    st.session_state["resume_text"] = text
                    st.success(f"✅ File read — {len(text.split())} words extracted")
                    with st.expander("Preview extracted text"):
                        st.text(text[:1500] + ("..." if len(text) > 1500 else ""))
                except Exception as e:
                    st.error(f"Could not read file: {e}")

    with tab_paste:
        pasted = st.text_area(
            "Paste your resume content here",
            height=260,
            placeholder="Paste your full resume text...",
        )
        if pasted.strip():
            st.session_state["resume_text"] = pasted

    # ── Analyze button ─────────────────────────────────────────────────────────
    text = st.session_state.get("resume_text", "").strip()
    if not text:
        st.info("Upload a file or paste your resume above to begin.")
        return

    st.markdown("---")
    if st.button("🚀 Analyze Resume", type="primary", use_container_width=True):
        _run_analysis(text)


def _run_analysis(text: str):
    progress_bar = st.progress(0, text="Starting analysis...")

    # Step 1 — Extract
    progress_bar.progress(15, text="🔍 Extracting text and sentences...")
    import time; time.sleep(0.3)

    # Step 2 — NLP
    progress_bar.progress(40, text="🧠 Running NLP skill identification...")
    profile = analyze_resume(text)
    time.sleep(0.3)

    # Step 3 — Questions
    progress_bar.progress(65, text="💡 Generating personalized questions...")
    tech_qs = generate_technical_questions(profile.skills, max_per_skill=2, total_max=12)
    hr_qs   = get_hr_questions()
    time.sleep(0.3)

    # Step 4 — Save to DB
    progress_bar.progress(85, text="💾 Saving to database...")
    session_id = create_session(profile.candidate_name, profile.skills, text)
    save_questions(session_id, tech_qs + hr_qs)

    # Step 5 — Session state
    progress_bar.progress(100, text="✅ Done!")
    st.session_state.update({
        "resume_analyzed":    True,
        "candidate_name":     profile.candidate_name,
        "candidate_title":    profile.candidate_title,
        "identified_skills":  profile.skills,
        "experience_summary": profile.experience_summary,
        "technical_questions": tech_qs,
        "hr_questions":        hr_qs,
        "session_id":          session_id,
    })
    time.sleep(0.4)
    st.rerun()


def _show_profile():
    skills  = st.session_state.get("identified_skills", [])
    name    = st.session_state.get("candidate_name", "")
    title   = st.session_state.get("candidate_title", "")
    summary = st.session_state.get("experience_summary", "")
    tech_qs = st.session_state.get("technical_questions", [])
    hr_qs   = st.session_state.get("hr_questions", [])

    # Hero banner
    st.markdown(f"""
    <div class="hero-banner">
      <h2>👋 Hi, {name}!</h2>
      <p>{title}</p>
    </div>
    """, unsafe_allow_html=True)

    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Skills found", len(skills))
    col2.metric("Tech questions", len(tech_qs))
    col3.metric("HR questions", len(hr_qs))
    col4.metric("Total questions", len(tech_qs) + len(hr_qs))

    st.markdown("---")

    # Skills
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown("#### 🛠️ Identified Skills")
        if skills:
            badges = "".join(f'<span class="skill-badge">{s}</span>' for s in skills)
            st.markdown(f'<div style="margin: 8px 0 16px;">{badges}</div>', unsafe_allow_html=True)

            # Group by category
            categories = {
                "Languages": ["Python", "Java", "JavaScript", "C++", "R", "Go", "Kotlin"],
                "ML / AI":   ["Machine Learning", "Deep Learning", "NLP", "Computer Vision",
                               "TensorFlow", "PyTorch", "scikit-learn"],
                "Data":      ["pandas", "NumPy", "SQL", "NoSQL", "Spark", "Hadoop"],
                "Web / API": ["Django", "Flask", "FastAPI", "React", "REST API", "HTML/CSS"],
                "CS Core":   ["Data Structures", "Algorithms", "OOP", "DBMS", "System Design"],
                "DevOps":    ["Docker", "Kubernetes", "AWS", "Azure", "Git", "CI/CD"],
            }
            matched: dict[str, list[str]] = {}
            for cat, cat_skills in categories.items():
                found = [s for s in skills if s in cat_skills]
                if found:
                    matched[cat] = found

            if matched:
                st.markdown("**Skill categories:**")
                for cat, cat_skills in matched.items():
                    st.markdown(f"- **{cat}:** {', '.join(cat_skills)}")
        else:
            st.warning("No skills identified. Make sure your resume lists technologies clearly.")

    with col_right:
        st.markdown("#### 📋 Experience Summary")
        if summary:
            st.markdown(f'<div class="prep-card" style="font-size:14px; line-height:1.7;">{summary}</div>',
                        unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 📝 Generated Questions Preview")

    q_col1, q_col2 = st.columns(2)
    with q_col1:
        st.markdown("**Technical questions**")
        for i, q in enumerate(tech_qs[:4], 1):
            badge_color = {"technical": "#E6F1FB", "conceptual": "#EEEDFE", "project": "#E1F5EE"}.get(q["type"], "#f5f5f5")
            text_color  = {"technical": "#0C447C", "conceptual": "#3C3489", "project": "#085041"}.get(q["type"], "#333")
            st.markdown(f"""
            <div class="q-block">
              <span class="q-type-badge" style="background:{badge_color}; color:{text_color};">{q['type']} · {q['skill']}</span>
              <div style="font-size:14px; line-height:1.5;">{q['text']}</div>
            </div>
            """, unsafe_allow_html=True)

    with q_col2:
        st.markdown("**HR questions**")
        for i, q in enumerate(hr_qs[:4], 1):
            st.markdown(f"""
            <div class="q-block">
              <span class="q-type-badge" style="background:#E1F5EE; color:#085041;">behavioral · {q['skill']}</span>
              <div style="font-size:14px; line-height:1.5;">{q['text']}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("🧠 Start Technical Practice →", type="primary", use_container_width=True):
            st.session_state["_nav"] = "technical"
            # Can't directly navigate; user clicks sidebar
            st.info("Click '🧠 Technical Practice' in the sidebar to begin.")
    with col_b:
        if st.button("🤝 Start HR Round →", use_container_width=True):
            st.info("Click '🤝 HR Round' in the sidebar to begin.")
