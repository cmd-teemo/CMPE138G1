-- AI disclosure: OpenAI Codex drafted these checks. Keys remain unenforced.
SELECT 'key:customers' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT customer_id FROM cmpe138_project.customers GROUP BY customer_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:customers', 'null_rows', COUNTIF(customer_id IS NULL) FROM cmpe138_project.customers
UNION ALL
SELECT 'key:orders' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT order_id FROM cmpe138_project.orders GROUP BY order_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:orders', 'null_rows', COUNTIF(order_id IS NULL) FROM cmpe138_project.orders
UNION ALL
SELECT 'key:order_items' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT order_item_id FROM cmpe138_project.order_items GROUP BY order_item_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:order_items', 'null_rows', COUNTIF(order_item_id IS NULL) FROM cmpe138_project.order_items
UNION ALL
SELECT 'key:products' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT product_id FROM cmpe138_project.products GROUP BY product_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:products', 'null_rows', COUNTIF(product_id IS NULL) FROM cmpe138_project.products
UNION ALL
SELECT 'key:product_images' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT uri FROM cmpe138_project.product_images GROUP BY uri HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:product_images', 'null_rows', COUNTIF(uri IS NULL) FROM cmpe138_project.product_images
UNION ALL
SELECT 'key:product_manuals' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT uri FROM cmpe138_project.product_manuals GROUP BY uri HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:product_manuals', 'null_rows', COUNTIF(uri IS NULL) FROM cmpe138_project.product_manuals
UNION ALL
SELECT 'key:pc_product_pairs' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT product_id, related_product_id FROM cmpe138_project.pc_product_pairs GROUP BY product_id, related_product_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:pc_product_pairs', 'null_rows', COUNTIF(product_id IS NULL OR related_product_id IS NULL) FROM cmpe138_project.pc_product_pairs
UNION ALL
SELECT 'key:pc_customer_profiles' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT customer_id FROM cmpe138_project.pc_customer_profiles GROUP BY customer_id HAVING COUNT(*) > 1)
UNION ALL
SELECT 'key:pc_customer_profiles', 'null_rows', COUNTIF(customer_id IS NULL) FROM cmpe138_project.pc_customer_profiles
UNION ALL
SELECT 'alternate_key:product_images.ref.uri', 'duplicate_groups', COUNT(*) FROM (SELECT ref.uri FROM cmpe138_project.product_images GROUP BY ref.uri HAVING COUNT(*) > 1)
UNION ALL
SELECT 'alternate_key:product_images.ref.uri', 'null_rows', COUNTIF(ref.uri IS NULL) FROM cmpe138_project.product_images
UNION ALL
SELECT 'alternate_key:product_manuals.ref.uri', 'duplicate_groups', COUNT(*) FROM (SELECT ref.uri FROM cmpe138_project.product_manuals GROUP BY ref.uri HAVING COUNT(*) > 1)
UNION ALL
SELECT 'alternate_key:product_manuals.ref.uri', 'null_rows', COUNTIF(ref.uri IS NULL) FROM cmpe138_project.product_manuals
UNION ALL
SELECT 'fk:orders.customer_id->customers', 'orphan_rows', COUNT(*) FROM cmpe138_project.orders c WHERE c.customer_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.customers p WHERE p.customer_id=c.customer_id)
UNION ALL
SELECT 'fk:order_items.order_id->orders', 'orphan_rows', COUNT(*) FROM cmpe138_project.order_items c WHERE c.order_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.orders p WHERE p.order_id=c.order_id)
UNION ALL
SELECT 'fk:order_items.product_id->products', 'orphan_rows', COUNT(*) FROM cmpe138_project.order_items c WHERE c.product_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.products p WHERE p.product_id=c.product_id)
UNION ALL
SELECT 'fk:pc_product_pairs.product_id->products', 'orphan_rows', COUNT(*) FROM cmpe138_project.pc_product_pairs c WHERE c.product_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.products p WHERE p.product_id=c.product_id)
UNION ALL
SELECT 'fk:pc_product_pairs.related_product_id->products', 'orphan_rows', COUNT(*) FROM cmpe138_project.pc_product_pairs c WHERE c.related_product_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.products p WHERE p.product_id=c.related_product_id)
UNION ALL
SELECT 'fk:pc_customer_profiles.customer_id->customers', 'orphan_rows', COUNT(*) FROM cmpe138_project.pc_customer_profiles c WHERE c.customer_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.customers p WHERE p.customer_id=c.customer_id)
UNION ALL
SELECT 'fk:products.uri->product_images', 'orphan_rows', COUNT(*) FROM cmpe138_project.products c WHERE c.uri IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.product_images p WHERE p.uri=c.uri)
UNION ALL
SELECT 'fk:profiles.purchased_product_ids->products', 'orphan_elements', COUNT(*) FROM cmpe138_project.pc_customer_profiles c, UNNEST(c.purchased_product_ids) AS purchased_id WHERE NOT EXISTS (SELECT 1 FROM cmpe138_project.products p WHERE p.product_id=purchased_id)
UNION ALL
SELECT 'fd:product_images.generation->ref.version', 'violating_groups', COUNT(*) FROM (SELECT generation, COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS y))) AS ys FROM cmpe138_project.product_images GROUP BY generation HAVING ys > 1)
UNION ALL
SELECT 'fd:product_images.ref.version->generation', 'violating_groups', COUNT(*) FROM (SELECT ref.version, COUNT(DISTINCT TO_JSON_STRING(STRUCT(generation AS y))) AS ys FROM cmpe138_project.product_images GROUP BY ref.version HAVING ys > 1)
UNION ALL
SELECT 'alias_rule:product_images', 'inconsistent_rows', COUNTIF(ref IS NULL OR generation IS NULL OR ref.uri IS DISTINCT FROM uri OR ref.version IS DISTINCT FROM CAST(generation AS STRING)) FROM cmpe138_project.product_images
UNION ALL
SELECT 'fd:product_manuals.generation->ref.version', 'violating_groups', COUNT(*) FROM (SELECT generation, COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS y))) AS ys FROM cmpe138_project.product_manuals GROUP BY generation HAVING ys > 1)
UNION ALL
SELECT 'fd:product_manuals.ref.version->generation', 'violating_groups', COUNT(*) FROM (SELECT ref.version, COUNT(DISTINCT TO_JSON_STRING(STRUCT(generation AS y))) AS ys FROM cmpe138_project.product_manuals GROUP BY ref.version HAVING ys > 1)
UNION ALL
SELECT 'alias_rule:product_manuals', 'inconsistent_rows', COUNTIF(ref IS NULL OR generation IS NULL OR ref.uri IS DISTINCT FROM uri OR ref.version IS DISTINCT FROM CAST(generation AS STRING)) FROM cmpe138_project.product_manuals
UNION ALL
SELECT 'fd:products.uri->image_ref.uri', 'violating_groups', COUNT(*) FROM (SELECT uri, COUNT(DISTINCT TO_JSON_STRING(STRUCT(image_ref.uri AS y))) AS ys FROM cmpe138_project.products GROUP BY uri HAVING ys > 1)
UNION ALL
SELECT 'fd:products.image_ref.uri->uri', 'violating_groups', COUNT(*) FROM (SELECT image_ref.uri, COUNT(DISTINCT TO_JSON_STRING(STRUCT(uri AS y))) AS ys FROM cmpe138_project.products GROUP BY image_ref.uri HAVING ys > 1)
ORDER BY check_name, kind;
