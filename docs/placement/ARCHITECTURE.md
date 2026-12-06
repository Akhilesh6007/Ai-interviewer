# AI-Interviewer Architecture

## Verified boundaries

The deployed-shaped application is a modular monolith: one React SPA, one FastAPI API, and one SQLite database. Clerk, Groq, Gemini, LeetCode, MediaPipe assets, and Vercel are external. Empty WebSocket files do not establish real-time server communication. Empty Docker configuration does not establish container deployment.

## Diagram index

1. `SYSTEM_ARCHITECTURE.mmd` - users, browser, API, persistence, external systems.
2. `BACKEND_ARCHITECTURE.mmd` - routers, services, ORM, direct demo SQL, providers.
3. `DATABASE_ERD.mmd` - seven verified tables and foreign keys.
4. `INTERVIEW_SEQUENCE.mmd` - standard interview request sequence.
5. `AUTH_FLOW.mmd` - Clerk token acquisition and verification plus legacy note.
6. `AI_PROCESSING_FLOW.mmd` - question generation, answer scoring, fallbacks, report.
7. `DEPLOYMENT_ARCHITECTURE.mmd` - verified local and Vercel configuration.

SVG exports are in `diagrams/`. They are simplified visual companions; the Mermaid source is authoritative and editable.

## Arrow explanations

- **User -> React:** interactive browser navigation, form input, camera/microphone permission.
- **React -> Clerk:** hosted authentication and token lifecycle.
- **React -> FastAPI:** JSON over HTTP with an Authorization bearer header.
- **FastAPI -> Clerk JWKS:** public-key lookup for token verification.
- **FastAPI -> SQLAlchemy -> SQLite:** synchronous session queries and commits.
- **FastAPI -> Groq:** question prompt and generated text/MCQ.
- **FastAPI -> Gemini:** answer evaluation and recruiter JSON analysis.
- **FastAPI -> LeetCode:** public GraphQL profile lookup.
- **Browser -> MediaPipe:** local face detection; no verified video upload.

## Two-minute whiteboard diagram

Draw five boxes from left to right: **Users**, **React Browser**, **FastAPI**, **Services**, **SQLite**. Above Services draw three external boxes: **Clerk**, **Groq/Gemini**, **LeetCode**. Connect Users to React; React to Clerk and FastAPI; FastAPI to Clerk JWKS; FastAPI to Services; Services to SQLite and the AI/LeetCode boxes. Inside the browser write `MediaPipe camera monitoring`. Under the diagram write: `REST modular monolith; no WebSockets; code judge simulated`.

Speaking order:

1. Identify three roles and the React SPA.
2. Explain Clerk token injection and backend validation.
3. Walk through interview routes and service orchestration.
4. Explain provider fallbacks and report formula.
5. Point to SQLite tables and drive ownership.
6. Close with verified limitations and the PostgreSQL/authorization/testing roadmap.

## Backend responsibilities

| Layer | Responsibility | Representative evidence |
|---|---|---|
| Presentation | Routes and Pydantic schemas | Backend/app/routes; Backend/app/schemas |
| Application | Interview, ranking, report, drive, LeetCode workflows | Backend/app/services |
| Data | SQLAlchemy models and SessionLocal | Backend/app/models; config/database.py |
| External | Clerk JWKS, Groq, Gemini, LeetCode | clerk_auth_service.py; ai_*; leetcode_service.py |

## Trust boundaries

Client state and localStorage are untrusted. AI output is untrusted structured/unstructured data. Invite codes are identifiers, not authorization. Browser proctor events can be fabricated. External API data can be stale or unavailable. Every object identifier must be checked against the authenticated local user and role.
