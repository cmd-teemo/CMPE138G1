SELECT 'product_images' AS t, COUNT(*) AS n,
COUNTIF(generation IS NULL) AS null_generations, COUNTIF(ref IS NULL) AS null_refs,
COUNTIF(ref.version IS DISTINCT FROM CAST(generation AS STRING)) AS version_mismatches,
COUNTIF(ref.uri IS DISTINCT FROM uri) AS uri_mismatches,
SUM(ARRAY_LENGTH(metadata)) AS metadata_entries FROM cmpe138_project.product_images
UNION ALL SELECT 'product_manuals', COUNT(*), COUNTIF(generation IS NULL), COUNTIF(ref IS NULL),
COUNTIF(ref.version IS DISTINCT FROM CAST(generation AS STRING)), COUNTIF(ref.uri IS DISTINCT FROM uri),
SUM(ARRAY_LENGTH(metadata)) FROM cmpe138_project.product_manuals
UNION ALL SELECT 'products', COUNT(*), 0, COUNTIF(image_ref IS NULL), 0,
COUNTIF(image_ref.uri IS DISTINCT FROM uri), SUM(ARRAY_LENGTH(search_keywords)) FROM cmpe138_project.products;
