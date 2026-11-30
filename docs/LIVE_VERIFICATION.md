# Live BigQuery verification — November 25, 2026

Project: `elated-lotus-508716-v7` (`cmpe138-fa25`), dataset `cmpe138_project`,
location `US`. The older `cmpe138` dataset was not changed. Google Cloud sign-in
and both the application's REST client and local browser connection worked.

Start the verified application from the repository root:

```bash
python3 -m app --project elated-lotus-508716-v7
```

Open <http://127.0.0.1:8000>. The in-app browser must use this HTTP address;
opening `app/static/index.html` as a file does not connect to the Python backend.

## Seed, keys and source-data finding

The target dataset did not exist at the start. The first seed copied all six
tables with matching source counts and unique keys. The added orphan check found
**25,535 order items referencing missing product 122**. A separate query against
the public source confirmed the same finding. The seed was corrected to preserve
all source rows and conditionally declare the product FK only when valid.
It then ran twice successfully; a later app reset and final independent check
also passed. The six primary keys and two valid foreign keys are declared.

| Relationship | Orphan rows | Declared foreign key |
|---|---:|---|
| orders.customer_id → customers | 0 | Yes |
| order_items.order_id → orders | 0 | Yes |
| order_items.product_id → products | 25,535 | No; conditional on valid references |

BigQuery's INFORMATION_SCHEMA reports FK names qualified by table, for example
`orders.fk_orders_customer`. The declaration-report query was corrected for that
format. Final authoritative metadata/checks are in
`evidence/live-restored-integrity/seed-verification.json`.
Earlier diagnostic files are retained, including the initial failed orphan audit.

| Table | Rows | Logical bytes |
|---|---:|---:|
| customers | 92,000 | 4,398,001 |
| orders | 1,945,000 | 84,174,995 |
| order_items | 4,316,985 | 172,679,400 |
| products | 205 | 3,703,390 |
| product_images | 205 | 74,391 |
| product_manuals | 9 | 3,486 |
| pc_product_pairs | 42,230 | 1,013,520 |
| pc_customer_profiles | 92,000 | 25,328,723 |

The base-table total is 252.7558 MiB. The summary sizes are additional storage.
All figures above were read from live table metadata, not copied from the old PDF.

## Workload measurements

The full benchmark ran from 8:12:42 PM to 8:15:04 PM Pacific. It saved 42 samples:
all 15 workload statements on both designs, two additional repetitions each for
Q03/Q05 per design, two initial builds and two separate refreshes. Query caching
was disabled. All write samples ended with ROLLBACK; DML child costs exclude
fixture/setup/script-parent costs and production COMMIT overhead.

| ID | Calls/day | Before processed bytes | After processed bytes | Before ms | After ms |
|---|---:|---:|---:|---:|---:|
| Q01 | 100 | 186,507,434 | 186,507,434 | 225 | 213 |
| Q02 | 1,500 | 75,421 | 75,421 | 187 | 211 |
| Q03 | 500 | 95,138,341 | 25,402,504 | 213 | 342 |
| Q04 | 100 | 6,350 | 6,350 | 145 | 176 |
| Q05 | 1,000 | 69,084,712 | 1,026,472 | 332 | 175 |
| Q06 | 250 | 129,615,032 | 129,615,032 | 405 | 3,077 |
| Q07 | 12 | 69,084,712 | 69,084,712 | 363 | 531 |
| Q08 | 4 | 69,075,616 | 69,075,616 | 176 | 183 |
| Q09A | 4 | 169,267,376 | 169,267,376 | 394 | 232 |
| Q09B | 10 | 169,265,160 | 169,265,160 | 250 | 616 |
| Q10A | 2 | 172,679,400 | 172,679,400 | 2,979 | 2,359 |
| Q10B | 2 | 84,174,995 | 84,174,995 | 4,117 | 1,887 |
| Q10C | 0.2 | 38,226,855 | 38,226,855 | 1,527 | 1,691 |
| Q11 | 10 | 3,703,390 | 3,703,390 | 1,020 | 1,109 |
| Q12 | 1 | 0 | 0 | 1,398 | 803 |

Q03/Q05 times are three-run medians; all other times are single observations.
The application read checks partly overlapped the benchmark, so elapsed times
describe this run rather than an isolated capacity test. No edits/resets occurred
until the benchmark finished. Cache-off does not eliminate scheduling variance.

| Target | Before samples, ms | After samples, ms | Result equivalence |
|---|---|---|---|
| Q03, customer 29858 | 213, 214, 202 | 591, 342, 303 | Complete result multisets equal; 138 rows |
| Q05, product 102 | 271, 557, 332 | 600, 175, 164 | Complete result multisets equal; 204 rows |

Q03 reduced scanned bytes by about 73.3%, but its measured median became slower.
Q05 reduced scanned bytes by about 98.5% and improved its median from 332 to
175 ms. Returning 204 other catalog products does not establish useful business
affinity; raw co-purchase counts should not be presented as validated relevance.

Standalone change estimates before any transaction were Q10A 172,679,400 bytes,
Q10B 84,174,995; Q10C 38,239,270; Q11 3,703,390; and Q12 0. The Q10C dry-run
estimate differed slightly from its measured fixture scan; retain both values.
Exact estimates, statements, parameters, billed bytes and job IDs are in the JSON
and CSV evidence, including the after-design estimates.

## Re-pricing and application guard costs

Using the report's stated call frequencies with these newly measured statements:

- Before: **171,855,578,573.0 processed bytes/day**.
- After application workload: **68,929,420,073.0 bytes/day**.
- Daily pair refresh: **69,071,760 bytes**, measured at 2,841 ms.
- Daily profile refresh: **95,068,416 bytes**, measured at 8,666 ms.
- After including both daily refreshes: **69,093,560,249.0 bytes/day**, a 59.8%
  reduction in modeled processed bytes.
- Initial construction: **164,140,176 bytes**, separate from recurring refreshes.

The raw workload measures Q10A/Q10B individually and Q11 without the app's guards.
The actual committed app edit processed **3,772,461 bytes** in 4,849 ms; the complete
guarded order-deletion script processed **272,414,395 bytes** in 7,785 ms. At ten
edits and two order removals per day, replacing the corresponding raw statements
with these full script costs adds **31,810,710 bytes/day** to each design: adjusted
before **171,887,389,283.0**, adjusted after **69,125,370,959.0**. Count one removal
script per event, not one for each of its two DELETE statements. Product-preview
loads, admin resets, rejected edits and other UI overhead are not traffic-modeled.

These are processed-byte models, not a dollar invoice. Minimum billing and other
project usage still apply. On November 25, Cloud Billing Reports showed a $0.00
filtered total for this project across all services, with the September 15-November
25 charge period selected. September 15 is the project creation date; monthly
grouping expands the display to September-November. The page showed no cost rows
and warned that costs may take more than 24 hours to appear. This is the displayed
total when read, not a final invoice. The framed evidence is included in Part E of
the revised report; private billing-account identifiers are excluded.
Do not substitute these new baseline totals for the old PDF's historical total
without replacing its SQL/measurement tables too.

## Actual Q05 execution graphs

The before R1 job was `cmpe138_8fa79cd863e34b06936c99be92961937`; the after R1
job was `cmpe138_479259a9383947e39da387a516cd3d7e`.
Both plans have one fused execution stage and report zero shuffle bytes. The
before plan reads order_items twice and products, performs two JOIN steps and
four AGGREGATE steps, and uses 2,892 slot-ms. The after plan reads pc_product_pairs
and products, performs one JOIN and no AGGREGATE steps, and uses 15 slot-ms.
The material change is inside the stage and its scan inputs; no reduction in
stage count or shuffle is claimed. These particular R1 wall times were 271 ms
before and 600 ms after; the three-run medians above give the separate latency
comparison.

Actual Cloud Console screenshots and raw plans are saved in:

- `evidence/live-benchmark/q05-before-execution-graph.jpg`
- `evidence/live-benchmark/q05-after-execution-graph.jpg`
- `evidence/live-benchmark/q05-before-plan.json`
- `evidence/live-benchmark/q05-after-plan.json`

## Application verification and final state

The browser ran Q01 plus Q03/Q05 on both designs with live estimates/results.
It committed a price change for product 102 to 9.99; a second tab holding the old
values was rejected. A reload confirmed the winning 9.99 price. Order 722351
and its two items were then deleted in the app's transaction. An independent
query confirmed both counts were zero. The app's reset restored the original
source price, that order and both items, and rebuilt both summaries. Final
source-count/key checks passed, with the documented inherited product references.

The application is left showing the tuned Q05 with 204 rows, its live estimate,
and cache hit false. Supporting app jobs, before/after state queries and screenshots
are under `evidence/live-verification-corrected/`; the final integrity check is
under `evidence/live-restored-integrity/`. Eighteen local unit tests also pass.

The release includes aggregate CSV measurements, a verification manifest with
the measured SQL and parameters, and the two Q05 plan JSON files under
`evidence/live-benchmark/`. `evidence/release-seed-verification.json` combines the
two successful seed-job IDs/count checks with authoritative final key metadata
and the source orphan audit. These selected files contain no customer result rows.
Raw query results, full job payloads and browser screenshots remain local and
gitignored. The screenshot paths above are local evidence for the final report.

The verified release is identified by the annotated `phase-3` tag; use
`git show phase-3` to inspect its commit and date. The revised report review copy
is under `output/pdf/CMPE138-Phase2-Revised.pdf`. It adds the dated Billing total
and confirmed full names. The reviewed AI paragraph is mirrored in SQL. The
`phase-2-redo` release contains these report updates; the original `phase-3` tag
continues to identify the November 25 application and measurement baseline.
