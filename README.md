# Cymbal Pets Workload Studio

A local application for exploring the Cymbal Pets workload and maintaining its
copied catalog. It shows a live pre-run BigQuery estimate, results, processed and
billed bytes, uncached elapsed time, and a link to the actual job's Execution graph.
Q03 and Q05 run against either the base tables or the Phase 2 summaries.

## December 1 demo and defense

**Tuesday, December 1, 2026, from 9:00 AM, ENG 337.** Eight minutes of laptop
demo plus two minutes of individual questions; no hosting and nothing to upload.
The demo is worth 60 points: 30 shared team points and 30 individual points.
The Phase 3 design retrospective is due Thursday, December 10, 2026 at 11:59 PM
Pacific. The report and executed extra-credit evidence are described in
[the report audit](docs/PHASE3_REPORT_STATUS.md). The final file is
[phase3-report.pdf](output/pdf/phase3-report.pdf).

The application supports two distinct proposal changes through **Manage data**:
correct product information (question 11) and remove an incorrect order together
with its items (question 10). The two DELETE statements are one user change.
Both flows must work, although only one change is required in the timed demo.
Use [demo readiness](docs/DEMO_READINESS.md), [the eight-minute script](docs/PHASE3_PRESENTATION.md)
and [individual defense practice](docs/DEFENSE_PREP.md). Every member presents
and prepares all three questions. The actual defense permits no AI or teammate help.

## Install and sign in once

Install Python 3.10+ and the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install)
(`gcloud` and `bq`). No Python or JavaScript packages are needed. Use a Cloud project
with BigQuery enabled, billing configured, and permission to run jobs and
create/update tables. Copied data stays in `cmpe138_project`, location `US`.

```bash
git clone https://github.com/cmd-teemo/CMPE138G1.git
cd CMPE138G1
git checkout phase-3-report
gcloud auth application-default login
gcloud auth application-default set-quota-project elated-lotus-508716-v7
```

These commands select the Phase 3 report/agent release. The development branch
is `codex/phase3-requirements`. `phase-3` points to the
December 1 demo release, commit `6d00842`; `phase-2-redo` points to the corrected
Phase 2 baseline, `67f6393`. The original November 25 application/measurement
release is preserved at `archive/phase-3-2026-11-25`. December 8 report/agent work
is released separately as `phase-3-report`; do not move the demo tag.
The presentation/rehearsal and final submission checklist remain in
[the work split](docs/PHASE3_WORK_SPLIT.md).

Choose the actual project **ID**, not its display name. The app requires an
explicit project rather than silently using the current `gcloud` project.
The current development webapp prefers Application Default Credentials so its
workload and MCP agent use the same login. Workload queries retain the `phase-3`
client's regular `gcloud` login fallback; the agent requires ADC. Tokens stay in
memory and never enter the repository. The quota-project example above is this
team's project; replace it if using your own project.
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

The full benchmark and committed-write verification completed on November 25,
2026 in `elated-lotus-508716-v7`. Read-only browser checks were repeated on
November 30; see [the webapp test report](docs/WEBAPP_TEST_REPORT.md).
For this team's project, start with
`python3 -m app --project elated-lotus-508716-v7`.
See [observations, measured results, and saved evidence](docs/LIVE_VERIFICATION.md).

## Phase 3 report and MCP agent

The updated [design retrospective](output/pdf/phase3-report.pdf) includes the ER
diagram, dependencies/closures, normal forms, priced design change, concurrency,
team/system diagram and executed extra-credit evidence. See
[the report status and remaining review](docs/PHASE3_REPORT_STATUS.md).

The optional agent uses Gemini on **Vertex AI**, the same Cloud project as the
dataset, and **Application Default Credentials**. Its local MCP server exposes
three fixed read tools and accepts no SQL. The live report transcript uses public
catalog rows. [Agent setup, commands, metrics and billing follow-up](agent/README.md).

```bash
gcloud auth application-default login
python3 -m agent --project elated-lotus-508716-v7 --question 'Find Toys below 50 dollars.'
```

The demo tag remains `phase-3`; the report and agent release is
`phase-3-report`. Rebuilding the PDF uses saved evidence and submits no Cloud jobs.

### Agent chat and charts in the development webapp

The current `codex/phase3-requirements` working version adds **Agent chat** to the
same local application. The published `phase-3` demo tag and `phase-3-report`
report tag remain historical releases. Start the development checkout with the
usual command and open [Agent chat](http://127.0.0.1:8000/#agent):

```bash
python3 -m app --project elated-lotus-508716-v7
```

The chat additions described here are on `codex/phase3-requirements`. To use
them after cloning, run `git switch codex/phase3-requirements`; switching to
either published tag loads that release's older interface.

Ask a question such as “Find Toys costing at most 10 dollars.” The selected MCP
tool/arguments, BigQuery results and answer stream into the page. Follow up with
“Make the budget at most 5 dollars instead.” The last four completed exchanges
can be included as bounded context. **New chat** clears it; reload also clears
chat. The server does not save conversations.

- Compare returned prices, ratings or shared-order counts with bar charts.
- Switch to **Price vs. rating** when both columns are available. Numbered
  points group identical values; select again to cycle the grouped products.
- Select a chart mark or **Inspect** in the table for full product details.
- Export the displayed rows as CSV, save the chart as SVG, or save the complete
  MCP transcript as JSON. Charts and summaries cover the returned preview only.
- Use **View query & chart** on an earlier answer to inspect that turn's evidence.

**Check Cloud connections** independently tests BigQuery and Vertex using ADC.
It makes a BigQuery dry run and a small Vertex text request. It names
`phase-3 / 6d00842` as the connection-code baseline and shows actionable errors.
See [the connection reference and fixes](docs/CLOUD_CONNECTIONS.md).
Read [the chat verification record](docs/AGENT_WEBAPP_TEST_REPORT.md) for the live
job IDs, timings, browser checks and current limitations.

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

In **Explore workload**, select Q03 or Q05 and choose **Before**. Click
**Estimate scan**, read the estimate on screen, then click **Run workload query**.
Run remains disabled until the matching estimate is visible; changing any input
requires another estimate. Repeat with **After** using the same inputs. Q01 is a
useful additional query. The estimate stays on screen with measured results.
The UI previews up to 1,000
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
and, originally, line-total `SUM(price)` revenue. On December 8 the team confirmed
that `order_items.price` is a **unit price**, so current Q08/Q09A/Q09B use
`SUM(quantity * price)`. New measurements are kept in
`evidence/phase3-retrospective/revenue/`, separate from the original benchmark.
Q09A is category; Q09B is product. The exact
historical measured job SQL was not supplied. Rerun these new statements: old
byte counts cannot be presented as their measured results. Report generators for
the historical Phase 2 results compare the manifest SQL with an independent
`phase-2-redo` SQL archive, rather than assigning those results to changed statements.

## Make a change

In **Manage data**, load a product, edit its price/name/description and save.
The app compares all three previously loaded values inside a transaction. A
stale edit or concurrent transaction surfaces an error; reload and review it.
The app does not blindly retry or overwrite a stale edit. This is a local demo
tool using your Cloud identity, not a public multi-user login system.

For the required before/after demonstration, run Q02 for Toys with a $50 budget,
then click **Keep as before-change result**. Choose a product ID actually shown
in those rows. In **Manage data**, load that product and append ` [demo]` to its
name, leaving its price and other values unchanged. Save, return to the same
Q02 inputs/design, estimate again and rerun. **Before and after** shows the saved
name and the newly queried name. Both rows have the same product ID; this proves
the application change through a query. Restore the original name afterward.
Saved comparison rows stay only in this browser tab's memory and disappear on
reload. Comparisons show at most the first 1,000 rows of each query.

Order removal deletes its items and parent in one transaction. Removing a product
referenced by items would break the logical relationship, so Q10C benchmarks
use an unreferenced synthetic fixture. There is no production insert form:
BigQuery does not enforce unique keys and naive check-then-insert can race.

Summaries are manually refreshed snapshots, not automatically maintained views.
After changing order membership, refresh before using the tuned recommendations.
Product display attributes remain live through the products join. Once-daily
refresh is a pricing assumption; no Cloud refresh schedule is installed.

## Reproduce the saved measurements

The completed November 25 benchmark is preserved in
[`evidence/live-benchmark/`](evidence/live-benchmark/). Rerunning the command below
is optional for reproducing or updating it and submits billable Cloud jobs.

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
The [feature-to-SQL map](docs/FEATURE_QUERY_MAP.md) lists every feature, input,
output and implementation file, including benchmark-only writes.

## Phase 3 requirements review

The [requirements audit](docs/PHASE3_REQUIREMENTS_AUDIT.md) maps the supplied
technical-report rubric to the revised artifacts. The new
[technical report draft](output/pdf/CMPE138-Phase3-Technical-Report.pdf) adds the
introduction, cited related work, methods, estimated I/O, measured results and
conclusions. Its [editable content](docs/PHASE3_TECHNICAL_REPORT.md) is generated
from `reports/phase3_report.py`. The revised Phase 2 A-E report remains separate.

Use the [work split and open issues](docs/PHASE3_WORK_SPLIT.md) for team review
and the [two-slide outline and eight-minute script](docs/PHASE3_PRESENTATION.md)
for presentation preparation. The actual slide file, timed laptop rehearsal,
individual team surveys and final release revision remain team tasks. The full
current Phase 3 A-F/optional G rubric was not supplied; this review does not
claim to verify those unseen criteria.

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
on November 25. The latest announcement moves the demo from December 3 to
**Tuesday, December 1, 2026, from 9:00 AM, ENG 337**. The application and
`phase-3` commit must exist before 9:00 AM that day. The report follows in finals
week; there is nothing to upload for the demo. Never backdate a commit.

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

**Release issue:** the pushed branch `codex/phase3-requirements` contains the
new estimate-first UI and comparison flow, but the required `phase-3` tag still
points to `99d9c54`. Running that tag will not show the new controls. Updating
the shared tag needs an explicit release decision; preserve the old baseline
commit and its evidence references when preparing that release.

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

For isolated browser testing without Cloud jobs, run
`python3 -m tests.webapp_fixture` and open `http://127.0.0.1:8002`.
It uses fake data and must not be presented as live BigQuery evidence. The
[test report](docs/WEBAPP_TEST_REPORT.md) separates fixture checks from live reads
and the earlier committed-write verification.

On macOS, some python.org installations have no trusted certificate bundle.
The app uses Python's verified TLS defaults and, only when there are no CA roots
or explicit `SSL_CERT_FILE`/`SSL_CERT_DIR` settings, loads `/etc/ssl/cert.pem`.
Hostname and certificate verification remain enabled. If your installation uses
a custom trust store, configure that store or run its bundled
`Install Certificates.command`; do not disable TLS verification. After signing
in or changing Python, retry **Estimate scan** before the demo.
