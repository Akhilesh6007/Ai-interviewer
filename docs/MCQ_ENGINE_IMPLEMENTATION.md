# MCQ Engine Implementation

Groq uses the configurable `GROQ_MODEL` value, defaulting to `openai/gpt-oss-20b`. Responses use JSON mode and `GeneratedMCQ` validates question text, exactly four unique options, a 0–3 correct index, explanation, topic, difficulty, type, and source. Invalid or unavailable AI output uses a local bank with verified keys and explanations.

New questions persist options, correct index, explanation, topic, difficulty, type, source, and legacy status. Assessment endpoints expose only public question fields. Submitted MCQs are scored locally: correct = 10, incorrect = 0, unanswered = 0 in assessment-level scoring. Descriptive answers remain pending; legacy answers are unavailable.

The database and service layer both prevent more than one answer per session/question. Completed sessions reject questions, answers, and proctor events. Ownership is checked on all candidate interview endpoints. The current unanswered question endpoint safely resumes interrupted assessments.

