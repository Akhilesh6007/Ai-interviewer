from typing import Optional

from pydantic import BaseModel, Field, model_validator


class AnswerCreate(BaseModel):
    question_id: int
    answer_text: Optional[str] = None
    selected_option_index: Optional[int] = Field(default=None, ge=0, le=3)
    response_duration_seconds: Optional[int] = Field(default=None, ge=0, le=86400)

    @model_validator(mode="after")
    def require_an_answer(self):
        if self.selected_option_index is None and not (self.answer_text or "").strip():
            raise ValueError("An answer is required")
        return self


class AnswerResponse(BaseModel):
    id: int
    question_id: int
    session_id: int
    answer_text: str
    selected_option_index: Optional[int] = None
    ai_score: Optional[int] = None
    ai_feedback: Optional[str] = None
    evaluation_status: str

    class Config:
        from_attributes = True
