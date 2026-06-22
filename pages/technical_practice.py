"""
pages/technical_practice.py
Interactive technical interview practice with AI-powered evaluation.
"""

import streamlit as st
from utils.evaluator import evaluate_answer
from utils.database import save_answer, get_answer_for_question


def render():
    st.markdown("## 🧠 Technical Practice")

    if not st.session_state.get("resume_analyzed"):
        st.warning("⚠️ Please upload your resume first to get personalized questions.")
        return

    questions = st.session_state.get("technical_questions", [])
    if not questions:
        st.error("No questions generated. Please re-analyze your resume.")
        return

    # ── Controls row ───────────────────────────────────────────────────────────
    col_filter, col_progress = st.columns([3, 2])

    with col_filter:
        types_available = ["All"] + sorted(set(q["type"] for q in questions))
        current_filter = st.selectbox("Filter by type", types_available,
                                      key="q_type_filter", label_visibility="collapsed")

    with col_progress:
        answered_ids = set(st.session_state.get("answers", {}).keys())
        q_ids = [q["id"] for q in questions]
        done = len([qid for qid in q_ids if qid in answered_ids])
        st.markdown(
            f"<div style='text-align:right; padding-top:6px; font-size:14px; color:#534ab7;'>"
            f"<strong>{done}/{len(questions)}</strong> questions answered</div>",
            unsafe_allow_html=True,
        )
        st.progress(done / len(questions) if questions else 0)

    # ── Filter questions ───────────────────────────────────────────────────────
    filtered = questions if current_filter == "All" else [
        q for q in questions if q["type"] == current_filter
    ]

    # ── Skill filter pills ─────────────────────────────────────────────────────
    skills_available = sorted(set(q["skill"] for q in filtered))
    selected_skill = st.radio(
        "Filter by skill",
        ["All skills"] + skills_available,
        horizontal=True,
        label_visibility="collapsed",
    )
    if selected_skill != "All skills":
        filtered = [q for q in filtered if q["skill"] == selected_skill]

    st.markdown(f"**{len(filtered)} question{'s' if len(filtered) != 1 else ''}** · based on your resume skills")
    st.markdown("---")

    # ── Render each question ───────────────────────────────────────────────────
    for q in filtered:
        _render_question(q)


def _render_question(q: dict):
    qid      = q["id"]
    answered = st.session_state.get("answers", {}).get(qid)
    score    = st.session_state.get("scores", {}).get(qid)
    feedback = st.session_state.get("feedbacks", {}).get(qid)

    badge_color = {
        "technical":  ("#E6F1FB", "#0C447C"),
        "conceptual": ("#EEEDFE", "#3C3489"),
        "project":    ("#E1F5EE", "#085041"),
    }.get(q["type"], ("#f5f5f5", "#333"))

    with st.container():
        st.markdown(f"""
        <div class="q-block">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <span class="q-type-badge" style="background:{badge_color[0]}; color:{badge_color[1]};">
              {q['type']}
            </span>
            <span style="font-size:12px; color:#888;">🔧 {q['skill']}</span>
          </div>
          <div style="font-size:16px; font-weight:500; line-height:1.5; color:var(--text-color);">{q['text']}</div>
        </div>
        """, unsafe_allow_html=True)

        if answered:
            # Show submitted answer
            with st.expander("📝 Your answer", expanded=True):
                st.markdown(
                    f"<div style='background:#f8f7ff; border-radius:8px; padding:12px; "
                    f"font-size:14px; line-height:1.7; color:#333 !important;'>"
                    f"<span style='color:#333 !important;'>{answered}</span></div>",
                    unsafe_allow_html=True,
                )

            if score is not None and feedback:
                _render_feedback(score, feedback, q["id"])

            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button("🔄 Retry", key=f"retry_{qid}", help="Clear and try again"):
                    answers = dict(st.session_state.get("answers", {}))
                    scores  = dict(st.session_state.get("scores", {}))
                    fbs     = dict(st.session_state.get("feedbacks", {}))
                    answers.pop(qid, None)
                    scores.pop(qid, None)
                    fbs.pop(qid, None)
                    st.session_state["answers"]   = answers
                    st.session_state["scores"]    = scores
                    st.session_state["feedbacks"] = fbs
                    st.rerun()
        else:
            # Answer input
            answer_text = st.text_area(
                "Your answer",
                key=f"input_{qid}",
                height=130,
                placeholder="Write your answer here. Be specific — use examples from your projects and experience.",
                label_visibility="collapsed",
            )
            st.caption("💡 Tip: Include a specific example and explain your reasoning.")

            col1, col2, col3 = st.columns([2, 2, 3])
            with col1:
                if st.button("✅ Submit Answer", key=f"submit_{qid}", type="primary"):
                    if not answer_text.strip():
                        st.warning("Please write your answer before submitting.")
                    else:
                        _submit_answer(q, answer_text.strip())
                        st.rerun()
            with col2:
                if st.button("💡 Get a hint", key=f"hint_{qid}"):
                    st.session_state[f"show_hint_{qid}"] = True

            if st.session_state.get(f"show_hint_{qid}"):
                _show_hint(q)

        st.markdown("<div style='margin-bottom:1rem;'></div>", unsafe_allow_html=True)


def _submit_answer(q: dict, answer: str):
    session_id = st.session_state.get("session_id")

    with st.spinner("🤖 AI is evaluating your answer..."):
        result = evaluate_answer(
            question=q["text"],
            answer=answer,
            skill=q.get("skill", "General"),
            q_type=q.get("type", "technical"),
            use_api=True,
        )

    # Store in session
    answers   = dict(st.session_state.get("answers", {}))
    scores    = dict(st.session_state.get("scores", {}))
    feedbacks = dict(st.session_state.get("feedbacks", {}))

    answers[q["id"]]   = answer
    scores[q["id"]]    = result.score
    feedbacks[q["id"]] = {
        "feedback":     result.feedback,
        "tip":          result.tip,
        "strengths":    result.strengths,
        "weaknesses":   result.weaknesses,
        "model_answer": result.model_answer,
    }

    st.session_state["answers"]   = answers
    st.session_state["scores"]    = scores
    st.session_state["feedbacks"] = feedbacks

    # Persist to DB
    if session_id:
        save_answer(
            session_id=session_id,
            question_id=q["id"],
            answer=answer,
            score=result.score,
            feedback=result.feedback,
            tip=result.tip,
        )


def _render_feedback(score: float, feedback: dict, qid: str):
    score_pct = int(score * 10)
    fill_color = "#1d9e75" if score >= 7 else "#ef9f27" if score >= 5 else "#e24b4a"
    box_class  = "feedback-good" if score >= 7 else "feedback-improve"
    label      = "✅ Strong answer" if score >= 7 else "⚠️ Needs improvement" if score >= 5 else "❌ Needs work"

    st.markdown(f"""
    <div style="margin: 10px 0 6px;">
      <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:4px;">
        <span style="color:#666;">{label}</span>
        <span style="font-weight:600; color:{fill_color};">{score}/10</span>
      </div>
      <div class="score-bar">
        <div class="score-fill" style="width:{score_pct}%; background:{fill_color};"></div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="{box_class}">
      <strong>Feedback:</strong> {feedback['feedback']}<br><br>
      <strong>💡 Tip:</strong> {feedback['tip']}
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🔍 Detailed breakdown"):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**✅ Strengths**")
            for s in feedback.get("strengths", []):
                st.markdown(f"- {s}")
        with col2:
            st.markdown("**📈 Areas to improve**")
            for w in feedback.get("weaknesses", []):
                st.markdown(f"- {w}")

        if feedback.get("model_answer"):
            st.markdown("---")
            st.markdown("**📖 Ideal answer outline**")
            st.markdown(
                f"<div style='background:#f8f7ff; border-left:4px solid #534ab7; "
                f"padding:10px 14px; border-radius:0 8px 8px 0; font-size:14px; "
                f"line-height:1.6; color:#262626 !important;'>"
                f"<span style='color:#262626 !important;'>{feedback['model_answer']}</span></div>",
                unsafe_allow_html=True,
            )


def _show_hint(q: dict):
    skill   = q.get("skill", "this topic")
    q_type  = q.get("type", "technical")

    hints_map = {
        "technical":  f"Structure your answer: 1) Define the concept, 2) Explain how it works with {skill}, 3) Mention time/space complexity or tradeoffs, 4) Give a code example or use case.",
        "conceptual": f"For conceptual questions about {skill}: Start with a clear definition, then explain the underlying mechanism, contrast with related concepts, and give a real-world analogy.",
        "project":    f"Use the STAR-PAR format: Situation → Task → Action → Result → Problem encountered → How you solved it. Quantify the impact if possible.",
    }

    hint = hints_map.get(q_type, f"Break your answer into: definition, mechanism, use case, and personal experience with {skill}.")

    st.markdown(
        f"<div style='background:#fff8e8; border-left:4px solid #ef9f27; padding:10px 14px; "
        f"border-radius:0 8px 8px 0; font-size:14px; margin-top:6px; color:#633806 !important;'>"
        f"<span style='color:#633806 !important;'>💡 <strong>Hint:</strong> {hint}</span></div>",
        unsafe_allow_html=True,
    )
