import json

from app.models.question_model import Question


def evaluate_answer(question: Question, answer_text: str | None, selected_option_index: int | None) -> dict:
    if question.question_type == "mcq":
        if question.is_legacy or question.correct_option_index is None or not question.options_json:
            return {"score": None, "feedback": "Objective answer key is unavailable for this legacy question.", "status": "unavailable"}
        options = json.loads(question.options_json)
        if selected_option_index is None and answer_text:
            try:
                selected_option_index = options.index(answer_text)
            except ValueError as exc:
                raise ValueError("The submitted answer is not one of this question's options") from exc
        if selected_option_index is None or selected_option_index < 0 or selected_option_index >= len(options):
            raise ValueError("A valid option index is required")
        correct = selected_option_index == question.correct_option_index
        return {
            "score": 10 if correct else 0,
            "feedback": "Correct answer." if correct else "Incorrect answer.",
            "status": "evaluated",
            "selected_option_index": selected_option_index,
            "answer_text": options[selected_option_index],
        }
    return {"score": None, "feedback": "Descriptive evaluation is pending.", "status": "pending"}
