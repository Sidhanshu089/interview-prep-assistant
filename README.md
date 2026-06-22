# AI Interview Preparation Assistant

A personalized, AI-powered interview prep tool. Upload a resume, get skills
extracted via NLP, practice tailored technical + HR questions, receive
AI-evaluated feedback, and track progress on a live dashboard.

## Project structure

```
interview_prep/
├── app.py                      # Entry point — run this with streamlit
├── requirements.txt
├── utils/
│   ├── __init__.py
│   ├── database.py             # SQLite schema + CRUD
│   ├── session.py               # st.session_state initialization
│   ├── resume_analyzer.py      # PDF/DOCX parsing + NLP skill extraction
│   ├── question_generator.py   # Skill -> curated question bank mapping
│   └── evaluator.py            # AI (Anthropic API) + heuristic answer scoring
├── pages/
│   ├── __init__.py
│   ├── resume_analysis.py      # Step 1: upload & analyze
│   ├── technical_practice.py   # Step 2: technical Q&A
│   ├── hr_round.py             # Step 3: behavioral Q&A (STAR method)
│   └── dashboard.py            # Step 4: Plotly performance dashboard
└── data/
    └── interview_prep.db       # auto-created SQLite file
```

## Setup

```bash
cd interview_prep
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -m nltk.downloader punkt stopwords averaged_perceptron_tagger
```

### Optional: enable real AI evaluation

The app works fully offline with heuristic scoring. To use Claude for
answer evaluation instead, set your API key:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."     # macOS/Linux
setx ANTHROPIC_API_KEY "sk-ant-..."       # Windows
```

If the key isn't set, `utils/evaluator.py` automatically falls back to
rule-based scoring — no errors, no missing functionality.

## Run

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (typically `http://localhost:8501`).

## How it works (workflow)

1. **Upload resume** → `pages/resume_analysis.py`
2. **Extract text** → `utils/resume_analyzer.py::extract_text` (pdfplumber/docx)
3. **Identify skills** → `utils/resume_analyzer.py::identify_skills` (keyword + TF-IDF)
4. **Generate questions** → `utils/question_generator.py::generate_technical_questions`
5. **User answers** → `pages/technical_practice.py` / `pages/hr_round.py`
6. **AI evaluates** → `utils/evaluator.py::evaluate_answer` (Anthropic API or heuristic)
7. **Feedback shown** → score, strengths/weaknesses, tip, model answer
8. **Dashboard** → `pages/dashboard.py` (Plotly charts, SQLite-backed history)

## Extending the skill taxonomy

Add new skills/keywords to `SKILL_TAXONOMY` in `utils/resume_analyzer.py`,
then add matching questions to `QUESTION_BANK` in `utils/question_generator.py`.
