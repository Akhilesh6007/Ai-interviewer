# Database Migration Report

Migration is implemented in `app/config/migrations.py` and runs before SQLAlchemy table creation. It inspects columns, applies only missing additions, and is safe to repeat.

Added to `questions`: `options_json`, `correct_option_index`, `correct_answer_explanation`, `topic`, `difficulty`, `question_type`, `generation_source`, and `is_legacy`.

Added to `answers`: `selected_option_index`, `evaluation_status`, and `response_duration_seconds`. A unique index enforces `(session_id, question_id)`.

Before alteration, the database was copied to `Backend/database/backups/ai_interview-pre-report-upgrade-20261206T093032Z.db`. Verification found 104 question rows and 37 answer rows both before and after migration. No records were deleted or rewritten. Existing questions default to legacy and retain their original scores/data.

