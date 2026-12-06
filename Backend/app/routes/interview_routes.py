from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config.database import get_db
from app.models.answer_model import Answer
from app.models.interview_model import InterviewSession
from app.models.question_model import Question
from app.schemas.answer_schema import AnswerCreate, AnswerResponse
from app.schemas.ai_hiring_schema import AIHiringAnalysisResponse
from app.schemas.interview_schema import InterviewCreate, InterviewResponse
from app.schemas.proctor_schema import ProctorEventCreate, ProctorEventResponse
from app.schemas.report_schema import ReportResponse
from app.services.ai_hiring_service import generate_ai_hiring_analysis
from app.services.ai_question_service import generate_ai_question
from app.services.answer_evaluation_service import evaluate_answer
from app.services.answer_service import DuplicateAnswerError, create_answer
from app.services.clerk_auth_service import verify_clerk_token
from app.services.clerk_user_service import get_or_create_clerk_user
from app.services.interview_service import create_interview_session, end_interview_by_id, get_user_interviews
from app.services.proctor_service import create_proctor_event, get_proctor_events
from app.services.question_service import create_question, public_question
from app.services.report_service import generate_report


router = APIRouter(prefix="/interview", tags=["Interview"])


def _owned_session(db: Session, session_id: int, clerk_user: dict) -> InterviewSession:
    user = get_or_create_clerk_user(db, clerk_user)
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    return session


@router.post("/start", response_model=InterviewResponse)
def start_interview(data: InterviewCreate, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    user = get_or_create_clerk_user(db, clerk_user)
    return create_interview_session(db=db, data=data, user_id=user.id)


@router.get("/my-sessions", response_model=list[InterviewResponse])
def my_sessions(db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    user = get_or_create_clerk_user(db, clerk_user)
    return get_user_interviews(db=db, user_id=user.id)


@router.get("/history")
def assessment_history(db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    user = get_or_create_clerk_user(db, clerk_user)
    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user.id, InterviewSession.status == "completed").order_by(InterviewSession.ended_at.asc()).all()
    items = []
    previous_comparable = {}
    for session in sessions:
        report = generate_report(db, session.id, include_answer_key=False)
        key = (session.role.casefold(), session.difficulty.casefold())
        score = report["assessment_score"]
        previous = previous_comparable.get(key)
        improvement = round(score - previous, 2) if score is not None and previous is not None else None
        items.append({"assessment_id": session.id, "date": session.ended_at, "role": session.role, "difficulty": session.difficulty, "assessment_score": score, "classification": report["performance_classification"], "improvement_vs_comparable": improvement})
        if score is not None:
            previous_comparable[key] = score
    scores = [item["assessment_score"] for item in items if item["assessment_score"] is not None]
    return {"assessments": list(reversed(items)), "average_performance": round(sum(scores) / len(scores), 2) if scores else None, "best_performance": max(scores) if scores else None}


@router.get("/{session_id}", response_model=InterviewResponse)
def get_interview(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    return _owned_session(db, session_id, clerk_user)


@router.get("/{session_id}/question/current")
def current_question(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    question = db.query(Question).outerjoin(Answer, (Answer.question_id == Question.id) & (Answer.session_id == session_id)).filter(Question.session_id == session_id, Answer.id.is_(None)).order_by(Question.question_number).first()
    if not question:
        raise HTTPException(status_code=404, detail="No unanswered generated question")
    return public_question(question)


@router.post("/{session_id}/question")
def generate_question_for_interview(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Completed assessments cannot be modified")
    existing = db.query(Question).filter(Question.session_id == session_id).order_by(Question.question_number).all()
    unanswered = db.query(Question).outerjoin(Answer, (Answer.question_id == Question.id) & (Answer.session_id == session_id)).filter(Question.session_id == session_id, Answer.id.is_(None)).order_by(Question.question_number).first()
    if unanswered:
        return public_question(unanswered)
    if len(existing) >= session.total_questions:
        raise HTTPException(status_code=400, detail="Question limit reached. Please end the assessment.")
    generated = generate_ai_question(session.role, session.difficulty, [q.question_text for q in existing])
    question = create_question(db, session_id, len(existing) + 1, generated)
    return public_question(question)


@router.post("/{session_id}/answer", response_model=AnswerResponse)
def submit_answer(session_id: int, answer_data: AnswerCreate, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Completed assessments cannot be modified")
    question = db.query(Question).filter(Question.id == answer_data.question_id, Question.session_id == session_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question does not belong to this assessment")
    try:
        evaluation = evaluate_answer(question, answer_data.answer_text, answer_data.selected_option_index)
        answer = create_answer(
            db,
            session_id=session_id,
            question_id=question.id,
            answer_text=evaluation.get("answer_text", (answer_data.answer_text or "").strip()),
            selected_option_index=evaluation.get("selected_option_index", answer_data.selected_option_index),
            ai_score=evaluation["score"],
            ai_feedback=evaluation["feedback"],
            evaluation_status=evaluation["status"],
            response_duration_seconds=answer_data.response_duration_seconds,
        )
        return answer
    except DuplicateAnswerError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{session_id}/end", response_model=InterviewResponse)
def end_interview(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    if session.status == "completed":
        return session
    return end_interview_by_id(db=db, session_id=session_id, user_id=session.user_id)


@router.post("/{session_id}/proctor-event", response_model=ProctorEventResponse)
def save_proctor_event(session_id: int, event_data: ProctorEventCreate, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    if session.status == "completed":
        raise HTTPException(status_code=409, detail="Completed assessments cannot be modified")
    return create_proctor_event(db, session_id, event_data.event_type, event_data.severity, event_data.message)


@router.get("/{session_id}/proctor-events", response_model=list[ProctorEventResponse])
def list_proctor_events(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    _owned_session(db, session_id, clerk_user)
    return get_proctor_events(db, session_id)


@router.get("/{session_id}/report", response_model=ReportResponse)
def get_report(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    return generate_report(db, session_id, include_answer_key=session.status == "completed" and session.drive_id is None)


@router.get("/{session_id}/ai-hiring-analysis", response_model=AIHiringAnalysisResponse)
def get_ai_hiring_analysis(session_id: int, db: Session = Depends(get_db), clerk_user: dict = Depends(verify_clerk_token)):
    session = _owned_session(db, session_id, clerk_user)
    return generate_ai_hiring_analysis(db=db, session_id=session_id, user_id=session.user_id)
