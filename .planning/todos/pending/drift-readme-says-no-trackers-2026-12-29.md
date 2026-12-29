# READMEs say "no trackers"; the hall sends PostHog events and offers no opt-out

Severity: high. Source: `.planning/audits/drift-2026-12-29.md` D1, checked at `8b48d25`.

## Evidence
- `README.md:7` "沒有追蹤器" and `README.en.md:7` "no trackers".
- `index.html:252` posts to `us.i.posthog.com`; `index.html:433-434` starts it and sends a pageview. A UUID is kept in localStorage (`index.html:255`).
- `index.html:229` says "opt-out in footer/settings" and `index.html:245` says a settings toggle must call `DA.setOptOut`. No control on the page calls it; only Do Not Track or the console works.
- Cause: the READMEs date from the build of 2026-11-24, analytics came in `fe46030` (2026-11-30), and the README rewrite `49f12d1` (2026-12-27) carried the claim over.

## Do
Correct both READMEs (pseudonymous analytics, hall only). Add an opt-out control to the hall that calls `DA.setOptOut`, and test it in `.smoke/page_behaviour_test.py`.
