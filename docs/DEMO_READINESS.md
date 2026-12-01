# December 1 demo readiness

Source: the full course announcement pasted by the user on November 30, 2026.
It supersedes the old December 3 date and older presentation-scoring guidance.

**When and where:** Tuesday, December 1, 2026, from 9:00 AM, ENG 337.
Eight minutes of demo plus two minutes of questions, on a laptop, no hosting.
Nothing to upload for the demo. The report follows in finals week; check Canvas
for its exact deadline. Project phases have no late days. For a documented
emergency absence, the member should email the instructor as soon as possible.

## Scoring and evidence

| Requirement | Points | Current implementation / remaining action |
|---|---:|---|
| Team: live seed or reset and printed row-count check | 10 | Schema & reset restores six base tables, refreshes two summaries and displays source/copy counts and key/orphan checks. Saved live restoration passed November 25. Time a fresh run on the demo laptop. |
| Team: two or three live workload runs, estimate visible first | 10 | Browser gates Run on a matching estimate. Use Q05 after, Q02 before the edit and the same Q02 afterward. Explain the actual displayed numbers. |
| Team: one-command app, proposal answer, interface change proved by query | 10 | `python3 -m app --project elated-lotus-508716-v7`. Q05 answers proposal question 5; Q02 supports budget search. Pin Q02, change one returned product's name through Manage data, estimate/rerun and compare. |
| Individual: present a part | 10 each | All four have suggested speaking parts in PHASE3_PRESENTATION.md; each must rehearse. |
| Individual: answer alone | 20 each | Prepare schema, numbers and change questions. One question is repeated for this four-person team. About 30 seconds each; no AI or teammate help during defense. |

The application must support at least two distinct data changes even though the
timed demo shows one. Product correction (proposal 11) and incorrect-order
removal (proposal 10) are implemented through Manage data. The order's two DELETE
statements form one change. Both committed flows and subsequent restoration were
verified November 25; see LIVE_VERIFICATION.md. The November 30 follow-up used
live reads and isolated write fixtures, as recorded in WEBAPP_TEST_REPORT.md.

## Proposal Part C mapping

Checked against the user's local Phase 1 proposal, pages 6-7. The mapping below
describes the implemented scope rather than claiming every proposed feature is
fully exposed in the browser.

| Proposal question | Implementation | Scope |
|---|---|---|
| 1. Prior purchases | Q01 | Browser |
| 2. Recommendations within a budget | Q02 | Category/budget/inventory filter and rating order; no separate animal-type filter |
| 3. Recommendations from purchase history | Q03 before/after | Browser; excludes previously purchased products |
| 4. Highest-rated brands by category | Q04 | Browser; average product rating per brand |
| 5. Products frequently bought together | Q05 before/after | Browser; exact main demo proposal question |
| 6. Popular products among a category's customers | Q06 | Browser; category cohort, no separate animal-type filter |
| 7. Overall popularity | Q07 | Browser |
| 8. Category sales | Q08 | Browser; SUM(item.price) retains the documented line-total assumption |
| 9. Product/category sales over time | Q09A and Q09B | Browser |
| 10. Remove incorrect orders / duplicate products | Q10A+B in sql/delete-order.sql; Q10C | Order removal through browser; unreferenced duplicate removal is benchmark-only |
| 11. Correct product information | Q11 in sql/update-product.sql | Browser; optimistic guarded transaction |
| 12. Add a catalog product | Q12 | Rollback benchmark only; no production insert form |

## Remaining release and laptop actions

1. **Release tag:** `phase-3` still resolves to `99d9c54` (November 25), while the
   verified app fixes are on `codex/phase3-requirements` at `601f04b` before these
   documentation updates. The old tag meets the date condition but lacks the
   newer estimate-first and comparison controls. A branch push does not update
   that tag. Select the final reviewed commit and explicitly decide whether to
   replace the existing published tag, preserving the old baseline and evidence.
   Do not backdate anything. The tagged commit must be before December 1, 9:00 AM.
2. **Clocked rehearsal:** use a clean terminal and the actual laptop. Sign in
   before the slot. Measure the current full-copy reset instead of assuming it
   fits one minute; the app has no separate fast restore. End with row-count
   checks visible, run the three-query sequence and prove the edit by query.
   Rehearse the second change separately and restore the seed afterward.
3. **All four speakers:** follow the proposed speaking parts and practice every
   table/query/change explanation. One repeated defense question means the
   fourth member still answers alone. Use DEFENSE_PREP.md during preparation.
4. **Room readiness:** projector adapter, charged laptop/power supply, browser
   text large enough for the projector, phone hotspot, and posted team order.
5. **Report afterward:** continue the technical-report draft and verify the full
   A-F/G report rubric and finals-week deadline in Canvas. The supplied link
   could not be read with the web tool; no exact report due date is inferred.
   The AI agent is optional report Part G, up to 32 points per this announcement.
   Demonstrating it in extra time requires arranging that minute in advance.

Office hours in the announcement: Tuesday/Thursday, 10:30-11:30 AM, ENG 187.
Bring the laptop and failing command if asking for help. This checklist does not
send emails, messages, submissions or change release tags.
