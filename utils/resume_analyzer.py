"""
utils/resume_analyzer.py
NLP pipeline:
  1. Extract raw text from PDF / DOCX / plain text
  2. Tokenize and clean with NLTK / spaCy
  3. Identify skills via keyword matching + TF-IDF ranking
  4. Extract candidate name, title, experience summary
"""

import re
import io
from pathlib import Path
from typing import NamedTuple

# ── Optional heavy deps — graceful fallback if not installed ──────────────────
try:
    import pdfplumber
    PDF_OK = True
except ImportError:
    PDF_OK = False

try:
    import docx as python_docx
    DOCX_OK = True
except ImportError:
    DOCX_OK = False

try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
    SPACY_OK = True
except Exception:
    SPACY_OK = False

try:
    import nltk
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.corpus import stopwords
    for resource in ["punkt", "stopwords", "averaged_perceptron_tagger"]:
        try:
            nltk.data.find(f"tokenizers/{resource}")
        except LookupError:
            nltk.download(resource, quiet=True)
    NLTK_OK = True
except Exception:
    NLTK_OK = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    SKLEARN_OK = True
except ImportError:
    SKLEARN_OK = False

# ── Skill taxonomy (extend as needed) ────────────────────────────────────────
SKILL_TAXONOMY: dict[str, list[str]] = {
    # Programming languages
    "Python":       ["python", "py"],
    "Java":         ["java", "spring", "springboot"],
    "JavaScript":   ["javascript", "js", "node", "nodejs", "node.js", "typescript"],
    "C++":          ["c++", "cpp"],
    "C":            ["c programming", "c language"],
    "Go":           ["golang", "go programming", "go lang"],
    "R":            ["rstudio", "r programming", "r language"],
    "Kotlin":       ["kotlin"],
    "Swift":        ["swift", "swiftui"],

    # ML / Data Science
    "Machine Learning": ["machine learning", "ml", "supervised learning", "unsupervised"],
    "Deep Learning":    ["deep learning", "dl", "neural network", "ann", "cnn", "rnn", "lstm"],
    "NLP":              ["nlp", "natural language processing", "text mining", "sentiment analysis",
                         "named entity", "ner", "tokeniz"],
    "Computer Vision":  ["computer vision", "cv", "image classification", "object detection", "opencv"],
    "TensorFlow":       ["tensorflow", "tf", "keras"],
    "PyTorch":          ["pytorch", "torch"],
    "scikit-learn":     ["scikit", "sklearn", "scikit-learn"],
    "pandas":           ["pandas", "dataframe", "pd."],
    "NumPy":            ["numpy", "np."],
    "Matplotlib":       ["matplotlib", "pyplot", "plt."],
    "Plotly":           ["plotly"],
    "Seaborn":          ["seaborn", "sns."],

    # Data Engineering
    "SQL":              ["sql", "mysql", "postgresql", "postgres", "sqlite", "oracle", "t-sql"],
    "NoSQL":            ["nosql", "mongodb", "cassandra", "redis", "dynamodb", "firebase"],
    "Spark":            ["apache spark", "pyspark", "spark"],
    "Hadoop":           ["hadoop", "hdfs", "mapreduce"],
    "Kafka":            ["kafka"],
    "Airflow":          ["airflow", "dag", "apache airflow"],

    # Web Development
    "Django":           ["django"],
    "Flask":            ["flask"],
    "FastAPI":          ["fastapi"],
    "React":            ["react", "reactjs", "react.js"],
    "Vue":              ["vue", "vuejs"],
    "Angular":          ["angular", "angularjs"],
    "HTML/CSS":         ["html", "css", "sass", "scss", "tailwind"],
    "REST API":         ["rest", "restful", "api", "http", "json"],

    # Cloud & DevOps
    "AWS":              ["aws", "amazon web services", "ec2", "s3", "lambda", "sagemaker"],
    "Azure":            ["azure", "microsoft azure"],
    "GCP":              ["gcp", "google cloud", "bigquery"],
    "Docker":           ["docker", "dockerfile", "containeriz"],
    "Kubernetes":       ["kubernetes", "k8s"],
    "Git":              ["git", "github", "gitlab", "version control"],
    "CI/CD":            ["ci/cd", "jenkins", "github actions", "gitlab ci"],
    "Linux":            ["linux", "ubuntu", "bash", "shell script"],

    # CS Fundamentals
    "Data Structures":  ["data structure", "array", "linked list", "tree", "graph", "heap",
                         "hash map", "stack", "queue"],
    "Algorithms":       ["algorithm", "dynamic programming", "recursion", "sorting", "searching",
                         "complexity", "big o"],
    "OOP":              ["object oriented", "oop", "inheritance", "polymorphism", "encapsulation",
                         "abstraction", "design pattern"],
    "System Design":    ["system design", "scalability", "microservices", "distributed system"],
    "Operating Systems":["operating system", "os", "process", "thread", "memory management"],
    "DBMS":             ["dbms", "database management", "normalization", "er diagram", "acid"],
    "Computer Networks":["computer network", "tcp", "ip", "osi model", "networking"],

    # Tools
    "Jupyter":          ["jupyter", "notebook", "ipynb"],
    "VS Code":          ["vscode", "vs code"],
    "Streamlit":        ["streamlit"],
    "JIRA":             ["jira", "agile", "scrum", "kanban"],
    "Excel":            ["excel", "spreadsheet"],
    "Tableau":          ["tableau"],
    "Power BI":         ["power bi", "powerbi"],
}


class ResumeProfile(NamedTuple):
    candidate_name: str
    candidate_title: str
    skills: list[str]
    experience_summary: str
    raw_text: str


# ── Text extraction ────────────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    if not PDF_OK:
        raise ImportError("pdfplumber not installed. Run: pip install pdfplumber")
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    if not DOCX_OK:
        raise ImportError("python-docx not installed. Run: pip install python-docx")
    doc = python_docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(uploaded_file) -> str:
    """Accept a Streamlit UploadedFile and return raw text."""
    name = uploaded_file.name.lower()
    raw = uploaded_file.read()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(raw)
    elif name.endswith(".docx"):
        return extract_text_from_docx(raw)
    else:
        return raw.decode("utf-8", errors="ignore")


# ── Skill extraction ───────────────────────────────────────────────────────────

def identify_skills(text: str) -> list[str]:
    """
    Match resume text against SKILL_TAXONOMY using word-boundary regex
    (prevents false positives like 'js' matching inside 'projects').
    Returns skills sorted by frequency x importance weight.
    """
    lower = text.lower()
    found: dict[str, int] = {}

    for skill, keywords in SKILL_TAXONOMY.items():
        hits = 0
        for kw in keywords:
            kw_clean = kw.strip()
            if not kw_clean:
                continue
            # Word-boundary match for alphanumeric keywords; substring match
            # for symbol-containing keywords like "c++" where \b doesn't apply.
            if re.search(r"[^\w\s]", kw_clean):
                hits += lower.count(kw_clean)
            else:
                pattern = r"\b" + re.escape(kw_clean) + r"\b"
                hits += len(re.findall(pattern, lower))
        if hits > 0:
            found[skill] = hits

    # TF-IDF re-ranking if sklearn available
    if SKLEARN_OK and len(found) > 3:
        try:
            skill_docs = {s: " ".join(kws) for s, kws in SKILL_TAXONOMY.items() if s in found}
            docs = list(skill_docs.values()) + [lower]
            vec = TfidfVectorizer(ngram_range=(1, 2))
            mat = vec.fit_transform(docs)
            resume_vec = mat[-1]
            from sklearn.metrics.pairwise import cosine_similarity
            sims = cosine_similarity(resume_vec, mat[:-1])[0]
            for i, skill in enumerate(skill_docs.keys()):
                found[skill] = int(found[skill] * (1 + sims[i] * 10))
        except Exception:
            pass

    return sorted(found, key=lambda s: found[s], reverse=True)


# ── Name / title extraction ───────────────────────────────────────────────────

def _extract_name_spacy(text: str) -> str:
    """Use spaCy NER to find PERSON entity at start of resume."""
    if not SPACY_OK:
        return ""
    doc = _nlp(text[:500])
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text.strip()
    return ""


def _extract_name_heuristic(text: str) -> str:
    """Fallback: first non-blank line that looks like a name."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return "Candidate"
    first = lines[0]
    # Likely a name if ≤ 5 words and no digits
    if len(first.split()) <= 5 and not re.search(r"\d", first):
        return first
    return "Candidate"


def extract_name(text: str) -> str:
    name = _extract_name_spacy(text)
    return name if name else _extract_name_heuristic(text)


def extract_title(text: str) -> str:
    """Look for degree / role lines near the top of the resume."""
    degree_patterns = [
        r"b\.?tech|b\.?e\.?|bachelor|b\.?sc",
        r"m\.?tech|m\.?e\.?|master|m\.?sc",
        r"mba|ph\.?d",
        r"software engineer|data scientist|data analyst|developer|intern",
    ]
    lines = text.splitlines()[:20]
    for line in lines:
        ll = line.lower()
        for pat in degree_patterns:
            if re.search(pat, ll):
                return line.strip()[:80]
    return "Computer Science Student"


def extract_experience_summary(text: str, max_sentences: int = 4) -> str:
    """Extract the most informative sentences about experience."""
    if NLTK_OK:
        try:
            sents = sent_tokenize(text)
        except Exception:
            sents = text.split(".")
    else:
        sents = text.split(".")

    keywords = {"experience", "project", "develop", "build", "intern", "work",
                "implement", "design", "lead", "research", "achiev", "award"}
    scored = []
    for s in sents:
        sl = s.lower()
        score = sum(1 for k in keywords if k in sl)
        if score > 0:
            scored.append((score, s.strip()))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [s for _, s in scored[:max_sentences] if len(s) > 20]
    return " · ".join(selected) if selected else text[:300]


# ── Main entry ────────────────────────────────────────────────────────────────

def analyze_resume(text: str) -> ResumeProfile:
    """Full pipeline: text → ResumeProfile."""
    skills = identify_skills(text)
    name = extract_name(text)
    title = extract_title(text)
    summary = extract_experience_summary(text)
    return ResumeProfile(
        candidate_name=name,
        candidate_title=title,
        skills=skills,
        experience_summary=summary,
        raw_text=text,
    )
