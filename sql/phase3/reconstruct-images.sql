-- AI disclosure: OpenAI Codex drafted the lossless reconstruction query.
WITH m AS (
  SELECT uri, ARRAY_AGG(STRUCT(name, value) ORDER BY pos) AS metadata
  FROM cmpe138_project.p3_image_metadata GROUP BY uri
)
SELECT c.uri, c.generation, c.content_type, c.size, c.md5_hash, c.updated,
  IFNULL(m.metadata, ARRAY<STRUCT<name STRING, value STRING>>[]) AS metadata,
  STRUCT(c.ref_uri AS uri, v.ref_version AS version,
         c.ref_authorizer AS authorizer, c.ref_details AS details) AS ref
FROM cmpe138_project.p3_image_core c
JOIN cmpe138_project.p3_image_versions v USING (generation)
LEFT JOIN m ON m.uri = c.uri
