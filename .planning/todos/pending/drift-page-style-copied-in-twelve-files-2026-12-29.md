# One stylesheet is pasted into 11 paper pages, and a fixed pitfall came back through it

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D5, checked at `8b48d25`.

## Evidence
- The 68-line `<style>` block is byte-identical in all 11 `papers/*.html` (same MD5), and the hall carries a close variant.
- Pitfall repeated: long source URLs overflowed on phones. `0dfd285` (2026-11-24) fixed the hall only (`index.html:66`). The paper pages kept the bug until `99b7b1a` (2026-12-27), which made the same one-line edit in 11 files.
- The copies also carry hall-only rules the papers never use: `hero`, `statusline`, `promise`, `measure` (`papers/cold-gas-giant.html:51`).
- The page script (from `papers/cold-gas-giant.html:158`) is repeated per page as well. dup-sweep reports 0 because it does not scan HTML.

## Do
Move the shared rules and the page script into one file each (for example `/site.css`, `/paper.js`), add them to `_routes.json`, and link them from every page. `card_overflow_test.py` loads pages through `srcdoc` from `file://`, so root-relative files will not resolve there: serve the tree over localhost as `page_behaviour_test.py` does.
