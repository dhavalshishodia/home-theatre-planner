# Proposal document (only if the person asked for one)

`scripts/proposal/build_proposal.js` turns a JSON file into a minimal, dark-theme
Word document; LibreOffice converts it to PDF. Example:
`examples/lobby-12x15ft/proposal.json`.

```bash
node scripts/proposal/build_proposal.js proposal.json Proposal.docx
soffice --headless --convert-to pdf Proposal.docx
pdftoppm -jpeg -r 60 Proposal.pdf page     # then look at every page
```
Needs `npm i docx` (and LibreOffice + poppler for PDF/preview).

## Structure
1. Title block (kicker, title, subtitle).
2. One section per tier: core setup table, QOS/QOL upgrades table (with a subtotal
   when several items replace one core item), totals card (Experience | Cost),
   then a page of renders.
3. Optional TV route: TV table (pros/cons), all tier x TV combinations with totals
   and one-line verdicts, recommended picks starred.
4. Global recommendations: non-negotiables (bullets) and optional upgrades with
   cost estimates.
5. Footnote on how totals work; "Prices checked on <date>".

## Totals - never type them
- **Optimised for Cost** = sum of the tier's core items.
- **Optimised for Experience** = core items with each upgrade swapped in for the
  core item whose `category` it `replaces`; several upgrades replacing one category
  are summed (e.g. a speaker system replacing a soundbar).
- Prices can be numbers or `[min, max]`; ranges carry into totals.
- TV route = TV + the tier's core `Audio` item (+ streamer unless `dropStreamer`).
- The script prints every total; quote those, don't recompute by hand.
State any assumption about totals to the person when you send the file.

## Style rules
- Dark background `#111316`, cards `#1A1D22`, text `#E8E6E3`, muted `#9AA0A6`, one
  accent (`#D9A55B` amber) - override via `"theme"` in the JSON.
- One idea per page where possible; tiers start on a new page; renders get their
  own page (3 x 16:9 images at ~5.3 in wide fit A4).
- Keep the TV-route page to one page: shorten verdicts before shrinking type.
- Product names as the maker writes them; correct obvious typos and say which.
- Word doesn't print page colour by default - tell the person to enable
  "Print background colours and images", or send the PDF.

## Before sending
- Render every page to an image and look at it: overflow, blank pages (a page
  break that lands at the bottom of a page makes one - use `pageBreakBefore`),
  orphaned rows.
- Re-check prices (`sourcing.md`) and update `pricesCheckedOn`.
- Remove personal names if the document will be shared publicly.
