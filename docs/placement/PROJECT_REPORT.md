# AI-Interviewer: Complete Technical Project Report

**Repository analyzed:** `C:\Users\Akhilesh Kumar\OneDrive\Desktop\Ai-interviewer`  
**Evidence baseline:** branch `main`, commit `2c48c4c`  
**Analysis date:** 14 November 2026  
**Scope:** source-code review only; no paid AI requests, migrations, deployments, or user-data mutation were performed.

## 1. Cover Page

**AI-Interviewer**  
AI-Proctored Interview, Coding Practice, Hiring Drive, and Recruiter Decision-Support Platform  
Placement Project Technical Report

## 2. Executive Summary

AI-Interviewer is a React and FastAPI prototype for three users: students, companies, and recruiters. It combines Clerk identity, role-based dashboards, interview session persistence, Groq question generation, Gemini answer evaluation, browser-side MediaPipe face detection, deterministic report scoring, hiring-drive invite codes, LeetCode profile analysis, template coding contests, submission tracking, and recruiter rankings.

The repository demonstrates broad full-stack integration, but it is not production-ready. The most important distinction for interviews is between the intended product and verified implementation. Code execution is simulated, WebSockets are absent, several proctor components are not mounted, no automated tests exist, and serious authorization defects allow cross-user data access and self-promotion to recruiter/company roles. Present the system as a capable placement prototype with a clear hardening roadmap.

## 3. Abstract

The platform attempts to reduce fragmented placement preparation and manual early-stage screening. A candidate can configure an interview, receive AI-generated questions, submit answers, receive scores, and see an integrity-adjusted report. Companies create drives and inspect attempts. Recruiters compare candidates using interview, coding, and proctoring signals. The design is a modular monolith: a React SPA calls a FastAPI REST service, which uses SQLAlchemy against SQLite and connects synchronously to Clerk, Groq, Gemini, and LeetCode.

## 4. Introduction

Interview preparation tools often isolate mock questions, coding practice, identity, and reports. Hiring tools often require manual aggregation. AI-Interviewer explores a single workflow that links these stages. Its value for a placement demonstration is the number of system boundaries it exposes: browser permissions, third-party identity, REST design, persistence, LLM fallbacks, scoring, access control, and deployment configuration.

## 5. Problem Statement

Students need repeatable, role-specific interview practice and actionable feedback. Companies need a low-friction way to create entry-level assessment drives. Recruiters need a consolidated view of answers, coding signals, and integrity events. Existing manual workflows are slow and inconsistent; isolated practice tools do not show an end-to-end hiring lifecycle.

## 6. Motivation and Objectives

- Generate role- and difficulty-aware interview questions.
- Store interview sessions, answers, proctor events, and reports.
- Provide a browser-based practice environment with camera signals.
- Connect public LeetCode statistics to a practice contest.
- Support company drive links and recruiter comparison views.
- Demonstrate resilient AI integration through local fallbacks.

## 7. Existing System and Limitations

Traditional mock interviews depend on human availability and subjective feedback. Coding sites usually do not connect interview answers with hiring-drive context. Basic video calls provide no structured scoring. Conversely, fully automated AI hiring can amplify bias and must not be treated as an authoritative employment decision. The project is best positioned as practice and recruiter decision support, not autonomous hiring.

## 8. Proposed Solution

A Clerk-authenticated React SPA communicates with a FastAPI modular monolith. Interview routes orchestrate session creation, Groq question generation, Gemini answer evaluation, SQLAlchemy persistence, proctor event ingestion, and report computation. Separate routes expose hiring drives, LeetCode analysis, code submissions, and recruiter rankings. Local fallbacks preserve demo continuity when AI credentials are absent.

## 9. Software and Hardware Requirements

Verified local commands are `npm install` then `npm run dev` in `frontend`, and `uvicorn app.main:app --reload` from `Backend` after installing `requirements.txt`. Required configuration names observed in code are `VITE_CLERK_PUBLISHABLE_KEY`, `VITE_API_BASE_URL`, `CLERK_JWKS_URL`, `GROQ_API_KEY`, and `GEMINI_API_KEY`. A modern Chromium browser is recommended for camera, microphone, speech synthesis, and optional Web Speech support. A webcam and microphone are required for media features.

## 10. Technology Stack and Technical Justification

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| Frontend | React, React DOM | latest (lockfile resolves installed versions) | Single-page user interface |
| Build and routing | Vite, React Router DOM | latest | Development/build tooling and client routing |
| HTTP client | Axios | latest | Calls the FastAPI API |
| Identity | Clerk React + Clerk RS256 JWTs | @clerk/clerk-react ^5.61.8 | Hosted sign-in and bearer tokens |
| Computer vision | MediaPipe Tasks Vision | ^0.10.35 | Browser-side face count detection |
| Backend | FastAPI + Uvicorn | unpinned | REST API and dependency injection |
| Validation/ORM | Pydantic + SQLAlchemy | unpinned | Request/response models and persistence |
| Database | SQLite | file database | Local persistence in Backend/ai_interview.db |
| AI questions | Groq API | llama-3.1-8b-instant | Role-specific text/MCQ generation with fallback |
| AI evaluation | Google Gemini | gemini-2.0-flash | Answer evaluation and recruiter analysis |
| External assessment data | LeetCode GraphQL | remote API | Public profile statistics |
| Frontend deployment | Vercel SPA rewrite | vercel.json | Routes all paths to index.html |

React provides composable role dashboards and stateful assessment screens. FastAPI provides typed request handling and concise dependency injection. SQLAlchemy isolates most persistence logic, while SQLite lowers demo setup cost. Clerk reduces the amount of credential-handling code. Groq and Gemini split generation and evaluation responsibilities. MediaPipe keeps face inference in the browser, avoiding raw video upload in the verified implementation.

## 11. System Requirements

### Functional requirements

- Authenticate users and create a local profile.
- Select a role and route users to an appropriate dashboard.
- Configure, start, answer, and end interviews.
- Generate reports from answer scores and proctor events.
- Create and join hiring drives.
- Fetch LeetCode profiles and generate practice questions.
- Persist coding submissions and expose recruiter views.

### Non-functional requirements

The intended system needs confidentiality, integrity, availability, low-latency feedback, accessible UI, auditability, deterministic authorization, provider timeouts, and reproducible deployment. The current repository only partially satisfies these requirements.

## 12. Functional and Non-Functional Requirement Traceability

Source evidence lives primarily in `frontend/src/App.jsx`, `frontend/src/pages`, `frontend/src/components`, `Backend/app/routes`, `Backend/app/services`, and `Backend/app/models`. No formal requirements file or test traceability matrix exists. This report supplies a source-derived traceability baseline.

## 13. Complete Feature Description

| Feature | Status | Evidence | Verified behavior |
|---|---|---|---|
| Clerk sign-in and token forwarding | Implemented | frontend/src/main.jsx; frontend/src/App.jsx; Backend/app/services/clerk_auth_service.py | Clerk renders sign-in/up. An Axios interceptor adds a Clerk bearer token; FastAPI verifies the RS256 signature through Clerk JWKS. |
| Legacy local password/JWT authentication | Partially implemented | Backend/app/routes/auth_routes.py; Backend/app/utils/jwt_handler.py | Registration/login endpoints exist, but the React UI uses Clerk. The JWT secret is hard-coded and the two identity paths can create inconsistent users. |
| Self-selected roles | Implemented but insecure | frontend/src/pages/Login.jsx; Backend/app/routes/user_routes.py | Any authenticated user can change their persisted role to student, company, or recruiter. This is a functional role selector, not trustworthy RBAC. |
| AI interview setup and sessions | Implemented with defects | frontend/src/pages/InterviewSetup.jsx; Backend/app/routes/interview_routes.py | Creates a role/difficulty/question-count session and can attach it to a drive invite code. One session GET path references an unimported symbol. |
| AI question generation | Implemented | Backend/app/services/ai_question_service.py | Groq generates text or MCQ questions. Missing keys, malformed output, duplicate text, and exceptions fall back to local templates. |
| AI answer evaluation | Implemented | Backend/app/services/answer_evaluation_service.py | Gemini evaluates free text on a 0-10 scale. Exceptions fall back to answer-length heuristics; MCQ correctness is not checked against an answer key. |
| Interview reports | Implemented | Backend/app/services/report_service.py; frontend/src/pages/Report.jsx | Computes average answer score, severity penalties, selection band, and integrity status. |
| Browser proctoring | Partially implemented/broken persistence | frontend/src/components/VideoFeed.jsx; TabMonitor.jsx; KeyboardMonitor.jsx; FullscreenMonitor.jsx | MediaPipe face detection and browser event monitors exist. The active room renders only VideoFeed, and the backend route calls create_proctor_event with an incompatible argument. |
| Audio recording | Partially implemented | frontend/src/pages/InterviewRoom.jsx; frontend/src/components/VoiceRecorder.jsx | Records a local WebM preview. Audio is not uploaded, transcribed, evaluated, or persisted. |
| Speech synthesis | Implemented | frontend/src/pages/InterviewRoom.jsx | Browser SpeechSynthesis reads the current question. |
| Speech-to-text | Partially implemented/unwired | frontend/src/components/SpeechToText.jsx | Browser speech recognition component exists but is not mounted in the active interview room. |
| Hiring drives | Implemented | Backend/app/routes/hiring_drive_routes.py; frontend/src/pages/CompanyDashboard.jsx | Company users create drives, receive short invite codes, view aggregates, and inspect candidates linked to the drive. |
| Recruiter ranking | Implemented but authorization missing | Backend/app/routes/admin_routes.py; Backend/app/services/admin_service.py | Ranks all database users by 70% interview score and 30% coding score. Any valid Clerk token can call recruiter endpoints. |
| AI recruiter analysis | Implemented | Backend/app/services/ai_hiring_service.py | Gemini combines report, answers, proctor events, and recent code submissions; a deterministic fallback returns a recommendation and roadmap. |
| LeetCode profile analysis | Implemented | Backend/app/services/leetcode_service.py | Reads profile and contest data from LeetCode GraphQL and classifies readiness. |
| Generated coding contest | Implemented as templates | Backend/app/services/leetcode_service.py | Chooses fixed question templates based on profile thresholds; it does not retrieve real LeetCode problems. |
| Code editor and submissions | UI implemented; judge not implemented | frontend/src/pages/CodingEditor.jsx; Backend/app/services/code_submission_service.py | The Run button displays a hard-coded example. Submission score is based on code length and keyword presence; code is never executed. |
| WebSockets/realtime | Not implemented | Backend/app/routes/websocket_routes.py; frontend/src/hooks/useWebSocket.js | Both files are empty and no router is registered. |
| Automated tests/CI | Not implemented | repository scan | No test suites or CI workflow were found. |
| Docker backend deployment | Not implemented | Backend/docker-compose.yml | The file is empty. Only a frontend Vercel SPA rewrite is verified. |

## 14. High-Level System Architecture

The browser hosts the React SPA, Clerk UI, MediaPipe detector, media APIs, and speech APIs. JSON requests travel over Axios to FastAPI with a Clerk JWT. FastAPI validates tokens, creates or finds a local user, orchestrates services, and persists data through SQLAlchemy. Groq, Gemini, Clerk JWKS, and LeetCode are external trust and availability boundaries. See `SYSTEM_ARCHITECTURE.mmd` and its SVG export.

## 15. Detailed Component Architecture

FastAPI routers are thin in some areas but include orchestration in `interview_routes.py`. Services cover identity mapping, interviews, questions, answer evaluation, reports, proctor events, hiring drives, ranking, LeetCode, and code submissions. Pydantic schemas validate wire shapes. SQLAlchemy models define seven active tables. Empty AI, WebSocket, and speech service files are placeholders, not active architecture.

## 16. Database Design and ER Diagram

The verified database has `users`, `hiring_drives`, `interview_sessions`, `questions`, `answers`, `proctor_events`, and `code_submissions`. Foreign keys express ownership and session containment. The checked-in database also retains a legacy `number_of_questions` column that is absent from the current model, proving schema drift. Fix scripts use ad hoc `ALTER TABLE`; there is no Alembic migration history.

Relationships: a user owns interviews, drives, and submissions; a drive groups interviews; an interview contains questions, answers, and proctor events; each answer references both a question and session. ORM relationship properties are not declared, so navigation is performed with explicit queries.

## 17. API Design and Integration

| Method | Path | Purpose | Access observed |
|---|---|---|---|
| POST | /auth/register | Legacy registration | Public |
| POST | /auth/login | Legacy password login | Public |
| GET | /auth/me | Legacy JWT identity | Legacy HS256 token |
| GET | /users/me | Get/create Clerk-backed user | Clerk token |
| PUT | /users/role | Change own role | Clerk token |
| POST | /interview/start | Create session | Clerk token |
| GET | /interview/my-sessions | List own sessions | Clerk token |
| GET | /interview/{id} | Read session | Clerk token; intended owner check |
| POST | /interview/{id}/question | Generate and save question | Clerk token; ownership check missing |
| POST | /interview/{id}/answer | Evaluate and save answer | Clerk token; ownership check missing |
| POST | /interview/{id}/proctor-event | Save monitoring event | Clerk token; broken call signature |
| GET | /interview/{id}/proctor-events | List monitoring events | Clerk token; ownership check missing |
| GET | /interview/{id}/report | Computed report | Clerk token; ownership check missing |
| GET | /interview/{id}/ai-hiring-analysis | AI recruiter analysis | Clerk token; ownership/role checks missing |
| POST | /interview/{id}/end | Complete a session | Clerk token; ownership check missing |
| POST | /company/drives | Create drive | Clerk token + company role |
| GET | /company/drives | List own drives and aggregates | Clerk token + company role |
| GET | /company/drives/public/{code} | Drive details | Public API; frontend route requires sign-in |
| GET | /company/drives/{id}/candidates | Drive candidates | Clerk token + ownership |
| POST | /leetcode/profile | Fetch LeetCode profile | Clerk token |
| POST | /leetcode/generate-contest | Create template contest | Clerk token |
| POST | /code/submit | Persist heuristically scored code | Clerk token |
| GET | /code/my-submissions | List own submissions | Clerk token |
| GET | /admin/candidate-rankings | Rank all users | Clerk token; recruiter check missing |
| GET | /admin/recruiter-summary | Ranking summary | Clerk token; recruiter check missing |
| GET | /admin/candidate/{user_id} | Candidate detail | Clerk token; recruiter check missing |
| POST | /demo/seed | Mutating demo data generator | Any Clerk token; changes caller to company |

Example fictional request:

```json
{"role":"Backend Developer","difficulty":"medium","number_of_questions":5,"drive_code":null}
```

Example report formula supported by source:

`average_score_percent = mean(answer.ai_score) * 10`

`proctor_penalty = 10 * high_events + 5 * medium_events`

`final_score = clamp(average_score_percent - proctor_penalty, 0, 100)`

## 18. AI Model Integration and Processing

Question generation uses Groq `llama-3.1-8b-instant`. A timestamp seed and high temperature encourage variation. Text questions are returned directly; MCQs are parsed from A-D lines. Missing credentials, invalid structure, empty output, exceptions, or duplicates lead to local questions.

Answer evaluation uses Gemini `gemini-2.0-flash`, requesting a strict text format. A regex extracts `Score:` and clamps it to 0-10. A failed model call becomes a length heuristic: very short answers receive 3, otherwise 8. Hiring analysis sends reports, answers, proctor events, and up to five recent submissions to Gemini and parses JSON; a deterministic fallback generates recommendations. Output is not schema-validated before business use beyond basic dictionary defaults.

## 19. Interview Lifecycle and User Journey

1. Clerk authenticates the user; Axios attaches a token.
2. `/users/me` maps the Clerk subject to a local user.
3. The candidate selects role, difficulty, and question count; optional drive data pre-fills these fields.
4. `/interview/start` creates an active session.
5. The room requests a question; Groq or a fallback produces it and the API saves it.
6. The candidate types/selects an answer. Gemini or a heuristic evaluates it; the answer and feedback are saved.
7. Browser camera logic attempts to send proctor events, but current backend persistence is broken by a service-call mismatch.
8. Ending sets status to completed and records `ended_at`.
9. The report aggregates scores and event penalties. Recruiter analysis may add a Gemini recommendation.

## 20. Proctoring, Monitoring, and Security

`VideoFeed` requests camera and audio, loads a remote MediaPipe WASM/model, detects faces once per second, and uses a five-second event cooldown. Separate components detect visibility changes, blur, copy/paste/cut/context-menu events, and fullscreen exits. The active `InterviewRoom` renders only `VideoFeed`. Raw frames are not sent to the backend in verified code. Privacy notices, explicit consent records, retention controls, accessibility alternatives, and an appeal workflow are absent.

## 21. Coding Assessment Features

LeetCode GraphQL supplies public counts/rankings. Threshold rules label the profile Beginner, Intermediate, or Advanced and select fixed templates. The editor offers Python, JavaScript, Java, and C++ starter text. It does not compile or execute code. The backend calculates a dummy score using length, loop keywords, return, and difficulty, then persists the code. It is a UI/submission prototype, not a judge.

## 22. Authentication and Authorization

The production-facing UI uses Clerk. FastAPI fetches JWKS, selects a key by `kid`, and decodes RS256. It currently disables audience and issued-at checks and logs sensitive diagnostics. A second HS256/password system exists but is unused by the UI and contains a committed secret. Backend authorization is incomplete: role assignment is user-controlled, admin routes lack role checks, and multiple session routes lack ownership checks.

## 23. Deployment and Infrastructure

Vercel SPA rewrites are verified for the frontend. CORS permits localhost, the named Vercel application, and all Vercel preview subdomains. No production backend host, database service, CI/CD workflow, container image, health/readiness strategy, TLS termination, secret manager, logging sink, or backup system is configured. `Backend/docker-compose.yml` is empty.

## 24. Testing Strategy and Verified Test Results

No automated tests were found. Verification performed for this report was non-mutating: all 62 Python files passed AST parsing; routes/models/dependencies were statically inspected; both SQLite files were opened read-only and the active schema enumerated; the documentation PDF was rendered for visual QA. This is not evidence that the application works end to end.

Recommended tests: unit tests for report formulas and contest thresholds; route contract tests for question/proctor flows; authorization matrix tests; mocked provider failure tests; React tests for routing and permission errors; Playwright interview smoke tests; migration tests; and security checks for IDOR and role escalation.

## 25. Error Handling and Reliability

AI generation and evaluation have fallbacks, which is useful for demonstrations. Other external calls lack consistent retry/backoff/circuit breaking. LeetCode errors bubble to a generic frontend failure. JWKS retrieval does not call `raise_for_status` and is repeated for each request. Many endpoints catch broad exceptions and print to stdout. There is no request ID, structured logging, idempotency key, queue, or recovery of in-progress interviews.

## 26. Performance and Scalability

Synchronous provider calls occupy worker capacity. SQLite limits concurrent writes and is local to one instance. Recruiter rankings issue queries inside a user loop and repeatedly regenerate reports, producing an N+1 pattern. MediaPipe runs each second in the browser and uses remote assets. The next scale step is PostgreSQL plus indexes/migrations, cached JWKS, batched aggregates, bounded provider clients, background jobs for expensive analysis, and horizontally scalable stateless API instances.

## 27. Technical Challenges and Solutions

- **Provider unreliability:** local question, evaluation, and recruiter fallbacks keep the demo moving.
- **Identity mapping:** Clerk subjects are mapped to local records on demand.
- **Heterogeneous database revisions:** dynamic insertion and fix scripts attempt compatibility, but proper migrations are the correct long-term solution.
- **Browser proctoring:** inference stays client-side, but event persistence and false-positive handling need repair.
- **Combined scoring:** the source uses transparent formulas, which are explainable but simplistic.

## 28. Known Limitations and Technical Debt

| Severity | Finding | Evidence |
|---|---|---|
| Critical | Broken authorization on interview/recruiter data | Backend/app/routes/interview_routes.py and admin_routes.py |
| Critical | Users can self-promote to privileged roles | Backend/app/routes/user_routes.py:update_user_role |
| High | Clerk token verification leaks diagnostics and weakens checks | Backend/app/services/clerk_auth_service.py |
| High | Hard-coded legacy JWT secret | Backend/app/utils/jwt_handler.py |
| High | Proctor event endpoint fails | Backend/app/routes/interview_routes.py:save_proctor_event |
| High | Interview GET raises NameError | Backend/app/routes/interview_routes.py:get_interview |
| High | Code judge is simulated | Backend/app/services/code_submission_service.py; frontend/src/pages/CodingEditor.jsx |
| High | Demo seeding available to every user | Backend/app/routes/demo_routes.py:seed_demo_data |
| Medium | MCQ answers have no answer key | Backend/app/services/ai_question_service.py; answer_evaluation_service.py |
| Medium | Active room omits several monitors | frontend/src/pages/InterviewRoom.jsx |
| Medium | Audio is local-only | frontend/src/pages/InterviewRoom.jsx |
| Medium | SQLite and synchronous external calls limit concurrency | Backend/app/config/database.py and AI/LeetCode services |
| Medium | Dependencies are unpinned | Backend/requirements.txt and frontend/package.json |
| Medium | No automated tests or CI | Repository-wide scan |
| Low | README contains merge markers and overclaims | README.md |

Additional debt includes duplicated imports, empty placeholder modules, an empty Docker file, an empty second database, legacy and Clerk auth coexistence, README conflict markers, unpinned dependencies, and database/source drift.

## 29. Future Improvements

**Week 1:** fix broken routes; centralize authorization; remove self-promotion and token logs; rotate/remove legacy secrets; add unit and API tests.  
**Week 2:** add Alembic, PostgreSQL, structured settings, timeouts, cached JWKS, logging, and error envelopes.  
**Week 3:** mount verified monitors with consent, improve false-positive thresholds, store only minimal events, and add offline/retry behavior.  
**Week 4:** either build a real isolated judge or clearly remove assessment claims; add per-drive attempts and idempotency.  
**Later:** queues, observability, accessibility, bias evaluation, human review/appeals, data retention, CI/CD, backups, and disaster recovery.

## 30. Conclusion

AI-Interviewer is a strong learning prototype because it connects frontend media APIs, identity, REST services, persistence, AI providers, scoring, and role-specific workflows. Its strongest interview presentation is honest: demonstrate the implemented flow, explicitly label simulated or broken parts, explain the security risks, and present a prioritized engineering roadmap. That shows more maturity than claiming production readiness.

## 31. References and Source-Code Evidence

- `frontend/package.json`, `frontend/src/App.jsx`, `frontend/src/pages/*`, and `frontend/src/components/*`.
- `Backend/requirements.txt`, `Backend/app/main.py`, routes, services, schemas, and models.
- Read-only SQLite schema from `Backend/ai_interview.db`.
- Git branch `main`, commit `2c48c4c`.
- External services referenced by code: Clerk, Groq, Google Gemini, LeetCode GraphQL, MediaPipe, and Vercel.
