# Three paper source links answer 404

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D2, checked at `8b48d25`.

## Evidence
- `papers/fusion-lh-threshold.html:135`, `papers/quantum-correlated-errors.html:135`, `papers/sleep-memory-interneurons.html:135`: the Chinese note after the URL is inside the `href`.
- Checked 2026-12-29: all three answer 404. Without the note the two arXiv links answer 200 and the DOI answers 302.
- The tests stay green because the pages are pinned as expected failures (`.smoke/site_integrity_test.py:28`). First recorded in `coverage-2026-12-28.md`, with no todo until now.

## Do
End each `href` at the URL, keep the note as text after the link, and empty `BROKEN_SOURCE_LINK`.
