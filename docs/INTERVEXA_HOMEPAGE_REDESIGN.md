# Intervexa Homepage Redesign

Replaced the generic landing page with an editorial product experience focused on role based preparation, structured assessment and evidence informed hiring review.

## Design and information architecture

The page now moves from a concise hero and illustrative assessment workspace to a capability strip, interactive audience views, asymmetric feature layout, browser-only MCQ sample, four step workflow, report visualization, transparent-use statement, FAQ, conversion section and complete footer. The visual system uses navy, blue, teal, off-white surfaces, Manrope/DM Sans with system fallbacks, restrained borders, and responsive layouts.

## Interactions and accessibility

Audience tabs, sample answer selection/scoring, and FAQ accordion use React state. Tabs expose ARIA selection and panel relations. Controls have focus-visible styles; sample results use a live status region. Reduced-motion preferences are respected. The demo does not call external services, request camera access, or persist data.

## Accuracy and limitations

Copy describes existing role practice, structured MCQ results, monitoring signals, coding practice, hiring drives and report review. It avoids usage statistics and selection-probability claims. Camera signals are described as review evidence. The authenticated navigation and route behavior are preserved through the existing Navbar and React Router.

## Files

- Replaced `frontend/src/pages/Home.jsx`.
- Added `frontend/src/pages/Home.css`.
- Updated browser title and metadata in `frontend/index.html`.

## Verification

`npm run build` passed. Vite reported the existing non-blocking JavaScript chunk-size warning. Lint remains unavailable because ESLint is not installed in the project dependencies. No browser screenshot or Lighthouse run was available in this pass.
