"""
utils/session.py
Streamlit session_state initialisation and helpers.
"""

import streamlit as st


def init_session():
    defaults = {
        "resume_analyzed": False,
        "resume_text": "",
        "candidate_name": "",
        "candidate_title": "",
        "identified_skills": [],
        "experience_summary": "",
        "technical_questions": [],
        "hr_questions": [],
        "answers": {},       # question_id -> answer text
        "scores": {},        # question_id -> float score
        "feedbacks": {},     # question_id -> {feedback, tip}
        "session_id": None,
        "current_q_filter": "All",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_session():
    keys = [
        "resume_analyzed", "resume_text", "candidate_name", "candidate_title",
        "identified_skills", "experience_summary", "technical_questions",
        "hr_questions", "answers", "scores", "feedbacks", "session_id",
    ]
    for k in keys:
        if k in st.session_state:
            del st.session_state[k]
    init_session()
