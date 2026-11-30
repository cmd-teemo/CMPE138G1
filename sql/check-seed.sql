-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

WITH counts AS (
  SELECT 'customers' AS tbl,
         (SELECT COUNT(*) FROM cmpe138_project.customers) AS copy_rows,
         (SELECT COUNT(DISTINCT customer_id) FROM cmpe138_project.customers) AS distinct_keys,
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.customers`) AS source_rows
  UNION ALL
  SELECT 'orders',
         (SELECT COUNT(*) FROM cmpe138_project.orders),
         (SELECT COUNT(DISTINCT order_id) FROM cmpe138_project.orders),
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.orders`)
  UNION ALL
  SELECT 'order_items',
         (SELECT COUNT(*) FROM cmpe138_project.order_items),
         (SELECT COUNT(DISTINCT order_item_id) FROM cmpe138_project.order_items),
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.order_items`)
  UNION ALL
  SELECT 'products',
         (SELECT COUNT(*) FROM cmpe138_project.products),
         (SELECT COUNT(DISTINCT product_id) FROM cmpe138_project.products),
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.products`)
  UNION ALL
  SELECT 'product_images',
         (SELECT COUNT(*) FROM cmpe138_project.product_images),
         (SELECT COUNT(DISTINCT uri) FROM cmpe138_project.product_images),
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.product_images`)
  UNION ALL
  SELECT 'product_manuals',
         (SELECT COUNT(*) FROM cmpe138_project.product_manuals),
         (SELECT COUNT(DISTINCT uri) FROM cmpe138_project.product_manuals),
         (SELECT COUNT(*) FROM `bigquery-public-data.cymbal_pets.product_manuals`)
)
SELECT tbl, source_rows, copy_rows, distinct_keys,
       IF(copy_rows = source_rows, 'OK', 'MISMATCH') AS counts_match,
       IF(copy_rows = distinct_keys, 'unique', 'DUPLICATES') AS key_check
FROM counts
ORDER BY tbl;