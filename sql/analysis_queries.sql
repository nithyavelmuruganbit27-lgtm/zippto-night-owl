-- Zippto Night Owl | SQLite analysis queries
-- Run build_database.py first. Tables: clean_delivered_orders, post_launch_orders,
-- experiment_assignment, raw_orders_summary. Timestamp parsing and deduplication are
-- performed in Python before loading these analysis-ready tables.

-- Q1. Delivered orders after cleaning, all 16 weeks
SELECT COUNT(*) AS cleaned_delivered_orders
FROM clean_delivered_orders;

-- Q2. Net GMV by city since launch, ranked
SELECT city_clean AS city,
       ROUND(SUM(net_gmv), 2) AS net_gmv_inr
FROM post_launch_orders
GROUP BY city_clean
ORDER BY net_gmv_inr DESC;

-- Q3. Night order share since launch
SELECT ROUND(100.0 * SUM(CASE WHEN hour BETWEEN 0 AND 3 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_order_share_pct
FROM post_launch_orders;

-- Q4. AOV (gross GMV) for night and day
SELECT period, ROUND(AVG(gmv), 2) AS aov_inr
FROM post_launch_orders
GROUP BY period;

-- Q5. On-time delivery percentage for night and day
SELECT period,
       ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM post_launch_orders
GROUP BY period;

-- Q6. Contribution margin per order for night and day
-- store_cost_allocated includes the complete fixed night-store pool divided by all night orders.
SELECT period, ROUND(AVG(contribution_margin), 2) AS contribution_margin_per_order_inr
FROM post_launch_orders
GROUP BY period;

-- Q7. City with most negative night contribution margin per night order
SELECT city_clean AS city, ROUND(AVG(contribution_margin), 2) AS night_cm_per_order_inr
FROM post_launch_orders
WHERE period = 'Night'
GROUP BY city_clean
ORDER BY night_cm_per_order_inr ASC
LIMIT 1;

-- Q8. Night repeat rate: denominator is customers with >=1 night order
WITH night_customer_counts AS (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM post_launch_orders
  WHERE period = 'Night'
  GROUP BY customer_id
)
SELECT ROUND(100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0.0 END), 2) AS night_repeat_rate_pct
FROM night_customer_counts;

-- Q9. Refund rate (refunded GMV / gross GMV) for night and day
SELECT period, ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
FROM post_launch_orders
GROUP BY period;

-- Q10. Duplicate rows removed (captured from raw-to-clean row counts)
SELECT raw_rows - unique_order_ids AS duplicate_rows_removed
FROM raw_orders_summary;

-- Q11. Raw UTC rows (legacy_pos source rows)
SELECT utc_rows AS raw_utc_timestamp_rows
FROM raw_orders_summary;

-- Q12. Night orders per assigned user and relative lift
WITH user_night_orders AS (
  SELECT a.customer_id, a.experiment_group, COUNT(p.order_id) AS night_orders
  FROM experiment_assignment a
  LEFT JOIN post_launch_orders p
    ON p.customer_id = a.customer_id AND p.period = 'Night'
  GROUP BY a.customer_id, a.experiment_group
), group_rates AS (
  SELECT experiment_group, AVG(1.0 * night_orders) AS night_orders_per_assigned_user
  FROM user_night_orders
  GROUP BY experiment_group
)
SELECT experiment_group, night_orders_per_assigned_user,
       100.0 * (MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_assigned_user END) OVER () /
                MAX(CASE WHEN experiment_group='control' THEN night_orders_per_assigned_user END) OVER () - 1) AS lift_pct
FROM group_rates;

-- M4 experiment outcomes: conversion, frequency, AOV and margin per assigned user
WITH user_metrics AS (
  SELECT a.customer_id, a.experiment_group,
         COUNT(CASE WHEN p.period='Night' THEN p.order_id END) AS night_orders,
         SUM(CASE WHEN p.period='Night' THEN p.gmv ELSE 0 END) AS night_gmv,
         SUM(CASE WHEN p.period='Night' THEN p.contribution_margin ELSE 0 END) AS night_margin
  FROM experiment_assignment a
  LEFT JOIN post_launch_orders p ON p.customer_id=a.customer_id
  GROUP BY a.customer_id, a.experiment_group
)
SELECT experiment_group,
       COUNT(*) AS assigned_users,
       AVG(CASE WHEN night_orders>0 THEN 1.0 ELSE 0.0 END) AS night_conversion,
       AVG(1.0*night_orders) AS night_orders_per_assigned_user,
       SUM(night_gmv)*1.0/NULLIF(SUM(night_orders),0) AS night_aov,
       AVG(night_margin) AS night_margin_per_assigned_user
FROM user_metrics
GROUP BY experiment_group;

-- M2 required breakdown: contribution margin by city AND hour band
SELECT city_clean AS city, hour_band,
       COUNT(*) AS orders,
       ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
       ROUND(SUM(rider_cost), 2) AS rider_cost_inr,
       ROUND(SUM(packaging_cost), 2) AS packaging_cost_inr,
       ROUND(SUM(store_cost_allocated), 2) AS night_store_cost_inr,
       ROUND(AVG(contribution_margin), 2) AS contribution_margin_per_order_inr
FROM post_launch_orders
GROUP BY city_clean, hour_band
ORDER BY city_clean, hour_band;
