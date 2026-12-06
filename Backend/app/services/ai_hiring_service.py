import json
import os

from groq import Groq
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from app.models.performance_coach_model import PerformanceCoachCache
from app.services.report_service import generate_report


class _RoadmapDay(BaseModel):
    day: int = Field(ge=1, le=7)
    focus: str
    action: str


class _CoachPayload(BaseModel):
    overall_performance_summary: str
    technical_strengths: list[str]
    technical_weaknesses: list[str]
    skill_gaps: list[str]
    recommended_topics: list[str]
    practical_exercises: list[str]
    preparation_roadmap: list[_RoadmapDay]
    next_assessment_recommendation: str


def _fallback(report: dict) -> dict:
    topics = report["topic_performance"]
    scored = [item for item in topics if item["topic_score"] is not None]
    strengths = [item["topic"] for item in scored if item["topic_score"] >= 70]
    weaknesses = [item["topic"] for item in scored if item["topic_score"] < 70]
    unavailable = not scored
    summary = (
        "Objective coaching is limited because this assessment does not contain enough evaluated topic data."
        if unavailable else
        f"You completed {report['completion_percentage']}% of the assessment with {report['accuracy']}% accuracy across evaluated answers."
    )
    focus = weaknesses or ["core concepts for the selected role"]
    roadmap = [{"day": day, "focus": focus[(day - 1) % len(focus)], "action": "Review the concept, write a short explanation, and solve two practice questions."} for day in range(1, 8)]
    return {
        "overall_performance_summary": summary,
        "technical_strengths": strengths,
        "technical_weaknesses": weaknesses,
        "skill_gaps": weaknesses,
        "recommended_topics": focus,
        "practical_exercises": [f"Complete a focused practice set on {topic}." for topic in focus],
        "preparation_roadmap": roadmap,
        "next_assessment_recommendation": "Retake a comparable role and difficulty assessment after completing the roadmap.",
    }


def _compat(payload: dict, report: dict, source: str) -> dict:
    risk = report["integrity_status"]
    roadmap = payload["preparation_roadmap"]
    gaps = payload["skill_gaps"]
    return {**payload, "source": source, "overall_recommendation": "Learning recommendation only — no hiring prediction", "hiring_confidence": 0, "technical_fit": payload["overall_performance_summary"], "communication_fit": "Not evaluated by the objective MCQ assessment.", "integrity_risk": risk, "leetcode_readiness": "Not evaluated in this assessment report.", "strengths": payload["technical_strengths"], "weaknesses": payload["technical_weaknesses"], "recruiter_notes": "Technical coaching and proctoring signals require independent human review.", "improvement_roadmap": [f"Day {item['day']}: {item['focus']} — {item['action']}" for item in roadmap], "skill_gap_analysis": [{"skill": gap, "level": "Needs practice", "reason": "Derived from evaluated topic performance."} for gap in gaps]}


def generate_ai_hiring_analysis(db: Session, session_id: int, user_id: int):
    cached = db.query(PerformanceCoachCache).filter(PerformanceCoachCache.session_id == session_id).first()
    if cached:
        return json.loads(cached.payload_json)
    report = generate_report(db, session_id, include_answer_key=False)
    fallback = _fallback(report)
    source = "rule_based"
    payload = fallback
    api_key = os.getenv("GROQ_API_KEY")
    if api_key:
        safe_input = {key: report[key] for key in ("role", "difficulty", "completion_percentage", "accuracy", "assessment_score", "evaluation_status", "topic_performance")}
        try:
            response = Groq(api_key=api_key).chat.completions.create(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                messages=[{"role": "system", "content": "Create evidence-based technical learning coaching. Do not predict hiring. Return only JSON."}, {"role": "user", "content": json.dumps({"assessment": safe_input, "required_fields": list(_CoachPayload.model_fields)})}],
                response_format={"type": "json_object"}, temperature=0.3, max_completion_tokens=1800, timeout=30.0,
            )
            payload = _CoachPayload.model_validate_json(response.choices[0].message.content or "{}").model_dump()
            source = "groq"
        except (ValidationError, json.JSONDecodeError, Exception):
            payload = fallback
    result = _compat(payload, report, source)
    db.add(PerformanceCoachCache(session_id=session_id, payload_json=json.dumps(result), source=source))
    db.commit()
    return result
