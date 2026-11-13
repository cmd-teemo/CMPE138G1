

-- Query 1: What products have I purchased previously?
-- User: Customer

SELECT c.customer_id, o.order_id, o.order_date, o.store_id, p.product_name, i.quantity, i.price
FROM `bigquery-public-data.cymbal_pets.customers` AS c
JOIN `bigquery-public-data.cymbal_pets.orders` AS o
ON c.customer_id = o.customer_id
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i
ON o.order_id = i.order_id
JOIN `bigquery-public-data.cymbal_pets.products` AS p
ON i.product_id = p.product_id
	-- Specify CUSTOMER_ID for demo. Ex: 8037
WHERE c.customer_id = 8037
ORDER BY o.order_date DESC;



-- Query 2: What products are recommended for my pet, based on my budget?
-- User: Customer

SELECT p.product_id, p.product_name, p.brand, p.category, p.price, p.average_rating, p.description
	FROM `bigquery-public-data.cymbal_pets.products` AS p
-- When more products are added with a specified animal_type, replace IS NULL with = ANIMAL_TYPE for demo. Ex: = Dog
	WHERE p.animal_type IS NULL
	-- Specify BUDGET_AMOUNT for demo, Ex: 10.00
AND p.price <= 10.00
	AND p.inventory_level > 0
	ORDER BY p.average_rating DESC, p.price ASC;



-- Query 3: What products are recommended for my pet, based on my purchase history?
-- User: Customer

SELECT p.product_id, p.product_name, p.brand, p.category, p.price, p.average_rating, p.description
FROM `bigquery-public-data.cymbal_pets.products` AS p
-- When more products are added with a specified animal_type, replace IS NULL with = ANIMAL_TYPE for demo. Ex: = Dog
WHERE p.animal_type IS NULL
AND p.category IN
(SELECT DISTINCT p2.category FROM `bigquery-public-data.cymbal_pets.customers` AS c2
JOIN `bigquery-public-data.cymbal_pets.orders` AS o2
ON c2.customer_id = o2.customer_id
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i2
ON o2.order_id = i2.order_id
JOIN `bigquery-public-data.cymbal_pets.products` AS p2
ON i2.product_id = p2.product_id
-- Specify CUSTOMER_ID for demo. Ex: 8037
WHERE c2.customer_id = 8037)
AND NOT EXISTS
(SELECT 1 FROM `bigquery-public-data.cymbal_pets.orders` AS o
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i
ON o.order_id = i.order_id
-- Specify CUSTOMER_ID for demo. Ex: 8037
WHERE o.customer_id = 8037
AND i.product_id = p.product_id)
ORDER BY p.average_rating DESC, p.price ASC;



-- Query 4: What are brands that make the highest-rated products of a specific category?
-- User: Customer

SELECT p.brand, MAX(p.average_rating) AS highest_rating
FROM `bigquery-public-data.cymbal_pets.products` AS p
-- When more products are added with a specified animal_type, replace IS NULL with = ANIMAL_TYPE for demo. Ex: = Dog
WHERE p.animal_type IS NULL
-- Specify CATEGORY_TYPE for demo between the quotes.Ex: 'Food' or 'Accessories'
AND p.category = 'Food'
GROUP BY p.brand
ORDER BY highest_rating DESC;



-- Query 5: (CHALLENGE) Which products are most frequently purchased together with the product I’m planning to buy?
-- User: Customer

SELECT p2.product_id, p2.product_name, p2.brand, p2.category, COUNT(DISTINCT i2.order_id) AS orders_purchased_together
FROM `bigquery-public-data.cymbal_pets.order_items` AS i1
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i2
ON i1.order_id = i2.order_id
AND NOT (i1.product_id = i2.product_id)
JOIN `bigquery-public-data.cymbal_pets.products` AS p2
ON i2.product_id = p2.product_id
-- Specify PRODUCT_ID for demo . Ex: 91
WHERE i1.product_id = 91
GROUP BY p2.product_id, p2.product_name, p2.brand, p2.category
ORDER BY orders_purchased_together DESC;



-- Query 6: (CHALLENGE) What are popular products for my pet, based on other customers who purchased a particular category of product?
-- User: Customer

SELECT p.product_id, p.product_name, p.brand, p.category, p.average_rating, COUNT(DISTINCT o.customer_id) AS customers_purchased, SUM(i.quantity) AS total_purchased
	FROM `bigquery-public-data.cymbal_pets.orders` AS o
	JOIN `bigquery-public-data.cymbal_pets.order_items` AS i
	ON o.order_id = i.order_id
	JOIN `bigquery-public-data.cymbal_pets.products` AS p
	ON i.product_id = p.product_id
-- When more products are added with a specified animal_type, replace IS NULL with = ANIMAL_TYPE for demo. Ex: = Dog
	WHERE p.animal_type IS NULL
AND o.customer_id IN
(SELECT DISTINCT o2.customer_id FROM `bigquery-public-data.cymbal_pets.orders` AS o2
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i2
ON o2.order_id = i2.order_id
JOIN `bigquery-public-data.cymbal_pets.products` AS p2
ON i2.product_id = p2.product_id
-- Specify CATEGORY_TYPE for demo between the quotes. Ex: 'Food' or 'Accessories'
WHERE p2.category ='Accessories')
GROUP BY p.product_id, p.product_name, p.brand, p.category, p.average_rating
ORDER BY customers_purchased DESC, total_purchased DESC;



-- Query 7: Which products are the most frequently purchased overall?
-- User: Manager

SELECT p.product_id, p.product_name, p.brand, p.category, COUNT(DISTINCT i.order_id) AS number_of_orders
FROM `bigquery-public-data.cymbal_pets.order_items` AS i
JOIN `bigquery-public-data.cymbal_pets.products` AS p
ON i.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.brand, p.category
ORDER BY number_of_orders DESC;



-- Query 8: Which product categories produced the most amount of sales?
-- User: Manager

SELECT p.category, SUM(i.quantity * i.price) AS total_sales
FROM `bigquery-public-data.cymbal_pets.order_items` AS i
JOIN `bigquery-public-data.cymbal_pets.products` AS p
ON i.product_id = p.product_id
GROUP BY p.category
ORDER BY total_sales DESC;



-- Query 9A: How have sales of a particular product changed over time?
-- User: Manager

SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.quantity * i.price) AS total_sales
FROM `bigquery-public-data.cymbal_pets.orders` AS o
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i
ON o.order_id = i.order_id
JOIN `bigquery-public-data.cymbal_pets.products` AS p
ON i.product_id = p.product_id
-- Specify CATEGORY_TYPE for demo between the quotes. Ex: 'Food' or 'Accessories'
WHERE p.category = 'Food'
GROUP BY o.order_date
ORDER BY o.order_date;


-- Query 9B: How have sales of a particular category changed over time?
-- User: Manager

SELECT o.order_date, SUM(i.quantity) AS units_sold, SUM(i.quantity * i.price) AS total_sales
FROM `bigquery-public-data.cymbal_pets.orders` AS o
JOIN `bigquery-public-data.cymbal_pets.order_items` AS i
ON o.order_id = i.order_id
JOIN `bigquery-public-data.cymbal_pets.products` AS p
ON i.product_id = p.product_id
-- Specify PRODUCT_ID for demo . Ex: 91
WHERE p.product_id = 91
GROUP BY o.order_date
ORDER BY o.order_date;



-- Query 10: (DATA CHANGE) How can I remove incorrect orders and duplicate products?
-- User: Manager

-- Specify ORDER_ID for demo . Ex: 16709
DELETE FROM `bigquery-public-data.cymbal_pets.order_items` WHERE order_id = 16709;
-- Specify ORDER_ID for demo . Ex: 16709
DELETE FROM `bigquery-public-data.cymbal_pets.orders` WHERE order_id = 16709;
-- Specify PRODUCT_ID for demo . Ex: 91
DELETE FROM `bigquery-public-data.cymbal_pets.products` WHERE product_id = 91;



-- Query 11: (DATA CHANGE) How can the price/product information for an existing product be corrected?
-- User: Manager

UPDATE `bigquery-public-data.cymbal_pets.products`
SET
	-- Specify NEW_PRICE for demo . Ex: 29.99
price = 29.99,
-- Specify NEW_PRODUCT_NAME for demo . Ex: 'Dog Bowl'
	product_name = 'Dog Bowl',
	-- Specify NEW_DESCRIPTION for demo . Ex: 'Special and one-of-a-kind'
	description = 'Special and one-of-a-kind'
-- Specify PRODUCT_ID for demo . Ex: 91
WHERE product_id = 91;



-- Query 12: (DATA CHANGE) How can a new product be added to the product catalog/database?
-- User: Manager

INSERT INTO `bigquery-public-data.cymbal_pets.products`
(product_id, product_name, brand, category, subcategory, animal_type, search_keywords, price, description, inventory_levels, supplier_id, average_rating)
VALUES (12345, 'Dog Chow', 'Subway', 'Food', NULL, 'Dog', NULL, NULL, 10000, 'Bob’s Delivery', 2.6);


