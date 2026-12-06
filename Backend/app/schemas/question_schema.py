from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class GeneratedMCQ(BaseModel):
    question_text: str = Field(min_length=10, max_length=1000)
    options: List[str]
    correct_option_index: int = Field(ge=0, le=3)
    correct_answer_explanation: str = Field(min_length=5, max_length=2000)
    topic: str = Field(min_length=1, max_length=120)
    difficulty: str = Field(min_length=1, max_length=30)
    question_type: Literal["mcq"] = "mcq"
    generation_source: str = "groq"

    @field_validator("options")
    @classmethod
    def validate_options(cls, value: List[str]) -> List[str]:
        cleaned = [str(item).strip() for item in value]
        if len(cleaned) != 4 or any(not item for item in cleaned):
            raise ValueError("MCQs require exactly four non-empty options")
        if len({item.casefold() for item in cleaned}) != 4:
            raise ValueError("MCQ options must be unique")
        return cleaned


class QuestionResponse(BaseModel):
    id: int
    session_id: int
    question_text: str
    question_number: int
    topic: Optional[str] = None
    difficulty: Optional[str] = None
    question_type: str = "mcq"
    options: Optional[List[str]] = None
    generation_source: Optional[str] = None

    class Config:
        from_attributes = True
