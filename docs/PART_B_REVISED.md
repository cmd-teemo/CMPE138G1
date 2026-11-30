# Part B. The workload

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
