# Eight summary cards are labelled as full text

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D4, checked at `8b48d25`.

## Evidence
- The hall says of every card "Read the full text →" / "睇全文 →" (`index.html:182`, key `read`; used at `index.html:208`).
- The eight Content Pack pages hold a 1,287 to 1,707 character summary of someone else's paper, yet say "Full text as filed in the Dawn DB" (label at `papers/cold-gas-giant.html:163`, shown at line 136; same in the other seven).
- `README.en.md:7-9` says every page is rendered from full texts and that a summary is never a substitute. Only the three Dawn papers (9,768 to 48,876 characters) fit that.
- No renderer is in the repo either: `99b7b1a` edited all 11 pages directly.

## Do
Give pack cards their own labels (for example "Read the card" and "Summary card; the paper is at the source link"). Say in both READMEs which pages are full texts, and where the renderer lives or that pages are edited by hand.

## Done 2026-12-31
Pack cards and pages say "summary card"; both READMEs say which pages are full texts and that pages are edited by hand. Test: `.smoke/full_text_test.py` (Labels).
