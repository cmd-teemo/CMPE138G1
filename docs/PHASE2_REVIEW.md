# Remaining grading issues

Release update, November 30: the two release/disclosure issues recorded below
are addressed in `phase-2-redo`. The report cover identifies the submission tag,
and its approved AI paragraph is mirrored in every SQL file. The following notes
describe the earlier November 27 review, before those release updates.

Review completed November 27, 2026 against the user's revised Word document,
the instructor's itemized deductions, the saved BigQuery measurements, and the
current GitHub refs. This is a review of the listed deductions, not a guarantee
of the regrade or a complete Phase 3 rubric review.

The updated PDF is `output/pdf/CMPE138-Phase2-Revised.pdf` (25 pages). The corrected
editable copy is `output/docx/CMPE138-Phase2-Revised.docx`. The original document
in Downloads is unchanged. The user's AI paragraph is preserved verbatim.

## Remaining point risks

| Item | Evidence and remaining action | Original deduction at risk |
|---|---|---:|
| Redo release and tag | GitHub still has `main` at `99d9c54` and only the `phase-3` release tag. Commit the final reviewed report/disclosures and all intended files, create/push `phase-2-redo`, and put that actual submission tag on the cover and checkout instructions. The cover currently identifies the existing verified baseline honestly. | 1 |
| AI disclosure in SQL | E3 now names OpenAI Codex for application/SQL repairs, measurement tooling/verification and report drafting, and Gemini for BigQuery lookup/tutorials. SQL headers still name only Codex. Mirror the complete team disclosure in the SQL, including the Gemini use. Ensure its stated scope covers the original phases and revisions accurately. | 2 |

An AI paragraph in the report alone does not complete the requirement to disclose
in the SQL. After the final tag is ready, the instructor also needs the Canvas
message identifying it. No new
commit, push, redo tag or Canvas message was made during this review.

## Checked without further discrepancies

- All eight table row counts and logical sizes match the saved metadata; the six
  base tables total 265,033,663 bytes, or 252.7558 MiB. The two valid declared FKs
  and 25,535 inherited missing-product references are reported consistently.
- The report's fifteen baseline SQL bodies, two summary builds and two rewrites
  match the canonical repository SQL. Q12 uses `inventory_level`, with eight
  columns and eight values, and workload queries target `cmpe138_project`.
- All 42 saved uncached observations pass the evidence checks. The frequency,
  estimate/processed/billed, before/after, build/refresh and median tables match
  them. Before processing is 171,855,578,573.0 bytes/day; recurring after is
  69,093,560,249.0, including refresh. Q06's shares are 18.86% before and 46.90%
  after. Q03's slower measured median is disclosed.
- Both actual Q05 execution graphs and the dated Cloud Billing evidence remain
  in the document. Billing's $0.00 is explicitly the amount displayed when read
  November 25, with the reporting-delay caveat; it is not represented as a new
  reading on November 27 or a final invoice.
- The saved two seed runs and the README's real installation, workload, system
  diagram and reset instructions remain present. This document review did not
  submit new billed queries or repeat the live seed.

## Corrections made in this review

The cover now says the AI paragraph is included in E3 and still needs to be
mirrored in SQL. The review also restores page starts and setup-command line
breaks lost in PDF-to-Word conversion, removes the accidental blank page and
duplicate graph-page footers, and replaces the imported footer's erroneous
`NUMPAGES` date field with the actual November 25 measurement date. Team references
now use neutral assigned-role and file labels, as requested. The numerical content,
AI paragraph and original embedded evidence images are preserved.

The final 25 pages were rendered for inspection, and the PDF was checked for
text outside the page margins. The Word document is now the editable authority
for this version. The older ReportLab-generated Markdown remains a historical
draft and should not overwrite the user's reviewed disclosure or ownership edits.

## Advice beyond the listed deductions

The AI paragraph's opening phrase, "Verified context for that paragraph," can be
made a direct team statement before submission. Confirm the scope of AI use in
both original phases; do not add unconfirmed tools or uses. This is a wording/
coverage check, not a newly assigned point deduction. Keep the disclosure honest
when making later changes to the source report or SQL.
