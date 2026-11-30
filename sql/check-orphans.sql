-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

-- AI disclosure: OpenAI Codex drafted logical-reference checks and declaration flags.
-- BigQuery exposes foreign-key names as table_name.constraint_name here.
SELECT 'orders.customer_id -> customers' AS foreign_key, COUNT(*) AS orphan_rows,
       EXISTS(SELECT 1 FROM cmpe138_project.INFORMATION_SCHEMA.TABLE_CONSTRAINTS
              WHERE constraint_name = 'orders.fk_orders_customer') AS declared
FROM cmpe138_project.orders AS o
LEFT JOIN cmpe138_project.customers AS c ON c.customer_id = o.customer_id
WHERE o.customer_id IS NOT NULL AND c.customer_id IS NULL
UNION ALL
SELECT 'order_items.order_id -> orders', COUNT(*),
       EXISTS(SELECT 1 FROM cmpe138_project.INFORMATION_SCHEMA.TABLE_CONSTRAINTS
              WHERE constraint_name = 'order_items.fk_items_order')
FROM cmpe138_project.order_items AS i
LEFT JOIN cmpe138_project.orders AS o ON o.order_id = i.order_id
WHERE i.order_id IS NOT NULL AND o.order_id IS NULL
UNION ALL
SELECT 'order_items.product_id -> products', COUNT(*),
       EXISTS(SELECT 1 FROM cmpe138_project.INFORMATION_SCHEMA.TABLE_CONSTRAINTS
              WHERE constraint_name = 'order_items.fk_items_product')
FROM cmpe138_project.order_items AS i
LEFT JOIN cmpe138_project.products AS p ON p.product_id = i.product_id
WHERE i.product_id IS NOT NULL AND p.product_id IS NULL;
