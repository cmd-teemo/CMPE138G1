-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

-- AI disclosure: OpenAI Codex adapted the Phase 2 appendix for portable refreshes.
-- Ordinary stored snapshots, refreshed explicitly; not automatically maintained.

-- PAIRS | Refresh product-pair summary
CREATE OR REPLACE TABLE cmpe138_project.pc_product_pairs
CLUSTER BY product_id AS
SELECT i1.product_id, i2.product_id AS related_product_id,
       COUNT(DISTINCT i1.order_id) AS orders_purchased_together
FROM cmpe138_project.order_items AS i1
JOIN cmpe138_project.order_items AS i2
  ON i2.order_id = i1.order_id AND i2.product_id <> i1.product_id
GROUP BY i1.product_id, i2.product_id;

-- PROFILES | Refresh customer purchase profiles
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
