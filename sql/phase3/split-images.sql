-- AI disclosure: OpenAI Codex drafted this isolated decomposition experiment.
-- No application table is replaced. Nullable/repeated values are preserved.
CREATE OR REPLACE TABLE cmpe138_project.p3_image_core AS
SELECT uri, generation, content_type, size, md5_hash, updated,
  ref.uri AS ref_uri, ref.authorizer AS ref_authorizer, ref.details AS ref_details
FROM cmpe138_project.product_images;
CREATE OR REPLACE TABLE cmpe138_project.p3_image_versions AS
SELECT DISTINCT generation, ref.version AS ref_version
FROM cmpe138_project.product_images;
CREATE OR REPLACE TABLE cmpe138_project.p3_image_metadata AS
SELECT uri, pos, m.name, m.value
FROM cmpe138_project.product_images, UNNEST(metadata) AS m WITH OFFSET AS pos;
