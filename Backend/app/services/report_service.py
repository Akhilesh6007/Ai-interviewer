import json
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.answer_model import Answer
from app.models.interview_model import InterviewSession
from app.models.proctor_event_model import ProctorEvent
from app.models.question_model import Question
from app.models.user_model import User


def _classification(score: float | None) -> str:
    if score is None:
        return "Evaluation Incomplete"
    if score >= 90:
        return "Outstanding"
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Needs Improvement"
    return "Needs More Practice"


def _options(question: Question):
    try:
        return json.loads(question.options_json) if question.options_json else None
    except (TypeError, json.JSONDecodeError):
        return None


def generate_report(db: Session, session_id: int, include_answer_key: bool = True):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        raise ValueError("Interview session not found")
    questions = db.query(Question).filter(Question.session_id == session_id).order_by(Question.question_number, Question.id).all()
    raw_answers = db.query(Answer).filter(Answer.session_id == session_id).order_by(Answer.created_at, Answer.id).all()
    answers_by_question = {}
    for answer in raw_answers:
        answers_by_question.setdefault(answer.question_id, answer)
    events = db.query(ProctorEvent).filter(ProctorEvent.session_id == session_id).order_by(ProctorEvent.created_at).all()
    user = db.query(User).filter(User.id == session.user_id).first()

    configured = max(0, int(session.total_questions or 0))
    generated = len(questions)
    attempted = len(answers_by_question)
    unanswered = max(0, configured - attempted)
    evaluated = [a for a in answers_by_question.values() if a.evaluation_status == "evaluated" and a.ai_score is not None]
    correct = sum(1 for a in evaluated if a.ai_score == 10)
    incorrect = sum(1 for a in evaluated if a.ai_score == 0)
    pending = sum(1 for a in answers_by_question.values() if a.evaluation_status in {"pending", "unavailable", "legacy"} or a.ai_score is None)
    average = round(sum(a.ai_score for a in evaluated) / len(evaluated), 2) if evaluated else None
    accuracy = round(correct / len(evaluated) * 100, 2) if evaluated else None
    completion = round(attempted / configured * 100, 2) if configured else 0.0
    fully_evaluable = configured > 0 and generated == configured and all(
        q.question_type == "mcq" and not q.is_legacy and q.correct_option_index is not None for q in questions
    )
    assessment_score = round(correct / configured * 100, 2) if fully_evaluable else None
    evaluation_status = "complete" if fully_evaluable else ("unavailable" if generated and all(q.is_legacy for q in questions) else "incomplete")

    topics = defaultdict(lambda: {"questions": 0, "attempted": 0, "correct": 0, "incorrect": 0, "pending": 0})
    review = []
    for index, question in enumerate(questions, start=1):
        topic = question.topic or "Uncategorized"
        bucket = topics[topic]
        bucket["questions"] += 1
        answer = answers_by_question.get(question.id)
        options = _options(question)
        if answer:
            bucket["attempted"] += 1
            if answer.evaluation_status == "evaluated" and answer.ai_score == 10:
                bucket["correct"] += 1
                result = "correct"
            elif answer.evaluation_status == "evaluated" and answer.ai_score == 0:
                bucket["incorrect"] += 1
                result = "incorrect"
            else:
                bucket["pending"] += 1
                result = answer.evaluation_status or "pending"
        else:
            result = "unanswered"
        correct_answer = None
        if include_answer_key and options and question.correct_option_index is not None and 0 <= question.correct_option_index < len(options):
            correct_answer = options[question.correct_option_index]
        review.append({
            "question_id": question.id,
            "question_number": question.question_number or index,
            "question_text": question.question_text,
            "options": options,
            "candidate_answer": answer.answer_text if answer else None,
            "candidate_option_index": answer.selected_option_index if answer else None,
            "correct_answer": correct_answer,
            "correct_option_index": question.correct_option_index if include_answer_key else None,
            "explanation": question.correct_answer_explanation if include_answer_key else None,
            "result": result,
            "topic": topic,
            "difficulty": question.difficulty or session.difficulty,
            "marks": answer.ai_score if answer else 0,
            "response_duration_seconds": answer.response_duration_seconds if answer else None,
        })

    topic_performance = []
    for topic, values in sorted(topics.items()):
        topic_evaluated = values["correct"] + values["incorrect"]
        topic_performance.append({"topic": topic, **values, "topic_score": round(values["correct"] / topic_evaluated * 100, 2) if topic_evaluated else None})

    severity = {level: sum(1 for event in events if (event.severity or "medium").lower() == level) for level in ("high", "medium", "low")}
    integrity_status = "Manual review recommended" if severity["high"] else ("Review signals" if severity["medium"] else "No elevated signals")
    penalty = severity["high"] * 10 + severity["medium"] * 5
    penalty_adjusted = max(0.0, assessment_score - penalty) if assessment_score is not None else None
    duration = int((session.ended_at - session.started_at).total_seconds()) if session.started_at and session.ended_at else None
    classification = _classification(assessment_score)
    return {
        "assessment_id": session.id,
        "session_id": session.id,
        "drive_id": session.drive_id,
        "candidate": {"id": user.id, "name": user.name, "email": user.email} if user else None,
        "role": session.role,
        "difficulty": session.difficulty,
        "status": session.status,
        "started_at": session.started_at,
        "completed_at": session.ended_at,
        "total_time_seconds": duration,
        "total_configured_questions": configured,
        "total_generated_questions": generated,
        "attempted_questions": attempted,
        "unanswered_questions": unanswered,
        "correct_answers": correct,
        "incorrect_answers": incorrect,
        "pending_evaluations": pending,
        "average_answer_score": average,
        "assessment_score": assessment_score,
        "accuracy": accuracy,
        "completion_percentage": completion,
        "evaluation_status": evaluation_status,
        "performance_classification": classification,
        "topic_performance": topic_performance,
        "question_review": review,
        "proctoring": {
            "total_events": len(events), **{f"{key}_severity_events": value for key, value in severity.items()},
            "monitoring_available": bool(events), "manual_review_status": "pending" if severity["high"] else "not_required",
            "events": [{"id": e.id, "type": e.event_type, "severity": e.severity, "description": e.message, "timestamp": e.created_at} for e in events],
        },
        "integrity_status": integrity_status,
        "penalty_adjusted_score": penalty_adjusted,
        "penalty_explanation": "Legacy compatibility indicator only; integrity signals do not change the technical assessment score.",
        "generated_at": datetime.now(timezone.utc),
        "total_questions": generated,
        "total_answers": attempted,
        "average_score": average,
        "final_score": assessment_score,
        "selection_percentage": assessment_score,
        "selection_status": classification,
    }
