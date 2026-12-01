# Phase 3 requirements audit

Reviewed November 30, 2026 against the three-page
`projectReportRequirements.pdf` supplied by the user. The reference supplies
grading criteria; it is not an instruction to message Canvas or publish changes.
The latest announcement supplied in the conversation controls the December 1,
9:00 AM application/tag deadline instead of the PDF's older April/May dates.

The full demo announcement subsequently supplied by the user controls the demo:
Tuesday, December 1, 2026, from 9:00 AM, ENG 337, eight minutes plus two minutes
of questions, 60 points (30 team + 30 individual), nothing to upload. The report
and optional Part G follow in finals week. See DEMO_READINESS.md for the current
demo-only checklist. The older PDF's presentation percentage is not the new
demo score, and finishing the report is not a prerequisite for this demo.

The existing A-E Phase 2 report was insufficient as a standalone final technical
report. This branch adds `output/pdf/CMPE138-Phase3-Technical-Report.pdf` and its
editable content in `docs/PHASE3_TECHNICAL_REPORT.md`. Existing Phase 2 files and
published tags are preserved. Status below describes this review branch.

| Source criterion | Weight | Resolution / evidence | Status |
|---|---:|---|---|
| Technical, reproducible report (p1) | Overall | New report; README one-command start, seed-twice and benchmark commands; exact SQL/parameters and aggregates in evidence/live-benchmark | Draft prepared; team review |
| Introduction / motivation / problem (p1) | 10% | Report section 1 identifies dataset, staff users, use cases, scale, challenges and chosen algorithms | Added |
| Related work (p1-2) | 10% | Section 2 compares item-to-item precomputation, BigQuery materialized views and clustering with cited primary sources, benefits and limits | Added |
| Methods (p2) | 20% | Section 3 includes architecture, eight-table ER diagram, constraints, feature/SQL map, exact Q03/Q05 SQL and repository links | Added / consolidated |
| Query analysis (p2) | 20% | Section 4 explains Q03/Q05 inputs/outputs, optimizations, all frequencies and estimates; estimated query totals and measured refresh allowance are separate | Added / consolidated |
| Results (p2) | 20% | Section 5 gives raw important-query timing samples, medians, scan table/chart, Q05 plan observations, refresh overhead and future work | Uses verified November 25 measurements |
| Conclusions and lessons (p2) | 10% | Section 6: scan versus latency, constraints, freshness and concurrent changes | Added |
| Style and writing (p2) | 10% | Consistent report sections, units, tables, references and page numbering; PDF rendered and checked | Layout checked; team proofreading |
| Slides + application, maximum 8 minutes + 2 minutes questions (p3) | Presentation 25% of project | Working app, DEMO.md, two-slide outline and timed run of show in PHASE3_PRESENTATION.md | Actual slides and timed team rehearsal remain |
| Canvas survey and GitHub history (p3) | Teamwork 10% of project | Each member completes the course survey; retain truthful commit history | Individual/team task |

The section weights above are percentages within the final report. The PDF
separately assigns proposal 10%, report 55%, presentation 25% and teamwork 10%
of the project grade. Do not confuse those scales with the later announcement's
75-point A-F report or optional G points. The complete updated A-F/G rubric was
not supplied and cannot be independently checked from this PDF.

## Application and README findings

The later screenshot supplied by the user sharpens the eight-minute demo:
a live seed/reset ending in its on-screen row-count check, two or three live
workload runs with estimates visible before execution, the one-command app
launch, a proposal question answered and an interface change shown by a query
before and after. Every member presents. Clean-terminal clocked rehearsal,
projector adapter, hotspot and pre-slot sign-in are part of readiness.

The browser now requires a matching estimate before Run is enabled and can keep
a before-change result alongside a fresh run with the same inputs. DEMO.md and
PHASE3_PRESENTATION.md specify Q05 plus Q02 before/after a guarded name edit.
The screenshot's instructions are used as grading criteria, not as permission
to reset the live Cloud dataset or submit messages. The existing reset still
performs a full copy/rebuild; its actual duration must be timed on the laptop.

The review fixed the macOS Python trust-store failure, asynchronous input/result
mismatches, estimate validation and malformed parameter handling. README and
DEMO.md now distinguish completed measurements from remaining work, published
tags from this branch, and fixture UI tests from live Cloud verification. See
WEBAPP_TEST_REPORT.md for test scope and results.

## Remaining work to split

See PHASE3_WORK_SPLIT.md for proposed owners and completion checks. The release
must still include the reviewed fixes/report, the slide file must be made, and
the team must rehearse on the demo laptop. Both published tags remain unchanged:
`phase-3` at 99d9c54 and `phase-2-redo` at 67f6393. No Canvas message has been sent
as part of this review.
