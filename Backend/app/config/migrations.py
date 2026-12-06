"""Repeatable SQLite migrations for installations without Alembic history."""

import shutil
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import inspect, text


QUESTION_COLUMNS = {
    "options_json": "TEXT",
    "correct_option_index": "INTEGER",
    "correct_answer_explanation": "TEXT",
    "topic": "VARCHAR",
    "difficulty": "VARCHAR",
    "question_type": "VARCHAR NOT NULL DEFAULT 'mcq'",
    "generation_source": "VARCHAR NOT NULL DEFAULT 'legacy'",
    "is_legacy": "BOOLEAN NOT NULL DEFAULT 1",
}

ANSWER_COLUMNS = {
    "selected_option_index": "INTEGER",
    "evaluation_status": "VARCHAR NOT NULL DEFAULT 'legacy'",
    "response_duration_seconds": "INTEGER",
}


def _backup_sqlite_database(engine) -> Path | None:
    database = engine.url.database
    if not database or database == ":memory:":
        return None
    source = Path(database).resolve()
    if not source.exists():
        return None
    backup_dir = source.parent / "database" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = backup_dir / f"{source.stem}-pre-report-upgrade-{stamp}{source.suffix}"
    shutil.copy2(source, destination)
    return destination


def ensure_schema(engine) -> Path | None:
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    if "questions" not in tables or "answers" not in tables:
        return None
    question_names = {column["name"] for column in inspector.get_columns("questions")}
    answer_names = {column["name"] for column in inspector.get_columns("answers")}
    changes = [("questions", name, ddl) for name, ddl in QUESTION_COLUMNS.items() if name not in question_names]
    changes += [("answers", name, ddl) for name, ddl in ANSWER_COLUMNS.items() if name not in answer_names]
    if not changes:
        return None
    backup = _backup_sqlite_database(engine)
    with engine.begin() as connection:
        for table, name, ddl in changes:
            connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_answers_session_question ON answers(session_id, question_id)"))
    return backup
