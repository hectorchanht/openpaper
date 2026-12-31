# Paper pages drop the reader's language and the status colour

Severity: low. Source: `.planning/audits/drift-2026-12-29.md` D8, checked at `8b48d25`.

## Evidence
- The hall saves `openpaper-lang`; no paper page reads or writes localStorage, and each starts in a fixed language (`papers/cold-gas-giant.html:166`).
- Hall status pills use `.checking` and `.peer` colours (`index.html:60-61`). Paper pages use one neutral inline style for every status (`papers/cold-gas-giant.html:135`, `papers/auto-grading-lifecycle.html:135`).

## Do
Read and save `openpaper-lang` on paper pages for the labels, and use the hall's status classes instead of the inline style.
