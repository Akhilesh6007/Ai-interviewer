# Final Report Acceptance

## Accepted

- Structured, validated, stored MCQs with safe fallback.
- Deterministic 10/0 scoring and explicit pending/unavailable states.
- No active-assessment answer-key exposure.
- Ownership, completion locks, option validation, and duplicate prevention.
- Non-destructive backed-up SQLite migration with legacy preservation.
- Record-derived reporting, topic analysis, question review, proctor audit, coaching cache, and assessment history.
- Responsive production build and printable PDF layout.

## Partial or remaining

- “Download PDF” opens the browser print dialog; users select Save as PDF. A server-rendered binary PDF was intentionally not added because no PDF dependency exists.
- Hiring-drive answer release is conservatively disabled. A future recruiter policy table can provide scheduled/manual release.
- Frontend unit tests are not configured in the repository.
- ESLint is referenced by `package.json` but absent from dependencies.
- The production bundle warning recommends later route-based code splitting.

## Run commands

Backend:

```powershell
cd Backend
.\\venv\\Scripts\\python.exe -m uvicorn app.main:app --reload
```

Frontend:

```powershell
cd frontend
npm run dev
```

Validation:

```powershell
cd Backend
.\\venv\\Scripts\\python.exe -m compileall app
.\\venv\\Scripts\\python.exe -m unittest discover -s tests -v
cd ..\\frontend
npm run build
```
