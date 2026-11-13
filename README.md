# CMPE138G1
Our application is a Pet Product Recommendation and Shopping Assistant that is built on top of the Cymbal Pets Database. The application is designed to be for customers who are trying to find pet products and discover products that are relevant to their pet and needs.

# Cymbal Pets Product Recommendation and Shopping Assistant

## What the Application Is

The Cymbal Pets Product Recommendation and Shopping Assistant helps customers find products suited to their pets, budgets, and purchasing histories. Customers can search the catalog, review previous purchases, receive product recommendations, and see products that are frequently purchased together.

Customers primarily read data, while authorized employees and database managers maintain it. Purchases add rows to `orders` and `order_items`; managers add products, correct information such as prices, and remove incorrect or duplicate records. A relational database is necessary because customers, orders, order items, and products must be connected and analyzed through shared keys.

## Repository layout

- `sql/seed.sql`: builds the dataset and tables and declares the keys
- `sql/check-seed.sql`: compares row counts and key uniqueness

## What the seed does

`sql/seed.sql` copies the Cymbal Pets slice into a dataset named
`cmpe138_project` in **your** default Google Cloud project:

| Table | Rows copied | Key |
|---|---|---|
| customers | 92,000 | customer_id |
| orders | 1,945,000 | order_id |
| order_items | 4,316,985 | order_item_id |
| products | 205 | product_id |
| product_images | 205 | uri |
| product_manuals | 9 | uri |

All rows are copied. On `customers` and `orders`, unneeded columns are
dropped to reduce bytes scanned. The script also declares primary keys and
foreign keys (`NOT ENFORCED`, so BigQuery records them but does not check them).

The seed uses `CREATE OR REPLACE TABLE`, so it is **safe to run more than
once**: every run rebuilds the tables and ends in the same state. It has no
hardcoded project ID, so it works in any member's project.

## Prerequisites

- A Google Cloud project with BigQuery enabled and billing set up
  (the whole copy scans roughly 265 MB, which is tiny)
- The Google Cloud SDK (`gcloud` and `bq`) installed

## How to run it

1. Clone the repo and check out the tagged commit:
   ```bash
   git clone git@github.com:cmd-teemo/CMPE138G1.git
   cd CMPE138G1
   git checkout <TAG_NAME>
   ```
2. Log in and set your project:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```
3. Run the seed (run it twice to confirm it is safe to repeat):
   ```bash
   bq query --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql
   bq query --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql
   ```
4. Run the check:
   ```bash
   bq query --use_legacy_sql=false < sql/check-seed.sql
   ```
## Expected output

The check returns one row per table. Every row should show
`counts_match = OK` and `key_check = unique`:

| tbl | source_rows | copy_rows | distinct_keys |
|---|---|---|---|
| customers | 92000 | 92000 | 92000 |
| order_items | 4316985 | 4316985 | 4316985 |
| orders | 1945000 | 1945000 | 1945000 |
| product_images | 205 | 205 | 205 |
| product_manuals | 9 | 9 | 9 |
| products | 205 | 205 | 205 |

- `counts_match`: the copy has the same number of rows as the source table.
- `key_check`: the key column has no duplicates or NULLs.

On a first run in a fresh project the seed may print a few `skip ...` rows.
That is expected: it tries to drop foreign keys left over from a previous run.

## System Diagram

To come.

## What to Install

To come.

## How to Sign In

Sign in to Google Cloud through the command line:

```bash
gcloud auth login
gcloud auth application-default login
