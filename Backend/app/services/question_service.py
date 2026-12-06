import json

from sqlalchemy.orm import Session

from app.models.question_model import Question


def create_question(db: Session, session_id: int, question_number: int, generated: dict) -> Question:
    question = Question(
        session_id=session_id,
        question_text=generated["question_text"],
        question_number=question_number,
        options_json=json.dumps(generated["options"]),
        correct_option_index=generated["correct_option_index"],
        correct_answer_explanation=generated["correct_answer_explanation"],
        topic=generated["topic"],
        difficulty=generated["difficulty"],
        question_type=generated.get("question_type", "mcq"),
        generation_source=generated.get("generation_source", "fallback"),
        is_legacy=False,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def public_question(question: Question) -> dict:
    return {
        "id": question.id,
        "session_id": question.session_id,
        "question_number": question.question_number,
        "question_text": question.question_text,
        "topic": question.topic,
        "difficulty": question.difficulty,
        "question_type": question.question_type,
        "options": json.loads(question.options_json) if question.options_json else None,
        "generation_source": question.generation_source,
    }
