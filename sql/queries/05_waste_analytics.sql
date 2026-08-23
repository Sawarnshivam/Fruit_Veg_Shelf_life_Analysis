-- ===========================================================================
-- FreshIQ | Waste Analytics
-- ---------------------------------------------------------------------------
-- Throughout: waste is realised ONLY on expired batches. Unsold stock still in
-- date is "at risk", not lost. Conflating the two overstates waste by counting
-- stock that may yet sell, and would make every waste KPI unreliable.
-- ===========================================================================

-- @query: waste_summary
-- @question: What is our total waste exposure?
SELECT
    COUNT(*)                                                   AS total_batches,
    SUM(is_expired)                                            AS expired_batches,
    ROUND(SUM(CASE WHEN is_expired = 1 THEN inventory_remaining ELSE 0 END), 0)
                                                               AS units_wasted,
    ROUND(SUM(estimated_waste_cost), 2)                        AS estimated_waste_cost,
    ROUND(SUM(estimated_waste_at_risk), 2)                     AS estimated_at_risk,
    ROUND(100.0 * SUM(CASE WHEN is_expired = 1 THEN inventory_remaining ELSE 0 END)
          / NULLIF(SUM(quantity_units), 0), 2)                 AS waste_rate_pct
FROM fact_inventory_batch;

-- @query: waste_by_category
-- @question: Where is waste concentrated?
SELECT
    p.category,
    p.temperature_regime,
    p.shelf_life_days,
    COUNT(*)                                    AS batches,
    SUM(b.is_expired)                           AS expired_batches,
    ROUND(SUM(b.estimated_waste_cost), 2)       AS estimated_waste_cost,
    ROUND(100.0 * SUM(b.estimated_waste_cost)
          / SUM(SUM(b.estimated_waste_cost)) OVER (), 2) AS pct_of_total_waste,
    ROUND(100.0 * SUM(b.estimated_waste_cost)
          / NULLIF(SUM(b.estimated_revenue), 0), 2)      AS waste_as_pct_of_revenue
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category, p.temperature_regime, p.shelf_life_days
ORDER BY estimated_waste_cost DESC;

-- @query: waste_pareto
-- @question: Does the 80/20 rule hold for waste?
WITH category_waste AS (
    SELECT p.category, SUM(b.estimated_waste_cost) AS waste_cost
    FROM fact_inventory_batch b
    JOIN dim_product p ON p.product_key = b.product_key
    GROUP BY p.category
    HAVING SUM(b.estimated_waste_cost) > 0
)
SELECT
    category,
    ROUND(waste_cost, 2) AS waste_cost,
    ROUND(100.0 * waste_cost / SUM(waste_cost) OVER (), 2) AS pct_of_waste,
    ROUND(100.0 * SUM(waste_cost) OVER (ORDER BY waste_cost DESC)
          / SUM(waste_cost) OVER (), 2)                    AS cumulative_pct,
    ROW_NUMBER() OVER (ORDER BY waste_cost DESC)           AS waste_rank
FROM category_waste
ORDER BY waste_cost DESC;

-- @query: waste_by_region
-- @question: Is waste a network-wide problem or localised?
SELECT
    l.region,
    COUNT(*)                                     AS batches,
    SUM(b.is_expired)                            AS expired_batches,
    ROUND(100.0 * SUM(b.is_expired) / COUNT(*), 2) AS expiry_rate_pct,
    ROUND(SUM(b.estimated_waste_cost), 2)        AS estimated_waste_cost,
    ROUND(AVG(b.waste_risk_score), 2)            AS avg_waste_risk_score
FROM fact_inventory_batch b
JOIN dim_location l ON l.location_key = b.location_key
GROUP BY l.region
ORDER BY estimated_waste_cost DESC;

-- @query: dead_stock_vs_expired
-- @question: Is waste driven by no demand, or by demand arriving too late?
-- The distinction changes the fix entirely: no demand means buy less, late
-- demand means move stock faster.
SELECT
    CASE
        WHEN is_dead_stock = 1 AND is_expired = 1 THEN 'Never ordered, now expired'
        WHEN is_dead_stock = 1 AND is_expired = 0 THEN 'Never ordered, still in date'
        WHEN is_dead_stock = 0 AND is_expired = 1 THEN 'Partly sold, expired with stock left'
        ELSE 'Partly sold, still in date'
    END                                       AS waste_pattern,
    COUNT(*)                                  AS batches,
    ROUND(SUM(inventory_remaining), 0)        AS units_remaining,
    ROUND(SUM(estimated_waste_cost), 2)       AS estimated_waste_cost,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_batches
FROM fact_inventory_batch
GROUP BY waste_pattern
ORDER BY estimated_waste_cost DESC;

-- @query: lost_revenue_by_category
-- @question: How much revenue did cancellations cost us?
SELECT
    p.category,
    SUM(b.cancelled_order_count)             AS cancelled_orders,
    ROUND(SUM(b.quantity_lost), 0)           AS units_released,
    ROUND(SUM(b.estimated_lost_revenue), 2)  AS estimated_lost_revenue,
    ROUND(100.0 * SUM(b.cancelled_order_count)
          / NULLIF(SUM(b.order_count), 0), 2) AS cancellation_rate_pct
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY estimated_lost_revenue DESC;

-- @query: total_value_leak
-- @question: What is the combined cost of waste plus lost sales?
-- The two failure modes pull in opposite directions, so they belong side by
-- side: fixing one by worsening the other is not a win.
SELECT
    p.category,
    ROUND(SUM(b.estimated_waste_cost), 2)    AS waste_cost,
    ROUND(SUM(b.estimated_lost_revenue), 2)  AS lost_revenue,
    ROUND(SUM(b.estimated_waste_cost + b.estimated_lost_revenue), 2)
                                             AS total_value_leak,
    ROUND(SUM(b.estimated_revenue), 2)       AS estimated_revenue,
    ROUND(100.0 * SUM(b.estimated_waste_cost + b.estimated_lost_revenue)
          / NULLIF(SUM(b.estimated_revenue), 0), 2) AS leak_as_pct_of_revenue
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY total_value_leak DESC;
