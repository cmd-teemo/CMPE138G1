-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

-- AI disclosure: OpenAI Codex drafted optimistic edit protection.
-- Conflicting transactions surface an error; never blindly retry an old edit.
BEGIN TRANSACTION;
ASSERT (SELECT COUNT(*) FROM cmpe138_project.products WHERE product_id = @product_id) = 1
  AS 'Product missing or duplicate key; reload before editing';
UPDATE cmpe138_project.products
SET price = @new_price, product_name = @new_name, description = @new_description
WHERE product_id = @product_id
  AND price IS NOT DISTINCT FROM @expected_price
  AND product_name IS NOT DISTINCT FROM @expected_name
  AND description IS NOT DISTINCT FROM @expected_description;
ASSERT @@row_count = 1 AS 'Product changed since loading; reload and review';
COMMIT TRANSACTION;
SELECT product_id, product_name, price, description
FROM cmpe138_project.products WHERE product_id = @product_id;
