-- BEGIN TEAM AI DISCLOSURE (report Part E3)
-- Verified context for that paragraph: this session used OpenAI Codex for application/SQL
-- repairs, measurement tooling and verification, and report drafting/assembly. Existing
-- SQL headers disclose the known current Codex assistance. Gemini was used for BigQuery
-- lookup and tutorials.
-- END TEAM AI DISCLOSURE

-- AI disclosure: OpenAI Codex adapted the Phase 2 appendix.
-- All unlisted IDs use sql/workload.sql unchanged. Refresh summaries before comparing.

-- Q03 | Purchase recommendations using stored customer profiles
SELECT p.product_id, p.product_name, p.brand, p.category,
       p.price, p.average_rating, p.description
FROM cmpe138_project.pc_customer_profiles AS cp
CROSS JOIN cmpe138_project.products AS p
WHERE cp.customer_id = @customer_id
  AND p.category IN UNNEST(cp.purchased_categories)
  AND NOT EXISTS (
    SELECT 1 FROM UNNEST(cp.purchased_product_ids) AS prior_id
    WHERE prior_id = p.product_id
  )
ORDER BY p.average_rating DESC, p.price, p.product_id;

-- Q05 | Co-purchases using stored product pairs
SELECT p.product_id, p.product_name, p.brand, p.category, pp.orders_purchased_together
FROM cmpe138_project.pc_product_pairs AS pp
JOIN cmpe138_project.products AS p ON p.product_id = pp.related_product_id
WHERE pp.product_id = @product_id
ORDER BY pp.orders_purchased_together DESC, p.product_id;
