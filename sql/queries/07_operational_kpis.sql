-- ===========================================================================
-- FreshIQ | Operational KPIs & Executive Summary
-- ===========================================================================

-- @query: business_health_scorecard
-- @question: One number for the weekly leadership meeting, plus its components.
SELECT * FROM vw_business_health;

-- @query: executive_kpi_summary
-- @question: The headline numbers on one row.
SELECT
    (SELECT COUNT(*) FROM fact_inventory_batch)                  AS total_batches,
    (SELECT COUNT(*) FROM fact_order_line)                       AS total_orders,
    (SELECT COUNT(*) FROM dim_supplier WHERE is_inactive = 0)    AS active_suppliers,
    (SELECT COUNT(*) FROM dim_customer WHERE is_dormant  = 0)    AS active_customers,
    (SELECT ROUND(SUM(estimated_revenue), 2)    FROM fact_inventory_batch)
                                                                 AS estimated_revenue,
    (SELECT ROUND(SUM(estimated_waste_cost), 2) FROM fact_inventory_batch)
                                                                 AS estimated_waste_cost,
    (SELECT ROUND(SUM(estimated_lost_revenue), 2) FROM fact_inventory_batch)
                                                                 AS estimated_lost_revenue,
    (SELECT ROUND(100.0 * SUM(is_fulfilled) / COUNT(*), 2)
     FROM fact_order_line o JOIN dim_order_status s ON s.status_key = o.status_key)
                                                                 AS fill_rate_pct;

-- @query: fulfilment_funnel
-- @question: Where do orders drop out?
SELECT
    st.status_name,
    COUNT(*)                                            AS orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_of_orders,
    ROUND(SUM(o.allocated_quantity), 2)                 AS units,
    ROUND(SUM(o.estimated_line_revenue), 2)             AS estimated_revenue
FROM fact_order_line o
JOIN dim_order_status st ON st.status_key = o.status_key
GROUP BY st.status_name
ORDER BY orders DESC;

-- @query: action_queue
-- @question: What needs doing, ordered by urgency and value?
-- The operational to-do list, straight out of the model.
SELECT
    b.reorder_recommendation,
    COUNT(*)                                  AS batches,
    ROUND(SUM(b.inventory_remaining), 0)      AS units_involved,
    ROUND(SUM(b.inventory_remaining * p.unit_cost_inr), 2) AS estimated_value,
    ROUND(AVG(b.waste_risk_score), 2)         AS avg_waste_risk
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
WHERE b.requires_action = 1
GROUP BY b.reorder_recommendation
ORDER BY estimated_value DESC;

-- @query: dark_store_performance
-- @question: Which dark stores are performing best?
SELECT
    l.dark_store,
    l.zone,
    l.region,
    COUNT(*)                                     AS batches,
    SUM(b.quantity_units)                        AS units_held,
    ROUND(100.0 * SUM(b.quantity_fulfilled)
          / NULLIF(SUM(b.quantity_units), 0), 2) AS sell_through_pct,
    ROUND(100.0 * SUM(b.is_dead_stock) / COUNT(*), 2) AS dead_stock_rate_pct,
    ROUND(SUM(b.estimated_revenue), 2)           AS estimated_revenue,
    ROUND(SUM(b.estimated_waste_cost), 2)        AS estimated_waste_cost,
    RANK() OVER (ORDER BY SUM(b.estimated_revenue) DESC) AS revenue_rank
FROM fact_inventory_batch b
JOIN dim_location l ON l.location_key = b.location_key
GROUP BY l.dark_store, l.zone, l.region
HAVING COUNT(*) >= 5
ORDER BY estimated_revenue DESC
LIMIT 25;

-- @query: fill_rate_vs_waste_tradeoff
-- @question: Which categories manage BOTH sides of the trade-off well?
-- The central tension of the whole project. Anyone can win one of these; the
-- quadrant shows who wins both.
SELECT
    p.category,
    ROUND(100.0 * SUM(b.fulfilled_order_count)
          / NULLIF(SUM(b.order_count), 0), 2)          AS fill_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN b.is_expired = 1
                           THEN b.inventory_remaining ELSE 0 END)
          / NULLIF(SUM(b.quantity_units), 0), 2)       AS waste_rate_pct,
    CASE
        WHEN 100.0 * SUM(b.fulfilled_order_count) / NULLIF(SUM(b.order_count), 0) >= 35
         AND 100.0 * SUM(CASE WHEN b.is_expired = 1 THEN b.inventory_remaining ELSE 0 END)
             / NULLIF(SUM(b.quantity_units), 0) <= 25
            THEN 'Best - good service, low waste'
        WHEN 100.0 * SUM(b.fulfilled_order_count) / NULLIF(SUM(b.order_count), 0) >= 35
            THEN 'Service bought with waste'
        WHEN 100.0 * SUM(CASE WHEN b.is_expired = 1 THEN b.inventory_remaining ELSE 0 END)
             / NULLIF(SUM(b.quantity_units), 0) <= 25
            THEN 'Low waste bought with poor service'
        ELSE 'Worst - poor service AND high waste'
    END AS quadrant
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY fill_rate_pct DESC;

-- @query: replenishment_priority_list
-- @question: What should the supply planner order today?
SELECT
    p.category,
    l.dark_store,
    COUNT(*)                                 AS batches_below_reorder_point,
    ROUND(SUM(b.reorder_point - b.available_to_promise), 1) AS units_short,
    ROUND(AVG(b.safety_stock_estimate), 1)   AS avg_safety_stock,
    MAX(b.lead_time_days_placeholder)        AS lead_time_days
FROM (SELECT *, 1 AS lead_time_days_placeholder FROM fact_inventory_batch) b
JOIN dim_product  p ON p.product_key  = b.product_key
JOIN dim_location l ON l.location_key = b.location_key
WHERE b.available_to_promise < b.reorder_point
  AND b.is_expired = 0
GROUP BY p.category, l.dark_store
ORDER BY units_short DESC
LIMIT 25;

-- @query: data_quality_monitor
-- @question: Is the model still internally consistent after the latest load?
-- Run after every rebuild. Every count here should be zero.
SELECT 'Orphan order lines (no batch)' AS check_name,
       COUNT(*) AS violation_count
FROM fact_order_line o
LEFT JOIN fact_inventory_batch b ON b.batch_key = o.batch_key
WHERE b.batch_key IS NULL
UNION ALL
SELECT 'Batches with no supplier',
       COUNT(*)
FROM fact_inventory_batch b
LEFT JOIN dim_supplier s ON s.supplier_key = b.supplier_key
WHERE s.supplier_key IS NULL
UNION ALL
SELECT 'Fulfilled units exceeding stock held',
       COUNT(*)
FROM fact_inventory_batch
WHERE quantity_fulfilled > quantity_units
UNION ALL
SELECT 'Negative inventory',
       COUNT(*)
FROM fact_inventory_batch
WHERE inventory_remaining < 0
UNION ALL
SELECT 'Freshness score out of range',
       COUNT(*)
FROM fact_inventory_batch
WHERE freshness_score < 0 OR freshness_score > 100
UNION ALL
SELECT 'Order dates outside observation window',
       COUNT(*)
FROM fact_order_line o
JOIN dim_date d ON d.date_key = o.order_date_key
WHERE d.is_in_observation_window = 0;
