-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

-- AI disclosure: OpenAI Codex reconstructed these statements from the Phase 2
-- report and original workload. These are NEW reproducible baselines; rerun them.
-- Historical job SQL was not supplied, so historical byte counts are not claimed.
-- Named parameters are supplied by: python3 -m app workload --project PROJECT --id Q01
-- Phase 3 correction: the team confirmed price is UNIT price on December 8, 2026.
-- Q08/Q09 therefore multiply quantity by price. The historical measured SQL is
-- preserved verbatim in evidence/live-benchmark/verification-manifest.json;
-- its line-total interpretation and numbers are not claimed for these statements.

-- Q01 | Customer purchase history
SELECT c.customer_id, o.order_id, o.order_date, o.store_id,
       p.product_name, i.quantity, i.price
FROM cmpe138_project.customers AS c
JOIN cmpe138_project.orders AS o ON o.customer_id = c.customer_id
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE c.customer_id = @customer_id
ORDER BY o.order_date DESC, o.order_id, p.product_name;

-- Q02 | Catalog by category and budget
SELECT product_id, product_name, brand, category, price, average_rating, description
FROM cmpe138_project.products
WHERE category = @category AND price <= @budget AND inventory_level > 0
ORDER BY average_rating DESC, price, product_id
LIMIT 20;

-- Q03 | Recommendations from purchase history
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

-- Q04 | Brands ranked by average rating
SELECT brand, AVG(average_rating) AS average_rating
FROM cmpe138_project.products
WHERE category = @category
GROUP BY brand
ORDER BY average_rating DESC, brand;

-- Q05 | Frequently purchased together
SELECT p.product_id, p.product_name, p.brand, p.category,
       COUNT(DISTINCT i2.order_id) AS orders_purchased_together
FROM cmpe138_project.order_items AS i1
JOIN cmpe138_project.order_items AS i2
  ON i2.order_id = i1.order_id AND i2.product_id <> i1.product_id
JOIN cmpe138_project.products AS p ON p.product_id = i2.product_id
WHERE i1.product_id = @product_id
GROUP BY p.product_id, p.product_name, p.brand, p.category
ORDER BY orders_purchased_together DESC, p.product_id;

-- Q06 | Popularity among customers who bought a category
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

-- Q07 | Overall product popularity
SELECT p.product_id, p.product_name, p.brand, p.category,
       COUNT(DISTINCT i.order_id) AS number_of_orders
FROM cmpe138_project.order_items AS i
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
GROUP BY p.product_id, p.product_name, p.brand, p.category
ORDER BY number_of_orders DESC, p.product_id;

-- Q08 | Sales by product category
SELECT p.category, SUM(i.quantity * i.price) AS total_sales
FROM cmpe138_project.order_items AS i
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
GROUP BY p.category
ORDER BY total_sales DESC, p.category;

-- Q09A | Category sales by day
SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.quantity * i.price) AS total_sales
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE p.category = @category
GROUP BY o.order_date
ORDER BY o.order_date;

-- Q09B | Product sales by day
SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.quantity * i.price) AS total_sales
FROM cmpe138_project.orders AS o
JOIN cmpe138_project.order_items AS i ON i.order_id = o.order_id
JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE p.product_id = @product_id
GROUP BY o.order_date
ORDER BY o.order_date;

-- Q10A | Delete an incorrect order's items
DELETE FROM cmpe138_project.order_items WHERE order_id = @order_id;

-- Q10B | Delete the incorrect order
DELETE FROM cmpe138_project.orders WHERE order_id = @order_id;

-- Q10C | Delete a confirmed unreferenced duplicate product
DELETE FROM cmpe138_project.products AS p
WHERE p.product_id = @new_product_id
AND NOT EXISTS (
  SELECT 1 FROM cmpe138_project.order_items AS i WHERE i.product_id = p.product_id
);

-- Q11 | Correct product information
UPDATE cmpe138_project.products
SET price = @new_price, product_name = @new_name, description = @new_description
WHERE product_id = @product_id;

-- Q12 | Add a catalog product
INSERT INTO cmpe138_project.products
  (product_id, product_name, brand, category, price, description, inventory_level, average_rating)
VALUES (@new_product_id, @new_name, 'Demo', @category, @new_price,
        @new_description, 10, 0.0);
