# Demo rehearsal

Every member should practice every explanation: the instructor chooses who answers.
Complete the live checks on the actual laptop before tagging.

1. Start `python3 -m app --project YOUR_PROJECT_ID`. Confirm the displayed project
   and US location. Reset through the app; inspect six count/key checks and three
   orphan counts. Explain the 25,535 inherited references to missing product 122;
   that invalid product FK is intentionally undeclared. The two declared FKs
   must have no orphans. Separately run the repository seed twice from a new dataset
   using the README commands for the redo evidence.
2. Run Q03 before/after with the same customer and Q05 before/after with the same
   product. Keep estimates on screen. Q01 is an optional third workload query.
3. Load a product, change/save its price, then reload to show persistence. Load it
   in two tabs; save a change in one, then try a different stale edit in the other.
   The second should fail and require reload.
4. For an order-removal demonstration, choose an existing order. One transaction
   removes parent and items. Refresh summaries afterward. Reset restores the
   source snapshot, including the changes made during the demo.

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

## Evidence still requiring real observations

- Seed twice, checks, live SQL and actual laptop launch.
- Completed benchmark with all before/after samples, Q03/Q05 three-run medians,
  change dry-run estimates, refresh costs and frequency-weighted totals. Inspect
  product-pair results before claiming meaningful affinity in generated data.
- Q05 Execution graph screenshots and an explanation of actual scan inputs,
  joins/aggregates, rows/shuffle and slot time before/after.
- Current table sizes; total Cloud Billing spend and date; full names, actual
  contributions/member-authored commits, and complete AI disclosure.
- A report following the full current Parts A–F rubric. Optional G only if
  separately completed; the Phase 2 PDF does not contain the updated rubric.
- A reviewed real commit before December 1, 2026 at 9:00 AM, with a pushed
  `phase-3` tag. The application does not create tags or fabricate results.

Correct old Part D arithmetic: Q06 is about **18.9%** of the historical
171,092,843,198.6-byte daily total, not 18.3%. Q02's historical billed amount is
**10,485,760** bytes. Rerun the reconstructed SQL before reporting current numbers.
