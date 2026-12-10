# Application features and SQL

All queries use the selected project's `cmpe138_project` dataset. Values are named
parameters, not SQL assembled from user input. The browser exposes ten read
statements, guarded product editing, and transactional order removal.

| Feature | SQL ID and file | Inputs | Output or effect | Available through |
|---|---|---|---|---|
| Customer purchase history | Q01, sql/workload.sql | customer_id | Ordered purchase lines and catalog names | Explore workload |
| Category and budget catalog | Q02, sql/workload.sql | category, budget | Up to 20 in-stock products ranked by rating/price | Explore workload |
| Purchase-history recommendations | Q03, both workload files | customer_id | Products in purchased categories, excluding prior product IDs | Explore workload, before/after |
| Brand comparison | Q04, sql/workload.sql | category | Average rating per brand | Explore workload |
| Co-purchase candidates | Q05, both workload files | product_id | Other products and distinct shared-order counts | Explore workload, before/after |
| Category-cohort popularity | Q06, sql/workload.sql | category | Distinct customers and purchased units per product | Explore workload |
| Overall popularity | Q07, sql/workload.sql | None | Distinct order count per product | Explore workload |
| Category sales | Q08, sql/workload.sql | None | SUM(item.quantity * item.price) by category; historical unit price | Explore workload |
| Category sales by day | Q09A, sql/workload.sql | category | Date, units, quantity-times-unit-price sales | Explore workload |
| Product sales by day | Q09B, sql/workload.sql | product_id | Date, units, quantity-times-unit-price sales | Explore workload |
| Remove order lines | Q10A; sql/delete-order.sql in the app | order_id, exact confirmation | Deletes dependent order items | Manage data, combined with Q10B |
| Remove the order | Q10B; sql/delete-order.sql in the app | Same order/confirmation | Deletes parent in the same transaction | Manage data, combined with Q10A |
| Remove an unreferenced duplicate | Q10C, sql/workload.sql | new_product_id | Conditional product DELETE | Controlled rollback benchmark; no production UI |
| Correct catalog data | Q11; sql/update-product.sql in the app | Product ID, new values, previously loaded values | Optimistic guarded UPDATE | Manage data |
| Add a catalog product | Q12, sql/workload.sql | New ID, name, category, price, description | INSERT VALUES | Controlled rollback benchmark; no production UI |
| Rebuild pair/profile snapshots | sql/tuning.sql | Current base snapshot | Two CREATE OR REPLACE summaries | Schema & reset / CLI refresh |
| Restore and check data | sql/seed.sql, check-seed.sql, check-orphans.sql | Exact RESET project confirmation | Six copied tables, two summaries and checks | Schema & reset |

Q10C and Q12 are measured workload statements rather than user-facing forms.
BigQuery does not enforce unique keys, so production insertion needs a defined
ID-allocation strategy before exposing a concurrent insert flow. No required
demo depends on these two forms: the demonstrated change is the guarded Q11 edit
or atomic Q10A/Q10B order removal.

The browser requires an on-screen estimate before enabling workload execution.
Its optional before-change snapshot keeps an existing query result in tab memory;
the latest result is compared only for the same query, design and inputs. It adds
no SQL statement. For the timed demo, Q02 before and after a guarded name edit
shows the change directly in query results.
