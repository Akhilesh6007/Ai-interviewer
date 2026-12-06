# Final Report Test Report

## Automated backend tests

Command: `Backend\\venv\\Scripts\\python.exe -m unittest discover -s tests -v`

Result: 10 tests passed. Coverage includes structured fallback MCQs, deterministic correct/incorrect scores, invalid options, duplicate prevention, unauthorized access, completed-session locks, unanswered/report calculations, topic scoring, proctor storage, safe legacy behavior, and backed-up repeatable migration.

## Validation

- `python -m compileall app`: passed.
- Backend application import/startup schema validation: passed.
- `npm run build`: passed with 161 modules transformed. Vite reported a non-blocking bundle-size warning.
- `npm run lint`: unavailable because the package defines an ESLint script but does not install ESLint. No dependency was added solely to hide this existing configuration issue.

External Groq calls are not consumed in tests. The fallback and validation paths are deterministic at the contract level.

