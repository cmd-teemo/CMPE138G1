# Part A. The build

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
