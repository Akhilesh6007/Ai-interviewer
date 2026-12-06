import json
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config.database import Base
from app.config.migrations import ensure_schema
from app.models.answer_model import Answer
from app.models.hiring_drive_model import HiringDrive  # noqa: F401
from app.models.interview_model import InterviewSession
from app.models.proctor_event_model import ProctorEvent
from app.models.question_model import Question
from app.models.user_model import User
from app.services.ai_question_service import fallback_question
from app.services.answer_evaluation_service import evaluate_answer
from app.services.answer_service import DuplicateAnswerError, create_answer
from app.services.report_service import generate_report
from app.services.proctor_service import create_proctor_event
from app.routes.interview_routes import _owned_session, submit_answer
from app.schemas.answer_schema import AnswerCreate


class AssessmentEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine)()
        user = User(name="Test Candidate", email="candidate@example.test", role="student", clerk_user_id="candidate-clerk")
        self.db.add(user); self.db.commit(); self.db.refresh(user)
        self.session = InterviewSession(user_id=user.id, role="Backend Developer", difficulty="medium", total_questions=2, status="active")
        self.db.add(self.session); self.db.commit(); self.db.refresh(self.session)

    def tearDown(self):
        self.db.close(); self.engine.dispose()

    def question(self, number=1, legacy=False):
        item = fallback_question("Backend Developer", "medium")
        question = Question(session_id=self.session.id, question_number=number, question_text=item["question_text"], options_json=json.dumps(item["options"]) if not legacy else None, correct_option_index=item["correct_option_index"] if not legacy else None, correct_answer_explanation=item["correct_answer_explanation"] if not legacy else None, topic=item["topic"], difficulty="medium", question_type="mcq", generation_source="legacy" if legacy else "fallback", is_legacy=legacy)
        self.db.add(question); self.db.commit(); self.db.refresh(question)
        return question

    def test_fallback_mcq_is_structurally_valid(self):
        item = fallback_question("Backend Developer", "hard")
        self.assertEqual(len(item["options"]), 4)
        self.assertEqual(len(set(item["options"])), 4)
        self.assertIn(item["correct_option_index"], range(4))
        self.assertTrue(item["correct_answer_explanation"])

    def test_correct_and_incorrect_scoring(self):
        question = self.question()
        correct = evaluate_answer(question, None, question.correct_option_index)
        wrong_index = (question.correct_option_index + 1) % 4
        incorrect = evaluate_answer(question, None, wrong_index)
        self.assertEqual(correct["score"], 10)
        self.assertEqual(incorrect["score"], 0)

    def test_invalid_option_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_answer(self.question(), None, 8)

    def test_duplicate_submission_is_prevented(self):
        question = self.question()
        values = dict(session_id=self.session.id, question_id=question.id, answer_text="answer", selected_option_index=0, ai_score=0, ai_feedback="Incorrect", evaluation_status="evaluated")
        create_answer(self.db, **values)
        with self.assertRaises(DuplicateAnswerError):
            create_answer(self.db, **values)

    def test_report_counts_unanswered_and_topics(self):
        question = self.question()
        create_answer(self.db, session_id=self.session.id, question_id=question.id, answer_text="answer", selected_option_index=question.correct_option_index, ai_score=10, ai_feedback="Correct", evaluation_status="evaluated")
        report = generate_report(self.db, self.session.id)
        self.assertEqual(report["attempted_questions"], 1)
        self.assertEqual(report["unanswered_questions"], 1)
        self.assertEqual(report["correct_answers"], 1)
        self.assertEqual(report["completion_percentage"], 50.0)
        self.assertIsNone(report["assessment_score"])
        self.assertEqual(report["topic_performance"][0]["topic_score"], 100.0)

    def test_legacy_question_is_not_given_an_invented_key(self):
        evaluation = evaluate_answer(self.question(legacy=True), "anything", None)
        self.assertIsNone(evaluation["score"])
        self.assertEqual(evaluation["status"], "unavailable")

    def test_unauthorized_session_access_is_hidden(self):
        with self.assertRaises(HTTPException) as context:
            _owned_session(self.db, self.session.id, {"sub": "different-user", "email": "different@example.test"})
        self.assertEqual(context.exception.status_code, 404)

    def test_completed_session_cannot_accept_answer(self):
        question = self.question()
        self.session.status = "completed"; self.db.commit()
        with self.assertRaises(HTTPException) as context:
            submit_answer(self.session.id, AnswerCreate(question_id=question.id, selected_option_index=0), self.db, {"sub": "candidate-clerk"})
        self.assertEqual(context.exception.status_code, 409)

    def test_proctor_event_is_stored_and_summarized(self):
        create_proctor_event(self.db, self.session.id, "face_not_visible", "medium", "Face was temporarily not visible")
        report = generate_report(self.db, self.session.id)
        self.assertEqual(report["proctoring"]["total_events"], 1)
        self.assertEqual(report["proctoring"]["medium_severity_events"], 1)
        self.assertEqual(report["integrity_status"], "Review signals")


class MigrationTests(unittest.TestCase):
    def test_migration_is_backed_up_and_repeatable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.db"
            engine = create_engine(f"sqlite:///{path.as_posix()}")
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE questions (id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL, question_text VARCHAR NOT NULL, question_number INTEGER NOT NULL)"))
                connection.execute(text("CREATE TABLE answers (id INTEGER PRIMARY KEY, question_id INTEGER NOT NULL, session_id INTEGER NOT NULL, answer_text TEXT NOT NULL)"))
            backup = ensure_schema(engine)
            self.assertIsNotNone(backup)
            self.assertTrue(backup.exists())
            self.assertIsNone(ensure_schema(engine))
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
