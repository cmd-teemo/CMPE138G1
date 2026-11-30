# Cymbal Pets Workload Studio

## Phase 2 revised report | Parts A-E | Submission copy

Timothy Fan
Leo Nguyen
Jonathan Ogunfunmi
Yashas Satheesh

Repository: [https://github.com/cmd-teemo/CMPE138G1](https://github.com/cmd-teemo/CMPE138G1)

**Verified application, SQL and measurement tag: phase-3**
Commit: 99d9c544fc706bbbfe74b2da0f30b08aebf44214
Committed November 25, 2026, 8:25:16 PM Pacific.

Project: **elated-lotus-508716-v7** (cmpe138-fa25)
Dataset: **cmpe138_project** | Location: **US**

Report revised using the November 25 live verification. This PDF replaces the older A-E text and retains the corrected Part C measurements. Workload results and table sizes come from the same copied dataset, with the original source restored after application tests.

**Submission tag: phase-2-redo.** The AI-use paragraph is included in E3 and mirrored in SQL.

A. Build and data | B. Exact workload and frequencies | C. Measured analysis
D. What the numbers say | E. Team, spend and tools

## Part A. The build

## A1. Copied tables, rows, sizes and keys

Source: bigquery-public-data.cymbal_pets. Target: elated-lotus-508716-v7.cmpe138_project (US). The seed copies every source row, projecting six customer fields, six order fields and five order-item fields; products, product_images and product_manuals retain all source columns. The two summary tables are derived locally and are additional to the six copied base tables.

| Table | One row | Primary / logical key | Rows | Logical bytes | MiB |
| --- | --- | --- | --- | --- | --- |
| customers | One customer | customer_id | 92,000 | 4,398,001 | 4.1943 |
| orders | One order | order_id | 1,945,000 | 84,174,995 | 80.2755 |
| order_items | One order line | order_item_id | 4,316,985 | 172,679,400 | 164.6799 |
| products | One catalog product | product_id | 205 | 3,703,390 | 3.5318 |
| product_images | One image object metadata record | uri | 205 | 74,391 | 0.0709 |
| product_manuals | One manual object metadata record | uri | 9 | 3,486 | 0.0033 |
| pc_product_pairs | One directed product pair | product_id + related_product_id (logical) | 42,230 | 1,013,520 | 0.9666 |
| pc_customer_profiles | One purchasing customer's profile | customer_id (logical) | 92,000 | 25,328,723 | 24.1554 |

Six base tables: **6,354,404 rows**, **265,033,663 bytes = 252.7558 MiB**. Including summaries: **291,375,906 bytes = 277.8777 MiB**. These are logical data sizes, not processed-query bytes or dollar charges. One MiB = 1,048,576 bytes.

Size provenance: the November 25 live BigQuery table metadata (numBytes), the logical-size measure displayed in table Details, saved in evidence/release-seed-verification.json. The largest copied table has 4,316,985 rows. Summary keys arise from GROUP BY and are not declared constraints.

## A2. Relationships and normalization

Solid links are declared NOT ENFORCED foreign keys: customers to orders, and orders to order_items (one to many). Dashed links are logical/derived relationships: products to items, customers to profiles, and products to pair IDs. Profile arrays and pairs derive from the order history; those lineage paths are omitted for clarity. Image/manual metadata has only its own URI key; no product FK is invented.

| Logical relationship | Orphan rows | FK declared |
| --- | --- | --- |
| orders.customer_id -> customers.customer_id | 0 | Yes |
| order_items.order_id -> orders.order_id | 0 | Yes |
| order_items.product_id -> products.product_id | 25,535 | No; conditional |

All six copied primary keys were unique and non-null in the count checks. BigQuery does not enforce these declarations: duplicate customer/product keys make joins ambiguous; duplicate order keys multiply matching lines; duplicate line keys can double-count sales; duplicate URIs conflict for the same object. Duplicate logical summary keys produce competing profiles or recommendations.

The public source itself has 25,535 items referencing missing product 122. The seed preserves those rows and omits this invalid FK unless an orphan audit returns zero. The other two FKs have zero orphans. A NOT ENFORCED declaration must still be true because the optimizer may rely on it.

Normalization: the projected customer, order and line relations separate facts by their keys: customer_id determines the copied customer attributes; order_id determines its customer/date/store/type/payment; order_item_id determines order/product/quantity/price. No additional transitive dependency is asserted without a business rule. Product search_keywords and nested embedding arrays remain from the source, so the whole copied dataset is not claimed to satisfy classical scalar 1NF/3NF. Profile arrays deliberately depart from scalar 1NF; pair counts and profiles materialize derived facts for cheaper reads, with explicit refresh and staleness costs.

## A3. Reproducible seed and application

Install Python 3.10+ and the official Google Cloud CLI (gcloud and bq). The application uses only Python's standard library. BigQuery must be enabled, billing configured, and the signed-in account permitted to run jobs and create/update tables. Internet access is required.

```sql
git clone https://github.com/cmd-teemo/CMPE138G1.git
cd CMPE138G1
git checkout phase-2-redo
gcloud auth login
python3 -m app --project elated-lotus-508716-v7
```

Open http://127.0.0.1:8000. This is the one start command after installation/sign-in. System: local browser -> Python HTTP service -> BigQuery REST API -> six base tables + two summaries. The CLI shares the SQL and REST client. gcloud supplies identity; access tokens stay in memory.

## Repeat the seed-only check using the README procedure

```sql
bq --project_id=elated-lotus-508716-v7 --location=US query \
  --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql
# Run the identical seed command a second time. Then:
python3 -m app check --project elated-lotus-508716-v7
python3 -m app refresh --project elated-lotus-508716-v7
```

CREATE OR REPLACE removes old constraints. The rejected ALTER TABLE IF EXISTS ... DROP CONSTRAINT IF EXISTS lines are gone. The target dataset was absent at initial verification. After correcting the inherited-product FK handling, the exact committed seed ran successfully twice. Every run reported source rows = copied rows = distinct keys for all six tables.

| Successful run | Saved BigQuery seed job |
| --- | --- |
| 1 | cmpe138_1c6b8ea3c99c4093b462fb6da5f22571 |
| 2 | cmpe138_7933cc2d433946b29cd0185eded9cb48 |

Demo verification: the app ran Q01/Q03/Q05 with live estimates, committed a product-102 edit, rejected another tab's stale edit, and atomically removed order 722351 with its two items. The app reset restored the source product, order and items and rebuilt both summaries. Final integrity checks passed with the same documented source orphan count.

For the demo, use Schema & reset, run two or three workload queries with the estimate visible, then save a loaded product in Manage data. Simultaneous edits can lose updates unless guarded: the app compares the loaded values inside a transaction and requires a reload after conflict. Order and item deletion commit together. No automatic retry hides a stale edit.

## Part B. The workload

## B1. Exact baseline SQL

Twelve proposal questions expand into fifteen statements: ten reads and five writes (Q10A/B/C, Q11, Q12). The following executable bodies are read directly from sql/workload.sql and checked against every saved benchmark record. All unqualified project references resolve to **elated-lotus-508716-v7.cmpe138_project**; the workload does not target the public dataset. Only the seed and source checks read the public source.

Named values used for the measurements (types follow the application's parameter schema):

**@customer_id** = 29858

**@product_id** = 102

**@order_id** = 722351

**@category** = Toys

**@budget** = 50

**@new_product_id** = 123450001

**@new_price** = 29.99

**@new_name** = Demo Dog Bowl

**@new_description** = Phase 3 demonstration product

The Q10C/Q12 fixture ID is unused before setup. Benchmark writes run in transactions ending in ROLLBACK; setup is excluded. Production product edits and order removal use the application's guarded scripts, whose added processing is priced separately in C5. Q12 now names inventory_level and has eight columns with eight values.

Revenue in Q08/Q09 follows the team's line-total interpretation, SUM(i.price), used in the measured baseline. A claim about real revenue still requires confirming that source business meaning. Both designs use the same interpretation.

## B1. Statements (1 of 4)

## Q01 - Customer purchase history

```sql
SELECT c.customer_id, o.order_id, o.order_date, o.store_id,
       p.product_name, i.quantity, i.price
FROM cmpe138_project.customers AS c
JOIN cmpe138_project.orders AS o ON o.customer_id = c.customer_id
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE c.customer_id = @customer_id
ORDER BY o.order_date DESC, o.order_id, p.product_name;
```

## Q02 - Catalog by category and budget

```sql
SELECT product_id, product_name, brand, category, price, average_rating, description
FROM cmpe138_project.products
WHERE category = @category AND price <= @budget AND inventory_level > 0
ORDER BY average_rating DESC, price, product_id
LIMIT 20;
```

## Q03 - Recommendations from purchase history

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

## Q04 - Brands ranked by average rating

```sql
SELECT brand, AVG(average_rating) AS average_rating
FROM cmpe138_project.products
WHERE category = @category
GROUP BY brand
ORDER BY average_rating DESC, brand;
```

## B1. Statements (2 of 4)

## Q05 - Frequently purchased together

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

## Q06 - Popularity among customers who bought a category

```sql
SELECT p.product_id, p.product_name, p.brand, p.category, p.average_rating,
       COUNT(DISTINCT o.customer_id) AS customers_purchased,
       SUM(i.quantity) AS total_purchased
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE o.customer_id IN (
  SELECT o2.customer_id FROM cmpe138_project.orders AS o2
  JOIN cmpe138_project.order_items AS i2 ON i2.order_id = o2.order_id
  JOIN cmpe138_project.products AS p2 ON p2.product_id = i2.product_id
  WHERE p2.category = @category
)
GROUP BY p.product_id, p.product_name, p.brand, p.category, p.average_rating
ORDER BY customers_purchased DESC, total_purchased DESC, p.product_id;
```

## B1. Statements (3 of 4)

## Q07 - Overall product popularity

```sql
SELECT p.product_id, p.product_name, p.brand, p.category,
       COUNT(DISTINCT i.order_id) AS number_of_orders
FROM cmpe138_project.order_items AS i
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
GROUP BY p.product_id, p.product_name, p.brand, p.category
ORDER BY number_of_orders DESC, p.product_id;
```

## Q08 - Sales by product category

```sql
SELECT p.category, SUM(i.price) AS total_sales
FROM cmpe138_project.order_items AS i
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
GROUP BY p.category
ORDER BY total_sales DESC, p.category;
```

## Q09A - Category sales by day

```sql
SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.price) AS total_sales
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE p.category = @category
GROUP BY o.order_date
ORDER BY o.order_date;
```

## Q09B - Product sales by day

```sql
SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.price) AS total_sales
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE p.product_id = @product_id
GROUP BY o.order_date
ORDER BY o.order_date;
```

## B1. Statements (4 of 4)

## Q10A - Delete an incorrect order's items

```sql
DELETE FROM cmpe138_project.order_items WHERE order_id = @order_id;
```

## Q10B - Delete the incorrect order

```sql
DELETE FROM cmpe138_project.orders WHERE order_id = @order_id;
```

## Q10C - Delete a confirmed unreferenced duplicate product

```sql
DELETE FROM cmpe138_project.products AS p
WHERE p.product_id = @new_product_id
AND NOT EXISTS (
  SELECT 1 FROM cmpe138_project.order_items AS i WHERE i.product_id = p.product_id
);
```

## Q11 - Correct product information

```sql
UPDATE cmpe138_project.products
SET price = @new_price, product_name = @new_name, description = @new_description
WHERE product_id = @product_id;
```

## Q12 - Add a catalog product

```sql
INSERT INTO cmpe138_project.products
  (product_id, product_name, brand, category, price, description, inventory_level, average_rating)
VALUES (@new_product_id, @new_name, 'Demo', @category, @new_price,
        @new_description, 10, 0.0);
```

## B2. Frequency model

Planning assumptions: 500 active customers/day and a 12-hour staff day. These are modeled demand, not measured production traffic. The same frequencies price both designs; C5 adds one explicit full refresh/day for each summary.

| ID | Calls/day | Who runs it and why |
| --- | --- | --- |
| Q01 | 100 | One in five of 500 daily customers checks purchase history once. |
| Q02 | 1,500 | Each daily customer performs three category/budget catalog searches. |
| Q03 | 500 | Each daily customer requests purchase-history recommendations once. |
| Q04 | 100 | One in five daily customers compares brands in a category. |
| Q05 | 1,000 | Each daily customer views two product pages with co-purchase suggestions. |
| Q06 | 250 | Half the daily customers request the category-cohort recommendation view. |
| Q07 | 12 | The manager's popularity dashboard refreshes hourly for a 12-hour day. |
| Q08 | 4 | Managers review category sales four times per day. |
| Q09A | 4 | Managers inspect daily category sales trends four times per day. |
| Q09B | 10 | Managers investigate ten individual products per day. |
| Q10A | 2 | Two order corrections per day each require removing the order's items. |
| Q10B | 2 | The same two corrections each require removing the parent order. |
| Q10C | 0.2 | One confirmed, unreferenced duplicate is removed every five days on average. |
| Q11 | 10 | Staff make ten catalog price/name/description corrections per day. |
| Q12 | 1 | Staff add one catalog product per day. |

Q10C's 0.2/day is an average over five days. Q10A and Q10B each run twice because two order-removal events require both statements; they are not four independent removals. Initial builds, benchmark fixtures and demo resets are separate from ordinary daily traffic.

## Part C. Measured workload analysis

## C1. Scope, workload and measurement method

This section replaces the earlier Part C and its appendices. It uses the successful November 25 remeasurement of **elated-lotus-508716-v7.cmpe138_project** in **US**. The old 171,092,843,198.6-byte daily baseline belongs to different historical SQL/data projections and is not combined with these results. The exact baseline statements are printed in Part B; the build/rewrite SQL is in the C appendix.

The benchmark submitted queries through the BigQuery REST API between 8:12:42 PM and 8:15:04 PM Pacific. It set **useQueryCache=false** and **maximumBytesBilled=500,000,000**. Elapsed milliseconds are endTime minus startTime, excluding local HTTP and result-download time. All 42 saved samples report cache hit false: 38 workload samples and four build/refresh samples. [1, 2]

| ID | Measured operation | Calls/day |
| --- | --- | --- |
| Q01 | Customer purchase history | 100 |
| Q02 | Catalog by category and budget | 1,500 |
| Q03 | Recommendations from purchase history | 500 |
| Q04 | Brands ranked by average rating | 100 |
| Q05 | Frequently purchased together | 1,000 |
| Q06 | Popularity among customers who bought a category | 250 |
| Q07 | Overall product popularity | 12 |
| Q08 | Sales by product category | 4 |
| Q09A | Category sales by day | 4 |
| Q09B | Product sales by day | 10 |
| Q10A | Delete an incorrect order's items | 2 |
| Q10B | Delete the incorrect order | 2 |
| Q10C | Delete a confirmed unreferenced duplicate product | 0.2 |
| Q11 | Correct product information | 10 |
| Q12 | Add a catalog product | 1 |

Frequencies retain the original planning model: 500 active customers/day and a 12-hour staff day. For example, 1,500 catalog searches are three/customer, 1,000 co-purchase queries are two/customer, and Q10C at 0.2/day is one cleanup every five days. Q10A and Q10B each run twice because each of two order removals needs both statements. These are assumptions, not observed production traffic.

## C2. Step 2 - Cost every statement

All values below are exact bytes. Every estimate, including all five change statements, was obtained as an individual dry run outside a transaction. Actual columns show the first uncached observation (R1); Q03/Q05 three-run medians are reported separately in C6. [1, 3]

| ID | Dry-run estimate | Processed bytes | Billed bytes | R1 ms |
| --- | --- | --- | --- | --- |
| Q01 | 186,507,434 | 186,507,434 | 186,646,528 | 225 |
| Q02 | 75,421 | 75,421 | 10,485,760 | 187 |
| Q03 | 95,138,341 | 95,138,341 | 95,420,416 | 213 |
| Q04 | 6,350 | 6,350 | 10,485,760 | 145 |
| Q05 | 69,084,712 | 69,084,712 | 69,206,016 | 271 |
| Q06 | 129,615,032 | 129,615,032 | 130,023,424 | 405 |
| Q07 | 69,084,712 | 69,084,712 | 69,206,016 | 363 |
| Q08 | 69,075,616 | 69,075,616 | 69,206,016 | 176 |
| Q09A | 169,267,376 | 169,267,376 | 169,869,312 | 394 |
| Q09B | 169,265,160 | 169,265,160 | 169,869,312 | 250 |
| Q10A | 172,679,400 | 172,679,400 | 173,015,040 | 2,979 |
| Q10B | 84,174,995 | 84,174,995 | 84,934,656 | 4,117 |
| Q10C | 38,239,270 | 38,226,855 | 38,797,312 | 1,527 |
| Q11 | 3,703,390 | 3,703,390 | 10,485,760 | 1,020 |
| Q12 | 0 | 0 | 0 | 1,398 |

The missing change estimates are now Q10A **172,679,400**, Q10B **84,174,995**, Q10C **38,239,270**, Q11 **3,703,390**, and Q12 **0** bytes. Q10C actually processed 38,226,855 bytes in its controlled fixture, so the estimate is retained as a distinct observation. Q12 inserted one row with INSERT VALUES and processed zero bytes; zero is measured, not missing.

Change samples execute inside transactions ending with ROLLBACK. Q10A/Q10B remove the selected order's items/parent; Q10C removes a separately inserted, unreferenced fixture. Setup, assertions and SCRIPT parents are excluded by identifying the exact DML child job. Production COMMIT overhead is excluded. The CSV records each child and the manifest records its parent; no child is counted twice.

Processed bytes are the workload's I/O proxy, not project spending: for example, Q02 processes 75,421 bytes but bills 10,485,760 bytes. One MiB is 1,048,576 bytes; decimal GB is 1,000,000,000 bytes.

## C3. Step 3 - Multiply by frequency

For statement i, daily contribution = measured processed bytes/call x assumed calls/day. The table is sorted by baseline contribution and includes all fifteen statements.

| ID | Bytes/call | Calls/day | Bytes/day | Share |
| --- | --- | --- | --- | --- |
| Q05 | 69,084,712 | 1,000 | 69,084,712,000.0 | 40.20% |
| Q03 | 95,138,341 | 500 | 47,569,170,500.0 | 27.68% |
| Q06 | 129,615,032 | 250 | 32,403,758,000.0 | 18.86% |
| Q01 | 186,507,434 | 100 | 18,650,743,400.0 | 10.85% |
| Q09B | 169,265,160 | 10 | 1,692,651,600.0 | 0.98% |
| Q07 | 69,084,712 | 12 | 829,016,544.0 | 0.48% |
| Q09A | 169,267,376 | 4 | 677,069,504.0 | 0.39% |
| Q10A | 172,679,400 | 2 | 345,358,800.0 | 0.20% |
| Q08 | 69,075,616 | 4 | 276,302,464.0 | 0.16% |
| Q10B | 84,174,995 | 2 | 168,349,990.0 | 0.10% |
| Q02 | 75,421 | 1,500 | 113,131,500.0 | 0.07% |
| Q11 | 3,703,390 | 10 | 37,033,900.0 | 0.02% |
| Q10C | 38,226,855 | 0.2 | 7,645,371.0 | 0.00% |
| Q04 | 6,350 | 100 | 635,000.0 | 0.00% |
| Q12 | 0 | 1 | 0.0 | 0.00% |
| Total |  |  | 171,855,578,573.0 | 100.00% |

The baseline is **171,855,578,573.0 bytes/day** (171.855579 GB/day). Q05 dominates at 40.20%; Q03 contributes 27.68%. Together they are 67.88% of modeled daily processing, which makes them the two tuning targets.

Q01 is the largest per-call scan at 186,507,434 bytes, but lower call frequency places it fourth per day. Frequency, rather than one slow or large call, determines the priority. Q06 contributes 18.86% of this new baseline.

## C4. Step 4 - Two targeted changes

## Product-pair summary for Q05

The baseline reads order_items twice, joins on order_id, excludes the same product, and counts distinct shared orders. pc_product_pairs stores one directed pair per row, keyed logically by (product_id, related_product_id), with orders_purchased_together. Its 42,230 rows occupy 1,013,520 logical bytes, and it is clustered by product_id. The rewrite filters product_id=102 and joins the live products catalog. It preserves distinct-order counting and the final ordering; no LIMIT is added. Repeated historical joining and aggregation move to a refresh.

## Customer-profile summary for Q03

The baseline repeatedly joins orders, order_items and products to reconstruct the selected customer's purchased categories and product IDs. pc_customer_profiles stores one row/customer, with distinct purchased_product_ids and purchased_categories arrays, clustered by customer_id. Its 92,000 rows occupy 25,328,723 logical bytes. The rewrite uses the selected profile, IN UNNEST for categories, and NOT EXISTS over prior product IDs. Display attributes remain live in products. NULLs are ignored in the stored arrays and exclusion semantics are checked by result-multiset comparison.

## Freshness and interpretation

Both summaries are ordinary stored tables, not automatically maintained materialized views. One full refresh/day is a modeling assumption; no scheduled refresh has been installed. Order membership and category changes may leave summaries stale until refresh. The arrays are intentional denormalization. Clustering is retained, but these small summaries do not establish an independent clustering benefit; the measured gain is primarily from replacing historical work. [4]

The full source slice is retained. An orphan audit found 25,535 items referring to absent product 122, including in the public source; that invalid FK is conditionally omitted by the seed. The pair build preserves the baseline item relationship rather than adding an orders join. The tested before/after outputs match on the same snapshot.

Measured statements use the report's revised semantics: Q02 category/budget with LIMIT 20; Q03 purchase history; Q04 AVG rating; Q08/Q09 SUM(item.price) under the team's line-total interpretation. Animal type is not used as a NULL-only filter. These statements were measured anew and are reproduced in Part B and the C appendix.

## C5. Step 5 - Re-price the after design

Each after statement was executed, including unchanged statements and all five writes. The following is measured after bytes/call x the same call frequency, sorted by after contribution.

| ID / maintenance | Measured bytes/call | Calls/day | Bytes/day |
| --- | --- | --- | --- |
| Q06 | 129,615,032 | 250 | 32,403,758,000.0 |
| Q01 | 186,507,434 | 100 | 18,650,743,400.0 |
| Q03 | 25,402,504 | 500 | 12,701,252,000.0 |
| Q09B | 169,265,160 | 10 | 1,692,651,600.0 |
| Q05 | 1,026,472 | 1,000 | 1,026,472,000.0 |
| Q07 | 69,084,712 | 12 | 829,016,544.0 |
| Q09A | 169,267,376 | 4 | 677,069,504.0 |
| Q10A | 172,679,400 | 2 | 345,358,800.0 |
| Q08 | 69,075,616 | 4 | 276,302,464.0 |
| Q10B | 84,174,995 | 2 | 168,349,990.0 |
| Q02 | 75,421 | 1,500 | 113,131,500.0 |
| Q11 | 3,703,390 | 10 | 37,033,900.0 |
| Q10C | 38,226,855 | 0.2 | 7,645,371.0 |
| Q04 | 6,350 | 100 | 635,000.0 |
| Q12 | 0 | 1 | 0.0 |
| Calls total |  |  | 68,929,420,073.0 |
| Pair refresh | 69,071,760 | 1 | 69,071,760.0 |
| Profile refresh | 95,068,416 | 1 | 95,068,416.0 |
| After total |  |  | 69,093,560,249.0 |

Recurring processing falls from **171,855,578,573.0** to **69,093,560,249.0 bytes/day**, including daily refreshes: **102,762,018,324.0 bytes/day saved (59.80%)**. Q06 now dominates, contributing 46.90% of the recurring after total.

## C5 continued - Builds, refreshes and writes

| Summary | Initial bytes | Initial ms | Refresh bytes | Refresh ms |
| --- | --- | --- | --- | --- |
| pc_product_pairs | 69,071,760 | 2,856 | 69,071,760 | 2,841 |
| pc_customer_profiles | 95,068,416 | 5,557 | 95,068,416 | 8,666 |

Initial construction processes **164,140,176** bytes once. A separately executed full refresh processes **164,140,176** bytes/cycle. These are measured refresh costs, not placeholders or an assumed reuse of the initial build figures.

## Substitution for the earlier unresolved variables

A3 = 25,402,504; A5 = 1,026,472; Fc = 95,068,416; Fp = 69,071,760, all in processed bytes.

```text
After/day = 55,201,696,073.0
          + 500 x 25,402,504
          + 1,000 x 1,026,472
          + 95,068,416 + 69,071,760
          = 69,093,560,249.0 bytes
```

For H days, if the initial build serves as day one's refresh, use **164,140,176 + H x 68,929,420,073.0 + (H - 1) x 164,140,176**. This counts the build once and avoids adding a refresh that did not occur on day one. Permanent-table storage and the Cloud Billing total are separate from processed-byte arithmetic.

## Canonical writes versus the protected application

The workload tables price the exact DML statements in sql/workload.sql; summaries are not synchronously maintained. Production order removal combines Q10A/Q10B in one transaction, and edits use optimistic checks. The measured complete application edit costs 3,772,461 bytes and the guarded removal script costs 272,414,395 bytes. Replacing ten raw Q11 calls and two raw order-removal events with these scripts adds 31,810,710 bytes/day to either design: adjusted before 171,887,389,283.0; adjusted after 69,125,370,959.0. The raw workload and protected-script adjustments are separate to avoid double counting. Preview loads, rejected edits and admin resets are not modeled as steady application traffic.

## C6. Step 6 - Before/after measurements

All rows below are actual uncached executions on each design. Q03/Q05 times are medians of three runs; other times are one observation each. Bytes were identical across repetitions of each target query. 'Unchanged' scans below are measured results, not estimates carried forward.

| ID | Before bytes | After bytes | Before ms | After ms |
| --- | --- | --- | --- | --- |
| Q01 | 186,507,434 | 186,507,434 | 225 | 213 |
| Q02 | 75,421 | 75,421 | 187 | 211 |
| Q03 | 95,138,341 | 25,402,504 | 213 | 342 |
| Q04 | 6,350 | 6,350 | 145 | 176 |
| Q05 | 69,084,712 | 1,026,472 | 332 | 175 |
| Q06 | 129,615,032 | 129,615,032 | 405 | 3,077 |
| Q07 | 69,084,712 | 69,084,712 | 363 | 531 |
| Q08 | 69,075,616 | 69,075,616 | 176 | 183 |
| Q09A | 169,267,376 | 169,267,376 | 394 | 232 |
| Q09B | 169,265,160 | 169,265,160 | 250 | 616 |
| Q10A | 172,679,400 | 172,679,400 | 2,979 | 2,359 |
| Q10B | 84,174,995 | 84,174,995 | 4,117 | 1,887 |
| Q10C | 38,226,855 | 38,226,855 | 1,527 | 1,691 |
| Q11 | 3,703,390 | 3,703,390 | 1,020 | 1,109 |
| Q12 | 0 | 0 | 1,398 | 803 |

| Target | Design | R1, R2, R3 elapsed ms | Median ms |
| --- | --- | --- | --- |
| Q03 | before | 213, 214, 202 | 213 |
| Q03 | after | 591, 342, 303 | 342 |
| Q05 | before | 271, 557, 332 | 332 |
| Q05 | after | 600, 175, 164 | 175 |

The complete projected-row multisets match for customer 29858 (Q03: 138 rows) and product 102 (Q05: 204 rows), including duplicate multiplicity. This validates those inputs on this snapshot, not every input or correctness after stale-summary changes.

## C6 continued - Interpretation and plan comparison

## Q03 scans fewer bytes but did not improve measured latency

Q03 drops from 95,138,341 to 25,402,504 bytes/call, about 73.3% fewer processed bytes. Its median increases from 213 to 342 ms. The scan result supports the frequency-weighted processing reduction, but the runtime result does not support a Q03 speedup claim.

## Q05 improves scans and its three-run median

Q05 drops from 69,084,712 to 1,026,472 bytes/call, about 98.5% fewer processed bytes. Its median falls from 332 to 175 ms. The graphs on the next two pages are the actual R1 jobs, whose wall times are 271 ms before and 600 ms after; those individual graph times are not the medians.

| Q05 R1 plan observation | Before | After |
| --- | --- | --- |
| Fused execution stages | 1 | 1 |
| JOIN steps | 2 | 1 |
| AGGREGATE steps | 4 | 0 |
| Stage records read | 8,634,175 | 42,435 |
| Stage records written | 204 | 204 |
| Slot-ms | 2,892 | 15 |
| Shuffle output bytes | 0 | 0 |

The before plan reads order_items twice and products, performs the historical self-join and distinct-count aggregation inside one fused stage. The after plan reads pc_product_pairs and products, keeping only the lookup join and ordering. The observed change is in scan inputs and operators inside the stage; neither stage count nor shuffle bytes fell. These observations come from the saved plan JSON and the actual Cloud Console graphs, not from an assumed plan shape.

## Limitations

Application read checks partly overlapped the benchmark; no edits or resets occurred until it finished. Cache-off does not remove scheduling variance, as Q06's after observation illustrates. Only target queries have repetitions. Daily frequencies and one refresh/day remain assumptions. Q05 returning 204 other products is not evidence of useful affinity in generated data. The results demonstrate measured processing savings with an honest mixed latency outcome.

## C6 evidence - Q05 before execution graph

Actual R1 job: **cmpe138_8fa79cd863e34b06936c99be92961937**. Elapsed 271 ms; 69,084,712 bytes processed; 2,892 slot-ms.

![Recorded Cloud Console evidence](../output/pdf/part-c-figures/q05-before-execution-graph.png)

Before: the graph reads order_items and products, with two item reads fused into the plan; the saved stage contains two JOIN and four AGGREGATE steps. Stage records read: 8,634,175.

Both graphs show one completed execution stage, 204 output records and zero shuffle bytes. Browser chrome/unused margins are excluded by document framing; graph data is unaltered. [Open the actual BigQuery job](https://console.cloud.google.com/bigquery?project=elated-lotus-508716-v7&j=bq:US:cmpe138_8fa79cd863e34b06936c99be92961937&page=queryresults).

## C6 evidence - Q05 after execution graph

Actual R1 job: **cmpe138_479259a9383947e39da387a516cd3d7e**. Elapsed 600 ms; 1,026,472 bytes processed; 15 slot-ms.

![Recorded Cloud Console evidence](../output/pdf/part-c-figures/q05-after-execution-graph.png)

After: pc_product_pairs replaces the historical self-join and distinct aggregation. The saved stage contains one JOIN and no AGGREGATE steps. Stage records read: 42,435.

Both graphs show one completed execution stage, 204 output records and zero shuffle bytes. Browser chrome/unused margins are excluded by document framing; graph data is unaltered. [Open the actual BigQuery job](https://console.cloud.google.com/bigquery?project=elated-lotus-508716-v7&j=bq:US:cmpe138_479259a9383947e39da387a516cd3d7e&page=queryresults).

## C appendix A. Measured build and rewrite SQL

These are the executable bodies in sql/tuning.sql and sql/workload-after.sql at phase-3 / 99d9c54. Both builds use CREATE OR REPLACE for an explicit refresh. All table references resolve inside the selected project's cmpe138_project dataset.

## Refresh product-pair summary

```sql
CREATE OR REPLACE TABLE cmpe138_project.pc_product_pairs
CLUSTER BY product_id AS
SELECT i1.product_id, i2.product_id AS related_product_id,
       COUNT(DISTINCT i1.order_id) AS orders_purchased_together
FROM cmpe138_project.order_items AS i1
JOIN cmpe138_project.order_items AS i2
  ON i2.order_id = i1.order_id AND i2.product_id <> i1.product_id
GROUP BY i1.product_id, i2.product_id;
```

## Refresh customer purchase profiles

```sql
CREATE OR REPLACE TABLE cmpe138_project.pc_customer_profiles
CLUSTER BY customer_id AS
SELECT o.customer_id,
       ARRAY_AGG(DISTINCT i.product_id IGNORE NULLS) AS purchased_product_ids,
       ARRAY_AGG(DISTINCT p.category IGNORE NULLS) AS purchased_categories
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE o.customer_id IS NOT NULL
GROUP BY o.customer_id;
```

## Q03 after - Purchase recommendations using stored customer profiles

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

## Q05 after - Co-purchases using stored product pairs

```sql
SELECT p.product_id, p.product_name, p.brand, p.category, pp.orders_purchased_together
FROM cmpe138_project.pc_product_pairs AS pp
JOIN cmpe138_project.products AS p ON p.product_id = pp.related_product_id
WHERE pp.product_id = @product_id
ORDER BY pp.orders_purchased_together DESC, p.product_id;
```

## C evidence index and reproducibility

The measurement snapshot is published with the repository's phase-3 tag at commit **99d9c544fc706bbbfe74b2da0f30b08aebf44214**. These observations were not taken from the original Part C's old project/dataset.

[**evidence/live-benchmark/measurements.csv**](https://github.com/cmd-teemo/CMPE138G1/blob/99d9c544fc706bbbfe74b2da0f30b08aebf44214/evidence/live-benchmark/measurements.csv)
All 42 observations: standalone estimates, actual/billed bytes, elapsed times, cache flags and job IDs.

[**evidence/live-benchmark/verification-manifest.json**](https://github.com/cmd-teemo/CMPE138G1/blob/99d9c544fc706bbbfe74b2da0f30b08aebf44214/evidence/live-benchmark/verification-manifest.json)
Measured SQL, run parameters, parent/child job relationships, rollback flags and equivalence results.

[**evidence/live-benchmark/q05-before-plan.json**](https://github.com/cmd-teemo/CMPE138G1/blob/99d9c544fc706bbbfe74b2da0f30b08aebf44214/evidence/live-benchmark/q05-before-plan.json)
Before R1 execution stage, scan inputs, operators, row counts and slot time.

[**evidence/live-benchmark/q05-after-plan.json**](https://github.com/cmd-teemo/CMPE138G1/blob/99d9c544fc706bbbfe74b2da0f30b08aebf44214/evidence/live-benchmark/q05-after-plan.json)
After R1 execution stage and the observed plan change.

[**evidence/release-seed-verification.json**](https://github.com/cmd-teemo/CMPE138G1/blob/99d9c544fc706bbbfe74b2da0f30b08aebf44214/evidence/release-seed-verification.json)
Source/copy counts, keys and the inherited missing-product reference finding.

## To collect another complete run in your project:

```bash
python3 -m app benchmark --project YOUR_PROJECT_ID
```

Seed/check first, use an empty evidence output directory, keep the dataset unchanged during measurement, and preserve failures as incomplete evidence. The runner captures standalone DML dry runs, rolled-back DML child jobs, target repetitions and separately measured refreshes.

## Method references

[1] [BigQuery Job statistics and query configuration](https://docs.cloud.google.com/bigquery/docs/reference/rest/v2/Job).

[2] [Use cached query results - disabling cache](https://docs.cloud.google.com/bigquery/docs/cached-results).

[3] [Multi-statement queries - dry runs and child jobs](https://docs.cloud.google.com/bigquery/docs/multi-statement-queries).

[4] [Introduction to clustered tables](https://docs.cloud.google.com/bigquery/docs/clustered-tables).

## Part D. What the numbers say

## D1. Which statement dominated before and after?

Before tuning, Q05 contributes 69,084,712,000 of 171,855,578,573.0 processed bytes/day (**40.20%**); Q03 follows at 27.68%. This is consistent with their assumed 1,000 and 500 calls/day repeatedly joining historical purchases. Q06 contributes 32,403,758,000 bytes/day, **18.86% (18.9% to one decimal)**. After replacing Q03/Q05 historical work with summary lookups, Q06 dominates at **46.90%** of the 69,093,560,249.0-byte recurring daily total, including refresh. Its bytes did not grow; the denominator shrank. Q01 is the largest per-call scan (186,507,434 bytes) but is only fourth per day at 100 calls. The measured processing reduction is 59.80%; Q03's slower median (213 -> 342 ms) prevents claiming both rewrites improved latency.

## D2. Where was the estimate furthest from measurement?

The largest standalone dry-run versus actual processed-byte gap on either design is Q10C: 38,239,270 estimated versus 38,226,855 measured, a **12,415-byte gap (about 0.0325% of the measured value)**. The estimate was taken outside the transaction; the actual DELETE was measured as a child job after inserting the controlled unreferenced fixture. The records establish the gap but do not isolate the optimizer's internal cause, so we retain both values. All other saved standalone estimates equal their actual processed bytes. Billing is a different comparison: Q02 processes 75,421 but bills 10,485,760 bytes (139.03x), while Q04 processes 6,350 but bills 10,485,760 (1,651.30x). BigQuery's minimum billing and rounding explain why billed bytes can greatly exceed small scans; this is not an estimation error. [D-ref 1]

## D3. Which assumption could be wrong, and how would we check it?

Q05's assumed 1,000 calls/day comes from 500 daily customers viewing two relevant pages. At baseline costs it exceeds Q03 only above 47,569,170,500 / 69,084,712 = 688.56 calls/day (689 integer calls), and Q06 only above 469.04 calls/day (470 integer calls). We would record successful user requests per operation and Pacific calendar day, then compare them with project-wide region-us INFORMATION_SCHEMA.JOBS labels (application=cmpe138_phase3; operation=q05, etc.) over a representative week. A SCRIPT parent is one logical request; cost accounting sums its children and excludes the parent to avoid double counting. Benchmark, refresh, seed/reset and failed/retried traffic must be separated from user calls. JOBS_BY_USER alone misses teammates' jobs. Historical orders/day do not measure recommendation requests. Replacing the frequency assumptions with observed calls can change the tuning priority and the value of a daily refresh. [D-ref 2]

[D-ref 1] [BigQuery pricing: processed/billed bytes, rounding and minimums](https://cloud.google.com/bigquery/pricing). [D-ref 2] [BigQuery JOBS: project scope, labels and SCRIPT parent/child accounting](https://docs.cloud.google.com/bigquery/docs/information-schema-jobs).

## Part E. Team, spend and tools

## E1. Project spending

**Cloud Billing reported total project spending of $0.00, read November 25, 2026**, for **elated-lotus-508716-v7** (cmpe138-fa25). Reports was filtered to this one project, all services/SKUs/locations, all savings, and charge period September 15-November 25, 2026. September 15 is the project's creation date. Monthly grouping expands the displayed range to full September-November calendar months; on the reading date this still covers its lifetime. The page showed no cost rows and a $0.00 filtered total; it did not itemize a discount cause.

![Recorded Cloud Console evidence](../output/pdf/report-figures/total.png)

Figure E1. Actual Cloud Billing report, framed to show the selected period and total; browser chrome and billing-account identifiers are excluded. The page warns that usage costs can take hours, and sometimes more than 24 hours, to appear. This is the displayed total as read, not a final invoice or a claim that the recent verification incurred no usage.

The 171.86 GB/day before and 69.09 GB/day after figures in Part C are hypothetical frequency-weighted processed bytes. They are not the project's accumulated spending and are not substituted for the Billing total.

## E2. Confirmed ownership and repository evidence

The team confirmed these full names and responsibilities. Named files and repository references are listed below.

| Member | Team-confirmed work / named files | Repository reference |
| --- | --- | --- |
| Timothy Fan | Part A: sql/seed.sql, sql/check-seed.sql and README.md data/setup content. | fa31b59 (seed), ac762a8 (checks), bc32cb3/c68234c (README), November 12. |
| Jonathan Ogunfunmi | Part B: original workload.sql and workload statements; canonical replacement is sql/workload.sql. | cc002b2, November 12, JonathanOgu. The old root file was replaced in the verified release. |
| Leo Nguyen | Part C analysis. Current verified app/SQL/evidence are in app/, sql/ and evidence/; editable revision: docs/PART_C_CORRECTED.md. | 99d9c54, November 25, cmd-teemo; earlier README commits October 13. Revised report files are included in this release. |
| Yashas Satheesh | Assigned Part D review. | docs/PART_D_REVISED.md |

The history has work on October 13, November 12 and November 25. The existing phase-3 tag continues to identify the verified release. The revised report is not yet in that tag.

## E3. AI disclosure

Verified context for that paragraph: this session used OpenAI Codex for application/SQL repairs, measurement tooling and verification, and report drafting/assembly. Existing SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery lookup and tutorials.

## E4. Credentials

The instructor's review reported no credentials in the repository history. The current app uses the signed-in gcloud identity and keeps access tokens in memory. .env, credentials and service-account JSON patterns are ignored; raw customer results and browser evidence remain local. No authentication tokens or private billing-account identifiers are included in this report.
