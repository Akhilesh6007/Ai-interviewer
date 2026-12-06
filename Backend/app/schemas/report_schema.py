from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel


class TopicPerformance(BaseModel):
    topic: str
    questions: int
    attempted: int
    correct: int
    incorrect: int
    pending: int
    topic_score: Optional[float]


class QuestionReview(BaseModel):
    question_id: int
    question_number: int
    question_text: str
    options: Optional[List[str]]
    candidate_answer: Optional[str]
    candidate_option_index: Optional[int]
    correct_answer: Optional[str]
    correct_option_index: Optional[int]
    explanation: Optional[str]
    result: str
    topic: str
    difficulty: str
    marks: Optional[int]
    response_duration_seconds: Optional[int]


class ReportResponse(BaseModel):
    assessment_id: int
    session_id: int
    drive_id: Optional[int]
    candidate: Optional[dict[str, Any]]
    role: str
    difficulty: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    total_time_seconds: Optional[int]
    total_configured_questions: int
    total_generated_questions: int
    attempted_questions: int
    unanswered_questions: int
    correct_answers: int
    incorrect_answers: int
    pending_evaluations: int
    average_answer_score: Optional[float]
    assessment_score: Optional[float]
    accuracy: Optional[float]
    completion_percentage: float
    evaluation_status: str
    performance_classification: str
    topic_performance: List[TopicPerformance]
    question_review: List[QuestionReview]
    proctoring: dict[str, Any]
    integrity_status: str
    penalty_adjusted_score: Optional[float]
    penalty_explanation: str
    generated_at: datetime
    total_questions: int
    total_answers: int
    average_score: Optional[float]
    final_score: Optional[float]
    selection_percentage: Optional[float]
    selection_status: str
