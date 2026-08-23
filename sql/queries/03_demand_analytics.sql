-- ===========================================================================
-- FreshIQ | Demand Analytics
-- ---------------------------------------------------------------------------
-- NOTE ON TIME SERIES (limitation SEM-01 / L-01)
-- Order activity spans 21 days. 3-day and 7-day rolling windows are honest at
-- this length; 30-day windows, month-over-month and year-over-year are not
-- computable and are deliberately absent rather than approximated.
-- ===========================================================================

-- @query: daily_demand_trend
-- @question: How did demand move day by day?
-- Driven from dim_date so zero-order days appear rather than vanish.
SELECT full_date, day_name, is_weekend, order_count,
       fulfilled_orders, cancelled_orders, quantity_ordered, estimated_revenue
FROM vw_daily_demand
ORDER BY full_date;

-- @query: rolling_7day_demand
-- @question: What is the smoothed demand trend?
-- Window frame is explicit. min_periods is emulated by nulling any window that
-- does not yet have 7 full days behind it - a partial average labelled as a
-- 7-day average would misrepresent the early part of the series.
WITH daily AS (
    SELECT full_date, quantity_ordered,
           ROW_NUMBER() OVER (ORDER BY full_date) AS day_index
    FROM vw_daily_demand
)
SELECT
    full_date,
    quantity_ordered,
    CASE WHEN day_index >= 7 THEN
        ROUND(AVG(quantity_ordered) OVER (
            ORDER BY full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ), 2)
    END AS rolling_7d_avg,
    CASE WHEN day_index >= 3 THEN
        ROUND(AVG(quantity_ordered) OVER (
            ORDER BY full_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2)
    END AS rolling_3d_avg
FROM daily
ORDER BY full_date;

-- @query: demand_day_over_day_change
-- @question: Where were the sharpest demand swings?
-- LAG for the previous day, LEAD to show what came next.
WITH daily AS (
    SELECT full_date, quantity_ordered FROM vw_daily_demand
)
SELECT
    full_date,
    quantity_ordered,
    LAG(quantity_ordered)  OVER (ORDER BY full_date) AS previous_day,
    LEAD(quantity_ordered) OVER (ORDER BY full_date) AS next_day,
    ROUND(quantity_ordered - LAG(quantity_ordered) OVER (ORDER BY full_date), 2)
        AS change_units,
    ROUND(100.0 * (quantity_ordered - LAG(quantity_ordered) OVER (ORDER BY full_date))
          / NULLIF(LAG(quantity_ordered) OVER (ORDER BY full_date), 0), 2)
        AS change_pct
FROM daily
ORDER BY full_date;

-- @query: running_total_demand
-- @question: How did cumulative demand build over the window?
SELECT
    full_date,
    quantity_ordered,
    ROUND(SUM(quantity_ordered) OVER (ORDER BY full_date), 2) AS running_total,
    ROUND(100.0 * SUM(quantity_ordered) OVER (ORDER BY full_date)
          / SUM(quantity_ordered) OVER (), 2)                 AS pct_of_period
FROM vw_daily_demand
ORDER BY full_date;

-- @query: demand_by_day_part
-- @question: When during the day do orders arrive?
-- The only intra-day pattern the data genuinely supports. Not calendar
-- seasonality, and deliberately not labelled as such.
SELECT
    order_day_part,
    COUNT(*)                                            AS orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)  AS pct_of_orders,
    ROUND(SUM(allocated_quantity), 2)                   AS units_ordered,
    ROUND(100.0 * SUM(is_post_expiry_order) / COUNT(*), 2) AS post_expiry_rate_pct
FROM fact_order_line
GROUP BY order_day_part
ORDER BY orders DESC;

-- @query: demand_by_weekday
-- @question: Is there a weekday pattern worth planning around?
SELECT
    d.day_name,
    d.day_of_week,
    COUNT(o.order_line_key)                     AS orders,
    ROUND(SUM(o.allocated_quantity), 2)         AS units_ordered,
    ROUND(AVG(o.allocated_quantity), 2)         AS avg_order_size,
    d.is_weekend
FROM dim_date d
LEFT JOIN fact_order_line o ON o.order_date_key = d.date_key
WHERE d.is_in_observation_window = 1
GROUP BY d.day_name, d.day_of_week, d.is_weekend
ORDER BY d.day_of_week;

-- @query: category_demand_share
-- @question: Which categories drive demand volume?
SELECT
    p.category,
    COUNT(o.order_line_key)                             AS orders,
    ROUND(SUM(o.allocated_quantity), 2)                 AS units_ordered,
    ROUND(100.0 * SUM(o.allocated_quantity)
          / SUM(SUM(o.allocated_quantity)) OVER (), 2)  AS pct_of_demand,
    ROUND(SUM(SUM(o.allocated_quantity)) OVER (
              ORDER BY SUM(o.allocated_quantity) DESC
          ) * 100.0 / SUM(SUM(o.allocated_quantity)) OVER (), 2)
                                                        AS cumulative_pct
FROM fact_order_line o
JOIN fact_inventory_batch b ON b.batch_key   = o.batch_key
JOIN dim_product          p ON p.product_key = b.product_key
GROUP BY p.category
ORDER BY units_ordered DESC;

-- @query: demand_volatility_by_category
-- @question: Which categories are predictable enough to plan tightly?
-- The coefficient of variation behind the XYZ classification.
WITH category_daily AS (
    SELECT p.category, d.full_date,
           COALESCE(SUM(o.allocated_quantity), 0) AS units
    FROM dim_date d
    CROSS JOIN dim_product p
    LEFT JOIN fact_inventory_batch b ON b.product_key = p.product_key
    LEFT JOIN fact_order_line o
           ON o.batch_key = b.batch_key AND o.order_date_key = d.date_key
    WHERE d.is_in_observation_window = 1
    GROUP BY p.category, d.full_date
)
SELECT
    category,
    ROUND(AVG(units), 2)                                  AS mean_daily_units,
    ROUND(
        (SUM(units * units) / COUNT(*)) - (AVG(units) * AVG(units))
    , 4)                                                  AS variance,
    COUNT(*)                                              AS days_observed
FROM category_daily
GROUP BY category
ORDER BY mean_daily_units DESC;

-- @query: top_customers_by_volume
-- @question: Who are the largest demand nodes?
SELECT
    c.receiver_id, c.customer_name, c.demand_archetype,
    COUNT(o.order_line_key)                          AS orders,
    ROUND(SUM(o.allocated_quantity), 2)              AS units_ordered,
    ROUND(SUM(o.estimated_line_revenue), 2)          AS estimated_revenue,
    ROUND(100.0 * SUM(st.is_fulfilled) / COUNT(*), 2) AS fill_rate_pct,
    RANK() OVER (ORDER BY SUM(o.allocated_quantity) DESC) AS volume_rank
FROM fact_order_line o
JOIN dim_customer     c  ON c.customer_key = o.customer_key
JOIN dim_order_status st ON st.status_key  = o.status_key
GROUP BY c.receiver_id, c.customer_name, c.demand_archetype
ORDER BY units_ordered DESC
LIMIT 20;

-- @query: demand_archetype_behaviour
-- @question: Do different customer types behave differently?
SELECT
    c.demand_archetype,
    COUNT(DISTINCT c.customer_key)                     AS customers,
    COUNT(o.order_line_key)                            AS orders,
    ROUND(AVG(o.allocated_quantity), 2)                AS avg_order_units,
    ROUND(100.0 * SUM(st.is_fulfilled) / COUNT(*), 2)  AS fill_rate_pct,
    ROUND(100.0 * SUM(st.is_lost)      / COUNT(*), 2)  AS cancellation_rate_pct
FROM dim_customer c
JOIN fact_order_line  o  ON o.customer_key = c.customer_key
JOIN dim_order_status st ON st.status_key  = o.status_key
GROUP BY c.demand_archetype
ORDER BY orders DESC;
