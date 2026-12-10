# Phase 3 review and work split

This is a proposed division of remaining review, rehearsal and release work.
It records future tasks, not claims about who authored completed work.

| Suggested owner | Work package | Concrete completion check |
|---|---|---|
| Timothy Fan | Data and reproducibility review | Follow the README on the demo laptop; check eight table sizes/keys, two declared FKs, and the documented 25,535 inherited product references. Review Methods and the ER diagram. |
| Jonathan Ogunfunmi | Query and I/O defense | Review `FEATURE_QUERY_MAP.md`; explain inputs/outputs for each query, the estimated versus measured daily totals, and why unpartitioned scans can remain large. Verify three demo inputs before presentation. |
| Leo Nguyen | Application and release | Review the application fixes, rehearse the live app, and select the final submission revision. Published `phase-3` and `phase-2-redo` tags remain unchanged; these new fixes are on `codex/phase3-requirements` until reviewed and released. |
| Yashas Satheesh | Presentation and conclusions | Prepare the two supporting slides from the outline, practice the lessons/limits speaking part, and time the full presentation/demo to eight minutes. Continue report review after the demo. |
| Everyone | Individual defense and team survey | Each person practices schema, query cost and simultaneous-change answers; complete the course's Canvas team survey individually. |

## Current release issues

1. **Final review and release:** the published `phase-3` tag identifies the
   November 25 baseline and does not contain this branch's fixes or new report.
   Agree on the final submission revision before the latest announced deadline,
   December 1 at 9:00 AM. Do not silently move an already published tag.
2. **Presentation:** `PHASE3_PRESENTATION.md` supplies two slide outlines and an
   eight-minute script. The actual presentation file and timed team rehearsal
   remain a team task. The source PDF requires a couple of PowerPoint slides.
   The latest demo rubric is 60 points, with 30 team and 30 individual. Nothing
   is uploaded for the demo. Report completion and optional Part G are finals-week
   work and should not displace laptop rehearsal now.
3. **Laptop rehearsal:** repeat the one-command launch, seed/reset, two or three
   live workload runs with an estimate shown before each one, and one guarded
   application change proven by the same query before and after on the
   presentation laptop. The November 30 browser checks used live reads and
   isolated fixtures for successful writes, not a new destructive Cloud reset.
   Every member presents a part; use the proposed speaking schedule. Rehearse
   from a clean terminal with a clock. Bring the projector adapter, prepare a
   phone hotspot, and sign in before the slot starts. The current reset re-copies
   the source; measure its duration rather than assuming it is a fast restore.
   Rehearse both distinct changes: product correction and atomic order removal.
   Every member prepares all three defense questions. With four members one
   question is repeated; answers are individual, about 30 seconds, without AI
   or teammate help.
4. **Source interpretation:** confirm whether item.price is a line total before
   making business revenue claims. Current measured SQL retains SUM(price).
5. **Recommendation quality:** raw co-purchase counts return 204 candidates for
   product 102. Relevance/lift, holdout accuracy, cold-start behavior and a
   representative traffic frequency are future validation work, not measured
   business improvements.
6. **Refresh operations:** once-daily refresh is a pricing assumption; no Cloud
   schedule is installed. Rehearse explicit refresh after order/category changes.

## Deadline interpretation

The supplied `projectReportRequirements.pdf` has April/May dates on page 3.
Use the later course announcement supplied in this chat for the December 1
application/tag deadline and three individual defense questions. The confirmed
demo is Tuesday, December 1, 2026, from 9:00 AM in ENG 337. The demo moved from
December 3; there is nothing to upload. The report is due after the demo in finals
week, with the exact date to be checked in Canvas. The PDF remains background
for report organization; the latest 60-point announcement controls demo scoring.
