"""
pages/dashboard.py
Performance dashboard — tracks progress across skills and question types
using Plotly charts and SQLite-backed history.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.database import get_answers, get_progress


def render():
    st.markdown("## 📊 Performance Dashboard")
    st.markdown("Track your interview preparation progress across skills and question types.")

    session_id = st.session_state.get("session_id")
    answers_dict = st.session_state.get("answers", {})
    scores_dict = st.session_state.get("scores", {})

    if not answers_dict:
        st.info("📭 No answers yet. Head to **Technical Practice** or **HR Round** to start practicing!")
        _show_empty_state()
        return

    # ── Pull from DB for persistence across reruns ─────────────────────────────
    db_answers = get_answers(session_id) if session_id else []
    db_progress = get_progress(session_id) if session_id else []

    # ── Top metrics ────────────────────────────────────────────────────────────
    scores = list(scores_dict.values())
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0
    strong = len([s for s in scores if s >= 7])
    weak = len([s for s in scores if s < 5])

    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(_metric_card(len(answers_dict), "Questions answered"), unsafe_allow_html=True)
    col2.markdown(_metric_card(f"{avg_score}/10", "Average score"), unsafe_allow_html=True)
    col3.markdown(_metric_card(strong, "Strong answers (7+)"), unsafe_allow_html=True)
    col4.markdown(_metric_card(weak, "Need work (<5)"), unsafe_allow_html=True)

    st.markdown("---")

    # ── Build dataframe from history ───────────────────────────────────────────
    if db_answers:
        df = pd.DataFrame(db_answers)
    else:
        # Fallback: reconstruct from session_state if DB empty
        rows = []
        all_qs = st.session_state.get("technical_questions", []) + st.session_state.get("hr_questions", [])
        q_lookup = {q["id"]: q for q in all_qs}
        for qid, ans in answers_dict.items():
            q = q_lookup.get(qid, {})
            rows.append({
                "question_id": qid,
                "answer_text": ans,
                "score": scores_dict.get(qid, 0),
                "skill": q.get("skill", "General"),
                "q_type": q.get("type", "technical"),
                "question": q.get("text", ""),
                "answered_at": "",
            })
        df = pd.DataFrame(rows)

    if df.empty:
        st.info("No data to chart yet.")
        return

    # ── Charts row ─────────────────────────────────────────────────────────────
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("#### 🎯 Score by skill")
        skill_avg = df.groupby("skill")["score"].mean().sort_values(ascending=True).reset_index()
        fig_bar = go.Figure(go.Bar(
            x=skill_avg["score"],
            y=skill_avg["skill"],
            orientation="h",
            marker=dict(
                color=skill_avg["score"],
                colorscale=[[0, "#e24b4a"], [0.5, "#ef9f27"], [1, "#1d9e75"]],
                cmin=0, cmax=10,
            ),
            text=skill_avg["score"].round(1),
            textposition="outside",
        ))
        fig_bar.update_layout(
            xaxis=dict(title="Avg score", range=[0, 10]),
            yaxis=dict(title=""),
            height=max(280, len(skill_avg) * 35),
            margin=dict(l=10, r=10, t=10, b=10),
            plot_bgcolor="white",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with chart_col2:
        st.markdown("#### 📈 Question type breakdown")
        type_counts = df["q_type"].value_counts().reset_index()
        type_counts.columns = ["type", "count"]
        color_map = {
            "technical": "#378ADD", "conceptual": "#7F77DD",
            "project": "#5DCAA5", "hr": "#1D9E75",
        }
        fig_pie = px.pie(
            type_counts, names="type", values="count", hole=0.55,
            color="type", color_discrete_map=color_map,
        )
        fig_pie.update_traces(textinfo="label+percent", textfont_size=12)
        fig_pie.update_layout(
            height=320,
            margin=dict(l=10, r=10, t=10, b=10),
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2),
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Score trend over time ──────────────────────────────────────────────────
    st.markdown("#### 📉 Score trend")
    if "answered_at" in df.columns and df["answered_at"].notna().any() and (df["answered_at"] != "").any():
        df_sorted = df.sort_values("answered_at").reset_index(drop=True)
        df_sorted["attempt_num"] = range(1, len(df_sorted) + 1)
    else:
        df_sorted = df.reset_index(drop=True)
        df_sorted["attempt_num"] = range(1, len(df_sorted) + 1)

    fig_line = go.Figure()
    fig_line.add_trace(go.Scatter(
        x=df_sorted["attempt_num"], y=df_sorted["score"],
        mode="lines+markers",
        line=dict(color="#534ab7", width=2.5),
        marker=dict(size=8, color="#534ab7"),
        fill="tozeroy", fillcolor="rgba(83,74,183,0.08)",
    ))
    fig_line.add_hline(y=7, line_dash="dash", line_color="#1d9e75",
                       annotation_text="Strong threshold", annotation_position="top right")
    fig_line.update_layout(
        xaxis=dict(title="Attempt #"),
        yaxis=dict(title="Score", range=[0, 10]),
        height=280,
        margin=dict(l=10, r=10, t=20, b=10),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_line, use_container_width=True)

    st.markdown("---")

    # ── Strengths vs weaknesses ────────────────────────────────────────────────
    st.markdown("#### 🧭 Strengths & focus areas")
    skill_avg_full = df.groupby("skill")["score"].agg(["mean", "count"]).reset_index()
    skill_avg_full.columns = ["skill", "avg_score", "attempts"]
    skill_avg_full = skill_avg_full.sort_values("avg_score", ascending=False)

    col_s, col_w = st.columns(2)
    with col_s:
        st.markdown("**💪 Strongest areas**")
        top = skill_avg_full.head(3)
        for _, row in top.iterrows():
            st.markdown(
                f"<div class='prep-card' style='padding:0.75rem 1rem;'>"
                f"<strong>{row['skill']}</strong> — {row['avg_score']:.1f}/10 "
                f"<span style='color:#888; font-size:12px;'>({int(row['attempts'])} attempt{'s' if row['attempts']>1 else ''})</span></div>",
                unsafe_allow_html=True,
            )
    with col_w:
        st.markdown("**🎯 Needs more practice**")
        bottom = skill_avg_full.tail(3).sort_values("avg_score")
        for _, row in bottom.iterrows():
            st.markdown(
                f"<div class='prep-card' style='padding:0.75rem 1rem;'>"
                f"<strong>{row['skill']}</strong> — {row['avg_score']:.1f}/10 "
                f"<span style='color:#888; font-size:12px;'>({int(row['attempts'])} attempt{'s' if row['attempts']>1 else ''})</span></div>",
                unsafe_allow_html=True,
            )

    st.markdown("---")

    # ── Recent answers table ───────────────────────────────────────────────────
    st.markdown("#### 🕘 Recent answers")
    display_df = df[["question", "skill", "q_type", "score"]].copy()
    display_df.columns = ["Question", "Skill", "Type", "Score"]
    display_df["Question"] = display_df["Question"].apply(lambda x: x[:70] + "..." if len(x) > 70 else x)
    display_df = display_df.sort_values("Score", ascending=False)

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=10, format="%.1f",
            ),
        },
    )

    # ── Export ─────────────────────────────────────────────────────────────────
    csv = display_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download progress report (CSV)",
        data=csv,
        file_name="interview_prep_progress.csv",
        mime="text/csv",
    )


def _metric_card(value, label) -> str:
    return f"""
    <div class="metric-card">
      <div class="metric-val">{value}</div>
      <div class="metric-lbl">{label}</div>
    </div>
    """


def _show_empty_state():
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="prep-card">
          <strong>🧠 Technical Practice</strong><br>
          <span style="font-size:13px; color:#666;">Answer skill-based questions generated from your resume.</span>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="prep-card">
          <strong>🤝 HR Round</strong><br>
          <span style="font-size:13px; color:#666;">Practice behavioral questions using the STAR method.</span>
        </div>
        """, unsafe_allow_html=True)
