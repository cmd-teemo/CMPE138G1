-- AI disclosure: OpenAI Codex drafted atomic child-and-parent deletion.
BEGIN TRANSACTION;
ASSERT (SELECT COUNT(*) FROM cmpe138_project.orders WHERE order_id = @order_id) = 1
  AS 'Order missing or duplicate key; reload before deleting';
DELETE FROM cmpe138_project.order_items WHERE order_id = @order_id;
DELETE FROM cmpe138_project.orders WHERE order_id = @order_id;
ASSERT @@row_count = 1 AS 'Order changed; reload before deleting';
COMMIT TRANSACTION;
SELECT @order_id AS deleted_order_id;
