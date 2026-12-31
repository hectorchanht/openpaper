# Analytics: an event that cannot fire, and pages it does not cover

Severity: low. Source: `.planning/audits/drift-2026-12-29.md` D9, checked at `8b48d25`.

## Evidence
- `index.html:438-439` sends `cta_click` for `[data-cta]`; no page has that attribute.
- The 11 paper pages carry no analytics, so reads of a paper are not counted, only visits to the hall.
- `index.html:231` calls the inline block "SINGLE SOURCE, do not fork" but it is a pasted copy, and the standard it cites (`index.html:232`, `~/workspace/dawn-game-analytics-standard.md`) is not at that path on this Mac.

## Do
Decide whether paper reads should count. If yes, load one shared file on all pages, after the opt-out control exists; tag the "read" links with `data-cta` or drop that event. Point the comment at a source that exists.
