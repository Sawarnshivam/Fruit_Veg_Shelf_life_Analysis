-- ===========================================================================
-- FreshIQ | Inventory Health
-- ---------------------------------------------------------------------------
-- Queries are delimited by "-- @query:" markers so scripts/05_run_sql_queries.py
-- can execute and verify each one independently.
-- ===========================================================================

-- @query: inventory_position_summary
-- @question: What is the overall inventory position right now?
SELECT
    COUNT(*)                                          AS total_batches,
    SUM(quantity_units)                               AS total_units,
    ROUND(SUM(quantity_fulfilled), 0)                 AS units_sold,
    ROUND(SUM(inventory_remaining), 0)                AS units_remaining,
    ROUND(100.0 * SUM(quantity_fulfilled)
          / NULLIF(SUM(quantity_units), 0), 2)        AS sell_through_pct,
    SUM(is_dead_stock)                                AS dead_stock_batches,
    ROUND(100.0 * SUM(is_dead_stock) / COUNT(*), 2)   AS dead_stock_rate_pct
FROM fact_inventory_batch;

-- @query: inventory_by_temperature_regime
-- @question: How does inventory performance differ by cold-chain requirement?
-- Temperature regime, not food type, is what actually drives shelf-life risk.
SELECT
    p.temperature_regime,
    COUNT(*)                                   AS batches,
    SUM(b.quantity_units)                      AS units_held,
    ROUND(AVG(b.freshness_score), 2)           AS avg_freshness,
    ROUND(AVG(b.days_to_expiry), 1)            AS avg_days_to_expiry,
    ROUND(100.0 * SUM(b.is_dead_stock) / COUNT(*), 2) AS dead_stock_rate_pct,
    ROUND(SUM(b.estimated_waste_cost), 2)      AS estimated_waste_cost
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.temperature_regime
ORDER BY estimated_waste_cost DESC;

-- @query: inventory_aging_buckets
-- @question: How old is the stock we are holding?
-- Age is expressed as a share of shelf life so a 30-day-old sack of rice and a
-- 3-day-old salad are compared on the same scale.
SELECT
    CASE
        WHEN 100.0 * b.inventory_age_days / p.shelf_life_days <  25 THEN '1. 0-25% of life'
        WHEN 100.0 * b.inventory_age_days / p.shelf_life_days <  50 THEN '2. 25-50% of life'
        WHEN 100.0 * b.inventory_age_days / p.shelf_life_days <  75 THEN '3. 50-75% of life'
        WHEN 100.0 * b.inventory_age_days / p.shelf_life_days < 100 THEN '4. 75-100% of life'
        ELSE '5. Past shelf life'
    END                                     AS age_bucket,
    COUNT(*)                                AS batches,
    ROUND(SUM(b.inventory_remaining), 0)    AS units_remaining,
    ROUND(AVG(b.freshness_score), 2)        AS avg_freshness,
    ROUND(SUM(b.inventory_remaining * p.unit_cost_inr), 2) AS estimated_value_held
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY age_bucket
ORDER BY age_bucket;

-- @query: stock_availability_by_category
-- @question: Which categories are at risk of stocking out?
SELECT
    p.category,
    COUNT(*)                                        AS batches,
    SUM(CASE WHEN b.available_to_promise > 0 THEN 1 ELSE 0 END) AS batches_with_stock,
    ROUND(100.0 * SUM(CASE WHEN b.available_to_promise > 0 THEN 1 ELSE 0 END)
          / COUNT(*), 2)                            AS availability_pct,
    ROUND(SUM(b.available_to_promise), 0)           AS units_available,
    ROUND(AVG(b.reorder_point), 1)                  AS avg_reorder_point
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY availability_pct ASC;

-- @query: inventory_turnover_ranking
-- @question: Which categories turn their stock fastest?
-- Window function ranks categories while keeping the detail rows visible.
SELECT
    p.category,
    ROUND(AVG(b.inventory_turnover), 4)  AS avg_turnover,
    ROUND(SUM(b.quantity_fulfilled), 0)  AS units_sold,
    RANK() OVER (ORDER BY AVG(b.inventory_turnover) DESC) AS turnover_rank,
    ROUND(AVG(b.inventory_turnover)
          - AVG(AVG(b.inventory_turnover)) OVER (), 4)    AS vs_average
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY turnover_rank;

-- @query: dead_stock_detail
-- @question: Exactly which batches never attracted a single order?
-- 35% of batches. The single largest value leak in the model.
SELECT
    b.food_id,
    p.category,
    s.supplier_name,
    l.dark_store,
    b.quantity_units,
    b.days_to_expiry,
    b.expiry_status,
    ROUND(b.quantity_units * p.unit_cost_inr,  2) AS estimated_cost_at_risk,
    ROUND(b.quantity_units * p.unit_price_inr, 2) AS estimated_revenue_forgone
FROM fact_inventory_batch b
JOIN dim_product  p ON p.product_key  = b.product_key
JOIN dim_supplier s ON s.supplier_key = b.supplier_key
JOIN dim_location l ON l.location_key = b.location_key
WHERE b.is_dead_stock = 1
ORDER BY estimated_cost_at_risk DESC
LIMIT 25;

-- @query: inventory_utilisation_distribution
-- @question: How is sell-through distributed across batches?
-- Percentile bands rather than an average: a mean of 20% could mean every batch
-- sold 20%, or that a fifth sold out and the rest sold nothing. Those demand
-- completely different responses.
SELECT
    CASE
        WHEN inventory_utilisation_pct =   0 THEN '0% - nothing sold'
        WHEN inventory_utilisation_pct <  25 THEN '1-25%'
        WHEN inventory_utilisation_pct <  50 THEN '25-50%'
        WHEN inventory_utilisation_pct <  75 THEN '50-75%'
        WHEN inventory_utilisation_pct < 100 THEN '75-99%'
        ELSE '100% - sold out'
    END                                  AS utilisation_band,
    COUNT(*)                             AS batches,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_batches,
    ROUND(SUM(inventory_remaining), 0)   AS units_left
FROM fact_inventory_batch
GROUP BY utilisation_band
ORDER BY MIN(inventory_utilisation_pct);

-- @query: regional_inventory_balance
-- @question: Is stock evenly distributed across the network?
SELECT
    l.region,
    COUNT(DISTINCT l.dark_store)          AS dark_stores,
    COUNT(*)                              AS batches,
    SUM(b.quantity_units)                 AS units_held,
    ROUND(SUM(b.quantity_units) * 1.0
          / COUNT(DISTINCT l.dark_store), 1) AS units_per_dark_store,
    ROUND(100.0 * SUM(b.quantity_fulfilled)
          / NULLIF(SUM(b.quantity_units), 0), 2) AS sell_through_pct,
    ROUND(100.0 * SUM(b.quantity_units)
          / SUM(SUM(b.quantity_units)) OVER (), 2) AS pct_of_network_stock
FROM fact_inventory_batch b
JOIN dim_location l ON l.location_key = b.location_key
GROUP BY l.region
ORDER BY units_held DESC;
