# Final Report Implementation

The report API returns assessment identity, candidate details for the authorized owner, role, difficulty, lifecycle timestamps, duration, configured/generated/attempted/unanswered totals, correct/incorrect/pending totals, average, assessment score, accuracy, completion, topic analytics, question review, and proctoring audit.

Formulas:

- Accuracy = correct evaluated MCQs / evaluated MCQs × 100.
- Assessment score = correct answers / configured questions × 100, only when the configured assessment is fully generated and objectively evaluable.
- Completion = unique submitted answers / configured questions × 100.

Missing keys or incomplete generation returns `null` metrics with `incomplete` or `unavailable` status. The UI never converts them to zero. Performance labels are descriptive, not hiring decisions. A legacy penalty-adjusted indicator remains separate and is explicitly explained.

The React report includes overview metrics, donut distribution, actual topic bars, expandable answer review, coaching, proctor audit, seven-day roadmap, history, responsive states, retry handling, and print/PDF styling.

