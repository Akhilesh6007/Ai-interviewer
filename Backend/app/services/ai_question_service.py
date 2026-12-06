import json
import os
import random
from typing import Iterable

from groq import Groq
from pydantic import ValidationError

from app.schemas.question_schema import GeneratedMCQ


FALLBACK_BANK = [
    {
        "question_text": "What is the main purpose of a unit test in a software project?",
        "options": ["Verify one unit of behavior", "Replace source control", "Measure network bandwidth", "Deploy the application"],
        "correct_option_index": 0,
        "correct_answer_explanation": "A unit test verifies a small, isolated unit of behavior and helps detect regressions.",
        "topic": "Software Testing",
    },
    {
        "question_text": "Which HTTP method is conventionally used to retrieve a resource without changing it?",
        "options": ["POST", "DELETE", "GET", "PATCH"],
        "correct_option_index": 2,
        "correct_answer_explanation": "GET retrieves a representation of a resource and is defined as a safe HTTP method.",
        "topic": "Web Fundamentals",
    },
    {
        "question_text": "What is the primary advantage of using a database transaction?",
        "options": ["It guarantees related changes are atomic", "It removes all indexes", "It encrypts every column", "It eliminates schema design"],
        "correct_option_index": 0,
        "correct_answer_explanation": "Transactions make related operations atomic, so they commit together or roll back together.",
        "topic": "Databases",
    },
    {
        "question_text": "Why is input validation required at an API boundary?",
        "options": ["To reject malformed or unsafe data", "To increase monitor resolution", "To replace authentication", "To prevent all server logs"],
        "correct_option_index": 0,
        "correct_answer_explanation": "Boundary validation rejects malformed or unsafe input before it reaches business logic or storage.",
        "topic": "API Security",
    },
    {
        "question_text": "Which data structure provides average constant-time lookup by key?",
        "options": ["Linked list", "Hash table", "Stack", "Binary file"],
        "correct_option_index": 1,
        "correct_answer_explanation": "A well-sized hash table provides O(1) average lookup by key.",
        "topic": "Data Structures",
    },
    {
        "question_text": "What does dependency injection primarily improve in an application?",
        "options": ["Component decoupling and testability", "Screen brightness", "Database row count", "Network cable speed"],
        "correct_option_index": 0,
        "correct_answer_explanation": "Dependency injection separates object construction from usage, improving decoupling and testability.",
        "topic": "Software Design",
    },
    {
        "question_text": "Which database index is most directly useful for equality lookups on a frequently queried column?",
        "options": ["An index on that column", "An index on an unrelated column", "No index under any workload", "A CSS source map"],
        "correct_option_index": 0,
        "correct_answer_explanation": "An index containing the queried column can reduce the rows scanned for equality lookups.",
        "topic": "Databases",
    },
    {
        "question_text": "What is the purpose of returning an HTTP 401 response?",
        "options": ["The request lacks valid authentication", "The resource was created", "The server is a proxy", "The response is permanently cached"],
        "correct_option_index": 0,
        "correct_answer_explanation": "HTTP 401 indicates that valid authentication credentials are missing or invalid.",
        "topic": "API Security",
    },
    {
        "question_text": "Why should a server validate authorization after authentication?",
        "options": ["To confirm the user may perform the requested action", "To format HTML", "To allocate more disk space", "To compile JavaScript"],
        "correct_option_index": 0,
        "correct_answer_explanation": "Authentication establishes identity; authorization verifies that identity has permission for the action.",
        "topic": "Application Security",
    },
    {
        "question_text": "What is the main benefit of an idempotent request operation?",
        "options": ["Retries do not create additional side effects", "Every retry creates a new record", "It disables validation", "It guarantees zero latency"],
        "correct_option_index": 0,
        "correct_answer_explanation": "An idempotent operation can be retried without changing the result beyond the first successful application.",
        "topic": "Distributed Systems",
    },
]


def _normalise(text: str) -> str:
    return " ".join(text.casefold().split())


def fallback_question(role: str, difficulty: str, excluded_texts: Iterable[str] = ()) -> dict:
    excluded = {_normalise(item) for item in excluded_texts}
    candidates = [item for item in FALLBACK_BANK if _normalise(item["question_text"]) not in excluded]
    item = random.choice(candidates or FALLBACK_BANK)
    return GeneratedMCQ(
        **item,
        difficulty=difficulty,
        question_type="mcq",
        generation_source="fallback",
    ).model_dump()


def generate_ai_question(role: str, difficulty: str, excluded_texts: Iterable[str] = ()) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return fallback_question(role, difficulty, excluded_texts)

    excluded = list(excluded_texts)[-20:]
    prompt = {
        "role": role,
        "difficulty": difficulty,
        "task": "Generate one professional, role-specific, single-correct-answer technical MCQ.",
        "requirements": [
            "Return exactly four unique plausible options.",
            "correct_option_index must be an integer from 0 to 3.",
            "Give a concise factual explanation.",
            "Do not repeat any excluded question.",
        ],
        "excluded_questions": excluded,
        "json_schema": {
            "question_text": "string",
            "options": ["string", "string", "string", "string"],
            "correct_option_index": 0,
            "correct_answer_explanation": "string",
            "topic": "string",
            "difficulty": difficulty,
            "question_type": "mcq",
            "generation_source": "groq",
        },
    }
    try:
        response = Groq(api_key=api_key).chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            messages=[
                {"role": "system", "content": "You are a precise technical assessment author. Return only valid JSON."},
                {"role": "user", "content": json.dumps(prompt)},
            ],
            response_format={"type": "json_object"},
            temperature=0.5,
            max_completion_tokens=1200,
            timeout=30.0,
        )
        data = json.loads(response.choices[0].message.content or "{}")
        data["generation_source"] = "groq"
        validated = GeneratedMCQ.model_validate(data)
        if _normalise(validated.question_text) in {_normalise(item) for item in excluded}:
            raise ValueError("Generated question is a duplicate")
        return validated.model_dump()
    except (json.JSONDecodeError, ValidationError, ValueError, Exception):
        return fallback_question(role, difficulty, excluded_texts)
