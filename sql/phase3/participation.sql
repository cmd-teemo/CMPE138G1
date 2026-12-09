SELECT 'orders.customer_id' AS role, COUNTIF(customer_id IS NULL) AS null_rows FROM cmpe138_project.orders
UNION ALL SELECT 'order_items.order_id', COUNTIF(order_id IS NULL) FROM cmpe138_project.order_items
UNION ALL SELECT 'order_items.product_id', COUNTIF(product_id IS NULL) FROM cmpe138_project.order_items
UNION ALL SELECT 'products.uri', COUNTIF(uri IS NULL) FROM cmpe138_project.products;
