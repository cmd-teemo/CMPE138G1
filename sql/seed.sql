-- CMPE 138 - Cymbal Pets seed script
-- Runs in whatever project is your default. Safe to run repeatedly.

CREATE SCHEMA IF NOT EXISTS cmpe138_project OPTIONS (location = 'US');

-- 0. Drop FKs from a previous run
ALTER TABLE IF EXISTS cmpe138_project.orders      DROP CONSTRAINT IF EXISTS fk_orders_customer;
ALTER TABLE IF EXISTS cmpe138_project.order_items DROP CONSTRAINT IF EXISTS fk_items_order;
ALTER TABLE IF EXISTS cmpe138_project.order_items DROP CONSTRAINT IF EXISTS fk_items_product;

-- 1. Copy the slice (explicit columns on the large tables)
CREATE OR REPLACE TABLE cmpe138_project.customers AS
SELECT customer_id, first_name, last_name, address_city, address_state, loyalty_member
FROM `bigquery-public-data.cymbal_pets.customers`;

CREATE OR REPLACE TABLE cmpe138_project.orders AS
SELECT order_id, customer_id, store_id, order_date, order_type, payment_method
FROM `bigquery-public-data.cymbal_pets.orders`;

CREATE OR REPLACE TABLE cmpe138_project.order_items AS
SELECT order_item_id, order_id, product_id, quantity, price
FROM `bigquery-public-data.cymbal_pets.order_items`;

CREATE OR REPLACE TABLE cmpe138_project.products        AS SELECT * FROM `bigquery-public-data.cymbal_pets.products`;
CREATE OR REPLACE TABLE cmpe138_project.product_images  AS SELECT * FROM `bigquery-public-data.cymbal_pets.product_images`;
CREATE OR REPLACE TABLE cmpe138_project.product_manuals AS SELECT * FROM `bigquery-public-data.cymbal_pets.product_manuals`;

-- 2. Primary keys
ALTER TABLE cmpe138_project.customers       ADD PRIMARY KEY (customer_id)   NOT ENFORCED;
ALTER TABLE cmpe138_project.products        ADD PRIMARY KEY (product_id)    NOT ENFORCED;
ALTER TABLE cmpe138_project.orders          ADD PRIMARY KEY (order_id)      NOT ENFORCED;
ALTER TABLE cmpe138_project.order_items     ADD PRIMARY KEY (order_item_id) NOT ENFORCED;
ALTER TABLE cmpe138_project.product_images  ADD PRIMARY KEY (uri)           NOT ENFORCED;
ALTER TABLE cmpe138_project.product_manuals ADD PRIMARY KEY (uri)           NOT ENFORCED;

-- 3. Foreign keys
ALTER TABLE cmpe138_project.orders
  ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
  REFERENCES cmpe138_project.customers(customer_id) NOT ENFORCED;
ALTER TABLE cmpe138_project.order_items
  ADD CONSTRAINT fk_items_order FOREIGN KEY (order_id)
  REFERENCES cmpe138_project.orders(order_id) NOT ENFORCED;
ALTER TABLE cmpe138_project.order_items
  ADD CONSTRAINT fk_items_product FOREIGN KEY (product_id)
  REFERENCES cmpe138_project.products(product_id) NOT ENFORCED;