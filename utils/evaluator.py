"""
utils/evaluator.py
AI-powered answer evaluation using the Anthropic API.
Falls back to heuristic scoring when API is unavailable.
"""

import re
import json
import time
from typing import NamedTuple

try:
    import anthropic
    _client = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY from env
    API_OK = True
except Exception:
    API_OK = False


class EvalResult(NamedTuple):
    score: float          # 1–10
    feedback: str         # 2-3 sentence qualitative assessment
    tip: str              # one concrete improvement tip
    strengths: list[str]  # bullet points
    weaknesses: list[str] # bullet points
    model_answer: str     # brief ideal answer outline


# ── Anthropic-powered evaluation ──────────────────────────────────────────────

_EVAL_SYSTEM = """You are an expert technical interviewer at a top tech company.
Your job is to evaluate a candidate's interview answer and return ONLY a JSON object — no prose, no markdown fences.

JSON schema:
{
  "score": <integer 1-10>,
  "feedback": "<2-3 sentences assessing depth, accuracy, and clarity>",
  "tip": "<one specific, actionable improvement suggestion>",
  "strengths": ["<point>", ...],
  "weaknesses": ["<point>", ...],
  "model_answer": "<brief outline of an ideal answer, 3-5 sentences>"
}

Scoring guide:
  9-10: Exceptional — deep knowledge, concrete examples, clear explanation
  7-8:  Good — covers main points, minor gaps
  5-6:  Average — correct but shallow, missing key aspects
  3-4:  Weak — partial understanding, notable errors
  1-2:  Poor — incorrect or missing answer

Be constructive, specific, and encouraging."""


def evaluate_with_api(question: str, answer: str, skill: str, q_type: str) -> EvalResult:
    prompt = f"""Question type: {q_type}
Skill being tested: {skill}

Interview Question:
{question}

Candidate's Answer:
{answer}

Evaluate this answer."""

    response = _client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        system=_EVAL_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown fences if model adds them
    raw = re.sub(r"^```json\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
    data = json.loads(raw)

    return EvalResult(
        score=float(data.get("score", 5)),
        feedback=data.get("feedback", ""),
        tip=data.get("tip", ""),
        strengths=data.get("strengths", []),
        weaknesses=data.get("weaknesses", []),
        model_answer=data.get("model_answer", ""),
    )


# ── Heuristic fallback evaluation ─────────────────────────────────────────────

_QUALITY_KEYWORDS = {
    "example", "instance", "project", "built", "implemented", "experience",
    "because", "therefore", "however", "advantage", "disadvantage",
    "tradeoff", "complexity", "performance", "efficient", "scalab",
}

_STAR_KEYWORDS = {"situation", "task", "action", "result", "outcome"}

_FILLER_PHRASES = {
    "i don't know", "not sure", "maybe", "i think so", "something like that",
}


def evaluate_heuristic(question: str, answer: str, skill: str, q_type: str) -> EvalResult:
    """Rule-based scoring when API is unavailable."""
    lower = answer.lower()
    words = lower.split()
    word_count = len(words)

    # Base score from length
    if word_count < 15:
        base = 2.5
    elif word_count < 30:
        base = 4.0
    elif word_count < 60:
        base = 5.5
    elif word_count < 100:
        base = 6.5
    else:
        base = 7.0

    # Quality keyword bonus (+0.3 per distinct keyword hit, max +2.5)
    kw_hits = sum(1 for kw in _QUALITY_KEYWORDS if kw in lower)
    kw_bonus = min(2.5, kw_hits * 0.3)

    # STAR format bonus for HR questions
    star_bonus = 0.0
    if q_type == "hr":
        hits = sum(1 for kw in _STAR_KEYWORDS if kw in lower)
        star_bonus = min(1.5, hits * 0.4)

    # Filler penalty
    filler_penalty = sum(0.5 for p in _FILLER_PHRASES if p in lower)

    score = round(min(10, max(1, base + kw_bonus + star_bonus - filler_penalty)), 1)

    # Generate feedback
    if score >= 8:
        feedback = (
            f"Strong answer demonstrating solid understanding of {skill}. "
            "You provided good detail and clear reasoning. "
            "Your response shows practical knowledge of the topic."
        )
        tip = "Reinforce your answer with a specific quantifiable outcome from a project to make it even more compelling."
        strengths = ["Clear explanation", "Adequate detail", "Relevant content"]
        weaknesses = ["Could add more specific metrics or outcomes"]
    elif score >= 6:
        feedback = (
            f"Decent response covering the basics of {skill}. "
            "The answer is on the right track but could benefit from more depth. "
            "Adding a concrete example would significantly strengthen it."
        )
        tip = "Use the structure: Definition → How it works → When to use it → Your personal experience with it."
        strengths = ["Covers core concept", "Shows familiarity with topic"]
        weaknesses = ["Lacks depth", "No concrete example", "Could be more specific"]
    else:
        feedback = (
            f"The answer only partially addresses the question about {skill}. "
            "Key concepts are missing or not fully explained. "
            "Review the fundamentals and practice explaining with examples."
        )
        tip = f"Study the core concepts of {skill} and practice explaining them aloud — structure: what it is, how it works, when to use it."
        strengths = ["Attempted an answer"]
        weaknesses = ["Missing key concepts", "Needs more detail", "No examples provided"]

    if q_type == "hr" and star_bonus < 0.4:
        tip = "Structure HR answers using STAR: Situation (context) → Task (your responsibility) → Action (what you did) → Result (measurable outcome)."

    model_answer = (
        f"A strong answer to this {q_type} question about {skill} would: "
        "1) define the core concept clearly, "
        "2) explain the mechanism or process, "
        "3) highlight key tradeoffs or use cases, and "
        "4) provide a concrete example from personal experience."
    )

    return EvalResult(
        score=score,
        feedback=feedback,
        tip=tip,
        strengths=strengths,
        weaknesses=weaknesses,
        model_answer=model_answer,
    )


# ── Public entry point ─────────────────────────────────────────────────────────

def evaluate_answer(
    question: str,
    answer: str,
    skill: str = "General",
    q_type: str = "technical",
    use_api: bool = True,
) -> EvalResult:
    """
    Evaluate an answer. Tries Anthropic API first, falls back to heuristics.
    """
    if not answer or not answer.strip():
        return EvalResult(
            score=0,
            feedback="No answer was provided.",
            tip="Please write your answer before submitting.",
            strengths=[],
            weaknesses=["Empty answer"],
            model_answer="",
        )

    if use_api and API_OK:
        try:
            return evaluate_with_api(question, answer, skill, q_type)
        except Exception as e:
            # Log and fall through to heuristic
            print(f"[evaluator] API call failed: {e}. Using heuristic fallback.")

    return evaluate_heuristic(question, answer, skill, q_type)
