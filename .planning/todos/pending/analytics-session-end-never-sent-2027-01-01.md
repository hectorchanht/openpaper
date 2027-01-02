# Analytics never sends `session_end`

Severity: low. Source: `.planning/audits/coverage-2027-01-01.md`, checked at `e561648`.

## Evidence
- `endSession()` in `index.html` sets `state.enabled = false` before it calls `flush()`, and `flush()` returns when not enabled.
- So on `pagehide` neither `session_end` nor any event queued since the last 5-second flush is sent from there.
- Pinned by `test_leaving_the_page_sends_what_is_queued` in `.smoke/page_behaviour_test.py`.

## Do
Flush first, then set `enabled = false`, and drop the `expectedFailure` decorator. The block is a copy of the shared fleet module, so check the other products too.
