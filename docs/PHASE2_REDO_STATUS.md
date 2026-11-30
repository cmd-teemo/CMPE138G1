# Phase 2 redo review status

The `phase-2-redo` report is `output/pdf/CMPE138-Phase2-Revised.pdf` (25 pages).
The original PDF in Downloads is preserved. The application, SQL and saved
measurements use `elated-lotus-508716-v7.cmpe138_project`, US.

November 30 release: the reviewed Word document is the authority for the PDF.
The cover names `phase-2-redo`; the AI paragraph is included in the report and
all SQL files. Executable SQL remains identical to the measured baseline.
The earlier November 27 findings are preserved in `docs/PHASE2_REVIEW.md` as
historical review notes. No Canvas message is sent by the release tooling.

| Deduction | Correction and evidence | PDF pages |
|---|---|---|
| A table sizes (-1) | Exact rows, logical bytes and MiB for all six base tables and both summaries; source is live table metadata. | 2 |
| A seed (-4) | Invalid ALTER syntax removed; two successful committed-file seed runs and count/key checks saved in `evidence/release-seed-verification.json`. | 4 |
| A tag (-1) | `phase-2-redo` identifies this submission; the cover also preserves the verified baseline commit/date. | 1 |
| A README (-1) | Real installation, system/data flow, seed/check, launch and workload commands. | 4 and README |
| B statements (-3) | All 15 bodies read from canonical SQL and checked against saved measurements; own dataset; Q12 fixed. | 5-9 |
| C estimates (-1) | Standalone dry-run estimates including Q10A-Q12. | 12 |
| C re-pricing (-8) | Actual after scans, builds and refreshes multiplied by the same frequencies, with complete daily totals. | 15-16 |
| C measurements (-19) | 42 uncached observations; all after statements; target three-run medians; actual Q05 graphs. | 17-20 |
| D (-0.5) | Q06 is 18.86% before, 46.90% after; three answers use the new measurements. | 23 |
| E spend (-1) | $0.00 displayed on Cloud Billing, read November 25, covering project creation through reading; reporting-lag caveat retained. | 24 |
| E AI disclosure (-2) | The approved report paragraph names Codex and Gemini and is mirrored in every SQL file's team disclosure header. | 25 |

The historical source-product FK is not declared as valid: 25,535 source items
reference missing product 122. The report shows two valid declared FKs, all six
base PKs, both logical summary keys, and the arrays' normalization tradeoff.
It omits pasted assignment/rubric pages.

## Reviewed report sources

The user requested review before publishing and has now supplied the AI disclosure.
The assigned Part D review uses `docs/PART_D_REVISED.md`. This file is editable
input to the PDF generator; regeneration preserves and reads its edits.

The revised Word/PDF and matching disclosure are packaged in `phase-2-redo`.
The existing `phase-3` tag is unchanged. No Canvas message has been sent.

## Rebuild and verification

Use an authoring Python environment with reportlab, pypdf, pdfplumber and Pillow,
plus Poppler's `pdftoppm` on PATH. This is separate from the dependency-free app.

```bash
python3 -m reports.review_word '/path/to/CMPE138-Phase2(Revised).docx'
python3 -m reports.release_word
# Render the corrected output DOCX with the documents skill's render_docx.py.
# Copy that verified PDF to output/pdf/CMPE138-Phase2-Revised.pdf, then:
python3 -m reports.qa_word_report
python3 -m unittest discover -s tests -v
```

The report audit uses the frozen 42-sample manifest, aggregate CSV, current
SQL, seed evidence and original local Cloud Console screenshots. It does not
submit billed Cloud jobs. `reports.qa_word_report` checks SQL/table/numeric consistency,
the corrected cover, the user's AI paragraph, text bounds and evidence images.
Every rendered page under `tmp/docx-review/final-render/` is inspected. Its fixed
page map should be updated when substantive team edits change pagination. Local raw screenshots
are ignored; framed report figures exclude browser/account metadata.
