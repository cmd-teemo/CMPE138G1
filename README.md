# Cymbal Pets Workload Studio

A local application for exploring the Cymbal Pets workload and maintaining its
copied catalog. It shows a live pre-run BigQuery estimate, results, processed and
billed bytes, uncached elapsed time, and a link to the actual job's Execution graph.
Q03 and Q05 run against either the base tables or the Phase 2 summaries.

## Install and sign in once

Install Python 3.10+ and the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)
(`gcloud` and `bq`). No Python or JavaScript packages are needed. Use a Cloud project
with BigQuery enabled, billing configured, and permission to run jobs and
create/update tables. Copied data stays in `cmpe138_project`, location `US`.

```bash
git clone https://github.com/cmd-teemo/CMPE138G1.git
cd CMPE138G1
git checkout phase-2-redo
gcloud auth login
```

Choose the actual project **ID**, not its display name. The app requires an
explicit project rather than silently using the current `gcloud` project.
Authentication uses the active `gcloud` account, falling back to Application
Default Credentials. Tokens stay in memory and never enter the repository.
An internet connection is required for BigQuery; the database is not copied offline.

## Start with one command

From the repository root, replace `YOUR_PROJECT_ID`:

```bash
python3 -m app --project YOUR_PROJECT_ID
```

Open [the local application](http://127.0.0.1:8000). Stop with Ctrl+C. Use
`--port 8001` if needed. `CMPE138_PROJECT` may supply the project ID instead.
Starting without a project opens setup instructions and submits no jobs.
All jobs disable the query cache and set a 500,000,000-byte maximum billed per
job; a benchmark submits multiple jobs and incurs actual Cloud charges.

Live verification completed on November 25, 2026 in `elated-lotus-508716-v7`.
For this team's project, start with
`python3 -m app --project elated-lotus-508716-v7`.
See [observations, measured results, and saved evidence](docs/LIVE_VERIFICATION.md).

## Seed / reset and verify

In **Schema & reset**, expand **Seed / reset copied data**, type
`RESET YOUR_PROJECT_ID`, and run it. This replaces the six copied base tables,
rebuilds both summaries, compares source/copy counts and key uniqueness, and checks
all three logical relationships for orphans. Previous application edits are removed.
Do not reset during another operation or while anyone is collecting benchmarks.
A failed reset can leave a partial build: correct the error and rerun before use.

For the instructor's seed-only repeatability check in a new/empty dataset:

```bash
bq --project_id=YOUR_PROJECT_ID --location=US query --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql
bq --project_id=YOUR_PROJECT_ID --location=US query --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql
python3 -m app check --project YOUR_PROJECT_ID
python3 -m app refresh --project YOUR_PROJECT_ID
```

Each seed-check row should have `counts_match = OK`, `key_check = unique`.
Declared foreign keys must have zero orphans. The public source currently has
25,535 order items referencing missing product 122 (verified November 25, 2026).
The seed preserves them, reports the finding, and omits that invalid product FK;
it declares it only if the relationship has no orphans. The customer/order and
order/item FKs are valid. Source data can change.

| Base table | Expected source rows from Phase 2 | Key |
|---|---:|---|
| customers | 92,000 | customer_id |
| orders | 1,945,000 | order_id |
| order_items | 4,316,985 | order_item_id |
| products | 205 | product_id |
| product_images | 205 | uri |
| product_manuals | 9 | uri |

`CREATE OR REPLACE TABLE` already removes the old keys. The three rejected
`ALTER TABLE IF EXISTS ... DROP CONSTRAINT IF EXISTS ...` lines were removed.
Declared keys are `NOT ENFORCED`, so the checks remain necessary. An incorrect
declaration can mislead the optimizer even though BigQuery accepts it.
**Inspect live tables** reads real counts, logical byte sizes, fields and keys,
including both summaries. Use current per-table sizes and correct units in Part A.

## Run the workload

In **Explore workload**, select Q03 or Q05, choose **Before**, and estimate or run.
Repeat with **After** using the same inputs. Q01 is a useful third demo query.
The estimate stays on screen with measured results. The UI previews up to 1,000
rows without modifying the SQL or its scan; other queries use the same SQL on
both designs.

`sql/workload.sql` is the canonical workload; `sql/workload-after.sql` overrides
Q03/Q05. The old root `workload.sql`, which targeted the public read-only dataset,
was removed. Named parameters keep user values out of SQL text.

```bash
python3 -m app workload --project YOUR_PROJECT_ID --id Q03 --design before --customer-id 29858
python3 -m app workload --project YOUR_PROJECT_ID --id Q03 --design after --customer-id 29858
python3 -m app workload --project YOUR_PROJECT_ID --id Q05 --product-id 102
python3 -m app workload --project YOUR_PROJECT_ID --id Q11 --estimate
```

All fifteen IDs support `--estimate`, including Q10A–Q12, outside a transaction.
CLI execution of actual writes is routed through rollback benchmark fixtures or
the app's protected change flows.

The reconstructed baseline follows the report's semantics: category/budget Q02
with LIMIT 20, purchase-history Q03, AVG brand ratings, no NULL animal-type filter,
and line-total `SUM(price)` revenue. Q09A is category; Q09B is product. The exact
historical measured job SQL was not supplied. Rerun these new statements: old
byte counts cannot be presented as their measured results. Confirm the team's
line-total interpretation against source documentation/data before revenue claims.

## Make a change

In **Manage data**, load a product, edit its price/name/description and save.
The app compares all three previously loaded values inside a transaction. A
stale edit or concurrent transaction surfaces an error; reload and review it.
The app does not blindly retry or overwrite a stale edit. This is a local demo
tool using your Cloud identity, not a public multi-user login system.

Order removal deletes its items and parent in one transaction. Removing a product
referenced by items would violate the declared relationship, so Q10C benchmarks
use an unreferenced synthetic fixture. There is no production insert form:
BigQuery does not enforce unique keys and naive check-then-insert can race.

Summaries are manually refreshed snapshots, not automatically maintained views.
After changing order membership, refresh before using the tuned recommendations.
Product display attributes remain live through the products join. Once-daily
refresh is a pricing assumption; no Cloud refresh schedule is installed.

## Collect missing report measurements

Seed, check, then ensure nobody is modifying/resetting the dataset:

```bash
python3 -m app benchmark --project YOUR_PROJECT_ID
```

This replaces only the two summaries, measures an initial build and a separate
refresh, dry-runs every statement, and measures every statement on both designs
with cache disabled. Q03/Q05 run three times per design; others run once.
All change samples end with `ROLLBACK`. Fixture setup and script parents are
excluded from measured DML child jobs; write timings exclude COMMIT overhead.
The table prices the canonical workload statements. Protected application writes
also execute guards and verification reads; the live-verification note records
their complete script costs and the corresponding daily adjustment separately.
Fixture product IDs must be unused and the sample customer/product/order must
exist. Override `--customer-id`, `--product-id`, `--order-id`, or `--new-product-id`
when necessary.

Outputs in a new `evidence/<UTC timestamp>/` directory:

- `measurements.json`: exact SQL, parameters, estimates, raw jobs, actual plans,
  samples, table metadata, and Q03/Q05 multiset equivalence checks.
- `measurements.csv`: all per-statement samples.
- `summary.md`: medians, frequency-weighted before/after daily totals, separately
  measured build/refresh costs, and Q05 job links.
- `q05-before-plan.json` and `q05-after-plan.json`: real execution stages.

Errors preserve partial JSON with `complete: false`; do not present it as complete.
Raw evidence is gitignored because it includes customer results and job metadata.
The `phase-3` release includes selected aggregate CSV/manifest, seed-verification
and plan JSON evidence; customer result rows and browser screenshots remain local.
Review future artifacts before committing. Open the Q05 job links and capture
actual **Execution graph screenshots**: plan JSON does not replace the requested
screenshots. Read total spending from Cloud Billing and include the date;
processed bytes are not dollar spending.

## System diagram

```mermaid
flowchart LR
  Browser[Local browser] --> Python[Python HTTP application]
  CLI[Workload / benchmark CLI] --> REST[BigQuery REST client]
  Python --> REST
  Auth[gcloud identity] --> REST
  REST --> Base[Six copied base tables]
  Base --> Refresh[Explicit measured refresh]
  Refresh --> Summaries[pc_customer_profiles / pc_product_pairs]
  Summaries --> REST
```

See [schema and normalization](docs/SCHEMA.md) and [demo rehearsal](docs/DEMO.md).

## Release and report

The `phase-2-redo` submission includes
[the revised A-E PDF](output/pdf/CMPE138-Phase2-Revised.pdf), with the editable
[reviewed Word document](output/docx/CMPE138-Phase2-Revised.docx) and
[Part D for Yashas to review](docs/PART_D_REVISED.md). It includes corrected
table sizes/keys, the exact measured workload, the completed Part C, updated
Part D arithmetic, and the dated Cloud Billing total. See
[redo status](docs/PHASE2_REDO_STATUS.md) for the evidence and page map.
The approved AI paragraph appears in Part E3 and in every SQL file's team
disclosure header. The report cover identifies the `phase-2-redo` submission tag.

The live seed-twice check, benchmark, graphs and laptop rehearsal were completed
on November 25. The latest announcement requires the application and `phase-3` commit
before **December 1, 2026 at 9:00 AM**. Older feedback separately mentions a
December 3 demo; verify that session time, but meet the December 1 requirement.
Never backdate a commit.

Inspect the redo submission and start the verified application:

```bash
git checkout phase-2-redo
git show -s --format=fuller phase-2-redo
python3 -m app --project elated-lotus-508716-v7
```

The original `phase-3` tag remains at `99d9c54`, the verified application/SQL and
measurement baseline. The redo release adds the revised report, authoring/audit
tools and matching disclosure; executable SQL is unchanged by the disclosure
comments. Do not move an existing published tag. This report covers Phase 2
Parts A-E; it does not claim optional Phase 3 extra credit.

## AI disclosure and verification

OpenAI Codex was used for application/SQL repairs, measurement tooling and
verification, and report drafting/assembly. Gemini was used for BigQuery lookup
and tutorials. The team's approved report paragraph is preserved in
`docs/AI_DISCLOSURE.txt` and mirrored in every SQL file's disclosure header.

```bash
python3 -m unittest discover -s tests -v
node --check app/static/app.js
```

Local tests exercise the REST protocol, parameters, service guards, measurement
accounting and transaction SQL. They do not substitute for running the committed
SQL against BigQuery on the demo laptop.
