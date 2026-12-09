# Superseded draft

The current retrospective and executed extra-credit results are in
[PHASE3_REPORT.md](PHASE3_REPORT.md) and
[phase3-report.pdf](../output/pdf/phase3-report.pdf). The text below is the
earlier generic technical draft, retained as historical context only.

# Cymbal Pets Workload Studio

## Phase 3 technical report | November 30, 2026 review draft

Timothy Fan
Leo Nguyen
Jonathan Ogunfunmi
Yashas Satheesh

Repository: [https://github.com/cmd-teemo/CMPE138G1](https://github.com/cmd-teemo/CMPE138G1)
Project: elated-lotus-508716-v7 | Dataset: cmpe138_project | Location: US

**Evidence baseline:** phase-3, commit 99d9c544fc706bbbfe74b2da0f30b08aebf44214. The published tag identifies the November 25 application and SQL measurements. This separate report and November 30 application fixes are local review-branch work and are not yet included in that tag. The revised Phase 2 A-E report is preserved separately at phase-2-redo.

## 1. Introduction, motivation and problem definition

The dataset is bigquery-public-data.cymbal_pets, copied into six owned BigQuery tables. The base snapshot contains 6,354,404 rows, including 1,945,000 orders and 4,316,985 order lines. Its catalog has 205 products plus image/manual object metadata. Staff can inspect purchase histories, search the catalog, compare brands, examine sales and recommendation candidates, and correct catalog or order data through a local application.

The problem is to support repeatable interactive queries while understanding how much historical data each request reads. A small result can require a large scan: customer filters and a 205-product catalog do not eliminate the cost of joining millions of lines. The workload is interesting because two useful recommendation views repeatedly derive the same historical relationships, while data integrity and concurrent edits still matter.

We choose category-history recommendations (Q03) and distinct co-purchase counts (Q05). These transparent SQL algorithms require no model training and permit exact before/after result comparisons. We materialize customer profiles and directed product pairs to move repeated historical work into explicit refresh jobs. This is a processing-cost experiment; we do not claim measured recommendation accuracy or business revenue improvement.

Figure 1. The browser and CLI share the same service/REST client. BigQuery holds all data; internet access and the signed-in Cloud identity are required.

## 2. Related work and design alternatives

**Offline item-to-item computation [R1].** Smith and Linden describe Amazon's use of precomputed related-item information to support efficient online recommendations. This separates expensive relationship computation from serving requests, but requires refresh and a useful similarity/ranking definition. Our Q05 follows that broad pattern using a directed pair table. Its score is only the number of distinct shared orders, without normalized similarity, personalization or evaluated relevance. Q03 uses category membership and excludes already purchased products. We improve measured scan cost relative to our own baseline, not Amazon's algorithm or recommendation quality.

**BigQuery materialized views [R2].** Google's managed materialized views reuse precomputed results and provide managed maintenance within supported query restrictions. Their convenience is balanced by SQL eligibility, refresh and storage costs. Our ordinary summary tables allow explicit SQL and reproducible full-build measurements, but refresh is manual and the snapshots can become stale. They are not automatically maintained materialized views. A managed-view design is future work only if its query forms and maintenance behavior satisfy these workload semantics.

**Clustered tables [R3].** BigQuery organizes clustered storage into blocks and may prune blocks using filters on clustering columns. Google's guidance says tables above 64 MB are more likely to benefit; small tables may see negligible gains. Our pair table is about 1.01 MB and profile table about 25.33 MB. Both are clustered by lookup ID, but the experiment does not isolate clustering from precomputation. Replacing large joins with stored relationships explains the design change; no specific measured fraction of the gain is attributed to block pruning or to an added B-tree index.

| Approach | Useful property | Tradeoff / our choice |
| --- | --- | --- |
| Historical joins per request | Always reflects current base rows | Large repeated scans; retained as baseline |
| Stored summaries | Smaller repeated reads; exact SQL semantics | Storage and full refresh; chosen for Q03/Q05 |
| Managed materialized view | Managed result reuse/maintenance | Eligibility and maintenance constraints; not implemented |
| Clustering alone | Potential filter-driven block pruning | Benefits depend on storage size/layout; not isolated here |

The workload frequencies model 500 daily customers plus manager activity; they are assumptions rather than observed production traffic. An algorithm that saves scans in this model can still have poor relevance, higher latency, or an uneconomic refresh frequency under a different workload.

[R1] B. Smith and G. Linden. Two Decades of Recommender Systems at Amazon.com. IEEE Internet Computing, 2017. [Primary source](https://cdn.amazon.science/76/9e/7eac89c14a838746e91dde0a5e9f/two-decades-of-recommender-systems-at-amazon.pdf).

[R2] Google Cloud. Introduction to materialized views. Accessed November 30, 2026. [Primary source](https://docs.cloud.google.com/bigquery/docs/materialized-views-intro).

[R3] Google Cloud. Introduction to clustered tables. Accessed November 30, 2026. [Primary source](https://docs.cloud.google.com/bigquery/docs/clustered-tables).

## 3. Methods: data model and integrity

Figure 2. Solid lines are the two declared NOT ENFORCED foreign keys (1:N). Dotted lines are logical or derived relationships. Image/manual tables have URI keys and no invented product-ID relationship. Summary keys are logical, not declared constraints.

| Table | One row | Key |
| --- | --- | --- |
| customers | One customer | customer_id |
| orders | One order | order_id |
| order_items | One order line | order_item_id |
| products | One catalog product | product_id |
| product_images | One image object metadata record | uri |
| product_manuals | One manual object metadata record | uri |
| pc_product_pairs | One directed product pair | product_id + related_product_id (logical) |
| pc_customer_profiles | One purchasing customer's profile | customer_id (logical) |

The six base keys are declared NOT ENFORCED, so duplicate/NULL checks remain required. Duplicate customers or orders multiply joined histories; duplicate product keys make catalog updates ambiguous and inflate joins. The source includes 25,535 order items referencing missing product 122. We preserve the source and omit that invalid product FK. The customer/order and order/item relationships have zero orphans in the saved seed check. Incorrect declared keys can mislead query optimization.

The base logical entities separate customers, orders, lines and products, but a primary key alone does not prove 3NF. The copied products also retain repeated/nested fields. Profiles deliberately store arrays, departing from classical scalar 1NF to reduce repeated work. Six base tables occupy 265,033,663 logical bytes (252.76 MiB); with both summaries the total is 291,375,906 bytes (277.88 MiB), as measured November 25.

## 3.1 Application features and implementation

Python's standard library serves a local browser interface and CLI. All user values are named SQL parameters. The browser shows Estimate scan before enabling Run; changed inputs require a new estimate. Runs show actual processed/billed bytes, uncached elapsed time, result count and a job link. The preview limit of 1,000 rows does not reduce the underlying query scan.

| Feature | SQL ID and file | Inputs | Output or effect | Available through |
| --- | --- | --- | --- | --- |
| Customer purchase history | Q01, sql/workload.sql | customer_id | Ordered purchase lines and catalog names | Explore workload |
| Category and budget catalog | Q02, sql/workload.sql | category, budget | Up to 20 in-stock products ranked by rating/price | Explore workload |
| Purchase-history recommendations | Q03, both workload files | customer_id | Products in purchased categories, excluding prior product IDs | Explore workload, before/after |
| Brand comparison | Q04, sql/workload.sql | category | Average rating per brand | Explore workload |
| Co-purchase candidates | Q05, both workload files | product_id | Other products and distinct shared-order counts | Explore workload, before/after |
| Category-cohort popularity | Q06, sql/workload.sql | category | Distinct customers and purchased units per product | Explore workload |
| Overall popularity | Q07, sql/workload.sql | None | Distinct order count per product | Explore workload |
| Category sales | Q08, sql/workload.sql | None | SUM(item.price) by category under the line-total assumption | Explore workload |
| Category sales by day | Q09A, sql/workload.sql | category | Date, units, line-total sales | Explore workload |
| Product sales by day | Q09B, sql/workload.sql | product_id | Date, units, line-total sales | Explore workload |
| Remove order lines | Q10A; sql/delete-order.sql in the app | order_id, exact confirmation | Deletes dependent order items | Manage data, combined with Q10B |
| Remove the order | Q10B; sql/delete-order.sql in the app | Same order/confirmation | Deletes parent in the same transaction | Manage data, combined with Q10A |
| Remove an unreferenced duplicate | Q10C, sql/workload.sql | new_product_id | Conditional product DELETE | Controlled rollback benchmark; no production UI |
| Correct catalog data | Q11; sql/update-product.sql in the app | Product ID, new values, previously loaded values | Optimistic guarded UPDATE | Manage data |
| Add a catalog product | Q12, sql/workload.sql | New ID, name, category, price, description | INSERT VALUES | Controlled rollback benchmark; no production UI |
| Rebuild pair/profile snapshots | sql/tuning.sql | Current base snapshot | Two CREATE OR REPLACE summaries | Schema & reset / CLI refresh |
| Restore and check data | sql/seed.sql, check-seed.sql, check-orphans.sql | Exact RESET project confirmation | Six copied tables, two summaries and checks | Schema & reset |

Product edits compare the three originally loaded values inside a transaction. A stale edit or conflicting transaction fails; the user reloads and reviews instead of blindly retrying. Order removal deletes items and parent atomically. BigQuery does not enforce unique keys, so no production insert form is exposed without an ID-allocation strategy. Q10C and Q12 remain measured rollback-only benchmark statements. The browser can save a before-change result and compare a fresh run with identical query inputs; both previews remain in tab memory only.

SQL source: [immutable phase-3 SQL directory](https://github.com/cmd-teemo/CMPE138G1/tree/99d9c544fc706bbbfe74b2da0f30b08aebf44214/sql). Guarded writes use update-product.sql and delete-order.sql; the complete feature map is docs/FEATURE_QUERY_MAP.md.

## 3.2 Exact Q03 workload SQL

The dataset prefix is resolved by the application to the selected project. These are the same executable workload statements checked against the benchmark manifest.

## Q03 before | sql/workload.sql

```sql
SELECT p.product_id, p.product_name, p.brand, p.category,
       p.price, p.average_rating, p.description
FROM cmpe138_project.products AS p
WHERE p.category IN (
  SELECT DISTINCT p2.category
  FROM cmpe138_project.orders AS o
  JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
  JOIN cmpe138_project.products AS p2 ON p2.product_id = i.product_id
  WHERE o.customer_id = @customer_id
)
AND NOT EXISTS (
  SELECT 1 FROM cmpe138_project.orders AS o
  JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
  WHERE o.customer_id = @customer_id AND i.product_id = p.product_id
)
ORDER BY p.average_rating DESC, p.price, p.product_id;
```

## Q03 after | sql/workload-after.sql

```sql
SELECT p.product_id, p.product_name, p.brand, p.category,
       p.price, p.average_rating, p.description
FROM cmpe138_project.pc_customer_profiles AS cp
CROSS JOIN cmpe138_project.products AS p
WHERE cp.customer_id = @customer_id
  AND p.category IN UNNEST(cp.purchased_categories)
  AND NOT EXISTS (
    SELECT 1 FROM UNNEST(cp.purchased_product_ids) AS prior_id
    WHERE prior_id = p.product_id
  )
ORDER BY p.average_rating DESC, p.price, p.product_id;
```

Input: customer_id = 29858. Output: catalog products in previously purchased categories, excluding purchased product IDs; 138 rows in the equivalence check. The tuned form reads stored product/category arrays instead of repeatedly joining customers, orders and order items.

## 3.2 Exact Q05 workload SQL

The dataset prefix is resolved by the application to the selected project. These are the same executable workload statements checked against the benchmark manifest.

## Q05 before | sql/workload.sql

```sql
SELECT p.product_id, p.product_name, p.brand, p.category,
       COUNT(DISTINCT i2.order_id) AS orders_purchased_together
FROM cmpe138_project.order_items AS i1
JOIN cmpe138_project.order_items AS i2
  ON i2.order_id = i1.order_id AND i2.product_id <> i1.product_id
JOIN cmpe138_project.products AS p ON p.product_id = i2.product_id
WHERE i1.product_id = @product_id
GROUP BY p.product_id, p.product_name, p.brand, p.category
ORDER BY orders_purchased_together DESC, p.product_id;
```

## Q05 after | sql/workload-after.sql

```sql
SELECT p.product_id, p.product_name, p.brand, p.category, pp.orders_purchased_together
FROM cmpe138_project.pc_product_pairs AS pp
JOIN cmpe138_project.products AS p ON p.product_id = pp.related_product_id
WHERE pp.product_id = @product_id
ORDER BY pp.orders_purchased_together DESC, p.product_id;
```

Input: product_id = 102. Output: other products with distinct shared-order counts, ranked by count; 204 rows. The pair build joins order_items to itself by order, excludes identical products and groups directed pairs. The tuned request filters the stored pair table and joins current product details.

Both summaries are rebuilt with CREATE OR REPLACE TABLE from tuning.sql. Refresh after order-membership changes and changes affecting category profiles. Name/price/description display values remain live through the products join. A once-daily refresh is a costing assumption; no Cloud schedule is installed.

## 4. Query analysis and estimated I/O

Q05 contributes 40.20% and Q03 27.68% of measured baseline daily processing. They are the optimization targets because their historical joins recur frequently. An equality filter on an unpartitioned base table can still scan referenced columns across many rows. Conventional B-tree indexes were not added. The change is precomputation plus clustering, with the separate effects not experimentally isolated.

| SQL ID | Calls/day | Before estimate, bytes/call | After estimate, bytes/call |
| --- | --- | --- | --- |
| Q01 | 100 | 186,507,434 | 186,507,434 |
| Q02 | 1500 | 75,421 | 75,421 |
| Q03 | 500 | 95,138,341 | 25,402,504 |
| Q04 | 100 | 6,350 | 6,350 |
| Q05 | 1000 | 69,084,712 | 1,026,472 |
| Q06 | 250 | 129,615,032 | 129,615,032 |
| Q07 | 12 | 69,084,712 | 69,084,712 |
| Q08 | 4 | 69,075,616 | 69,075,616 |
| Q09A | 4 | 169,267,376 | 169,267,376 |
| Q09B | 10 | 169,265,160 | 169,265,160 |
| Q10A | 2 | 172,679,400 | 172,679,400 |
| Q10B | 2 | 84,174,995 | 84,174,995 |
| Q10C | 0.2 | 38,239,270 | 38,239,270 |
| Q11 | 10 | 3,703,390 | 3,703,390 |
| Q12 | 1 | 0 | 0 |

Frequency model: 500 customers/day, three searches and two product pages each; manager dashboard activity and occasional changes supply the other calls. These frequencies were not measured. A fractional 0.2 Q10C call/day means one every five days.

**Dry-run query totals:** before = 171,855,581,056.0 bytes/day; after query calls = 68,929,422,556.0. Adding the separately **measured** refresh allowance of 164,140,176 gives 69,093,562,732.0 bytes/day. This last value is a forecast combining query estimates and a measured refresh allowance: no refresh dry-run observation was saved. Processed bytes are not billed bytes or dollar spending.

Estimates and actual totals differ by 2,483 bytes/day because Q10C's estimate is 38,239,270 bytes while actual processing is 38,226,855, multiplied by 0.2 calls/day. The remaining recorded per-call estimates match actual processing in this snapshot.

## 5. Results and findings

The November 25 benchmark has 42 complete uncached records. Q03/Q05 ran three times per design with identical inputs; other statements ran once. The manifest stores exact SQL, parameters, dry-run estimates, job IDs and equivalence outcomes. Both optimized outputs matched the baseline as multisets for the tested inputs. DML timings are child jobs inside controlled rollback fixtures and exclude setup and COMMIT overhead.

| Query / design | Processed bytes | Raw elapsed ms | Median ms |
| --- | --- | --- | --- |
| Q03 before | 95,138,341 | 213, 214, 202 | 213 |
| Q03 after | 25,402,504 | 591, 342, 303 | 342 |
| Q05 before | 69,084,712 | 271, 557, 332 | 332 |
| Q05 after | 1,026,472 | 600, 175, 164 | 175 |

Figure 3. Per-request processed bytes in decimal MB; shorter bars mean less processing. Q03 falls 73.30% and Q05 98.51%. This chart measures bytes, not latency or dollars.

Q05's median falls from 332 to 175 ms, a 47.29% reduction. Q03's median rises from 213 to 342 ms, a 60.56% increase, despite fewer bytes. Three samples do not establish statistical latency reliability; scheduling and execution overhead matter. Other unchanged queries also vary, so byte savings must not be described as universal speedup.

| Measured workload model | Bytes/day |
| --- | --- |
| Before calls | 171,855,578,573.0 |
| After calls | 68,929,420,073.0 |
| One pair + profile refresh/day | 164,140,176.0 |
| After recurring total | 69,093,560,249.0 |
| Savings (59.80%) | 102,762,018,324.0 |

Initial build separately processes 164,140,176 bytes. Pair/profile refresh jobs process 69,071,760 and 95,068,416 bytes and take 2,841 and 8,666 ms. Full guarded application writes add verification/guard reads beyond the canonical workload: the saved daily adjustment is 31,810,710 bytes in both designs. Including it yields 171,887,389,283 before and 69,125,370,959 after. No new dollar-cost claim is derived from these scans.

## 5.1 Actual execution-plan evidence

Figure 4. Actual Q05 before Execution graph, November 25 run 1. Captured graph times are single runs, not the medians above.

Figure 5. Actual Q05 after Execution graph, November 25 run 1. Captured graph times are single runs, not the medians above.

Both plans report one fused execution stage. Within it, JOIN steps fall from two to one and aggregate steps from four to zero. Records read fall from 8,634,175 to 42,435; both write 204 records. Slot time falls from 2,892 to 15 slot-ms; recorded shuffle output is zero in both. These observations support the removal of request-time historical aggregation, without inventing a missing multi-stage shuffle graph.

After tuning, Q06 becomes the largest modeled scan contributor (46.90%). Future work should evaluate a category-cohort summary with its own freshness, storage and refresh costs. Also test more customer/product inputs, collect larger randomized latency samples, evaluate recommendation relevance and verify item.price semantics before making revenue claims. Current SUM(price) assumes line totals.

## 6. Conclusions and lessons learned

Moving repeated historical computation into two summaries reduces modeled recurring processing by 59.80% including a daily refresh. The strongest lesson is that scan cost, elapsed time and recommendation quality are separate outcomes: Q03 reads less but has a slower measured median, and no quality metric was collected. The design trades freshness and maintenance effort for smaller repeated reads.

A reproducible experiment must retain the exact SQL, parameters, cache settings, raw samples and units. Dry-run estimates are forecasts, actual processing is observed work, and billing is a separate measurement. Keys declared NOT ENFORCED require real data checks. Transactions protect multi-statement changes, while optimistic comparisons make stale user intent visible. Neither mechanism automatically updates summary tables.

## 7. Reproduction, verification and release scope

## Laptop setup and launch

```sql
gcloud auth login
python3 -m app --project elated-lotus-508716-v7
```

Use README.md for installation, seed-twice commands and optional benchmark reproduction. For the timed demo, perform a live reset ending with row-count checks. Run Q05 after (product 102), then Q02 (Toys, budget 50) and keep its result. Edit the name of a product shown by Q02 through Manage data, then estimate and rerun the same Q02 to show both names for that product ID. Each run requires its estimate on screen first. Reset replaces the owned copied dataset; coordinate with the team. Each Cloud job has cache disabled and a 500,000,000-byte maximum billed setting. The app needs Python 3.10+ and gcloud/bq, with no third-party Python or JavaScript packages.

November 30 checks passed 25 automated tests, live browser reads for Q01/Q03/Q05 and eight-table inspection. Successful write and stale-tab browser flows used isolated fixtures; earlier November 25 evidence contains committed Cloud changes and reset. See WEBAPP_TEST_REPORT.md. A macOS Python trust-store issue was repaired while keeping certificate and hostname verification enabled.

**Before submission:** team review, actual slide file, timed eight-minute laptop rehearsal, individual Canvas survey, and the final reviewed release remain. The latest announcement requires the application/tag before December 1 at 9:00 AM. The old April/May dates in the supplied report handout are not used. The complete current A-F/optional G rubric was not supplied, so this report does not claim unseen extra credit.

## AI-use disclosure

Verified context for that paragraph: this session used OpenAI Codex for application/SQL repairs, measurement tooling and verification, and report drafting/assembly. Existing SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery lookup and tutorials.

## References and reproducibility artifacts

[R1] B. Smith and G. Linden. Two Decades of Recommender Systems at Amazon.com. IEEE Internet Computing, 2017. [Source link](https://cdn.amazon.science/76/9e/7eac89c14a838746e91dde0a5e9f/two-decades-of-recommender-systems-at-amazon.pdf).

[R2] Google Cloud. Introduction to materialized views. Accessed November 30, 2026. [Source link](https://docs.cloud.google.com/bigquery/docs/materialized-views-intro).

[R3] Google Cloud. Introduction to clustered tables. Accessed November 30, 2026. [Source link](https://docs.cloud.google.com/bigquery/docs/clustered-tables).

Repository evidence: evidence/live-benchmark/verification-manifest.json, measurements.csv, summary.md, q05-before-plan.json and q05-after-plan.json; evidence/release-seed-verification.json. Related review files: SCHEMA.md, FEATURE_QUERY_MAP.md, PHASE3_REQUIREMENTS_AUDIT.md and PHASE3_WORK_SPLIT.md under docs/.

Figures: see [schema](SCHEMA.md) and the generated PDF; graph PNGs are in `output/pdf/part-c-figures/`. Rebuild with `python3 -m reports.phase3_report`.
