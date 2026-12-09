-- AI disclosure: OpenAI Codex drafted these null-aware non-key FD checks.
SELECT 'products: uri -> image_ref.uri' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT uri, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(image_ref.uri AS dependent))) AS ys FROM cmpe138_project.products GROUP BY uri)
UNION ALL
SELECT 'products: image_ref.uri -> uri' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT image_ref.uri, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(uri AS dependent))) AS ys FROM cmpe138_project.products GROUP BY image_ref.uri)
UNION ALL
SELECT 'product_images: generation -> ref.version' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT generation, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS dependent))) AS ys FROM cmpe138_project.product_images GROUP BY generation)
UNION ALL
SELECT 'product_images: ref.version -> generation' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT ref.version, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(generation AS dependent))) AS ys FROM cmpe138_project.product_images GROUP BY ref.version)
UNION ALL
SELECT 'product_manuals: generation -> ref.version' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT generation, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS dependent))) AS ys FROM cmpe138_project.product_manuals GROUP BY generation)
UNION ALL
SELECT 'product_manuals: ref.version -> generation' AS dependency, COUNT(*) AS x_groups, COUNTIF(ys > 1) AS violating_groups, MAX(ys) AS max_distinct_y, COUNTIF(n > 1) AS repeated_x_groups FROM (SELECT ref.version, COUNT(*) AS n, COUNT(DISTINCT TO_JSON_STRING(STRUCT(generation AS dependent))) AS ys FROM cmpe138_project.product_manuals GROUP BY ref.version);
