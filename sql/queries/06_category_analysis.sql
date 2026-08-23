-- ===========================================================================
-- FreshIQ | Category Analysis
-- ===========================================================================

-- @query: category_scorecard
-- @question: How is every category performing overall?
SELECT * FROM vw_category_performance ORDER BY estimated_revenue DESC;

-- @query: abc_classification
-- @question: Which categories carry the revenue?
SELECT
    abc_class,
    COUNT(*)                                     AS categories,
    ROUND(SUM(estimated_revenue), 2)             AS estimated_revenue,
    ROUND(SUM(revenue_contribution_pct), 2)      AS pct_of_revenue,
    ROUND(AVG(waste_rate_pct), 2)                AS avg_waste_rate_pct,
    ROUND(AVG(sell_through_pct), 2)              AS avg_sell_through_pct
FROM vw_category_performance
GROUP BY abc_class
ORDER BY abc_class;

-- @query: abc_xyz_matrix
-- @question: How should each category be planned?
-- Value crossed with predictability. Neither dimension alone tells a planner
-- what to do; the cross does.
SELECT
    b.abc_xyz_class,
    COUNT(DISTINCT p.category)                AS categories,
    GROUP_CONCAT(DISTINCT p.category)         AS category_list,
    COUNT(*)                                  AS batches,
    ROUND(SUM(b.estimated_revenue), 2)        AS estimated_revenue,
    ROUND(AVG(b.safety_stock_estimate), 1)    AS avg_safety_stock
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
WHERE b.abc_xyz_class IS NOT NULL
GROUP BY b.abc_xyz_class
ORDER BY estimated_revenue DESC;

-- @query: category_contribution_pareto
-- @question: How concentrated is revenue?
SELECT
    category,
    ROUND(estimated_revenue, 2)              AS estimated_revenue,
    revenue_contribution_pct,
    ROUND(SUM(revenue_contribution_pct) OVER (
              ORDER BY estimated_revenue DESC
          ), 2)                              AS cumulative_pct,
    ROW_NUMBER() OVER (ORDER BY estimated_revenue DESC) AS revenue_rank
FROM vw_category_performance
ORDER BY estimated_revenue DESC;

-- @query: department_rollup
-- @question: How do departments compare?
SELECT
    department,
    COUNT(*)                              AS categories,
    SUM(batch_count)                      AS batches,
    SUM(total_units)                      AS units_held,
    ROUND(SUM(estimated_revenue), 2)      AS estimated_revenue,
    ROUND(SUM(estimated_waste_cost), 2)   AS estimated_waste_cost,
    ROUND(AVG(sell_through_pct), 2)       AS avg_sell_through_pct,
    ROUND(AVG(avg_freshness_score), 2)    AS avg_freshness
FROM vw_category_performance
GROUP BY department
ORDER BY estimated_revenue DESC;

-- @query: category_efficiency_ranking
-- @question: Which categories generate most revenue per unit of waste?
-- Revenue alone rewards big categories; this rewards efficient ones.
SELECT
    category,
    ROUND(estimated_revenue, 2)           AS estimated_revenue,
    ROUND(estimated_waste_cost, 2)        AS estimated_waste_cost,
    ROUND(estimated_revenue
          / NULLIF(estimated_waste_cost, 0), 2) AS revenue_per_waste_rupee,
    sell_through_pct,
    RANK() OVER (
        ORDER BY estimated_revenue / NULLIF(estimated_waste_cost, 0) DESC
    ) AS efficiency_rank
FROM vw_category_performance
ORDER BY efficiency_rank;

-- @query: food_type_analysis
-- @question: Do dietary segments behave differently?
SELECT
    p.category,
    p.department,
    COUNT(*)                                 AS batches,
    ROUND(AVG(b.demand_score), 2)            AS avg_demand_score,
    ROUND(AVG(b.fill_rate), 2)               AS avg_fill_rate_pct,
    ROUND(AVG(b.waste_risk_score), 2)        AS avg_waste_risk
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category, p.department
ORDER BY avg_demand_score DESC;

-- @query: movement_class_by_category
-- @question: Which categories have the most slow-moving stock?
SELECT
    p.category,
    SUM(CASE WHEN b.movement_class = 'Fast Moving'   THEN 1 ELSE 0 END) AS fast_moving,
    SUM(CASE WHEN b.movement_class = 'Medium Moving' THEN 1 ELSE 0 END) AS medium_moving,
    SUM(CASE WHEN b.movement_class = 'Slow Moving'   THEN 1 ELSE 0 END) AS slow_moving,
    ROUND(100.0 * SUM(CASE WHEN b.movement_class = 'Slow Moving' THEN 1 ELSE 0 END)
          / COUNT(*), 2)                                                AS slow_moving_pct
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY slow_moving_pct DESC;
