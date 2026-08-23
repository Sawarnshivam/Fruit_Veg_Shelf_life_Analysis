-- ===========================================================================
-- FreshIQ | Shelf-Life Analytics
-- ===========================================================================

-- @query: expiry_status_summary
-- @question: What proportion of stock sits in each expiry state?
SELECT
    expiry_status,
    COUNT(*)                                           AS batches,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_batches,
    ROUND(SUM(inventory_remaining), 0)                 AS units_remaining,
    ROUND(AVG(freshness_score), 2)                     AS avg_freshness,
    ROUND(SUM(estimated_waste_cost + estimated_waste_at_risk), 2)
                                                       AS estimated_exposure
FROM fact_inventory_batch
GROUP BY expiry_status
ORDER BY CASE expiry_status
             WHEN 'Expired' THEN 1 WHEN 'Critical' THEN 2
             WHEN 'Near Expiry' THEN 3 ELSE 4 END;

-- @query: near_expiry_action_list
-- @question: What must a dark-store lead act on today?
SELECT
    food_id, category, dark_store, expiry_date, days_to_expiry, expiry_status,
    inventory_remaining, waste_risk_score, reorder_recommendation,
    estimated_value_at_risk
FROM vw_expiry_watchlist
ORDER BY urgency_rank, estimated_value_at_risk DESC
LIMIT 30;

-- @query: shelf_life_vs_sell_through
-- @question: Do shorter-life products actually sell through faster?
-- If they do not, intake depth is wrong for those categories.
SELECT
    p.category,
    p.shelf_life_days,
    ROUND(AVG(b.inventory_utilisation_pct), 2) AS avg_sell_through_pct,
    ROUND(AVG(b.days_to_expiry), 1)            AS avg_days_remaining,
    COUNT(*)                                   AS batches,
    CASE
        WHEN p.shelf_life_days <= 3 AND AVG(b.inventory_utilisation_pct) < 30
            THEN 'Concern - short life, weak sell-through'
        WHEN p.shelf_life_days <= 3 THEN 'OK - short life, moving'
        ELSE 'Ambient - lower urgency'
    END AS assessment
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category, p.shelf_life_days
ORDER BY p.shelf_life_days;

-- @query: freshness_percentiles_by_category
-- @question: What does the freshness distribution look like per category?
-- NTILE splits each category into quartiles so the spread is visible, not just
-- the mean.
WITH ranked AS (
    SELECT
        p.category,
        b.freshness_score,
        NTILE(4) OVER (PARTITION BY p.category ORDER BY b.freshness_score) AS quartile
    FROM fact_inventory_batch b
    JOIN dim_product p ON p.product_key = b.product_key
)
SELECT
    category,
    quartile,
    COUNT(*)                        AS batches,
    ROUND(MIN(freshness_score), 2)  AS min_freshness,
    ROUND(AVG(freshness_score), 2)  AS avg_freshness,
    ROUND(MAX(freshness_score), 2)  AS max_freshness
FROM ranked
GROUP BY category, quartile
ORDER BY category, quartile;

-- @query: days_to_expiry_distribution
-- @question: How much runway does the stock have?
SELECT
    days_to_expiry,
    COUNT(*)                           AS batches,
    ROUND(SUM(inventory_remaining), 0) AS units,
    SUM(COUNT(*)) OVER (ORDER BY days_to_expiry) AS running_batch_total
FROM fact_inventory_batch
GROUP BY days_to_expiry
ORDER BY days_to_expiry;

-- @query: post_expiry_orders
-- @question: Which orders were raised against stock that had already expired?
-- 38 rows. Either expired stock reached customers, or the two date columns run
-- on different clocks. The data cannot distinguish the two, so the rows are
-- surfaced rather than filtered.
SELECT
    o.claim_id,
    o.order_timestamp,
    p.category,
    s.supplier_name,
    d.full_date                 AS batch_expiry_date,
    o.days_to_expiry_at_order,
    st.status_name,
    ROUND(o.allocated_quantity, 2) AS allocated_units
FROM fact_order_line o
JOIN fact_inventory_batch b ON b.batch_key    = o.batch_key
JOIN dim_product          p ON p.product_key  = b.product_key
JOIN dim_supplier         s ON s.supplier_key = b.supplier_key
JOIN dim_order_status    st ON st.status_key  = o.status_key
JOIN dim_date             d ON d.date_key     = b.expiry_date_key
WHERE o.is_post_expiry_order = 1
ORDER BY o.days_to_expiry_at_order;

-- @query: freshness_at_fulfilment
-- @question: How fresh is stock when it actually reaches a customer?
-- Post-expiry orders are excluded from the average and reported separately, so
-- one metric is not quietly doing two jobs.
SELECT
    p.category,
    COUNT(*)                                    AS fulfilled_orders,
    ROUND(AVG(o.days_to_expiry_at_order), 1)    AS avg_days_life_remaining,
    MIN(o.days_to_expiry_at_order)              AS worst_case_days,
    SUM(o.is_post_expiry_order)                 AS post_expiry_orders
FROM fact_order_line o
JOIN fact_inventory_batch b ON b.batch_key   = o.batch_key
JOIN dim_product          p ON p.product_key = b.product_key
JOIN dim_order_status    st ON st.status_key = o.status_key
WHERE st.is_fulfilled = 1
  AND o.is_post_expiry_order = 0
GROUP BY p.category
ORDER BY avg_days_life_remaining;

-- @query: waste_risk_ranking
-- @question: Which batches should be triaged first?
SELECT
    b.food_id, p.category, l.dark_store,
    b.waste_risk_score, b.waste_risk_band, b.days_to_expiry,
    ROUND(b.inventory_remaining, 0)                        AS units_at_risk,
    ROUND(b.inventory_remaining * p.unit_cost_inr, 2)      AS estimated_exposure,
    DENSE_RANK() OVER (ORDER BY b.waste_risk_score DESC)   AS risk_rank
FROM fact_inventory_batch b
JOIN dim_product  p ON p.product_key  = b.product_key
JOIN dim_location l ON l.location_key = b.location_key
WHERE b.inventory_remaining > 0
ORDER BY b.waste_risk_score DESC, estimated_exposure DESC
LIMIT 25;
