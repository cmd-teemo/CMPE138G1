# Demo rehearsal

Tuesday, December 1, 2026, from 9:00 AM in ENG 337. Eight minutes of demo plus
two minutes of questions. Nothing to upload; the report follows in finals week.
See DEMO_READINESS.md for the 60-point rubric and release issue.

Every member presents a part and practices every explanation: the instructor
chooses who answers. Rehearse from a clean terminal with a clock running on the
actual laptop. Sign in before the slot, bring the projector adapter and have a
phone hotspot ready. The eight-minute timer starts when the team is called.

1. Show the one-command launch from the clean terminal:
   `python3 -m app --project elated-lotus-508716-v7`. Confirm the displayed project
   and US location. Perform a live reset through the app, ending with its
   row-count checks visible on screen. Inspect six count/key checks and three
   orphan counts. Explain the 25,535 inherited references to missing product 122;
   that invalid product FK is intentionally undeclared. The two declared FKs
   must have no orphans. Separately run the repository seed twice from a new dataset
   using the README commands for the redo evidence.
2. Run Q05 after for product 102: first click **Estimate scan**, read the estimate,
   then click **Run workload query**. Run Q02 with category Toys, budget 50 and
   design Before in the same two steps. State the application question: "Which
   in-stock Toys products fit a $50 budget?" Keep these Q02 results with
   **Keep as before-change result**. These are two workload queries.
3. Choose an actual product ID from the Q02 results. Load it in **Manage data**,
   record its original name, append ` [demo]`, and save through the interface.
   Return to the same Q02 query/design/inputs, estimate again and rerun. The
   saved and latest query tables show the original and edited name for that ID.
   This is the third workload run and proves the change through a query.
   Restore the original name after the timed presentation.
4. Outside the timed demo, also practice Q03 before/after and a stale edit in two
   tabs. Save a change in one; a different edit using old loaded values in the
   other must fail and require reload. For an order-removal demonstration,
   choose an existing order. One transaction
   removes parent and items. Refresh summaries afterward. Reset restores the
   source snapshot, including the changes made during the demo.

The two required application changes are product correction (proposal 11) and
incorrect-order removal (proposal 10). Both must be available and rehearsed;
only the product edit is scheduled during the eight minutes. Q10A plus Q10B is
one atomic order-removal change, not two different changes. The existing live
verification documents both committed flows and restoration on November 25.

The screenshot's checklist requires a seed/reset from scratch during the demo;
showing only an earlier integrity check does not satisfy it. If the full seed
takes over a minute, use the app's reset flow and keep its row-count result on
screen. The current reset re-copies the source and rebuilds the summaries; it is
not a separate fast reset, so measure it during rehearsal and reserve its actual
time in the eight-minute budget.

## Three defense questions

**Schema:** Explain one row and the exact key for all eight tables using
SCHEMA.md. Describe a concrete duplicate-key consequence and why checks are needed
when declarations are `NOT ENFORCED`.

**Numbers:** Read the on-screen estimate in bytes and MiB (1 MiB = 1,048,576 bytes).
A selective filter need not reduce the unpartitioned base-table scan. BigQuery
reads referenced columns and performs joins/aggregates. Q05 moves the historical
self-join/distinct count to pc_product_pairs; Q03 moves history joins to profiles.
Explain actual observed scan/time changes and separately measured refresh cost.
Clustering might not prune small tables; do not promise a gain.

**Change:** Two editors can overwrite each other, two inserts can share a key,
and separate parent/child deletes can leave half a change. Product edits compare
loaded values inside a transaction, rejecting a stale edit. Order deletion
commits both statements together. BigQuery can abort conflicting transactions;
reload and review rather than blindly retrying. Transactions do not refresh
the derived summaries automatically.

With four members the instructor repeats one question about a different table
or query, so all four answer alone. Aim for about 30 seconds per answer. Use
DEFENSE_PREP.md during preparation; close AI tools and do not seek teammate
help during the defense. The individual score is 10 points for presenting and
20 for the answer. The team shares 10 points each for reset, queries and app.

## Saved evidence and remaining rehearsal

The November 25 seed-twice check, 42 uncached benchmark records, Q03/Q05
equivalence checks, measured refresh costs, actual Q05 Execution graph images,
table metadata and dated Billing reading are saved. See LIVE_VERIFICATION.md,
the revised Phase 2 report and `evidence/live-benchmark/`. Do not describe these
completed observations as missing. The current measured model is
171,855,578,573 bytes/day before and 69,093,560,249 after, including daily refresh;
Q06 contributes about 18.9% before and 46.9% after.

November 30 testing repeated live reads and used local fixtures for successful
write/stale-edit browser tests. It did not perform a new destructive Cloud reset
or replace the three-run benchmark. See WEBAPP_TEST_REPORT.md.

Before presentation, repeat the sequence above on the actual laptop, time the
slides plus demo to eight minutes. The session is December 1 from 9:00 AM,
ENG 337; check the posted team order.
Prepare slides from PHASE3_PRESENTATION.md. Review the new technical-report
draft against PHASE3_REQUIREMENTS_AUDIT.md; the complete current A-F/optional G
rubric is still needed for that separate checklist. Published `phase-3` remains
at 99d9c54; new changes on `codex/phase3-requirements` need final review/release
before December 1, 2026 at 9:00 AM. Never backdate or silently move a tag.
