"""
pages/hr_round.py
HR / behavioral interview practice with STAR method guidance.
"""

import streamlit as st
from utils.evaluator import evaluate_answer
from utils.database import save_answer


_STAR_GUIDE = """
**S — Situation:** Set the context. When and where did this happen?
**T — Task:** What was your responsibility? What needed to be done?
**A — Action:** What specific steps did YOU take? Use "I", not "we".
**R — Result:** What was the outcome? Quantify if possible (%, time saved, impact).
"""


def render():
    st.markdown("## 🤝 HR Interview Round")
    st.markdown(
        "Behavioral interviews assess how you handle real situations. "
        "Use the **STAR method** to structure every answer."
    )

    with st.expander("📖 STAR Method Guide", expanded=False):
        st.markdown(_STAR_GUIDE)
        st.info("📌 Always include a measurable **Result**: '35% faster', 'team of 4', 'delivered 2 weeks early'.")

    st.markdown("---")

    if not st.session_state.get("resume_analyzed"):
        st.warning("⚠️ Upload your resume first for a personalized experience.")
        hr_questions = _get_default_hr_questions()
    else:
        hr_questions = st.session_state.get("hr_questions", [])

    if not hr_questions:
        st.error("No HR questions found.")
        return

    # ── Progress ───────────────────────────────────────────────────────────────
    answered_ids = set(st.session_state.get("answers", {}).keys())
    hr_ids = [q["id"] for q in hr_questions]
    done = len([qid for qid in hr_ids if qid in answered_ids])

    col1, col2 = st.columns([4, 2])
    with col2:
        st.markdown(
            f"<div style='text-align:right; font-size:14px; color:#534ab7;'>"
            f"<strong>{done}/{len(hr_questions)}</strong> answered</div>",
            unsafe_allow_html=True,
        )
        st.progress(done / len(hr_questions) if hr_questions else 0)

    st.markdown("---")

    # ── Questions ──────────────────────────────────────────────────────────────
    for q in hr_questions:
        _render_hr_question(q)


def _render_hr_question(q: dict):
    qid      = q["id"]
    answered = st.session_state.get("answers", {}).get(qid)
    score    = st.session_state.get("scores", {}).get(qid)
    feedback = st.session_state.get("feedbacks", {}).get(qid)

    with st.container():
        st.markdown(f"""
        <div class="q-block">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
            <span class="q-type-badge" style="background:#E1F5EE; color:#085041;">behavioral</span>
            <span style="font-size:12px; color:#888;">💬 {q.get('skill', 'Communication')}</span>
          </div>
          <div style="font-size:16px; font-weight:500; line-height:1.5;">{q['text']}</div>
        </div>
        """, unsafe_allow_html=True)

        if answered:
            with st.expander("📝 Your answer", expanded=True):
                st.markdown(
                    f"<div style='background:#f8f7ff; border-radius:8px; padding:12px; "
                    f"font-size:14px; line-height:1.7; color:#262626 !important;'>"
                    f"<span style='color:#262626 !important;'>{answered}</span></div>",
                    unsafe_allow_html=True,
                )

            if score is not None and feedback:
                _render_hr_feedback(score, feedback)

            if st.button("🔄 Retry", key=f"hr_retry_{qid}"):
                for d in ["answers", "scores", "feedbacks"]:
                    store = dict(st.session_state.get(d, {}))
                    store.pop(qid, None)
                    st.session_state[d] = store
                st.rerun()
        else:
            # STAR scaffold toggle
            show_scaffold = st.toggle(
                "Show STAR scaffold", key=f"star_{qid}",
                help="Pre-fill the STAR structure as a writing guide",
            )

            default_text = (
                "Situation: \n\nTask: \n\nAction: \n\nResult: "
                if show_scaffold else ""
            )

            answer_text = st.text_area(
                "Your answer",
                key=f"hr_input_{qid}",
                value=default_text,
                height=160,
                placeholder="Describe a real situation using the STAR format...",
                label_visibility="collapsed",
            )

            col1, col2 = st.columns([2, 3])
            with col1:
                if st.button("✅ Submit Answer", key=f"hr_submit_{qid}", type="primary"):
                    cleaned = answer_text.strip()
                    if not cleaned or cleaned in (
                        "Situation: \n\nTask: \n\nAction: \n\nResult:", ""
                    ):
                        st.warning("Please write your answer before submitting.")
                    else:
                        _submit_hr_answer(q, cleaned)
                        st.rerun()
            with col2:
                if st.button("📖 Example answer structure", key=f"hr_ex_{qid}"):
                    st.session_state[f"show_ex_{qid}"] = True

            if st.session_state.get(f"show_ex_{qid}"):
                _show_example(q)

        st.markdown("<div style='margin-bottom:1rem;'></div>", unsafe_allow_html=True)


def _submit_hr_answer(q: dict, answer: str):
    session_id = st.session_state.get("session_id")

    with st.spinner("🤖 Evaluating your behavioral answer..."):
        result = evaluate_answer(
            question=q["text"],
            answer=answer,
            skill=q.get("skill", "Communication"),
            q_type="hr",
            use_api=True,
        )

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

    if session_id:
        save_answer(
            session_id=session_id,
            question_id=q["id"],
            answer=answer,
            score=result.score,
            feedback=result.feedback,
            tip=result.tip,
        )


def _render_hr_feedback(score: float, feedback: dict):
    fill_color = "#1d9e75" if score >= 7 else "#ef9f27" if score >= 5 else "#e24b4a"
    box_class  = "feedback-good" if score >= 7 else "feedback-improve"
    label      = "✅ Strong behavioral answer" if score >= 7 else "⚠️ Needs more structure"

    st.markdown(f"""
    <div style="margin: 10px 0 6px;">
      <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:4px;">
        <span style="color:#666;">{label}</span>
        <span style="font-weight:600; color:{fill_color};">{score}/10</span>
      </div>
      <div class="score-bar">
        <div class="score-fill" style="width:{int(score*10)}%; background:{fill_color};"></div>
      </div>
    </div>
    <div class="{box_class}">
      <strong>Feedback:</strong> {feedback['feedback']}<br><br>
      <strong>💡 Tip:</strong> {feedback['tip']}
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🔍 Full breakdown"):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**✅ Strengths**")
            for s in feedback.get("strengths", []):
                st.markdown(f"- {s}")
        with col2:
            st.markdown("**📈 Improve**")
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


def _show_example(q: dict):
    examples = {
        "hr_01": "Situation: I'm a final-year B.Tech CSE student passionate about data science. Task: To present myself clearly. Action: I focused on three projects — NLP sentiment analysis, stock predictor, recommendation engine. Result: I can demonstrate end-to-end ML skills and my commitment to this field.",
        "hr_02": "Situation: During my internship, we had a critical bug 2 days before release. Task: Fix it without delaying the launch. Action: I stayed extra hours, reproduced the bug in isolation, and wrote a targeted patch. Result: We shipped on time and the fix reduced error rate by 40%.",
        "hr_03": "Situation: Two teammates disagreed on the ML model architecture. Task: Keep the team aligned. Action: I organized a 30-minute technical discussion, listed pros/cons for each approach, and suggested a hybrid. Result: We implemented the hybrid, which performed 12% better.",
    }
    example = examples.get(
        q["id"],
        "Situation: [describe when/where] → Task: [your responsibility] → Action: [specific steps you took] → Result: [measurable outcome, e.g., '20% improvement', 'delivered on time']",
    )
    st.markdown(
        f"<div style='background:#f0fff4; border-left:4px solid #1d9e75; padding:10px 14px; "
        f"border-radius:0 8px 8px 0; font-size:13px; line-height:1.6; margin-top:6px; "
        f"color:#085041 !important;'>"
        f"<span style='color:#085041 !important;'>📖 <strong>Example structure:</strong><br>{example}</span></div>",
        unsafe_allow_html=True,
    )


def _get_default_hr_questions():
    from utils.question_generator import get_hr_questions
    return get_hr_questions()
