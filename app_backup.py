"""
AI Interview Preparation Assistant
Main entry point — run with: streamlit run app.py
"""

import streamlit as st
from utils.database import init_db
from utils.session import init_session

st.set_page_config(
    page_title="Interview Prep Assistant",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
# CSS BLOCK DISABLED FOR DEBUGGING
pass

# ── Bootstrap ─────────────────────────────────────────────────────────────────
init_db()
init_session()

# ── Sidebar navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 💼 Interview Prep")
    st.markdown("---")

    page = st.radio(
        "Navigate",
        ["📄 Resume Analysis", "🧠 Technical Practice", "🤝 HR Round", "📊 Dashboard"],
        label_visibility="collapsed",
    )

    st.markdown("---")

    if st.session_state.get("resume_analyzed"):
        st.success("✅ Resume analyzed")
        skills = st.session_state.get("identified_skills", [])
        if skills:
            st.markdown("**Top skills:**")
            for s in skills[:6]:
                st.markdown(f"• {s}")
            if len(skills) > 6:
                st.caption(f"+ {len(skills)-6} more")
    else:
        st.info("Upload your resume to begin")

    st.markdown("---")
    answered = len(st.session_state.get("answers", {}))
    scores   = list(st.session_state.get("scores", {}).values())
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    col1, col2 = st.columns(2)
    col1.metric("Answered", answered)
    col2.metric("Avg score", f"{avg_score}/10" if avg_score else "—")

# ── Page router ───────────────────────────────────────────────────────────────
if page == "📄 Resume Analysis":
    from pages.resume_analysis import render
    render()
elif page == "🧠 Technical Practice":
    from pages.technical_practice import render
    render()
elif page == "🤝 HR Round":
    from pages.hr_round import render
    render()
elif page == "📊 Dashboard":
    from pages.dashboard import render
    render()
