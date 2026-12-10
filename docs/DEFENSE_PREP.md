# Individual defense practice

Practice before the session, then close AI tools. During the defense each member
answers alone without AI or teammate help. The instructor chooses the table,
query and question. In this four-person team, one question is repeated about a
different table or query. Target roughly 30 seconds per answer; explain in your
own words rather than memorizing a script. Each member earns 10 points for
presenting and 20 for the answer; team points are separate.

## Schema: one row, key, duplicate consequence

| Table | One row | Key | If two rows share the key |
|---|---|---|---|
| customers | One customer | customer_id | Conflicting identities; purchase-history joins can multiply rows |
| orders | One order belonging to a customer | order_id | A line matches more than one parent and totals can be inflated |
| order_items | One order line | order_item_id | A purchased line can be duplicated and counted twice |
| products | One catalog product | product_id | Conflicting names/prices, duplicated joins and ambiguous updates |
| product_images | One image-object metadata record | uri | Competing metadata for the same file |
| product_manuals | One manual-object metadata record | uri | Competing metadata for the same document |
| pc_product_pairs | One directed product pair with a distinct shared-order count | (product_id, related_product_id), logical | Duplicate recommendation rows or conflicting counts |
| pc_customer_profiles | One customer's purchased product/category arrays | customer_id, logical | Competing histories can duplicate recommendations |

BigQuery does not enforce the six declared base-table primary keys or the two
declared foreign keys. Our checks must verify them. The summaries' keys are
logical GROUP BY keys. Do not invent product-ID foreign keys for images/manuals.
The source has 25,535 items referencing missing product 122; that invalid product
relationship is left undeclared. See SCHEMA.md and saved seed verification.
Google documents the optimizer's reliance on valid declared keys in
[Use primary and foreign keys](https://docs.cloud.google.com/bigquery/docs/primary-foreign-keys).

## Numbers: estimate, work performed, Phase 2 effect

Read the actual estimate shown immediately before the demonstrated run. These
saved November 25 values are practice anchors; use current on-screen numbers
if the source or data changes. A MiB is 1,048,576 bytes, a decimal MB is 1,000,000.

| Query | Before bytes | After bytes | Why it reads that much / Phase 2 change |
|---|---:|---:|---|
| Q05, product 102 | 69,084,712 | 1,026,472 | Base query self-joins order_items and counts distinct shared orders, then joins products. Tuned query filters pc_product_pairs and joins current catalog details; historical aggregation happens during refresh. |
| Q02, Toys and budget 50 | 75,421 | 75,421 | Reads the referenced product columns for filter/order/output. The Phase 2 summaries target Q03/Q05; Q02 is unchanged. LIMIT 20 reduces output, not necessarily bytes scanned. |
| Q03, customer 29858 | 95,138,341 | 25,402,504 | Base history/category joins and purchased-ID exclusion move to stored arrays in pc_customer_profiles; the catalog join remains. |

For Q05: explain the displayed estimate, historical self-join versus stored
pairs, and the separate refresh cost. Do not attribute all improvement to
clustering; the summary is small and that effect was not isolated. For Q02:
state explicitly that Phase 2 did not optimize it. Its saved 75,421 processed
bytes resulted in 10,485,760 billed bytes; processing and billing are different.

Q03's November 25 median was 213 ms before and 342 ms after, so lower processing
did not make every query faster. Q05's median was 332 to 175 ms. The full
frequency-weighted processing model falls 59.80%, including one daily refresh;
those assumed frequencies are not measured traffic or a dollar invoice.

## Change: simultaneous users and transaction vocabulary

**Product edit, the timed demo change:** two editors can load the same old price,
name and description. Blind saves risk a **lost update**. The app uses
**optimistic concurrency control**: its transaction updates only if all three
loaded values still match, then asserts exactly one affected row. A later stale
save fails. If transactions overlap, a conflicting write can be aborted; reload
and review the winning values instead of blindly retrying stale intent.

**Order removal, the second supported change:** separate child/parent deletes
could leave a **partial update** on failure. One **atomic transaction** commits
both deletes or neither. If two people delete the same order, one may encounter
a write conflict or a missing-order assertion; both should not report independent
successful removals. Derived summaries still require explicit refresh.

BigQuery provides **snapshot isolation**, not a promise that every application
invariant is enforced. In this non-session flow, an unhandled transaction error
rolls back the transaction; conflicting mutations can cancel a transaction.
These behaviors are documented in
[Multi-statement transactions](https://docs.cloud.google.com/bigquery/docs/transactions).
Do not claim row locks, automatic stale-edit retries, enforced unique keys or
automatic summary maintenance. A lost response after submission also requires
checking Jobs history before repeating a change.

## Practice together, answer alone

Have one person point at any of the eight schema rows, then randomly choose Q05,
Q02 or Q03 and a simultaneous-change scenario. Rotate until each member can
explain all three categories without prompts. Use a 30-second timer. During the
actual defense the instructor chooses; teammates and AI must not supply answers.
