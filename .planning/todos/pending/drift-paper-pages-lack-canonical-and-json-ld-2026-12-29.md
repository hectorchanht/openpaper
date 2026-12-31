# Paper pages have no canonical link, and no page has structured data

Severity: medium. Source: `.planning/audits/drift-2026-12-29.md` D7, checked at `8b48d25`.

## Evidence
- `rel="canonical"` exists only at `index.html:95` (added in `218b930`); none of the 11 `papers/*.html` has one.
- No page contains `application/ld+json`. The Dawn SEO rule asks for both on public pages.

## Do
Add a self canonical to each paper page and JSON-LD (Article for papers, CollectionPage for the hall). Extend `test_each_page_has_its_own_metadata`.
