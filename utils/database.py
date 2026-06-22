"""
utils/database.py
SQLite persistence layer — sessions, answers, scores, progress.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent.parent / "data" / "interview_prep.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at  TEXT NOT NULL,
            candidate   TEXT,
            skills_json TEXT,
            resume_text TEXT
        );

        CREATE TABLE IF NOT EXISTS questions (
            id          TEXT PRIMARY KEY,
            session_id  INTEGER,
            q_type      TEXT,       -- technical | conceptual | project | hr
            skill       TEXT,
            question    TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );

        CREATE TABLE IF NOT EXISTS answers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  INTEGER,
            question_id TEXT,
            answer_text TEXT NOT NULL,
            score       REAL,
            feedback    TEXT,
            tip         TEXT,
            answered_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        );

        CREATE TABLE IF NOT EXISTS progress (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  INTEGER,
            skill       TEXT,
            avg_score   REAL,
            attempts    INTEGER,
            last_updated TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );
    """)
    conn.commit()
    conn.close()


# ── Session ────────────────────────────────────────────────────────────────────

def create_session(candidate: str, skills: list[str], resume_text: str) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (created_at, candidate, skills_json, resume_text) VALUES (?,?,?,?)",
        (datetime.now().isoformat(), candidate, json.dumps(skills), resume_text),
    )
    session_id = cur.lastrowid
    conn.commit()
    conn.close()
    return session_id


def get_session(session_id: int) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["skills"] = json.loads(d["skills_json"] or "[]")
    return d


# ── Questions ──────────────────────────────────────────────────────────────────

def save_questions(session_id: int, questions: list[dict]):
    conn = get_conn()
    conn.executemany(
        "INSERT OR IGNORE INTO questions (id, session_id, q_type, skill, question) VALUES (?,?,?,?,?)",
        [(q["id"], session_id, q["type"], q.get("skill", ""), q["text"]) for q in questions],
    )
    conn.commit()
    conn.close()


def get_questions(session_id: int) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM questions WHERE session_id=?", (session_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Answers ────────────────────────────────────────────────────────────────────

def save_answer(session_id: int, question_id: str, answer: str,
                score: float, feedback: str, tip: str):
    conn = get_conn()
    # Upsert: delete existing then insert fresh
    conn.execute(
        "DELETE FROM answers WHERE session_id=? AND question_id=?",
        (session_id, question_id),
    )
    conn.execute(
        """INSERT INTO answers
           (session_id, question_id, answer_text, score, feedback, tip, answered_at)
           VALUES (?,?,?,?,?,?,?)""",
        (session_id, question_id, answer, score, feedback, tip,
         datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    _update_progress(session_id)


def get_answers(session_id: int) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        """SELECT a.*, q.skill, q.q_type, q.question
           FROM answers a
           JOIN questions q ON a.question_id = q.id
           WHERE a.session_id=?
           ORDER BY a.answered_at DESC""",
        (session_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_answer_for_question(session_id: int, question_id: str) -> dict | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM answers WHERE session_id=? AND question_id=?",
        (session_id, question_id),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Progress ───────────────────────────────────────────────────────────────────

def _update_progress(session_id: int):
    """Recompute per-skill averages after each answer submission."""
    conn = get_conn()
    rows = conn.execute(
        """SELECT q.skill, AVG(a.score) as avg_score, COUNT(*) as attempts
           FROM answers a
           JOIN questions q ON a.question_id = q.id
           WHERE a.session_id=?
           GROUP BY q.skill""",
        (session_id,),
    ).fetchall()
    now = datetime.now().isoformat()
    for row in rows:
        # Upsert via delete + insert (skill is not a unique-indexed column,
        # so a plain ON CONFLICT isn't usable here).
        conn.execute(
            "DELETE FROM progress WHERE session_id=? AND skill=?",
            (session_id, row["skill"]),
        )
        conn.execute(
            "INSERT INTO progress (session_id, skill, avg_score, attempts, last_updated) VALUES (?,?,?,?,?)",
            (session_id, row["skill"], row["avg_score"], row["attempts"], now),
        )
    conn.commit()
    conn.close()


def get_progress(session_id: int) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM progress WHERE session_id=? ORDER BY avg_score DESC",
        (session_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
