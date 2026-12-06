import { useEffect, useRef, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

import api from "../services/api";
import Navbar from "../components/Navbar";
import VideoFeed from "../components/VideoFeed";

function getErrorMessage(error, fallback) {
  const detail = error.response?.data?.detail;

  return typeof detail === "string" ? detail : fallback;
}

function InterviewRoom() {
  const { sessionId } = useParams();

  return (
    <AssessmentRoom
      key={sessionId}
      sessionId={sessionId}
    />
  );
}

function AssessmentRoom({ sessionId }) {
  const navigate = useNavigate();

  const [session, setSession] = useState(null);
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");

  const [initializing, setInitializing] = useState(true);
  const [loading, setLoading] = useState(false);
  const [submitLoading, setSubmitLoading] = useState(false);
  const [ending, setEnding] = useState(false);

  const [error, setError] = useState("");
  const [questionCount, setQuestionCount] = useState(0);
  const [totalQuestions, setTotalQuestions] = useState(5);
  const [answeredCount, setAnsweredCount] = useState(0);
  const [answerSaved, setAnswerSaved] = useState(false);

  const [resumeBlocked, setResumeBlocked] = useState(false);

  const requestLock = useRef(false);
  const initializationRef = useRef(null);
  const savedQuestionId = useRef(null);

  const busy =
    initializing || loading || submitLoading || ending;

  const progress =
    totalQuestions > 0
      ? Math.min(
          100,
          Math.round((answeredCount / totalQuestions) * 100)
        )
      : 0;

  // ==========================================
  // 1. INITIALIZE INTERVIEW
  // ==========================================

  useEffect(() => {
    let active = true;

    if (!initializationRef.current) {
      initializationRef.current = Promise.resolve().then(
        async () => {
          // Load session information first

          const sessionResponse = await api.get(
            `/interview/${sessionId}`
          );

          const sessionData = sessionResponse.data;

          if (sessionData.status === "completed") {
            return {
              completed: true,
            };
          }

          const limit =
            Number(sessionData.total_questions) || 5;

          // Read existing interview progress

          const reportResponse = await api.get(
            `/interview/${sessionId}/report`
          );

          const reportData = reportResponse.data;

          const generated = Number(
            reportData.generated_questions ??
              reportData.total_questions ??
              0
          );

          const attempted = Number(
            reportData.total_answers ??
              reportData.answered_questions ??
              0
          );

          const result = {
            completed: false,
            session: sessionData,
            limit,
            generated,
            attempted,
            question: null,
            resumeBlocked: false,
          };

          if (generated > attempted) {
            const currentResponse = await api.get(
              `/interview/${sessionId}/question/current`
            );
            return { ...result, question: currentResponse.data };
          }

          // No additional questions required

          if (generated >= limit) {
            return result;
          }

          // Generate the first or next question

          const questionResponse = await api.post(
            `/interview/${sessionId}/question`
          );

          return {
            ...result,
            question: questionResponse.data,
            generated: generated + 1,
          };
        }
      );
    }

    initializationRef.current
      .then((data) => {
        if (!active) return;

        if (data.completed) {
          navigate(`/report/${sessionId}`, {
            replace: true,
          });

          return;
        }

        setSession(data.session);
        setTotalQuestions(data.limit);
        setQuestionCount(data.generated);
        setAnsweredCount(data.attempted);
        setQuestion(data.question);
        setResumeBlocked(data.resumeBlocked);

        if (data.resumeBlocked) {
          setError(
            "This session contains previously generated unanswered questions. " +
            "The current backend cannot restore them safely. " +
            "Please finish this session or start a new assessment."
          );
        }
      })
      .catch((err) => {
        if (!active) return;

        console.error("Interview initialization failed:", err);

        setError(
          getErrorMessage(
            err,
            "Unable to initialize the assessment."
          )
        );
      })
      .finally(() => {
        if (active) {
          setInitializing(false);
        }
      });

    return () => {
      active = false;
    };
  }, [sessionId, navigate]);

  // ==========================================
  // 2. GENERATE NEXT QUESTION
  // ==========================================

  const generateQuestion = async () => {
    if (questionCount >= totalQuestions) {
      return false;
    }

    try {
      setLoading(true);
      setError("");

      const response = await api.post(
        `/interview/${sessionId}/question`
      );

      // Clear previous answer only after API success

      setQuestion(response.data);
      setQuestionCount((previous) => previous + 1);

      setAnswer("");
      setAnswerSaved(false);
      savedQuestionId.current = null;

      return true;
    } catch (err) {
      console.error(
        "Question generation failed:",
        err.response?.data
      );

      setError(
        getErrorMessage(
          err,
          "Failed to generate the next question. Please retry."
        )
      );

      return false;
    } finally {
      setLoading(false);
    }
  };

  // ==========================================
  // 3. SAVE ANSWER TO DATABASE
  // ==========================================

  const submitAnswer = async () => {
    if (!question?.id) {
      setError("No question is available.");
      return false;
    }

    // Prevent repeat submission after success

    if (savedQuestionId.current === question.id) {
      return true;
    }

    if (!answer.trim()) {
      setError("Please select or enter your answer.");
      return false;
    }

    // Validate MCQ answer

    if (
      question.question_type === "mcq" &&
      !question.options?.includes(answer)
    ) {
      setError("Please select a valid answer option.");
      return false;
    }

    try {
      setSubmitLoading(true);
      setError("");

      const response = await api.post(
        `/interview/${sessionId}/answer`,
        {
          question_id: question.id,
          answer_text: answer.trim(),
          selected_option_index:
            question.question_type === "mcq"
              ? question.options.indexOf(answer)
              : null,
        }
      );

      console.log(
        "Answer saved:",
        response.data.id
      );

      // Record successful submission locally

      savedQuestionId.current = question.id;

      setAnswerSaved(true);
      setAnsweredCount((previous) => previous + 1);

      return true;
    } catch (err) {
      console.error(
        "Answer submission failed:",
        err.response?.data
      );

      setError(
        getErrorMessage(
          err,
          "Your answer could not be saved. Please try again."
        )
      );

      return false;
    } finally {
      setSubmitLoading(false);
    }
  };

  // ==========================================
  // 4. COMPLETE ASSESSMENT
  // ==========================================

  const finishAssessment = async () => {
    try {
      setEnding(true);
      setError("");

      await api.post(
        `/interview/${sessionId}/end`
      );

      // Navigate only when the backend succeeds

      navigate(`/report/${sessionId}`, {
        replace: true,
      });

      return true;
    } catch (err) {
      console.error(
        "Assessment completion failed:",
        err.response?.data
      );

      setError(
        getErrorMessage(
          err,
          "Unable to complete the assessment. Please retry."
        )
      );

      return false;
    } finally {
      setEnding(false);
    }
  };

  // ==========================================
  // 5. SAVE & NEXT
  // ==========================================

  const saveAndNext = async () => {
    if (busy || requestLock.current) {
      return;
    }

    requestLock.current = true;

    try {
      // Save the current answer first

      const saved = await submitAnswer();

      // Never continue if answer submission fails

      if (!saved) {
        return;
      }

      // Finish automatically on the final question

      if (questionCount >= totalQuestions) {
        await finishAssessment();
        return;
      }

      // Generate next question only after saving

      await generateQuestion();
    } finally {
      requestLock.current = false;
    }
  };

  // ==========================================
  // 6. END INTERVIEW MANUALLY
  // ==========================================

  const endInterview = async () => {
    if (busy || requestLock.current || !session) {
      return;
    }

    const pendingAnswer =
      question &&
      answer.trim() &&
      savedQuestionId.current !== question.id;

    const projectedAnswers =
      answeredCount + (pendingAnswer ? 1 : 0);

    if (projectedAnswers < totalQuestions) {
      const confirmed = window.confirm(
        "Some questions are unanswered. " +
        "Are you sure you want to finish the assessment?"
      );

      if (!confirmed) return;
    }

    requestLock.current = true;

    try {
      // Save selected answer before ending

      if (pendingAnswer) {
        const saved = await submitAnswer();

        if (!saved) {
          return;
        }
      }

      await finishAssessment();
    } finally {
      requestLock.current = false;
    }
  };

  // ==========================================
  // 7. FULLSCREEN MODE
  // ==========================================

  const enterFullscreen = async () => {
    try {
      if (!document.fullscreenElement) {
        if (!document.documentElement.requestFullscreen) {
          setError("Fullscreen is unavailable in this browser.");
          return;
        }

        await document.documentElement.requestFullscreen();
      }
    } catch (err) {
      console.error("Fullscreen error:", err);
      setError("Unable to enter fullscreen mode.");
    }
  };

  const isMCQ =
    question?.question_type === "mcq" &&
    Array.isArray(question.options) &&
    question.options.length > 0;

  // ==========================================
  // 8. INTERVIEW USER INTERFACE
  // ==========================================

  return (
    <div className="leetcode-page">

      <Navbar />

      <div className="leetcode-container">

        {/* Assessment Header */}

        <div className="leetcode-hero">
          <h1>Intervexa Assessment</h1>

          <p>
            {session?.role || "Technical Assessment"}

            {session?.difficulty
              ? ` | ${session.difficulty.toUpperCase()}`
              : ""}
          </p>

          <p>
            Camera-based face monitoring remains active
            during the assessment.
          </p>

          <div className="assessment-header-actions">

            <button
              type="button"
              onClick={enterFullscreen}
              className="btn-dark"
            >
              Enter Fullscreen
            </button>

            <button
              type="button"
              onClick={endInterview}
              disabled={busy || !session}
            >
              {ending
                ? "Completing..."
                : "End Assessment"}
            </button>

          </div>
        </div>

        {/* Progress Section */}

        <div className="assessment-progress-card">

          <div className="assessment-progress-header">

            <div>
              <h3>Assessment Progress</h3>

              <p>
                {answeredCount} of {totalQuestions} answers saved
              </p>
            </div>

            <strong>{progress}%</strong>

          </div>

          <div
            className="assessment-progress-track"
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Assessment completion"
          >
            <div
              className="assessment-progress-fill"
              style={{ width: `${progress}%` }}
            />
          </div>

        </div>

        {/* Main Assessment Layout */}

        <div className="assessment-room-grid">

          {/* Main Question Panel */}

          <main className="assessment-question-panel">

            {error && (
              <div
                className="assessment-error"
                role="alert"
              >
                {error}
              </div>
            )}

            {initializing || loading ? (

              <div className="assessment-empty">
                <div className="assessment-loader" />

                <h3>
                  {initializing
                    ? "Preparing Assessment..."
                    : "Generating Question..."}
                </h3>

                <p>Please keep this page open.</p>
              </div>

            ) : question ? (

              <>
                {/* Question Header */}

                <div className="assessment-question-header">

                  <h2>Interview Question</h2>

                  <span className="assessment-question-number">
                    Question {questionCount} of {totalQuestions}
                  </span>

                </div>

                {/* Question Information */}

                <div className="assessment-question-content">

                  <div className="assessment-question-tags">

                    <span>
                      {question.topic ||
                        session?.role ||
                        "Technical"}
                    </span>

                    <span>
                      {question.difficulty || "Medium"}
                    </span>

                    <span>
                      {isMCQ
                        ? "Single Choice"
                        : "Descriptive"}
                    </span>

                  </div>

                  <h2>{question.question_text}</h2>

                  <p>
                    {isMCQ
                      ? "Select the most appropriate answer."
                      : "Enter your answer below."}
                  </p>

                </div>

                {/* MCQ Options */}

                {isMCQ ? (

                  <fieldset
                    className="assessment-options"
                    disabled={busy || answerSaved}
                    aria-label="Answer options"
                  >

                    {question.options.map((option, index) => (

                      <label
                        key={index}
                        className={`assessment-option ${
                          answer === option
                            ? "assessment-option-selected"
                            : ""
                        }`}
                      >

                        <input
                          type="radio"
                          name={`answer-${question.id}`}
                          value={option}
                          checked={answer === option}
                          onChange={(event) =>
                            setAnswer(event.target.value)
                          }
                        />

                        <span className="assessment-option-letter">
                          {String.fromCharCode(65 + index)}
                        </span>

                        <span className="assessment-option-text">
                          {option}
                        </span>

                        {answer === option && (
                          <span className="assessment-option-check">
                            ✓
                          </span>
                        )}

                      </label>

                    ))}

                  </fieldset>

                ) : (

                  <textarea
                    className="assessment-textarea"
                    value={answer}
                    onChange={(event) =>
                      setAnswer(event.target.value)
                    }
                    placeholder="Type your answer here..."
                    disabled={busy || answerSaved}
                    rows={8}
                  />

                )}

                {/* Answer Status */}

                <div className="assessment-answer-status">

                  {answerSaved ? (

                    <span style={{ color: "#15803d" }}>
                      ✓ Answer saved successfully
                    </span>

                  ) : answer.trim() ? (

                    <span style={{ color: "#2563eb" }}>
                      Answer selected
                    </span>

                  ) : (

                    <span>
                      No answer selected
                    </span>

                  )}

                </div>

                {/* Save and Next Button */}

                <div className="assessment-footer">

                  <span>
                    {Math.max(
                      0,
                      totalQuestions - answeredCount
                    )} questions remaining
                  </span>

                  <button
                    type="button"
                    className="assessment-next-button"
                    onClick={saveAndNext}
                    disabled={
                      busy ||
                      (!answer.trim() && !answerSaved)
                    }
                  >

                    {ending
                      ? "Completing Assessment..."
                      : submitLoading
                        ? "Saving Answer..."
                        : questionCount >= totalQuestions
                          ? "Finish Assessment"
                          : answerSaved
                            ? "Retry Next Question"
                            : "Save & Next →"}

                  </button>

                </div>

              </>

            ) : (

              <div className="assessment-empty">

                <h3>
                  {resumeBlocked
                    ? "Unable to Resume Question"
                    : "No Question Available"}
                </h3>

                {session && (
                  <button
                    type="button"
                    onClick={endInterview}
                    disabled={busy}
                  >
                    Finish Assessment
                  </button>
                )}

                {!session && (
                  <button
                    type="button"
                    onClick={() => window.location.reload()}
                  >
                    Retry
                  </button>
                )}

                <button
                  type="button"
                  className="btn-dark"
                  onClick={() => navigate("/interview")}
                >
                  Start New Assessment
                </button>

              </div>

            )}

          </main>

          {/* Right Sidebar */}

          <aside className="assessment-sidebar">

            {/* Background Camera Monitoring */}

            {session && (
              <VideoFeed sessionId={sessionId} />
            )}

            {/* Question Progress Navigator */}

            <div className="assessment-navigation-card">

              <h3>Question Progress</h3>

              <div className="assessment-number-grid">

                {Array.from(
                  { length: totalQuestions },
                  (_, index) => {

                    const number = index + 1;

                    const status =
                      number <= answeredCount
                        ? "completed"
                        : number === questionCount
                          ? "current"
                          : "pending";

                    return (
                      <div
                        key={number}
                        className={`assessment-number ${status}`}
                        title={`Question ${number}: ${status}`}
                      >
                        {number}
                      </div>
                    );
                  }
                )}

              </div>

              <div className="assessment-legend">

                <div>
                  <span className="legend-dot completed" />
                  Answered: {answeredCount}
                </div>

                <div>
                  <span className="legend-dot current" />
                  Current Question
                </div>

                <div>
                  <span className="legend-dot pending" />
                  Remaining: {
                    Math.max(0, totalQuestions - answeredCount)
                  }
                </div>

              </div>

            </div>

            {/* Instructions */}

            <div className="assessment-instructions">

              <h3>Assessment Instructions</h3>

              <p>
                • Keep your face visible.
              </p>

              <p>
                • Select one answer for each MCQ.
              </p>

              <p>
                • Click Save & Next to record your answer.
              </p>

              <p>
                • Avoid refreshing the assessment page.
              </p>

              <p>
                • Your results will appear after completion.
              </p>

            </div>

          </aside>

        </div>

      </div>

    </div>
  );
}

export default InterviewRoom;
