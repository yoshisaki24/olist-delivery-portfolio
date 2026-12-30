-- Grain: one order; child tables are reduced before joining.
DROP TABLE IF EXISTS order_fact;
CREATE TABLE order_fact AS
WITH item_totals AS (
  SELECT order_id, SUM(CAST(price AS REAL)) AS item_value,
         SUM(CAST(freight_value AS REAL)) AS freight_value
  FROM items GROUP BY order_id
), payment_totals AS (
  SELECT order_id, SUM(CAST(payment_value AS REAL)) AS payment_value
  FROM payments GROUP BY order_id
), review_totals AS (
  SELECT order_id, COUNT(*) AS review_count, AVG(CAST(review_score AS REAL)) AS review_score
  FROM reviews WHERE review_score BETWEEN '1' AND '5' GROUP BY order_id
)
SELECT o.order_id, substr(o.order_purchase_timestamp,1,7) AS purchase_month,
       COALESCE(NULLIF(c.customer_state,''),'Unknown') AS state, o.order_status,
       o.order_purchase_timestamp AS purchased_at, o.order_delivered_customer_date AS delivered_at,
       o.order_estimated_delivery_date AS estimated_at,
       CASE WHEN o.order_status='delivered' AND NULLIF(o.order_delivered_customer_date,'') IS NOT NULL THEN 1 ELSE 0 END AS delivered,
       CASE WHEN o.order_status='delivered' AND NULLIF(o.order_delivered_customer_date,'') IS NOT NULL AND NULLIF(o.order_estimated_delivery_date,'') IS NOT NULL THEN 1 ELSE 0 END AS eligible,
       CASE WHEN o.order_status='delivered' AND NULLIF(o.order_delivered_customer_date,'') IS NOT NULL AND NULLIF(o.order_estimated_delivery_date,'') IS NOT NULL THEN CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END END AS late,
       CASE WHEN julianday(o.order_delivered_customer_date)>=julianday(o.order_purchase_timestamp) THEN julianday(o.order_delivered_customer_date)-julianday(o.order_purchase_timestamp) END AS delivery_days,
       r.review_count, r.review_score, i.item_value, i.freight_value, p.payment_value
FROM orders o LEFT JOIN customers c ON c.customer_id=o.customer_id
LEFT JOIN item_totals i ON i.order_id=o.order_id
LEFT JOIN payment_totals p ON p.order_id=o.order_id
LEFT JOIN review_totals r ON r.order_id=o.order_id;
CREATE INDEX IF NOT EXISTS idx_fact_order ON order_fact(order_id);
DROP TABLE IF EXISTS order_category;
CREATE TABLE order_category AS
SELECT DISTINCT i.order_id, COALESCE(NULLIF(t.product_category_name_english,''),NULLIF(p.product_category_name,''),'Unknown') AS category
FROM items i LEFT JOIN products p ON p.product_id=i.product_id
LEFT JOIN translation t ON t.product_category_name=p.product_category_name;
CREATE INDEX IF NOT EXISTS idx_category_order ON order_category(order_id);
