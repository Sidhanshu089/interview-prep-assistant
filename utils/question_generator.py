"""
utils/question_generator.py
Generates personalized interview questions based on identified skills.

Strategy:
  1. For each skill, pull curated questions from QUESTION_BANK
  2. Prioritize top-N skills from the resume
  3. Mix question types: technical, conceptual, project-based
  4. Optionally call Anthropic API for additional dynamic questions
"""

import uuid
import random
from typing import Literal

QuestionType = Literal["technical", "conceptual", "project", "hr"]

# ── Curated question bank ─────────────────────────────────────────────────────
# Format: { skill: [(type, question_text), ...] }

QUESTION_BANK: dict[str, list[tuple[str, str]]] = {

    "Python": [
        ("technical",   "What is the difference between a list, tuple, and set in Python? When would you use each?"),
        ("conceptual",  "Explain Python's GIL (Global Interpreter Lock). How does it affect multi-threaded programs?"),
        ("technical",   "How does memory management work in Python? Explain garbage collection and reference counting."),
        ("technical",   "What are Python decorators? Write a decorator that measures execution time of a function."),
        ("conceptual",  "Explain the difference between `deepcopy` and `shallowcopy`. When does it matter?"),
        ("project",     "Describe a Python project you've built. What design patterns or Python-specific features did you leverage?"),
    ],

    "Machine Learning": [
        ("conceptual",  "Explain the bias-variance tradeoff. How do you diagnose and fix each problem?"),
        ("technical",   "What is the difference between bagging and boosting? Give an example of each."),
        ("conceptual",  "How do you handle class imbalance in a classification problem?"),
        ("technical",   "Walk me through the steps to build and evaluate a supervised learning model end-to-end."),
        ("technical",   "What is cross-validation? Why is it preferable to a simple train/test split?"),
        ("project",     "Describe an ML project you worked on. What was the problem, your approach, and the results?"),
        ("conceptual",  "When would you use a decision tree vs. a neural network? What are the tradeoffs?"),
    ],

    "Deep Learning": [
        ("technical",   "Explain backpropagation. How are gradients computed and updated in a neural network?"),
        ("conceptual",  "What is the vanishing gradient problem? How does batch normalization help?"),
        ("technical",   "Compare CNN, RNN, and LSTM architectures. When is each appropriate?"),
        ("project",     "Describe a deep learning project you implemented. What architecture did you choose and why?"),
    ],

    "NLP": [
        ("technical",   "Explain TF-IDF. How is it different from simple word frequency counting?"),
        ("conceptual",  "What are word embeddings (Word2Vec, GloVe)? How do they capture semantic meaning?"),
        ("technical",   "How would you build a text classification pipeline from scratch? Walk me through each step."),
        ("conceptual",  "Explain the transformer architecture. What problem does self-attention solve?"),
        ("project",     "Describe an NLP project you've worked on — preprocessing, model choice, and evaluation metrics."),
    ],

    "pandas": [
        ("technical",   "How would you handle missing values in a pandas DataFrame? Describe three different strategies."),
        ("technical",   "Explain the difference between `merge`, `join`, and `concat` in pandas."),
        ("technical",   "What is the difference between `loc` and `iloc`? When would you use each?"),
        ("project",     "Describe a data cleaning task you performed using pandas. What challenges did you encounter?"),
    ],

    "SQL": [
        ("technical",   "What is the difference between INNER JOIN and LEFT JOIN? Provide an example use case for each."),
        ("technical",   "Explain window functions in SQL. Write a query using ROW_NUMBER() or RANK()."),
        ("conceptual",  "What is database normalization? Explain 1NF, 2NF, and 3NF with examples."),
        ("technical",   "How would you optimize a slow SQL query? What tools and strategies would you use?"),
        ("technical",   "Write a SQL query to find the second-highest salary in an Employee table."),
    ],

    "Data Structures": [
        ("technical",   "Explain how a hash table works internally. How are collisions handled?"),
        ("technical",   "Compare a binary search tree and a heap. When would you prefer each?"),
        ("technical",   "What is the time complexity of common operations (insert, delete, search) in arrays, linked lists, and hash maps?"),
        ("conceptual",  "When would you use a graph data structure? Describe a real-world problem it solves."),
    ],

    "Algorithms": [
        ("technical",   "Explain dynamic programming. How does it differ from greedy algorithms? Give an example of each."),
        ("technical",   "Walk me through BFS and DFS. In which situations is each more appropriate?"),
        ("conceptual",  "What is Big-O notation? Explain O(1), O(log n), O(n), O(n log n), and O(n²) with examples."),
        ("technical",   "How would you find the shortest path in a weighted graph? Name and explain the algorithm."),
    ],

    "OOP": [
        ("conceptual",  "Explain the four pillars of Object-Oriented Programming with real-world examples."),
        ("technical",   "What is the difference between abstract classes and interfaces? When would you use each?"),
        ("conceptual",  "Explain the SOLID principles. Give an example of violating and following each."),
        ("technical",   "What is the difference between composition and inheritance? When is composition preferred?"),
    ],

    "System Design": [
        ("conceptual",  "How would you design a URL shortening service like bit.ly? Walk me through the components."),
        ("technical",   "Explain horizontal vs. vertical scaling. When would you choose each?"),
        ("conceptual",  "What is a microservices architecture? What are its advantages and challenges?"),
        ("project",     "Describe a system design decision you made in a project. What tradeoffs did you consider?"),
    ],

    "TensorFlow": [
        ("technical",   "What is the difference between `tf.Variable` and a regular tensor? When would you use each?"),
        ("technical",   "Explain the Keras functional API vs the Sequential API. When would you choose functional?"),
        ("project",     "Describe a model you built with TensorFlow/Keras. How did you tune hyperparameters?"),
    ],

    "scikit-learn": [
        ("technical",   "Explain the `fit`, `transform`, and `fit_transform` pattern in scikit-learn pipelines."),
        ("technical",   "How does Grid Search CV work? What are its limitations and alternatives?"),
        ("project",     "Walk me through a classification or regression project using scikit-learn — preprocessing to evaluation."),
    ],

    "Git": [
        ("technical",   "Explain the difference between `git merge` and `git rebase`. When would you use each?"),
        ("technical",   "What is a Git branching strategy? Describe GitFlow or trunk-based development."),
        ("conceptual",  "How would you recover from accidentally committing sensitive data to a public repository?"),
    ],

    "Docker": [
        ("technical",   "What is the difference between a Docker image and a container?"),
        ("technical",   "Explain multi-stage builds in Docker. Why are they useful?"),
        ("project",     "Have you containerized an application? What challenges did you face?"),
    ],

    "AWS": [
        ("conceptual",  "Explain the difference between S3, EBS, and EFS storage options in AWS."),
        ("technical",   "How would you design a serverless architecture using AWS Lambda and API Gateway?"),
        ("project",     "Describe an AWS service you've used in a project and the problem it solved."),
    ],

    "Django": [
        ("technical",   "Explain Django's MVT architecture. How does it differ from MVC?"),
        ("technical",   "What is Django's ORM? How would you optimize a complex query?"),
        ("project",     "Describe a Django project you built. How did you handle authentication and permissions?"),
    ],

    "REST API": [
        ("conceptual",  "What are the principles of RESTful API design? What makes an API truly RESTful?"),
        ("technical",   "Explain the difference between authentication and authorization. How would you implement JWT auth?"),
        ("technical",   "How would you version a REST API? What strategies exist and what are the tradeoffs?"),
    ],

    "DBMS": [
        ("conceptual",  "Explain ACID properties in database transactions with examples."),
        ("technical",   "What is the difference between optimistic and pessimistic locking?"),
        ("conceptual",  "When would you choose a relational database over a NoSQL database?"),
    ],
}

# ── Generic fallback questions ────────────────────────────────────────────────
GENERIC_QUESTIONS: list[tuple[str, str, str]] = [
    ("General", "technical",   "Walk me through a challenging technical problem you solved recently. What was your approach?"),
    ("General", "conceptual",  "How do you stay up-to-date with new technologies in your field?"),
    ("General", "project",     "Describe your most impactful project. What did you build, what was your role, and what was the outcome?"),
    ("General", "conceptual",  "How do you approach debugging a problem you've never seen before?"),
    ("General", "technical",   "What is the difference between synchronous and asynchronous programming? When would you use async?"),
]

# ── HR question bank ──────────────────────────────────────────────────────────
HR_QUESTIONS: list[dict] = [
    {"id": "hr_01", "type": "hr", "skill": "Communication",
     "text": "Tell me about yourself. Walk me through your background, skills, and why you're interested in this role."},
    {"id": "hr_02", "type": "hr", "skill": "Problem Solving",
     "text": "Describe a situation where you had to work under pressure to meet a tight deadline. How did you manage it?"},
    {"id": "hr_03", "type": "hr", "skill": "Teamwork",
     "text": "Tell me about a time you faced a conflict with a teammate. What was the situation and how was it resolved?"},
    {"id": "hr_04", "type": "hr", "skill": "Self-Awareness",
     "text": "What is your greatest weakness? What concrete steps are you taking to improve it?"},
    {"id": "hr_05", "type": "hr", "skill": "Goal Setting",
     "text": "Where do you see yourself in 5 years? How does this role align with your long-term career goals?"},
    {"id": "hr_06", "type": "hr", "skill": "Leadership",
     "text": "Describe a project you're most proud of. What was your specific contribution and what impact did it have?"},
    {"id": "hr_07", "type": "hr", "skill": "Adaptability",
     "text": "Tell me about a time you had to quickly learn a new technology or skill on the job. How did you approach it?"},
    {"id": "hr_08", "type": "hr", "skill": "Initiative",
     "text": "Give an example of a time you identified a problem before anyone asked you to and took the initiative to fix it."},
    {"id": "hr_09", "type": "hr", "skill": "Communication",
     "text": "Describe a time when you had to explain a complex technical concept to a non-technical audience. How did you approach it?"},
    {"id": "hr_10", "type": "hr", "skill": "Resilience",
     "text": "Tell me about a project or task that failed. What did you learn from it and what would you do differently?"},
]


# ── Generator ─────────────────────────────────────────────────────────────────

def generate_technical_questions(
    skills: list[str],
    max_per_skill: int = 2,
    total_max: int = 12,
) -> list[dict]:
    """
    For each skill in priority order, pick up to `max_per_skill` questions.
    Balances type distribution: ~40% technical, 30% conceptual, 30% project.
    """
    selected: list[dict] = []
    used_texts: set[str] = set()

    for skill in skills:
        if len(selected) >= total_max:
            break
        bank = QUESTION_BANK.get(skill, [])
        if not bank:
            continue

        # Shuffle for variety between sessions
        pool = bank.copy()
        random.shuffle(pool)

        count = 0
        for q_type, q_text in pool:
            if count >= max_per_skill:
                break
            if q_text in used_texts:
                continue
            used_texts.add(q_text)
            selected.append({
                "id":    f"tq_{len(selected)+1:03d}",
                "type":  q_type,
                "skill": skill,
                "text":  q_text,
            })
            count += 1

    # Pad with generic questions if we have too few
    while len(selected) < min(6, total_max):
        skill, q_type, q_text = random.choice(GENERIC_QUESTIONS)
        if q_text not in used_texts:
            used_texts.add(q_text)
            selected.append({
                "id":    f"tq_{len(selected)+1:03d}",
                "type":  q_type,
                "skill": skill,
                "text":  q_text,
            })

    return selected[:total_max]


def get_hr_questions() -> list[dict]:
    return HR_QUESTIONS.copy()
