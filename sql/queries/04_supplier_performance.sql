-- ===========================================================================
-- FreshIQ | Supplier Performance
-- ===========================================================================

-- @query: supplier_leaderboard
-- @question: Who are our best and worst suppliers?
SELECT supplier_name, sourcing_model, region, quality_score, supplier_tier,
       batch_count, sell_through_pct, fill_rate_pct, dead_stock_rate_pct,
       estimated_revenue, estimated_waste_cost
FROM vw_supplier_scorecard
ORDER BY quality_score DESC
LIMIT 20;

-- @query: supplier_bottom_performers
-- @question: Which suppliers should we be having a conversation with?
-- Minimum batch count filters out suppliers with too little history to judge -
-- ranking someone bottom on a single batch would be noise, not a finding.
SELECT supplier_name, sourcing_model, quality_score, supplier_tier,
       batch_count, sell_through_pct, dead_stock_rate_pct, estimated_waste_cost
FROM vw_supplier_scorecard
WHERE batch_count >= 2
ORDER BY quality_score ASC
LIMIT 20;

-- @query: supplier_quality_by_sourcing_model
-- @question: Which sourcing model performs best overall?
SELECT
    sourcing_model,
    COUNT(*)                            AS suppliers,
    ROUND(AVG(quality_score), 2)        AS avg_quality_score,
    ROUND(AVG(sell_through_pct), 2)     AS avg_sell_through_pct,
    ROUND(AVG(dead_stock_rate_pct), 2)  AS avg_dead_stock_rate_pct,
    ROUND(SUM(estimated_revenue), 2)    AS estimated_revenue,
    ROUND(SUM(estimated_waste_cost), 2) AS estimated_waste_cost
FROM vw_supplier_scorecard
GROUP BY sourcing_model
ORDER BY avg_quality_score DESC;

-- @query: supplier_quality_percentiles
-- @question: How is supplier quality distributed?
WITH banded AS (
    SELECT supplier_name, quality_score,
           NTILE(10) OVER (ORDER BY quality_score) AS decile
    FROM vw_supplier_scorecard
)
SELECT decile, COUNT(*) AS suppliers,
       ROUND(MIN(quality_score), 2) AS min_score,
       ROUND(AVG(quality_score), 2) AS avg_score,
       ROUND(MAX(quality_score), 2) AS max_score
FROM banded
GROUP BY decile
ORDER BY decile;

-- @query: supplier_waste_contribution
-- @question: Which suppliers account for most of our waste cost?
-- Running total exposes the Pareto: usually a small group drives most of it.
WITH ranked AS (
    SELECT supplier_name, estimated_waste_cost, dead_stock_batches, batch_count
    FROM vw_supplier_scorecard
    WHERE estimated_waste_cost > 0
)
SELECT
    supplier_name,
    ROUND(estimated_waste_cost, 2)                  AS estimated_waste_cost,
    dead_stock_batches,
    batch_count,
    ROUND(SUM(estimated_waste_cost) OVER (
              ORDER BY estimated_waste_cost DESC
          ), 2)                                     AS running_waste_cost,
    ROUND(100.0 * SUM(estimated_waste_cost) OVER (ORDER BY estimated_waste_cost DESC)
          / SUM(estimated_waste_cost) OVER (), 2)   AS cumulative_pct
FROM ranked
ORDER BY estimated_waste_cost DESC
LIMIT 25;

-- @query: supplier_category_matrix
-- @question: Which suppliers are strongest in which categories?
SELECT
    s.sourcing_model,
    p.category,
    COUNT(*)                                   AS batches,
    ROUND(AVG(b.inventory_utilisation_pct), 2) AS avg_sell_through_pct,
    ROUND(AVG(b.freshness_score), 2)           AS avg_freshness,
    ROUND(SUM(b.estimated_revenue), 2)         AS estimated_revenue
FROM fact_inventory_batch b
JOIN dim_supplier s ON s.supplier_key = b.supplier_key
JOIN dim_product  p ON p.product_key  = b.product_key
GROUP BY s.sourcing_model, p.category
HAVING COUNT(*) >= 5
ORDER BY s.sourcing_model, estimated_revenue DESC;

-- @query: inactive_suppliers
-- @question: How much of the supply base is onboarded but dormant?
SELECT
    sourcing_model,
    COUNT(*)                                            AS total_suppliers,
    SUM(is_inactive)                                    AS inactive_suppliers,
    ROUND(100.0 * SUM(is_inactive) / COUNT(*), 2)       AS inactive_rate_pct
FROM dim_supplier
GROUP BY sourcing_model
ORDER BY inactive_rate_pct DESC;

-- @query: supplier_post_expiry_leakage
-- @question: Which suppliers' stock ends up in post-expiry orders?
-- A quality signal no delivery-punctuality metric would ever reveal.
SELECT
    s.supplier_name,
    s.sourcing_model,
    COUNT(*)                                             AS total_orders,
    SUM(o.is_post_expiry_order)                          AS post_expiry_orders,
    ROUND(100.0 * SUM(o.is_post_expiry_order) / COUNT(*), 2)
                                                         AS post_expiry_rate_pct
FROM fact_order_line o
JOIN fact_inventory_batch b ON b.batch_key    = o.batch_key
JOIN dim_supplier         s ON s.supplier_key = b.supplier_key
GROUP BY s.supplier_name, s.sourcing_model
HAVING SUM(o.is_post_expiry_order) > 0
ORDER BY post_expiry_rate_pct DESC, post_expiry_orders DESC
LIMIT 20;
