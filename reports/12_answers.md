# Zippto Night Owl — 12 business answers

All metrics use cleaned, delivered orders; timestamps are IST; post-launch means 28 Sep 2026 onward. Queries are executable against `zippto_analysis.db` after `python build_database.py`. Full query set: `sql/analysis_queries.sql`.

## Q1. Cleaned delivered orders, all 16 weeks
**Answer:** 316981
**Query:**
```sql
SELECT COUNT(*) FROM clean_delivered_orders;
```

## Q2. Net GMV by city since launch (ranked)
**Answer:** Bengaluru: 32,123,771.74; Mumbai: 29,164,027.49; Gurugram: 17,017,372.66; Hyderabad: 16,815,852.52
**Query:**
```sql
SELECT city_clean AS city, ROUND(SUM(net_gmv),2) AS net_gmv_inr FROM post_launch_orders GROUP BY city_clean ORDER BY net_gmv_inr DESC;
```

## Q3. Night orders share since launch (%)
**Answer:** 16.890390615106547
**Query:**
```sql
SELECT ROUND(100.0*SUM(CASE WHEN hour BETWEEN 0 AND 3 THEN 1 ELSE 0 END)/COUNT(*),2) FROM post_launch_orders;
```

## Q4. AOV night / day (GMV)
**Answer:** Night: 475.08; Day: 575.30
**Query:**
```sql
SELECT period, ROUND(AVG(gmv),2) FROM post_launch_orders GROUP BY period;
```

## Q5. On-time % night / day
**Answer:** Night: 80.31; Day: 66.58
**Query:**
```sql
SELECT period, ROUND(100.0*AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END),2) FROM post_launch_orders GROUP BY period;
```

## Q6. Contribution margin per order night / day
**Answer:** Night: -24.36; Day: 94.88
**Query:**
```sql
SELECT period, ROUND(AVG(contribution_margin),2) FROM post_launch_orders GROUP BY period;
```

## Q7. City with most negative night contribution margin/order
**Answer:** Hyderabad
**Query:**
```sql
SELECT city_clean, ROUND(AVG(contribution_margin),2) FROM post_launch_orders WHERE period='Night' GROUP BY city_clean ORDER BY 2 ASC LIMIT 1;
```

## Q8. Night repeat rate (%)
**Answer:** 85.71587867975022
**Query:**
```sql
WITH night_customer_counts AS (SELECT customer_id, COUNT(*) AS night_orders FROM post_launch_orders WHERE period='Night' GROUP BY customer_id) SELECT ROUND(100.0*AVG(CASE WHEN night_orders>=2 THEN 1.0 ELSE 0.0 END),2) FROM night_customer_counts;
```

## Q9. Refund rate night / day (%)
**Answer:** Night: 2.72; Day: 1.81
**Query:**
```sql
SELECT period, ROUND(100.0*SUM(refund_gmv)/SUM(gmv),2) FROM post_launch_orders GROUP BY period;
```

## Q10. Duplicate order rows removed
**Answer:** 3702
**Query:**
```sql
SELECT raw_rows-unique_order_ids FROM raw_orders_summary;
```

## Q11. Raw rows with UTC timestamps
**Answer:** 102224
**Query:**
```sql
SELECT utc_rows FROM raw_orders_summary;
```

## Q12. Night orders per assigned user; lift
**Answer:** free_delivery: 0.75; control: 0.65; lift_pct: 14.85
**Query:**
```sql
WITH user_night_orders AS (
  SELECT a.customer_id,a.experiment_group,COUNT(p.order_id) AS night_orders
  FROM experiment_assignment a LEFT JOIN post_launch_orders p
    ON p.customer_id=a.customer_id AND p.period='Night'
  GROUP BY a.customer_id,a.experiment_group
), group_rates AS (
  SELECT experiment_group,AVG(1.0*night_orders) AS night_orders_per_assigned_user
  FROM user_night_orders GROUP BY experiment_group
)
SELECT experiment_group,night_orders_per_assigned_user,
  100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_assigned_user END) OVER () /
         MAX(CASE WHEN experiment_group='control' THEN night_orders_per_assigned_user END) OVER ()-1) AS lift_pct
FROM group_rates;
```
