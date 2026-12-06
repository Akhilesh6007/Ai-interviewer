# AI-Interviewer Read-Only Technical Audit

No application source, dependency, environment file, database row, or deployment setting was modified. Findings are source-based; no paid services or mutating tests were used.

## Priority overview

| Priority | Objective | Exit condition |
|---|---|---|
| P0 | Authorization and broken route repair | Ownership/role matrix enforced; proctor and interview GET pass integration tests |
| P0 | Secret/token hardening | Legacy secret removed/rotated; safe Clerk verification; no token diagnostics |
| P1 | Testing baseline | Unit + API + authorization + frontend smoke tests run in CI |
| P1 | Database lifecycle | Alembic migrations and PostgreSQL-ready configuration |
| P1 | Truthful coding assessment | Secure judge implemented or UI/product language clearly says simulated |
| P2 | Reliability and scale | Timeouts, retry policy, JWKS cache, structured logging, idempotency |
| P2 | Privacy and UX | Consent, retention, accessibility, proctor appeal and false-positive controls |

## Critical: Broken authorization on interview/recruiter data

**Evidence:** `Backend/app/routes/interview_routes.py and admin_routes.py`  
**Explanation/reproduction:** Several endpoints verify only that a Clerk token is valid, then accept arbitrary session/user IDs. Recruiter endpoints do not enforce recruiter role.  
**Recommended fix:** Resolve the local user, enforce session ownership or explicit recruiter/company permissions in a reusable dependency, and add authorization tests.  
**Placement importance:** Expect IDOR/RBAC questions in interviews.

## Critical: Users can self-promote to privileged roles

**Evidence:** `Backend/app/routes/user_routes.py:update_user_role`  
**Explanation/reproduction:** Any authenticated user may set role to recruiter or company; the frontend also trusts localStorage for routing.  
**Recommended fix:** Restrict privileged assignment to an administrator or verified organization onboarding flow. Treat client role values as display hints only.  
**Placement importance:** Be ready to explain authentication versus authorization.

## High: Clerk token verification leaks diagnostics and weakens checks

**Evidence:** `Backend/app/services/clerk_auth_service.py`  
**Explanation/reproduction:** It prints the JWKS URL, token header, token prefix, and exception detail; audience and issued-at checks are disabled; every call refetches JWKS without status handling/cache.  
**Recommended fix:** Remove token logging, validate issuer/audience/time claims, use a maintained verifier or cached JWKS client, call raise_for_status, and return generic errors.  
**Placement importance:** Shows secure JWT validation knowledge.

## High: Hard-coded legacy JWT secret

**Evidence:** `Backend/app/utils/jwt_handler.py`  
**Explanation/reproduction:** A constant HS256 secret is committed. If the legacy endpoint is reachable, attackers with source access can forge tokens.  
**Recommended fix:** Remove the unused legacy flow or load a rotated secret from a secret manager and validate issuer/audience.  
**Placement importance:** Demonstrates secret management awareness.

## High: Proctor event endpoint fails

**Evidence:** `Backend/app/routes/interview_routes.py:save_proctor_event`  
**Explanation/reproduction:** The route passes event_data=..., while create_proctor_event requires event_type, severity, and message. Calls raise TypeError.  
**Recommended fix:** Pass unpacked validated fields or change the service signature; add an integration test.  
**Placement importance:** Explain how contract tests catch layer mismatches.

## High: Interview GET raises NameError

**Evidence:** `Backend/app/routes/interview_routes.py:get_interview`  
**Explanation/reproduction:** get_interview_for_user is called but not imported from interview_service.  
**Recommended fix:** Import the symbol and cover the endpoint with a smoke test.  
**Placement importance:** A simple example of missing automated tests.

## High: Code judge is simulated

**Evidence:** `Backend/app/services/code_submission_service.py; frontend/src/pages/CodingEditor.jsx`  
**Explanation/reproduction:** Code is not executed. Score depends on length and the words for/while/return; runtime is always 42 ms; Run shows hard-coded output.  
**Recommended fix:** Label it as a prototype and integrate an isolated execution service with resource limits and hidden tests before claiming assessment correctness.  
**Placement importance:** Never describe this as secure code execution.

## High: Demo seeding available to every user

**Evidence:** `Backend/app/routes/demo_routes.py:seed_demo_data`  
**Explanation/reproduction:** Any Clerk-authenticated caller is changed to company and can insert many records repeatedly.  
**Recommended fix:** Disable outside development; require admin authorization and idempotency; separate demo fixtures from production API.  
**Placement importance:** Shows environment and privilege separation.

## Medium: MCQ answers have no answer key

**Evidence:** `Backend/app/services/ai_question_service.py; answer_evaluation_service.py`  
**Explanation/reproduction:** Generated MCQs explicitly omit the correct answer, then selected option text is sent to a generic LLM evaluator.  
**Recommended fix:** Request structured JSON with correct_option and rubric, validate it, store the key securely, and score deterministically.  
**Placement importance:** Explain why structured AI output matters.

## Medium: Active room omits several monitors

**Evidence:** `frontend/src/pages/InterviewRoom.jsx`  
**Explanation/reproduction:** The UI says tab, keyboard, and fullscreen are monitored, but only VideoFeed is rendered.  
**Recommended fix:** Mount the monitor components or change the claims; add an end-to-end test that produces each event.  
**Placement importance:** Avoid overstating features during demo.

## Medium: Audio is local-only

**Evidence:** `frontend/src/pages/InterviewRoom.jsx`  
**Explanation/reproduction:** Recorded audio becomes an object URL only. No upload, transcription, storage, or cleanup on repeated recordings is implemented.  
**Recommended fix:** Either label it preview-only or add consent, upload limits, storage lifecycle, transcription, and URL revocation.  
**Placement importance:** Discuss privacy and data minimization.

## Medium: SQLite and synchronous external calls limit concurrency

**Evidence:** `Backend/app/config/database.py and AI/LeetCode services`  
**Explanation/reproduction:** Sync FastAPI handlers call blocking requests and model SDKs. SQLite is a single file and lacks a migration framework.  
**Recommended fix:** Use timeouts/retries, background work where appropriate, PostgreSQL, connection pooling, queues, and Alembic migrations.  
**Placement importance:** Relevant to scale scenarios.

## Medium: Dependencies are unpinned

**Evidence:** `Backend/requirements.txt and frontend/package.json`  
**Explanation/reproduction:** Most Python dependencies have no versions and several frontend packages use latest, making builds non-reproducible.  
**Recommended fix:** Pin and lock reviewed versions; add dependency and vulnerability updates in CI.  
**Placement importance:** Shows reproducible build practices.

## Medium: No automated tests or CI

**Evidence:** `Repository-wide scan`  
**Explanation/reproduction:** No unit, integration, end-to-end tests, or CI workflows were found.  
**Recommended fix:** Prioritize auth/ownership, scoring, report formulas, route contracts, and a deployment smoke test.  
**Placement importance:** Do not claim verified tests in the interview.

## Low: README contains merge markers and overclaims

**Evidence:** `README.md`  
**Explanation/reproduction:** Conflict markers remain and advertised WebSockets/live behavior are not supported by registered code.  
**Recommended fix:** Clean the README and maintain a verified feature/status table.  
**Placement importance:** Documentation credibility matters in placements.

## Prioritized roadmap

1. Fix `get_interview_for_user` import and proctor service signature.
2. Add a reusable `require_role`/object-ownership dependency and authorization matrix tests.
3. Remove role self-promotion, sensitive logs, and the hard-coded legacy secret.
4. Lock dependencies and introduce CI with static checks, unit tests, and API tests.
5. Introduce Alembic and move production data to PostgreSQL.
6. Add structured provider clients with timeouts, caching, retry budgets, and generic error messages.
7. Mount only functioning monitors; add explicit consent, minimal retention, and an appeal path.
8. Implement a sandboxed judge or relabel the coding feature as heuristic practice.
9. Optimize recruiter queries and compute expensive AI analysis asynchronously.
10. Repair README claims, merge markers, runbooks, and production deployment documentation.
