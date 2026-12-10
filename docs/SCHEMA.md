# Schema as built

The six base primary keys and two valid foreign keys are declared `NOT ENFORCED`.
The product relationship is conditional: a November 25, 2026 public-source audit
found 25,535 items referencing missing product 122. The seed preserves all source
rows and omits that invalid FK. Summary keys are logical keys from GROUP BY,
not declared constraints.

| Table | One row | Key | Consequence of duplicate keys |
|---|---|---|---|
| customers | One customer with name, city, state, loyalty flag | customer_id | Ambiguous customer joins; duplicated histories. |
| orders | One order with an optional customer ID, date, store, type, payment method | order_id | Items join to multiple orders and inflate totals. |
| order_items | One order line with product, quantity, historical unit price | order_item_id | The same line can be counted twice. |
| products | One catalog product | product_id | Conflicting prices/names and multiplied join rows. |
| product_images | One image object metadata record | uri | Conflicting metadata for the same file. |
| product_manuals | One manual object metadata record | uri | Conflicting metadata for the same document. |
| pc_product_pairs | One directed pair with distinct shared-order count | (product_id, related_product_id) | Duplicate recommendations and conflicting pair counts. |
| pc_customer_profiles | One customer's purchased product/category arrays | customer_id | Competing profiles and duplicate recommendations. |

```mermaid
erDiagram
    customers ||--o{ orders : customer_id
    orders ||--o{ order_items : order_id
    products ||..o{ order_items : unresolved_product_id
    customers ||..o| pc_customer_profiles : derived_customer_id
    products ||..o{ pc_product_pairs : derived_product_ids
    product_images { STRING uri PK }
    product_manuals { STRING uri PK }
    customers { INT64 customer_id PK }
    orders { INT64 order_id PK
             INT64 customer_id FK }
    order_items { INT64 order_item_id PK
                  INT64 order_id FK
                  INT64 product_id FK }
    products { INT64 product_id PK }
    pc_product_pairs { INT64 product_id "logical composite key"
                       INT64 related_product_id "logical composite key"
                       INT64 orders_purchased_together }
    pc_customer_profiles { INT64 customer_id "logical key"
                           ARRAY purchased_product_ids
                           ARRAY purchased_categories }
```

Solid relationships are declared foreign keys. Dotted ones are logical or derived,
not declared constraints. ID types match the live INT64 inputs. The image/manual tables show their keys only;
no product_id relationship is declared or invented for those tables.

The base design separates customers, orders, lines and products to avoid repeating
their descriptive attributes. A primary key alone does not prove 3NF: identify
functional dependencies and discuss transitive dependencies in the actual fields.
The source products table also retains repeated search_keywords and nested
embedding records/arrays. Do not describe the whole copied dataset as scalar 1NF
or prove 3NF solely by its primary keys. The profile arrays deliberately depart
from the classical scalar-value definition of 1NF. This derived, denormalized structure trades freshness/refresh cost for
less repeated work. Product pairs store an aggregate with a composite logical key.
Neither replaces the normalized history.

Check duplicate/NULL keys and orphans because BigQuery does not enforce these
declarations. Invalid keys can also mislead join optimizations. Inspect live
per-table sizes through the application or table Details tabs.

December 8 retrospective: `(order_id, product_id)` is not a candidate key. There
are 25,857 repeated pairs and 19,386 pairs with different recorded unit prices.
`address_city -> address_state` and `subcategory -> category` are also rejected
by the live grouped checks. Object-reference URI aliases and generation/version
aliases are analyzed explicitly in the new report; their meaning is an import
invariant, not a conclusion inferred from uniqueness in one snapshot.
