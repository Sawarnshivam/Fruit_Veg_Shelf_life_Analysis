-- ===========================================================================
-- FreshIQ - analytical views
-- ---------------------------------------------------------------------------
-- One view per reporting theme. These are the shared contract between the SQL
-- layer, the Excel model and Power BI: defining "waste rate" once here means
-- all three tools report the same number, rather than three near-identical
-- definitions drifting apart over time.
--
-- SQLite has no materialised views. For a production PostgreSQL deployment the
-- notes in sql/ddl/postgres_notes.sql cover which of these are worth
-- materialising and how to refresh them.
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- vw_inventory_health
-- The workhorse view: one row per batch, fully denormalised for reporting.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_inventory_health AS
SELECT
    b.batch_key,
    b.food_id,
    p.category,
    p.department,
    p.temperature_regime,
    p.is_perishable,
    s.supplier_name,
    s.sourcing_model,
    s.quality_score            AS supplier_quality_score,
    l.dark_store,
    l.zone,
    l.region,
    d_exp.full_date            AS expiry_date,
    d_int.full_date            AS intake_date,

    b.quantity_units,
    b.quantity_fulfilled,
    b.inventory_remaining,
    b.available_to_promise,
    b.order_count,

    b.days_to_expiry,
    b.inventory_age_days,
    b.expiry_status,
    b.freshness_score,
    b.waste_risk_score,
    b.waste_risk_band,

    b.inventory_utilisation_pct,
    b.inventory_turnover,
    b.fill_rate,
    b.demand_score,
    b.abc_class,
    b.xyz_class,
    b.abc_xyz_class,
    b.movement_class,
    b.is_dead_stock,

    b.safety_stock_estimate,
    b.reorder_point,
    b.reorder_recommendation,
    b.requires_action,

    b.estimated_revenue,
    b.estimated_waste_cost,
    b.estimated_lost_revenue,
    b.estimated_gross_profit
FROM fact_inventory_batch b
JOIN dim_product  p     ON p.product_key  = b.product_key
JOIN dim_supplier s     ON s.supplier_key = b.supplier_key
JOIN dim_location l     ON l.location_key = b.location_key
JOIN dim_date     d_exp ON d_exp.date_key = b.expiry_date_key
JOIN dim_date     d_int ON d_int.date_key = b.intake_date_key;

-- ---------------------------------------------------------------------------
-- vw_expiry_watchlist
-- The operational view a dark-store lead opens each morning: what to mark
-- down, move or write off today, ordered by urgency.
--
-- Expired stock is listed first regardless of value, because a write-off is a
-- compliance action rather than a commercial choice.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_expiry_watchlist AS
SELECT
    b.food_id,
    p.category,
    p.temperature_regime,
    l.dark_store,
    s.supplier_name,
    d.full_date              AS expiry_date,
    b.days_to_expiry,
    b.expiry_status,
    b.inventory_remaining,
    b.freshness_score,
    b.waste_risk_score,
    b.waste_risk_band,
    b.reorder_recommendation,
    ROUND(b.inventory_remaining * p.unit_cost_inr,  2) AS estimated_value_at_risk,
    ROUND(b.inventory_remaining * p.unit_price_inr, 2) AS estimated_revenue_at_risk,
    CASE b.expiry_status
        WHEN 'Expired'     THEN 1
        WHEN 'Critical'    THEN 2
        WHEN 'Near Expiry' THEN 3
        ELSE 4
    END AS urgency_rank
FROM fact_inventory_batch b
JOIN dim_product  p ON p.product_key  = b.product_key
JOIN dim_supplier s ON s.supplier_key = b.supplier_key
JOIN dim_location l ON l.location_key = b.location_key
JOIN dim_date     d ON d.date_key     = b.expiry_date_key
WHERE b.inventory_remaining > 0
  AND b.expiry_status <> 'Fresh';

-- ---------------------------------------------------------------------------
-- vw_category_performance
-- One row per category: the category manager's landing page.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_category_performance AS
SELECT
    p.category,
    p.department,
    p.temperature_regime,
    p.shelf_life_days,
    COUNT(*)                                    AS batch_count,
    SUM(b.quantity_units)                       AS total_units,
    SUM(b.quantity_fulfilled)                   AS units_sold,
    SUM(b.inventory_remaining)                  AS units_remaining,
    SUM(b.is_dead_stock)                        AS dead_stock_batches,
    SUM(b.order_count)                          AS total_orders,

    ROUND(100.0 * SUM(b.quantity_fulfilled)
          / NULLIF(SUM(b.quantity_units), 0), 2) AS sell_through_pct,
    -- Waste counts ONLY expired stock. Unsold stock still in date is at risk,
    -- not yet lost, and conflating the two overstates waste.
    ROUND(100.0 * SUM(CASE WHEN b.is_expired = 1
                           THEN b.inventory_remaining ELSE 0 END)
          / NULLIF(SUM(b.quantity_units), 0), 2) AS waste_rate_pct,
    ROUND(100.0 * SUM(b.is_dead_stock) / COUNT(*), 2) AS dead_stock_rate_pct,
    ROUND(AVG(b.freshness_score),  2)            AS avg_freshness_score,
    ROUND(AVG(b.waste_risk_score), 2)            AS avg_waste_risk_score,
    ROUND(AVG(b.inventory_turnover), 4)          AS avg_inventory_turnover,

    ROUND(SUM(b.estimated_revenue),      2)      AS estimated_revenue,
    ROUND(SUM(b.estimated_waste_cost),   2)      AS estimated_waste_cost,
    ROUND(SUM(b.estimated_lost_revenue), 2)      AS estimated_lost_revenue,
    ROUND(SUM(b.estimated_gross_profit), 2)      AS estimated_gross_profit,
    ROUND(100.0 * SUM(b.estimated_revenue)
          / NULLIF((SELECT SUM(estimated_revenue) FROM fact_inventory_batch), 0), 2)
                                                 AS revenue_contribution_pct,
    MAX(b.abc_class)                             AS abc_class,
    MAX(b.xyz_class)                             AS xyz_class
FROM fact_inventory_batch b
JOIN dim_product p ON p.product_key = b.product_key
GROUP BY p.category, p.department, p.temperature_regime, p.shelf_life_days;

-- ---------------------------------------------------------------------------
-- vw_supplier_scorecard
-- Inactive suppliers are excluded rather than scored zero: a supplier who
-- never listed stock has no outcomes to judge, and ranking them alongside
-- genuinely poor performers would be misleading.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_supplier_scorecard AS
SELECT
    s.supplier_key,
    s.provider_id,
    s.supplier_name,
    s.supplier_type,
    s.sourcing_model,
    l.region,
    l.zone,
    l.dark_store,
    s.quality_score,
    s.supplier_tier,
    s.supplier_rank,
    COUNT(b.batch_key)                          AS batch_count,
    SUM(b.quantity_units)                       AS units_supplied,
    SUM(b.quantity_fulfilled)                   AS units_sold,
    SUM(b.is_dead_stock)                        AS dead_stock_batches,
    SUM(b.order_count)                          AS orders_received,
    SUM(b.fulfilled_order_count)                AS orders_fulfilled,
    ROUND(100.0 * SUM(b.quantity_fulfilled)
          / NULLIF(SUM(b.quantity_units), 0), 2) AS sell_through_pct,
    ROUND(100.0 * SUM(b.fulfilled_order_count)
          / NULLIF(SUM(b.order_count), 0), 2)    AS fill_rate_pct,
    ROUND(100.0 * SUM(b.is_dead_stock)
          / NULLIF(COUNT(b.batch_key), 0), 2)    AS dead_stock_rate_pct,
    ROUND(AVG(b.freshness_score), 2)             AS avg_freshness_score,
    ROUND(SUM(b.estimated_revenue),    2)        AS estimated_revenue,
    ROUND(SUM(b.estimated_waste_cost), 2)        AS estimated_waste_cost
FROM dim_supplier s
JOIN fact_inventory_batch b ON b.supplier_key = s.supplier_key
LEFT JOIN dim_location    l ON l.location_key = s.location_key
WHERE s.is_inactive = 0
GROUP BY s.supplier_key, s.provider_id, s.supplier_name, s.supplier_type,
         s.sourcing_model, l.region, l.zone, l.dark_store, s.quality_score,
         s.supplier_tier, s.supplier_rank;

-- ---------------------------------------------------------------------------
-- vw_daily_demand
-- Driven from dim_date rather than from the fact table, so days with no orders
-- appear as zero instead of vanishing. A rolling average over a series with
-- missing days averages across calendar gaps and overstates quiet-day demand.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_daily_demand AS
SELECT
    d.date_key,
    d.full_date,
    d.day_name,
    d.is_weekend,
    COALESCE(COUNT(o.order_line_key), 0)             AS order_count,
    COALESCE(SUM(st.is_fulfilled),    0)             AS fulfilled_orders,
    COALESCE(SUM(st.is_lost),         0)             AS cancelled_orders,
    COALESCE(ROUND(SUM(o.allocated_quantity), 2), 0) AS quantity_ordered,
    COALESCE(ROUND(SUM(o.quantity_fulfilled), 2), 0) AS quantity_fulfilled,
    COALESCE(ROUND(SUM(o.estimated_line_revenue), 2), 0) AS estimated_revenue
FROM dim_date d
LEFT JOIN fact_order_line   o  ON o.order_date_key = d.date_key
LEFT JOIN dim_order_status  st ON st.status_key    = o.status_key
WHERE d.is_in_observation_window = 1
GROUP BY d.date_key, d.full_date, d.day_name, d.is_weekend;

-- ---------------------------------------------------------------------------
-- vw_business_health
-- The executive single row. Weights match assumption A-15 and the Python
-- implementation in freshiq.features.health - the two are reconciled by a test
-- so the dashboard and the pipeline can never disagree.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_business_health AS
WITH batch_totals AS (
    SELECT
        SUM(order_count)           AS total_orders,
        SUM(fulfilled_order_count) AS fulfilled_orders,
        SUM(quantity_units)        AS total_units,
        SUM(CASE WHEN is_expired = 1 THEN inventory_remaining ELSE 0 END)
                                   AS wasted_units,
        AVG(freshness_score)       AS avg_freshness,
        SUM(estimated_revenue)     AS estimated_revenue,
        SUM(estimated_waste_cost)  AS estimated_waste_cost,
        SUM(estimated_lost_revenue) AS estimated_lost_revenue
    FROM fact_inventory_batch
),
supplier_quality AS (
    SELECT AVG(quality_score) AS avg_quality
    FROM dim_supplier
    WHERE quality_score IS NOT NULL
)
SELECT
    ROUND(100.0 * t.fulfilled_orders / NULLIF(t.total_orders, 0), 2) AS fill_rate_pct,
    ROUND(100.0 * t.wasted_units     / NULLIF(t.total_units,  0), 2) AS waste_rate_pct,
    ROUND(t.avg_freshness, 2)                                        AS avg_freshness_score,
    ROUND(q.avg_quality,   2)                                        AS avg_supplier_quality,
    ROUND(t.estimated_revenue,      2)                               AS estimated_revenue,
    ROUND(t.estimated_waste_cost,   2)                               AS estimated_waste_cost,
    ROUND(t.estimated_lost_revenue, 2)                               AS estimated_lost_revenue,
    ROUND(
          0.30 * (100.0 * t.fulfilled_orders / NULLIF(t.total_orders, 0))
        + 0.30 * (100.0 - 100.0 * t.wasted_units / NULLIF(t.total_units, 0))
        + 0.20 * t.avg_freshness
        + 0.20 * q.avg_quality
    , 2) AS business_health_score
FROM batch_totals t CROSS JOIN supplier_quality q;
