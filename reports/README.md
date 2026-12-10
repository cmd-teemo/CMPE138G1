# Revised Phase 2 report

## Phase 3 design retrospective (current)

`python3 -m reports.phase3_retrospective` generates
`output/pdf/phase3-report.pdf` and `docs/PHASE3_REPORT.md` from the frozen Phase 2
manifest and December 8 executed evidence. `python3 -m reports.phase3_report`
now delegates to this generator; the older technical-report PDF filename is
updated to the same report for compatibility. This replaces the generic draft
with the supplied Design retrospective rubric's Parts A-F and G1-G5.
It does not submit Cloud jobs or overwrite the Phase 2 Word/PDF. Use the
document-authoring runtime with reportlab and pypdf available, render the result
with Poppler, and inspect every page before delivering it. See
`docs/PHASE3_REPORT_STATUS.md` for evidence, missing inputs, G2 limitations and
release/billing follow-up. Do not rerun Cloud experiments merely to rebuild a PDF.

## Published Phase 2 Word/PDF workflow

The current PDF is based on the user's reviewed Word document. The corrected
editable copy is `output/docx/CMPE138-Phase2-Revised.docx`; the final PDF stays at
`output/pdf/CMPE138-Phase2-Revised.pdf`. See `docs/PHASE2_REVIEW.md` for the
historical grading review and its November 30 release update. The user's AI
paragraph is present and preserved, and mirrored in SQL.
Use `reports.review_word` for the targeted cover/layout repair, render the DOCX
with the documents skill's `render_docx.py`, and run `reports.qa_word_report`.
Run `reports.release_word` before rendering to apply the `phase-2-redo` cover
and checkout instructions. The release audit can run against the committed
Word/PDF without the private source file or local temporary evidence.
The original file in Downloads remains unchanged. The earlier generators and
Markdown described below are historical drafts; rerunning `reports.phase2_report`
would overwrite the current PDF and omit the user's later edits.

## Earlier generated A-E draft

The current integrated review copy is `output/pdf/CMPE138-Phase2-Revised.pdf`.
It replaces Parts A, B, D and E and incorporates the corrected Part C below,
without retaining assignment/rubric text. The full names are confirmed by the
team. Part E includes actual dated project Billing evidence and leaves the AI
paragraph to the user. Part D has a separate editable review file.
See `docs/PHASE2_REDO_STATUS.md` for the page map and status.

```bash
python3 -m reports.phase2_report
python3 -m reports.qa_report
```

The integrated generator exports `docs/PHASE2_REVISED.md` and section Markdown.
`docs/PART_D_REVISED.md` is editable input: regeneration reads rather than
overwrites it. Other sections are generated from `reports/phase2_report.py` and
the verified evidence. The QA command renders every page for visual inspection.
The authoring dependencies are listed below; the app needs none of them.
No commit, release tag, or Canvas message is generated automatically.

## Earlier Part C-only artifact

This report artifact targets the 28 lost Part C points: Step 2 (-1), Step 5 (-8)
and Step 6 (-19). All tables are generated from the successful, saved November 25
BigQuery measurements. It does not run new billed Cloud jobs.

The full updated PDF is `output/pdf/CMPE138-Phase2-PartC-corrected.pdf`. Its new
Part C is also exported to `docs/PART_C_CORRECTED.md` for editing/copying. The
source report in Downloads is preserved.

See `docs/PART_C_FIXES.md` for the exact deduction-to-evidence mapping and new
PDF page numbers. The replacement addresses the three charged Part C gaps;
it does not claim the entire redo submission is finished.

Generate in a document-authoring Python environment with `reportlab`, `pypdf`,
`pdfplumber` and Poppler's `pdftoppm` available:

```bash
python3 -m reports.part_c --source '/path/to/CMPE 138 Phase2-report-2.pdf'
```

The authoring environment is separate from the application's dependency-free
runtime. The original local Q05 screenshots under `evidence/live-benchmark/`
are required. The PDF frames them to show the actual graph and query summary,
then renders that framed PDF before embedding the figure. This removes unrelated
browser chrome from the embedded image data. Graph contents are not invented or
redrawn. Source screenshots are unchanged; importable figures are saved in
`output/pdf/part-c-figures/`.

The generator checks the full measurement manifest against the CSV and current
SQL, requires all 42 uncached samples, verifies all target repetitions and
rollback flags, and recalculates frequency-weighted totals with Decimal arithmetic.
It fails rather than silently applying measurements to changed SQL. The measured
SQL/evidence baseline remains the existing `phase-3` commit `99d9c54`.

## Integration scope

The original PDF has Part C beginning near the bottom of page 13 and Part D on
page 22. The replacement preserves original pages 1-12 and 22-24. Only page 13's
Part B frequency-table continuation is reflowed to retain its seven rows without
the old Part C introduction. The new Part C replaces original pages 14-21 and
that removed introduction. Original assignment text outside Part C is retained.

This is a Part C correction, not a fully revised redo submission. Before submitting:

- Replace the historical Part B statements with the exact baseline SQL reproduced
  in the new Part C appendix. Its earlier public-dataset targets do not match this
  measurement run.
- Update Part D to use the new baseline of 171,855,578,573.0 and recurring after
  total of 69,093,560,249.0 bytes/day. Q05 dominates before (40.20%); Q06 dominates
  after (46.90%). Q03 scans fewer bytes but has a slower median (213 to 342 ms).
- Correct Part A's FK claims: preserve the inherited 25,535 missing-product
  references and do not declare the invalid product FK as if it were true.
- Finish the separate cover/tag, table-size, spending, AI-disclosure and real team
  authorship requirements identified in the feedback. No signatures, spending
  totals or member contributions are inferred.

No commit, push, `phase-2-redo` tag or Canvas message is performed by this report
generator. The existing `phase-3` tag remains unchanged.
