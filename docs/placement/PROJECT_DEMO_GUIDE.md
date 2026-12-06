# AI-Interviewer Placement Demo Guide

## 30-second introduction

"AI-Interviewer is my full-stack placement and early-stage recruitment prototype. A React client uses Clerk authentication and calls a FastAPI API backed by SQLAlchemy and SQLite. It generates role-specific questions with Groq, evaluates answers and recruiter summaries with Gemini, records browser-side proctoring signals with MediaPipe, supports company hiring drives, and analyzes LeetCode profiles. I also identified clear prototype limitations: authorization needs hardening, code execution is simulated, and automated tests are still required."

## Two-minute explanation

Start with the three users. Students practice interviews and coding; companies create invite-code drives; recruiters review rankings. In the browser, Clerk supplies a JWT and Axios attaches it to each API call. FastAPI verifies it against Clerk JWKS and maps the subject to a local user. During an interview, the API stores the session, asks Groq for a question with local fallbacks, sends submitted answer text to Gemini, stores the score and feedback, and computes a report using a transparent proctor-penalty formula. MediaPipe performs face counting locally. LeetCode GraphQL data drives a threshold-based template contest. SQLAlchemy persists seven table types in SQLite. The repository is a modular monolith, and the next steps are strict backend RBAC/ownership, PostgreSQL migrations, tests/CI, provider resilience, and a real sandboxed coding judge.

## Five-minute walkthrough

1. **Home and role choice (30 seconds):** show student/company/recruiter entry points. Say the UI role choice is convenient but currently too permissive and must not be treated as secure authorization.
2. **Student interview setup (45 seconds):** select role, difficulty, and question count. Explain the optional drive code and the `interview_sessions` row.
3. **Interview room (90 seconds):** show generated question, answer submission, score/feedback, question speech, and camera face status. Clarify that only camera monitoring is mounted in this active page and current proctor persistence has a known service contract bug.
4. **Report (45 seconds):** explain `mean(answer score)*10 - severity penalties`, clamped to 0-100. Emphasize that selection labels are decision support, not proof of hiring suitability.
5. **LeetCode and code editor (45 seconds):** fetch profile and generate a threshold/template contest. Explicitly state that Run output and submission scoring are simulated; no untrusted code is executed.
6. **Company/recruiter dashboards (45 seconds):** show drive links, candidates, and 70/30 interview/coding rank. Explain the missing recruiter role guard as the top security fix.

## Modules to open in an interview

- `frontend/src/App.jsx`: routes, token interceptor, client guards.
- `frontend/src/pages/InterviewRoom.jsx`: question/answer/media workflow.
- `frontend/src/components/VideoFeed.jsx`: MediaPipe and event cooldown.
- `Backend/app/routes/interview_routes.py`: orchestration and known bugs.
- `Backend/app/services/ai_question_service.py`: Groq and fallbacks.
- `Backend/app/services/answer_evaluation_service.py`: Gemini and score parsing.
- `Backend/app/services/report_service.py`: transparent formula.
- `Backend/app/services/clerk_auth_service.py`: identity trust boundary.
- `Backend/app/services/admin_service.py`: 70/30 ranking.

## Whiteboard script

Draw Users -> React -> FastAPI -> Services -> SQLite. Add Clerk above React/API, Groq/Gemini above Services, and LeetCode beside them. Put MediaPipe inside React. Say "REST modular monolith, synchronous external calls, SQLite demo persistence, no verified WebSockets." Then trace one interview request and close with the hardening roadmap.

## Likely recruiter questions after each step

- Role choice: "Can a user become recruiter?" Answer honestly: currently yes; backend-controlled role assignment is P0.
- Interview: "What if AI fails?" Explain local fallbacks and the need for timeouts/retry budgets.
- Proctoring: "Can it falsely accuse someone?" Yes; events need thresholds, confidence, human review, consent, and appeal.
- Report: "Why these weights?" They are prototype heuristics, transparent but not empirically validated.
- Coding: "Do you execute code?" No. Explain the architecture of a safe isolated judge.
- Recruiter: "Can candidates access others' reports?" Current ID-based authorization is incomplete and must be fixed before production.

## Offline/external-service backup

- Groq missing: local role-based text/MCQ fallback works.
- Gemini missing: answer-length and deterministic recruiter fallbacks work.
- LeetCode unavailable: explain the GraphQL call and use screenshots/demo data; no fallback is implemented.
- Clerk unavailable: no verified offline authentication path in the React UI; do not expose the legacy JWT route as a production fallback.

## Confirmed local run commands

```powershell
cd Backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

```powershell
cd frontend
npm install
npm run dev
```

Configuration names: `Backend/.env` for `CLERK_JWKS_URL`, `GROQ_API_KEY`, and `GEMINI_API_KEY`; `frontend/.env` for `VITE_CLERK_PUBLISHABLE_KEY` and optionally `VITE_API_BASE_URL`. Do not show values during a demo.

## Troubleshooting checklist

- Confirm backend is started from `Backend` so the relative SQLite path resolves correctly.
- Confirm Vite and FastAPI ports match CORS and `VITE_API_BASE_URL`.
- Check only variable presence, never print keys/tokens.
- Use a Chromium browser and allow camera/microphone.
- Expect the current GET-session NameError and proctor-event TypeError until fixed.
- If AI calls fail, verify the UI still shows documented fallbacks.
- Do not run `/demo/seed` on real data; it mutates the database and changes the caller's role.
