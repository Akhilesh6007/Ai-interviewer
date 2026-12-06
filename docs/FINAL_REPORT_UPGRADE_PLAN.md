# Final Report Upgrade Plan

## Audit findings

The previous implementation returned MCQ options only to the browser and never stored an answer key. It evaluated every answer with Gemini, assigned fabricated fallback scores on errors, allowed repeated answers, trusted session identifiers without consistent ownership checks, and presented a penalty-adjusted score as a hiring probability.

## Delivery phases

1. Extend the SQLite schema without deleting records; back up before alteration.
2. Store validated structured MCQs and evaluate them deterministically.
3. calculate reports from unique stored answers, configured question counts, topics, and proctor events.
4. Provide cached Groq-based coaching with a clearly labelled rule-based fallback.
5. Replace the report screen with responsive, printable assessment analytics.
6. Add history, automated backend tests, build verification, and handover documentation.

## Architecture decisions

- Correct answers remain server-side during active assessments.
- Existing questions are marked legacy and never receive invented keys.
- Technical performance and integrity signals are independent.
- Practice reports release explanations only after completion; hiring-drive reports withhold keys.
- Browser print styles provide a dependency-free PDF workflow.

