-- AI disclosure: OpenAI Codex drafted the retrospective checks; team review required.
-- A result with no violations is evidence about this snapshot, not proof of a rule.
-- SQL NULL is counted explicitly rather than silently ignored by COUNT(DISTINCT).
WITH subcategories AS (
  SELECT subcategory AS x, COUNT(*) AS rows_in_group,
    COUNT(DISTINCT TO_JSON_STRING(STRUCT(category AS y))) AS distinct_y
  FROM cmpe138_project.products GROUP BY subcategory
), cities AS (
  SELECT address_city AS x, COUNT(*) AS rows_in_group,
    COUNT(DISTINCT TO_JSON_STRING(STRUCT(address_state AS y))) AS distinct_y
  FROM cmpe138_project.customers GROUP BY address_city
), line_prices AS (
  SELECT order_id, product_id, COUNT(*) AS rows_in_group,
    COUNT(DISTINCT TO_JSON_STRING(STRUCT(price AS y))) AS distinct_y
  FROM cmpe138_project.order_items GROUP BY order_id, product_id
), object_versions AS (
  SELECT generation AS x, COUNT(*) AS rows_in_group,
    COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS y))) AS distinct_y
  FROM cmpe138_project.product_images GROUP BY generation
)
SELECT 'products: subcategory -> category' AS candidate_fd, COUNT(*) AS determinant_groups,
  COUNTIF(distinct_y > 1) AS violating_groups, MAX(distinct_y) AS max_distinct_y,
  COUNTIF(rows_in_group > 1) AS repeated_x_groups FROM subcategories
UNION ALL
SELECT 'customers: address_city -> address_state', COUNT(*), COUNTIF(distinct_y > 1),
  MAX(distinct_y), COUNTIF(rows_in_group > 1) FROM cities
UNION ALL
SELECT 'order_items: (order_id,product_id) -> price', COUNT(*), COUNTIF(distinct_y > 1),
  MAX(distinct_y), COUNTIF(rows_in_group > 1) FROM line_prices
UNION ALL
SELECT 'product_images: generation -> ref.version', COUNT(*), COUNTIF(distinct_y > 1),
  MAX(distinct_y), COUNTIF(rows_in_group > 1) FROM object_versions;
