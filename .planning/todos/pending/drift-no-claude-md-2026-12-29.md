# The repo has no CLAUDE.md, so its rules are scattered

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D6, checked at `8b48d25`.

## Evidence
- `git ls-files` has no CLAUDE.md or AGENTS.md, and neither README names a check to run.
- The rules exist only in comments: do not edit `.smoke/check-site.py` (its line 5), run `sync` after editing `dawn-chrome.json` (`scripts/dawn-chrome.mjs:6`), new site files go on the `_routes.json` allowlist (`functions/_middleware.js:3`), 404.html comes from a maker (`404.html:11`).

## Do
Add a short CLAUDE.md with those four rules, the test commands, the main-only branch flow, and the two pitfalls from this audit (fix shared style in every copy; end `href` at the URL).
