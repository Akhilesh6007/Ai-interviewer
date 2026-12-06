from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.answer_model import Answer


class DuplicateAnswerError(ValueError):
    pass


def create_answer(db: Session, *, session_id: int, question_id: int, answer_text: str, selected_option_index: int | None, ai_score: int | None, ai_feedback: str, evaluation_status: str, response_duration_seconds: int | None = None) -> Answer:
    existing = db.query(Answer).filter(Answer.session_id == session_id, Answer.question_id == question_id).first()
    if existing:
        raise DuplicateAnswerError("An answer for this question has already been submitted")
    answer = Answer(
        session_id=session_id,
        question_id=question_id,
        answer_text=answer_text,
        selected_option_index=selected_option_index,
        ai_score=ai_score,
        ai_feedback=ai_feedback,
        evaluation_status=evaluation_status,
        response_duration_seconds=response_duration_seconds,
    )
    db.add(answer)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateAnswerError("An answer for this question has already been submitted") from exc
    db.refresh(answer)
    return answer
