# December 1 presentation rehearsal pack

Prepared December 1, 2026 for the eight-minute demo in ENG 337, followed by two
minutes of individual questions. Use this before the presentation. Each member
must answer the actual defense alone, without AI or teammate help.

## Current release and preflight

- `phase-3` points to `6d0084278186e31fa1fe2d67d4e2280b8a871a4a`.
  The commit is dated November 30, 2026, 8:41:30 PM Pacific.
- `archive/phase-3-2026-11-25` preserves the original annotated tag and commit
  `99d9c544fc706bbbfe74b2da0f30b08aebf44214`. Both remote tags were checked today.
- Some README/audit text inside the tagged commit predates the tag update and
  says the tag still points to the old commit. The values above are current.
- Python, gcloud and bq are installed on this laptop. Today's dry runs reached
  BigQuery: Q05 after 1,026,472 bytes; Q02 before 75,421; Q03 after 25,402,504.
  This confirms usable sign-in and read-query access, without executing the queries.
- Port 8000 was occupied by this project's Python app at preparation time. Stop
  the existing instance with Ctrl+C in its terminal before the timed launch, or
  use the documented port-8001 alternative below.
- No reset, edit, deletion or new full benchmark was performed for this pack.
  The latency and daily-model numbers below remain the November 25 measurements.

## 1. Speaker notes and handoffs

The two slides support the live application. Keep slide remarks short. The clock
includes query/reset waits. The proposed speaking totals are Leo 2:50, Timothy
1:40, Jonathan 2:10 and Yashas 1:20, totaling eight minutes.

### Leo Nguyen, 0:00-0:20: launch

Action: show the one-command launch in a clean terminal, then open the local app.

> This is our local Python application connected to our BigQuery dataset. We
> will answer a recommendation question, then correct product information and
> show the correction through a query.

Handoff: "Timothy will introduce the data and reset it."

### Timothy Fan, 0:20-1:00: slide 1

> We copied 6,354,404 rows into six base tables. Customers place orders, and
> order_items stores individual order lines. Each base table has the key shown
> on the slide. BigQuery does not enforce those keys, so our seed checks row
> counts and uniqueness. We also store two derived summaries: directed product
> pairs and customer purchasing profiles.

If asked, images and manuals use URI keys. Summary keys are logical keys, not
declared constraints. Do not claim every copied field is scalar 1NF.

### Timothy Fan, 1:00-2:00: live reset

Action: **Schema & reset**, expand **Seed / reset copied data**, enter
`RESET elated-lotus-508716-v7`, then **Reset and check dataset**.
Wait for completion and leave its row-count check on screen.

> The reset restores our copied source data and rebuilds both summaries. These
> checks compare source and copied row counts and verify unique keys.

| Table | Saved expected rows |
|---|---:|
| customers | 92,000 |
| orders | 1,945,000 |
| order_items | 4,316,985 |
| products | 205 |
| product_images | 205 |
| product_manuals | 9 |

Read the actual displayed checks. `counts_match` should be `OK` and `key_check`
should be `unique`. The saved source has 25,535 items referring to absent product
122. We preserve those rows and omit that invalid product FK. The two declared
customer/order and order/item FKs should have no orphans.

Handoff: "Jonathan will show what our recommendation query reads."

The app currently performs a full-copy reset, not a fast snapshot restore. Time
it on the laptop. If it takes longer than the allocated minute, shorten slide
remarks and transitions. A saved check does not replace the required live reset.

### Jonathan Ogunfunmi, 2:00-3:10: Q05

Show slide 2 briefly, then the application.

> Phase 2 moves repeated history calculations into stored summaries. Q05 asks
> which products customers most frequently buy with a selected product. The
> original query reads about 69.08 MB. The tuned version reads about 1.03 MB.

Action: **Explore workload**, Q05, **After**, product `102`.
Click **Estimate scan**, point to the estimate and read its value. Only then
click **Run workload query**. The current verified estimate is 1,026,472 bytes.
Show the returned candidates, actual processing/time and cache false.

> The base query joins order_items to itself and counts distinct shared orders.
> The tuned query looks up precomputed product pairs and joins current catalog
> details. We pay the historical computation during refresh instead.

### Jonathan Ogunfunmi, 3:10-4:10: Q02 before the change

Action: Q02, **Before**, category `Toys`, budget `50`. Estimate, read, then run.

> Which in-stock Toys products fit a $50 budget? This query filters the catalog
> and orders products by rating, price and ID. Phase 2 did not change Q02.

The saved estimate is 75,421 bytes. Read the current on-screen value. Click
**Keep as before-change result**. Choose an actual product ID in those returned
rows; do not assume product 102 appears in Q02.

Handoff: "Leo will correct this product, then run the same question again."

### Leo Nguyen, 4:10-5:40: one change through the app

Action: **Manage data**, enter the selected product ID and **Load current product**.
Record its original name. Append ` [demo]` to the name. Leave price and description
unchanged. Click **Save product changes**.

> I loaded the current product before editing it. The transaction compares its
> price, name and description with those loaded values. A stale edit fails
> rather than silently overwriting someone else's change.

The other distinct supported change is atomic removal of an incorrect order and
its items. Rehearse it separately; only this product edit is scheduled in the
eight minutes. Q10A and Q10B together form one user change, not two.

### Leo Nguyen, 5:40-6:40: prove the change by query

Action: return to Q02 with the same **Before**, `Toys`, `50` settings. Estimate
again, point to the estimate, then run. In **Before and after**, show the same
product ID with the original name and with the new ` [demo]` name.

> The same query now returns the corrected name for the same product ID. This
> confirms that our interface changed the data used by the query.

Changing only the name preserves the product's filter eligibility and ordering.
The name comes from the live products table, so this edit needs no summary
refresh. Restore the original name through the app after the timed presentation.

Handoff: "Yashas will explain the measured result and its limitations."

### Yashas Satheesh, 6:40-8:00: slide 2 and conclusion

> Q05's median falls from 332 to 175 milliseconds. Q03 reads fewer bytes, but
> its median rises from 213 to 342 milliseconds. Lower processing does not
> guarantee lower latency. With our assumed daily frequencies and one refresh
> of each summary per day, processing falls from 171.856 to 69.094 decimal
> gigabytes, a 59.80 percent reduction. The initial build is separate. These
> are processed bytes, not dollar spending. Historical changes need explicit
> summary refresh. For concurrent edits, optimistic checks reject stale values
> and conflicting transactions can abort. We reload and review rather than
> blindly retry. Our order-removal flow commits the parent and line deletions
> atomically.

Stop by eight minutes. During the two-minute defense, each of the four members
answers alone. The instructor repeats one question about a different table or
query. Every member should prepare all three categories.

## 2. Part C knowledge points

### Proposal Part C: which questions the demo answers

| Proposal question | App behavior |
|---|---|
| 5: frequently purchased together | Q05, directed product-pair counts |
| 2: recommendations within a budget | Q02, category/budget/in-stock catalog search |
| 11: correct product information | Guarded product edit through Manage data |
| 10: remove incorrect orders | One transaction removes lines and parent order |

Q02 and Q06 have no separate animal-type filter. Q12 insertion and Q10C duplicate
removal remain benchmark-only. The demo uses the implemented budget/recommendation
questions and the supported product correction/order-removal flows.

### Phase 2 Part C: the numbers and their explanation

| Query and input | Before bytes | After bytes | Before / after median ms |
|---|---:|---:|---|
| Q05, product 102 | 69,084,712 | 1,026,472 | 332 / 175, three samples per design |
| Q03, customer 29858 | 95,138,341 | 25,402,504 | 213 / 342, three samples per design |
| Q02, Toys, budget 50 | 75,421 | 75,421 | 187 / 211, one observation per design |

1. **What the estimate means:** dry-run bytes BigQuery expects to process. Actual
   processed bytes, billed bytes and elapsed time are separate measurements.
   Read the live estimate before each run; do not recite a saved number if it differs.
2. **Why so much data for a small result:** BigQuery reads the referenced columns
   and performs the necessary joins/aggregations. A customer/product filter and
   a small output do not imply a small unpartitioned historical scan. Q02's
   `LIMIT 20` limits output, not necessarily input processing.
3. **Why Q05 improves:** the base self-join/count happens during pair refresh.
   `pc_product_pairs` stores one directed pair per row, keyed logically by both
   product IDs. The request filters the selected product and joins catalog data.
   It reads 98.51% fewer bytes for the tested input.
4. **Why Q03 improves processing:** one customer profile stores distinct purchased
   product/category arrays. The request uses those arrays instead of reconstructing
   history. It excludes already purchased products and reads about 73.30% fewer
   bytes for the tested customer. Its median got slower; do not claim Q03 speedup.
5. **Q02 is unchanged:** its plan still reads the required products columns for
   category, budget, inventory and rating ordering. The two Phase 2 summaries do
   not optimize it. A product-name edit remains visible through its live query.
6. **What was checked:** 42 uncached benchmark records. Q03/Q05 had three samples
   per design. Their outputs matched as multisets for customer 29858/product 102
   on the benchmark snapshot. This is evidence for those inputs, not every input.
7. **How daily cost is modeled:** sum `bytes_per_call * calls_per_day`, then add
   refresh processing. Frequencies model 500 daily customers plus manager work;
   they are assumptions. Q05 contributes 40.20% and Q03 27.68% before tuning.
8. **The recurring result:** before 171,855,578,573 bytes/day; after calls
   68,929,420,073; daily pair/profile refresh 164,140,176; after total
   69,093,560,249. Savings: 102,762,018,324 bytes/day, or 59.80%.
9. **Maintenance matters:** the initial build also processes 164,140,176 bytes,
   measured separately and counted once. The summaries are ordinary stored
   tables with manual full refresh. No automatic refresh schedule is installed.
   Refresh after changes to historical order membership or profile categories.
10. **What the execution graph shows:** Q05 has one fused stage before and after.
    JOIN steps fall from two to one; AGGREGATE steps from four to zero; records
    read from 8,634,175 to 42,435; slot-ms from 2,892 to 15. Both write 204 rows
    and report zero shuffle output. Do not claim fewer stages or reduced shuffle.
11. **What it does not prove:** lower dollar spending, universal speedup, better
    recommendation relevance or an isolated clustering benefit. Q06 becomes the
    largest after-model contributor, at 46.90%. Prioritize future measurement there.

Q02's saved 75,421 processed bytes billed 10,485,760 bytes. Use binary MiB
(1,048,576 bytes) and decimal MB (1,000,000 bytes) correctly. The slide uses MB/GB.
The displayed project Billing total was $0.00 on November 25, with reporting
delay caveats; it is not a freshly checked spending value or final invoice.

The canonical workload's DML child timings exclude fixture setup and COMMIT.
The protected application scripts perform extra guard/verification reads.
Their modeled adjustment is 31,810,710 bytes/day in either design, yielding
171,887,389,283 before and 69,125,370,959 after. Keep this separate from the
canonical totals on the slide rather than mixing the two models.

### Leo's short concurrency explanation for rehearsal

> Two editors can load the same old product and overwrite each other's work,
> which is a lost update. We use optimistic concurrency control: a transaction
> updates only when the originally loaded price, name and description still
> match, and asserts one affected row. A stale save or conflicting transaction
> fails. The user reloads and reviews instead of automatically retrying old values.

Also be able to identify one products row and its `product_id` key, explain
duplicate-key ambiguity, and explain atomic order deletion. Use
[the all-table practice guide](DEFENSE_PREP.md) for the remaining schema questions.

## 3. Leo's terminal actions

### Before the slot, outside the eight-minute timer

Open Terminal and run:

```bash
cd /Users/leo/Documents/CMPE138/CMPE138G1
git status --short
git show -s --format='%h %cI %s' 'phase-3^{commit}'
git rev-parse HEAD 'phase-3^{commit}'
command -v python3 gcloud bq
gcloud auth login
```

Expected release: `6d00842`, dated `2026-11-30T20:41:30-08:00`. HEAD and the tag
should identify the same application revision on this laptop. The new local
rehearsal pack may appear as an untracked file; it does not change application code.
Complete browser sign-in before the slot. Do not display access tokens or keys.
The explicit `--project` argument supplies the project ID without changing a
global Cloud CLI project setting.

Confirm access using a dry run:

```bash
python3 -m app workload --project elated-lotus-508716-v7 --id Q05 --design after --product-id 102 --estimate
```

Expected saved/current verified estimate: 1,026,472 bytes. This submits a dry run,
not a real query execution or a data change. Keep the presentation slides and
app browser tab ready. Use the exported PowerPoint for offline slide viewing;
BigQuery itself still needs internet. Bring the adapter, power supply and hotspot.

### At 0:00, one documented launch command

From the repository root in a clean terminal:

```bash
python3 -m app --project elated-lotus-508716-v7
```

Open [the application](http://127.0.0.1:8000/). Leave the terminal running.
Show the command and project, then move to the application. The live reset,
queries and product edit happen through the application interface.

If port 8000 is occupied, first stop the old instance with Ctrl+C in its terminal.
To identify the listener without stopping unrelated programs:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

The documented alternative is also one launch command:

```bash
python3 -m app --project elated-lotus-508716-v7 --port 8001
```

Then open [port 8001](http://127.0.0.1:8001/), and keep all demo actions in that tab.
Use the actual listening address printed by the app. Avoid restarting mid-reset
or mid-change. On an uncertain response, inspect Jobs history before repeating
a write. After the presentation, Ctrl+C stops the local server.

### Backup checks, outside the timed sequence

```bash
python3 -m app workload --project elated-lotus-508716-v7 --id Q02 --design before --category Toys --budget 50 --estimate
python3 -m app workload --project elated-lotus-508716-v7 --id Q03 --design after --customer-id 29858 --estimate
```

`python3 -m app check --project elated-lotus-508716-v7` is a read-only CLI
integrity check, but it is not a substitute for the live reset and visible
row-count check required during the demo. Do not run the full benchmark during
the timed presentation.

## Sources

- The two-slide deck's saved speaker notes and the full course announcement.
- [Presentation outline](PHASE3_PRESENTATION.md), [demo readiness](DEMO_READINESS.md),
  [all-table defense practice](DEFENSE_PREP.md), [schema](SCHEMA.md).
- [Corrected Part C](PART_C_CORRECTED.md),
  [saved measurement summary](../evidence/live-benchmark/summary.md),
  [exact measurement manifest](../evidence/live-benchmark/verification-manifest.json).
- [Live verification](LIVE_VERIFICATION.md), including prior committed changes
  and restoration. Today's preflight was read-only and did not repeat those writes.
