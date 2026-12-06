from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text

from app.config.database import Base


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False, index=True)
    question_text = Column(String, nullable=False)
    question_number = Column(Integer, nullable=False)
    options_json = Column(Text, nullable=True)
    correct_option_index = Column(Integer, nullable=True)
    correct_answer_explanation = Column(Text, nullable=True)
    topic = Column(String, nullable=True)
    difficulty = Column(String, nullable=True)
    question_type = Column(String, nullable=False, default="mcq")
    generation_source = Column(String, nullable=False, default="legacy")
    is_legacy = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
