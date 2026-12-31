# Three of the five test files never run in CI

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D3, checked at `8b48d25`.

## Evidence
- `.smoke/middleware_test.mjs`, `.smoke/site_integrity_test.py` and `.smoke/page_behaviour_test.py` (36 tests, added in `8b48d25`) are named in no file under `.github/workflows/`.
- `card-overflow.yml:15` and `smoke.yml:24` run only the other two. The middleware that keeps repo-only files private therefore has no unit test in CI.

## Do
Add one workflow on push and pull_request that runs the three as parallel jobs. `ubuntu-latest` has Chrome (card-overflow already relies on it).

## Done (2026-12-31)
`.github/workflows/tests.yml` runs all three, plus `full_text_test.py`, as parallel jobs on push and pull_request.
