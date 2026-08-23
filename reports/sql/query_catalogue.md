# FreshIQ - SQL Query Catalogue

> **Generated artefact.** Produced by `scripts/05_run_sql_queries.py`. Every query below was executed against `data/freshiq.db` at generation time, and the previews are real output - nothing here is untested.

- **Generated:** 2026-08-23 05:38:37
- **Queries:** 57 (57 executing cleanly)

---

## Index

| # | Query | Business question | Rows |
|---:|---|---|---:|
| 1 | [`inventory_position_summary`](#inventory-position-summary) | What is the overall inventory position right now? | 1 |
| 2 | [`inventory_by_temperature_regime`](#inventory-by-temperature-regime) | How does inventory performance differ by cold-chain requirement? | 3 |
| 3 | [`inventory_aging_buckets`](#inventory-aging-buckets) | How old is the stock we are holding? | 5 |
| 4 | [`stock_availability_by_category`](#stock-availability-by-category) | Which categories are at risk of stocking out? | 10 |
| 5 | [`inventory_turnover_ranking`](#inventory-turnover-ranking) | Which categories turn their stock fastest? | 10 |
| 6 | [`dead_stock_detail`](#dead-stock-detail) | Exactly which batches never attracted a single order? | 25 |
| 7 | [`inventory_utilisation_distribution`](#inventory-utilisation-distribution) | How is sell-through distributed across batches? | 5 |
| 8 | [`regional_inventory_balance`](#regional-inventory-balance) | Is stock evenly distributed across the network? | 4 |
| 9 | [`expiry_status_summary`](#expiry-status-summary) | What proportion of stock sits in each expiry state? | 4 |
| 10 | [`near_expiry_action_list`](#near-expiry-action-list) | What must a dark-store lead act on today? | 30 |
| 11 | [`shelf_life_vs_sell_through`](#shelf-life-vs-sell-through) | Do shorter-life products actually sell through faster? | 10 |
| 12 | [`freshness_percentiles_by_category`](#freshness-percentiles-by-category) | What does the freshness distribution look like per category? | 40 |
| 13 | [`days_to_expiry_distribution`](#days-to-expiry-distribution) | How much runway does the stock have? | 15 |
| 14 | [`post_expiry_orders`](#post-expiry-orders) | Which orders were raised against stock that had already expired? | 38 |
| 15 | [`freshness_at_fulfilment`](#freshness-at-fulfilment) | How fresh is stock when it actually reaches a customer? | 10 |
| 16 | [`waste_risk_ranking`](#waste-risk-ranking) | Which batches should be triaged first? | 25 |
| 17 | [`daily_demand_trend`](#daily-demand-trend) | How did demand move day by day? | 21 |
| 18 | [`rolling_7day_demand`](#rolling-7day-demand) | What is the smoothed demand trend? | 21 |
| 19 | [`demand_day_over_day_change`](#demand-day-over-day-change) | Where were the sharpest demand swings? | 21 |
| 20 | [`running_total_demand`](#running-total-demand) | How did cumulative demand build over the window? | 21 |
| 21 | [`demand_by_day_part`](#demand-by-day-part) | When during the day do orders arrive? | 5 |
| 22 | [`demand_by_weekday`](#demand-by-weekday) | Is there a weekday pattern worth planning around? | 7 |
| 23 | [`category_demand_share`](#category-demand-share) | Which categories drive demand volume? | 10 |
| 24 | [`demand_volatility_by_category`](#demand-volatility-by-category) | Which categories are predictable enough to plan tightly? | 10 |
| 25 | [`top_customers_by_volume`](#top-customers-by-volume) | Who are the largest demand nodes? | 20 |
| 26 | [`demand_archetype_behaviour`](#demand-archetype-behaviour) | Do different customer types behave differently? | 4 |
| 27 | [`supplier_leaderboard`](#supplier-leaderboard) | Who are our best and worst suppliers? | 20 |
| 28 | [`supplier_bottom_performers`](#supplier-bottom-performers) | Which suppliers should we be having a conversation with? | 20 |
| 29 | [`supplier_quality_by_sourcing_model`](#supplier-quality-by-sourcing-model) | Which sourcing model performs best overall? | 4 |
| 30 | [`supplier_quality_percentiles`](#supplier-quality-percentiles) | How is supplier quality distributed? | 10 |
| 31 | [`supplier_waste_contribution`](#supplier-waste-contribution) | Which suppliers account for most of our waste cost? | 25 |
| 32 | [`supplier_category_matrix`](#supplier-category-matrix) | Which suppliers are strongest in which categories? | 40 |
| 33 | [`inactive_suppliers`](#inactive-suppliers) | How much of the supply base is onboarded but dormant? | 4 |
| 34 | [`supplier_post_expiry_leakage`](#supplier-post-expiry-leakage) | Which suppliers' stock ends up in post-expiry orders? | 20 |
| 35 | [`waste_summary`](#waste-summary) | What is our total waste exposure? | 1 |
| 36 | [`waste_by_category`](#waste-by-category) | Where is waste concentrated? | 10 |
| 37 | [`waste_pareto`](#waste-pareto) | Does the 80/20 rule hold for waste? | 10 |
| 38 | [`waste_by_region`](#waste-by-region) | Is waste a network-wide problem or localised? | 4 |
| 39 | [`dead_stock_vs_expired`](#dead-stock-vs-expired) | Is waste driven by no demand, or by demand arriving too late? | 4 |
| 40 | [`lost_revenue_by_category`](#lost-revenue-by-category) | How much revenue did cancellations cost us? | 10 |
| 41 | [`total_value_leak`](#total-value-leak) | What is the combined cost of waste plus lost sales? | 10 |
| 42 | [`category_scorecard`](#category-scorecard) | How is every category performing overall? | 10 |
| 43 | [`abc_classification`](#abc-classification) | Which categories carry the revenue? | 3 |
| 44 | [`abc_xyz_matrix`](#abc-xyz-matrix) | How should each category be planned? | 5 |
| 45 | [`category_contribution_pareto`](#category-contribution-pareto) | How concentrated is revenue? | 10 |
| 46 | [`department_rollup`](#department-rollup) | How do departments compare? | 6 |
| 47 | [`category_efficiency_ranking`](#category-efficiency-ranking) | Which categories generate most revenue per unit of waste? | 10 |
| 48 | [`food_type_analysis`](#food-type-analysis) | Do dietary segments behave differently? | 10 |
| 49 | [`movement_class_by_category`](#movement-class-by-category) | Which categories have the most slow-moving stock? | 10 |
| 50 | [`business_health_scorecard`](#business-health-scorecard) | One number for the weekly leadership meeting, plus its components. | 1 |
| 51 | [`executive_kpi_summary`](#executive-kpi-summary) | The headline numbers on one row. | 1 |
| 52 | [`fulfilment_funnel`](#fulfilment-funnel) | Where do orders drop out? | 3 |
| 53 | [`action_queue`](#action-queue) | What needs doing, ordered by urgency and value? | 3 |
| 54 | [`dark_store_performance`](#dark-store-performance) | Which dark stores are performing best? | 25 |
| 55 | [`fill_rate_vs_waste_tradeoff`](#fill-rate-vs-waste-tradeoff) | Which categories manage BOTH sides of the trade-off well? | 10 |
| 56 | [`replenishment_priority_list`](#replenishment-priority-list) | What should the supply planner order today? | 25 |
| 57 | [`data_quality_monitor`](#data-quality-monitor) | Is the model still internally consistent after the latest load? | 6 |

---

## 01 Inventory Health

### inventory_position_summary

**Question.** What is the overall inventory position right now?

```sql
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
```

**Result:** 1 row(s), 7 column(s).

|   total_batches |   total_units |   units_sold |   units_remaining |   sell_through_pct |   dead_stock_batches |   dead_stock_rate_pct |
|----------------:|--------------:|-------------:|------------------:|-------------------:|---------------------:|----------------------:|
|            1000 |         25794 |         5298 |             20496 |              20.54 |                  353 |                  35.3 |

### inventory_by_temperature_regime

**Question.** How does inventory performance differ by cold-chain requirement?

```sql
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
```

**Result:** 3 row(s), 7 column(s).

| temperature_regime   |   batches |   units_held |   avg_freshness |   avg_days_to_expiry |   dead_stock_rate_pct |   estimated_waste_cost |
|:---------------------|----------:|-------------:|----------------:|---------------------:|----------------------:|-----------------------:|
| CHILLED              |       514 |        12754 |           51.31 |                    2 |                 34.82 |               253102   |
| AMBIENT              |       216 |         5759 |            1.41 |                    2 |                 34.26 |               113209   |
| FRESH                |       270 |         7281 |           51.5  |                    2 |                 37.04 |                60182.2 |

### inventory_aging_buckets

**Question.** How old is the stock we are holding?

```sql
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
```

**Result:** 5 row(s), 5 column(s).

| age_bucket         |   batches |   units_remaining |   avg_freshness |   estimated_value_held |
|:-------------------|----------:|------------------:|----------------:|-----------------------:|
| 1. 0-25% of life   |       348 |              7072 |           99.01 |               505484   |
| 2. 25-50% of life  |        38 |               707 |           63.89 |                28800.3 |
| 3. 50-75% of life  |        67 |              1419 |           43.6  |                80446.6 |
| 4. 75-100% of life |       154 |              3234 |            5.05 |               201709   |
| 5. Past shelf life |       393 |              8064 |            0    |               507242   |

### stock_availability_by_category

**Question.** Which categories are at risk of stocking out?

```sql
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
```

**Result:** 10 row(s), 6 column(s).

| category         |   batches |   batches_with_stock |   availability_pct |   units_available |   avg_reorder_point |
|:-----------------|----------:|---------------------:|-------------------:|------------------:|--------------------:|
| Dairy & Chilled  |       103 |                   62 |              60.19 |              1523 |               140.8 |
| Fresh Vegetables |        91 |                   56 |              61.54 |              1226 |               112.3 |
| Bakery           |        98 |                   61 |              62.24 |              1524 |               164.3 |
| Ready-to-Cook    |       111 |                   71 |              63.96 |              1558 |               216   |
| Staples - Pasta  |       102 |                   66 |              64.71 |              1701 |               311.1 |

### inventory_turnover_ranking

**Question.** Which categories turn their stock fastest?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category           |   avg_turnover |   units_sold |   turnover_rank |   vs_average |
|:-------------------|---------------:|-------------:|----------------:|-------------:|
| Bakery             |         0.5186 |          735 |               1 |       0.1425 |
| Fresh Vegetables   |         0.461  |          603 |               2 |       0.0849 |
| Cut & Ready-to-Eat |         0.3938 |          635 |               3 |       0.0178 |
| Dairy & Chilled    |         0.379  |          516 |               4 |       0.0029 |
| Ready-to-Cook      |         0.3689 |          644 |               5 |      -0.0072 |

### dead_stock_detail

**Question.** Exactly which batches never attracted a single order?

```sql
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
```

**Result:** 25 row(s), 9 column(s).

|   food_id | category   | supplier_name            | dark_store     |   quantity_units |   days_to_expiry | expiry_status   |   estimated_cost_at_risk |   estimated_revenue_forgone |
|----------:|:-----------|:-------------------------|:---------------|-----------------:|-----------------:|:----------------|-------------------------:|----------------------------:|
|       975 | Seafood    | Coleman-Farley           | DS-North-Z3-02 |               48 |               -2 | Expired         |                   8025.6 |                       10560 |
|       960 | Seafood    | Hudson, Spence and Perez | DS-East-Z3-04  |               46 |                6 | Fresh           |                   7691.2 |                       10120 |
|       309 | Poultry    | Jenkins-Brooks           | DS-North-Z2-02 |               47 |                6 | Fresh           |                   6768   |                        8460 |
|       773 | Seafood    | Roth-Mathews             | DS-South-Z3-01 |               40 |               -1 | Expired         |                   6688   |                        8800 |
|       409 | Poultry    | Wilson Group             | DS-North-Z3-03 |               46 |                3 | Fresh           |                   6624   |                        8280 |

### inventory_utilisation_distribution

**Question.** How is sell-through distributed across batches?

```sql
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
```

**Result:** 5 row(s), 4 column(s).

| utilisation_band   |   batches |   pct_of_batches |   units_left |
|:-------------------|----------:|-----------------:|-------------:|
| 0% - nothing sold  |       713 |             71.3 |        18480 |
| 1-25%              |         1 |              0.1 |            7 |
| 25-50%             |        33 |              3.3 |          599 |
| 50-75%             |       110 |             11   |         1410 |
| 100% - sold out    |       143 |             14.3 |            0 |

### regional_inventory_balance

**Question.** Is stock evenly distributed across the network?

```sql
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
```

**Result:** 4 row(s), 7 column(s).

| region   |   dark_stores |   batches |   units_held |   units_per_dark_store |   sell_through_pct |   pct_of_network_stock |
|:---------|--------------:|----------:|-------------:|-----------------------:|-------------------:|-----------------------:|
| West     |            16 |       265 |         6902 |                  431.4 |              20.41 |                  26.76 |
| North    |            16 |       256 |         6645 |                  415.3 |              19.21 |                  25.76 |
| East     |            16 |       257 |         6486 |                  405.4 |              22.35 |                  25.15 |
| South    |            16 |       222 |         5761 |                  360.1 |              20.2  |                  22.33 |


---

## 02 Shelf Life

### expiry_status_summary

**Question.** What proportion of stock sits in each expiry state?

```sql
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
```

**Result:** 4 row(s), 6 column(s).

| expiry_status   |   batches |   pct_of_batches |   units_remaining |   avg_freshness |   estimated_exposure |
|:----------------|----------:|-----------------:|------------------:|----------------:|---------------------:|
| Expired         |       339 |             33.9 |              6944 |            0    |               426493 |
| Critical        |       130 |             13   |              2724 |           15.25 |               182138 |
| Near Expiry     |       127 |             12.7 |              2604 |            6.83 |               165040 |
| Fresh           |       404 |             40.4 |              8223 |           93.4  |                    0 |

### near_expiry_action_list

**Question.** What must a dark-store lead act on today?

```sql
SELECT
    food_id, category, dark_store, expiry_date, days_to_expiry, expiry_status,
    inventory_remaining, waste_risk_score, reorder_recommendation,
    estimated_value_at_risk
FROM vw_expiry_watchlist
ORDER BY urgency_rank, estimated_value_at_risk DESC
LIMIT 30;
```

**Result:** 30 row(s), 10 column(s).

|   food_id | category   | dark_store     | expiry_date   |   days_to_expiry | expiry_status   |   inventory_remaining |   waste_risk_score | reorder_recommendation   |   estimated_value_at_risk |
|----------:|:-----------|:---------------|:--------------|-----------------:|:----------------|----------------------:|-------------------:|:-------------------------|--------------------------:|
|       975 | Seafood    | DS-North-Z3-02 | 2025-03-19    |               -2 | Expired         |                    48 |                100 | Write off - expired      |                    8025.6 |
|       773 | Seafood    | DS-South-Z3-01 | 2025-03-20    |               -1 | Expired         |                    40 |                100 | Write off - expired      |                    6688   |
|       974 | Poultry    | DS-North-Z2-03 | 2025-03-17    |               -4 | Expired         |                    45 |                100 | Write off - expired      |                    6480   |
|       860 | Seafood    | DS-South-Z1-01 | 2025-03-17    |               -4 | Expired         |                    37 |                100 | Write off - expired      |                    6186.4 |
|       763 | Seafood    | DS-North-Z2-01 | 2025-03-17    |               -4 | Expired         |                    33 |                100 | Write off - expired      |                    5517.6 |

### shelf_life_vs_sell_through

**Question.** Do shorter-life products actually sell through faster?

```sql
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
```

**Result:** 10 row(s), 6 column(s).

| category           |   shelf_life_days |   avg_sell_through_pct |   avg_days_remaining |   batches | assessment                              |
|:-------------------|------------------:|-----------------------:|---------------------:|----------:|:----------------------------------------|
| Cut & Ready-to-Eat |                 2 |                  21.83 |                  2   |       105 | Concern - short life, weak sell-through |
| Poultry            |                 2 |                  20.1  |                  2.3 |       103 | Concern - short life, weak sell-through |
| Seafood            |                 2 |                  18.01 |                  1.8 |        92 | Concern - short life, weak sell-through |
| Bakery             |                 3 |                  27.81 |                  1.9 |        98 | Concern - short life, weak sell-through |
| Fresh Vegetables   |                 4 |                  25.18 |                  2.4 |        91 | Ambient - lower urgency                 |

### freshness_percentiles_by_category

**Question.** What does the freshness distribution look like per category?

```sql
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
```

**Result:** 40 row(s), 6 column(s).

| category           |   quartile |   batches |   min_freshness |   avg_freshness |   max_freshness |
|:-------------------|-----------:|----------:|----------------:|----------------:|----------------:|
| Bakery             |          1 |        25 |            0    |            0    |            0    |
| Bakery             |          2 |        25 |            0    |           25.33 |           66.67 |
| Bakery             |          3 |        24 |           66.67 |           94.44 |          100    |
| Bakery             |          4 |        24 |          100    |          100    |          100    |
| Cut & Ready-to-Eat |          1 |        27 |            0    |            0    |            0    |

### days_to_expiry_distribution

**Question.** How much runway does the stock have?

```sql
SELECT
    days_to_expiry,
    COUNT(*)                           AS batches,
    ROUND(SUM(inventory_remaining), 0) AS units,
    SUM(COUNT(*)) OVER (ORDER BY days_to_expiry) AS running_batch_total
FROM fact_inventory_batch
GROUP BY days_to_expiry
ORDER BY days_to_expiry;
```

**Result:** 15 row(s), 4 column(s).

|   days_to_expiry |   batches |   units |   running_batch_total |
|-----------------:|----------:|--------:|----------------------:|
|               -5 |        61 |    1277 |                    61 |
|               -4 |        71 |    1563 |                   132 |
|               -3 |        66 |    1222 |                   198 |
|               -2 |        68 |    1434 |                   266 |
|               -1 |        73 |    1448 |                   339 |

### post_expiry_orders

**Question.** Which orders were raised against stock that had already expired?

```sql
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
```

**Result:** 38 row(s), 8 column(s).

|   claim_id | order_timestamp     | category           | supplier_name                  | batch_expiry_date   |   days_to_expiry_at_order | status_name   |   allocated_units |
|-----------:|:--------------------|:-------------------|:-------------------------------|:--------------------|--------------------------:|:--------------|------------------:|
|        466 | 2025-03-21 04:34:00 | Cut & Ready-to-Eat | Giles, Weiss and Brown         | 2025-03-16          |                        -5 | Pending       |              32   |
|        479 | 2025-03-21 05:08:00 | Fresh Vegetables   | Yoder-Murray                   | 2025-03-16          |                        -5 | Pending       |              16.5 |
|        714 | 2025-03-21 01:57:00 | Fresh Vegetables   | Evans-Harrison                 | 2025-03-16          |                        -5 | Pending       |              10   |
|        804 | 2025-03-21 06:12:00 | Cut & Ready-to-Eat | Hampton-Lee                    | 2025-03-16          |                        -5 | Cancelled     |              43   |
|        371 | 2025-03-20 03:44:00 | Dairy & Chilled    | Ferguson, Henderson and Watson | 2025-03-16          |                        -4 | Pending       |              43   |

### freshness_at_fulfilment

**Question.** How fresh is stock when it actually reaches a customer?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category           |   fulfilled_orders |   avg_days_life_remaining |   worst_case_days |   post_expiry_orders |
|:-------------------|-------------------:|--------------------------:|------------------:|---------------------:|
| Poultry            |                 30 |                      10.7 |                 0 |                    0 |
| Staples - Pasta    |                 30 |                      11.8 |                 1 |                    0 |
| Cut & Ready-to-Eat |                 37 |                      12   |                 1 |                    0 |
| Seafood            |                 32 |                      12.1 |                 1 |                    0 |
| Ready-to-Cook      |                 38 |                      12.3 |                 3 |                    0 |

### waste_risk_ranking

**Question.** Which batches should be triaged first?

```sql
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
```

**Result:** 25 row(s), 9 column(s).

|   food_id | category   | dark_store     |   waste_risk_score | waste_risk_band   |   days_to_expiry |   units_at_risk |   estimated_exposure |   risk_rank |
|----------:|:-----------|:---------------|-------------------:|:------------------|-----------------:|----------------:|---------------------:|------------:|
|       556 | Seafood    | DS-North-Z2-01 |                100 | Critical          |                0 |              48 |               8025.6 |           1 |
|       975 | Seafood    | DS-North-Z3-02 |                100 | Critical          |               -2 |              48 |               8025.6 |           1 |
|       773 | Seafood    | DS-South-Z3-01 |                100 | Critical          |               -1 |              40 |               6688   |           1 |
|       974 | Poultry    | DS-North-Z2-03 |                100 | Critical          |               -4 |              45 |               6480   |           1 |
|       860 | Seafood    | DS-South-Z1-01 |                100 | Critical          |               -4 |              37 |               6186.4 |           1 |


---

## 03 Demand Analytics

### daily_demand_trend

**Question.** How did demand move day by day?

```sql
-- Driven from dim_date so zero-order days appear rather than vanish.
SELECT full_date, day_name, is_weekend, order_count,
       fulfilled_orders, cancelled_orders, quantity_ordered, estimated_revenue
FROM vw_daily_demand
ORDER BY full_date;
```

**Result:** 21 row(s), 8 column(s).

| full_date   | day_name   |   is_weekend |   order_count |   fulfilled_orders |   cancelled_orders |   quantity_ordered |   estimated_revenue |
|:------------|:-----------|-------------:|--------------:|-------------------:|-------------------:|-------------------:|--------------------:|
| 2025-03-01  | Saturday   |            1 |            40 |                 13 |                 13 |             608.25 |            14458.3  |
| 2025-03-02  | Sunday     |            1 |            47 |                 10 |                 24 |             819.67 |             9995.83 |
| 2025-03-03  | Monday     |            0 |            46 |                 17 |                 15 |             694.78 |            23863.3  |
| 2025-03-04  | Tuesday    |            0 |            44 |                 19 |                 11 |             838.75 |            27704.6  |
| 2025-03-05  | Wednesday  |            0 |            47 |                 20 |                 11 |             782.58 |            17390.8  |

### rolling_7day_demand

**Question.** What is the smoothed demand trend?

```sql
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
```

**Result:** 21 row(s), 4 column(s).

| full_date   |   quantity_ordered |   rolling_7d_avg |   rolling_3d_avg |
|:------------|-------------------:|-----------------:|-----------------:|
| 2025-03-01  |             608.25 |              nan |           nan    |
| 2025-03-02  |             819.67 |              nan |           nan    |
| 2025-03-03  |             694.78 |              nan |           707.57 |
| 2025-03-04  |             838.75 |              nan |           784.4  |
| 2025-03-05  |             782.58 |              nan |           772.04 |

### demand_day_over_day_change

**Question.** Where were the sharpest demand swings?

```sql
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
```

**Result:** 21 row(s), 6 column(s).

| full_date   |   quantity_ordered |   previous_day |   next_day |   change_units |   change_pct |
|:------------|-------------------:|---------------:|-----------:|---------------:|-------------:|
| 2025-03-01  |             608.25 |         nan    |     819.67 |         nan    |       nan    |
| 2025-03-02  |             819.67 |         608.25 |     694.78 |         211.42 |        34.76 |
| 2025-03-03  |             694.78 |         819.67 |     838.75 |        -124.89 |       -15.24 |
| 2025-03-04  |             838.75 |         694.78 |     782.58 |         143.97 |        20.72 |
| 2025-03-05  |             782.58 |         838.75 |     549.03 |         -56.17 |        -6.7  |

### running_total_demand

**Question.** How did cumulative demand build over the window?

```sql
SELECT
    full_date,
    quantity_ordered,
    ROUND(SUM(quantity_ordered) OVER (ORDER BY full_date), 2) AS running_total,
    ROUND(100.0 * SUM(quantity_ordered) OVER (ORDER BY full_date)
          / SUM(quantity_ordered) OVER (), 2)                 AS pct_of_period
FROM vw_daily_demand
ORDER BY full_date;
```

**Result:** 21 row(s), 4 column(s).

| full_date   |   quantity_ordered |   running_total |   pct_of_period |
|:------------|-------------------:|----------------:|----------------:|
| 2025-03-01  |             608.25 |          608.25 |            3.66 |
| 2025-03-02  |             819.67 |         1427.92 |            8.58 |
| 2025-03-03  |             694.78 |         2122.7  |           12.76 |
| 2025-03-04  |             838.75 |         2961.45 |           17.8  |
| 2025-03-05  |             782.58 |         3744.03 |           22.51 |

### demand_by_day_part

**Question.** When during the day do orders arrive?

```sql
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
```

**Result:** 5 row(s), 5 column(s).

| order_day_part   |   orders |   pct_of_orders |   units_ordered |   post_expiry_rate_pct |
|:-----------------|---------:|----------------:|----------------:|-----------------------:|
| Night            |      274 |            27.4 |         4650.17 |                   5.47 |
| Morning          |      243 |            24.3 |         4143.52 |                   3.7  |
| Afternoon        |      216 |            21.6 |         3563.57 |                   3.7  |
| Evening          |      188 |            18.8 |         3082.43 |                   2.66 |
| Late Night       |       79 |             7.9 |         1194.32 |                   1.27 |

### demand_by_weekday

**Question.** Is there a weekday pattern worth planning around?

```sql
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
```

**Result:** 7 row(s), 6 column(s).

| day_name   |   day_of_week |   orders |   units_ordered |   avg_order_size |   is_weekend |
|:-----------|--------------:|---------:|----------------:|-----------------:|-------------:|
| Monday     |             0 |      160 |         2540.45 |            15.88 |            0 |
| Tuesday    |             1 |      145 |         2750.32 |            18.97 |            0 |
| Wednesday  |             2 |      149 |         2366.53 |            15.88 |            0 |
| Thursday   |             3 |      144 |         2473.48 |            17.18 |            0 |
| Friday     |             4 |      123 |         1982.25 |            16.12 |            0 |

### category_demand_share

**Question.** Which categories drive demand volume?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category           |   orders |   units_ordered |   pct_of_demand |   cumulative_pct |
|:-------------------|---------:|----------------:|----------------:|-----------------:|
| Staples - Rice     |      122 |            2250 |           13.53 |            13.53 |
| Cut & Ready-to-Eat |      106 |            1940 |           11.66 |            25.19 |
| Ready-to-Cook      |      114 |            1918 |           11.53 |            36.72 |
| Bakery             |       94 |            1783 |           10.72 |            47.44 |
| Dairy & Chilled    |      110 |            1674 |           10.06 |            57.5  |

### demand_volatility_by_category

**Question.** Which categories are predictable enough to plan tightly?

```sql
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
```

**Result:** 10 row(s), 4 column(s).

| category           |   mean_daily_units |   variance |   days_observed |
|:-------------------|-------------------:|-----------:|----------------:|
| Staples - Rice     |             107.14 |    2831.26 |              21 |
| Cut & Ready-to-Eat |              92.38 |    3666.32 |              21 |
| Ready-to-Cook      |              91.33 |    5442.56 |              21 |
| Bakery             |              84.9  |    2205.14 |              21 |
| Dairy & Chilled    |              79.71 |    1306.45 |              21 |

### top_customers_by_volume

**Question.** Who are the largest demand nodes?

```sql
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
```

**Result:** 20 row(s), 8 column(s).

|   receiver_id | customer_name     | demand_archetype         |   orders |   units_ordered |   estimated_revenue |   fill_rate_pct |   volume_rank |
|--------------:|:------------------|:-------------------------|---------:|----------------:|--------------------:|----------------:|--------------:|
|           742 | Matthew Webb      | Community Bulk Buyer     |        5 |          120.17 |              2480   |           40    |             1 |
|           901 | Donald Caldwell   | Dark Store Replenishment |        4 |          120.17 |              1102.5 |           25    |             1 |
|           493 | Chelsea Powell    | Community Bulk Buyer     |        4 |          110    |              1820   |           25    |             3 |
|           532 | David Sellers DVM | Retail Consumer          |        3 |           95    |              2070   |           33.33 |             4 |
|           382 | Patricia Stevens  | Dark Store Replenishment |        3 |           93.5  |              2405   |           33.33 |             5 |

### demand_archetype_behaviour

**Question.** Do different customer types behave differently?

```sql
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
```

**Result:** 4 row(s), 6 column(s).

| demand_archetype         |   customers |   orders |   avg_order_units |   fill_rate_pct |   cancellation_rate_pct |
|:-------------------------|------------:|---------:|------------------:|----------------:|------------------------:|
| Institutional Bulk Buyer |         168 |      272 |             16.71 |           33.82 |                   36.4  |
| Community Bulk Buyer     |         168 |      268 |             17.85 |           35.82 |                   31.34 |
| Retail Consumer          |         135 |      230 |             15.42 |           31.3  |                   35.65 |
| Dark Store Replenishment |         153 |      230 |             16.35 |           34.35 |                   30.87 |


---

## 04 Supplier Performance

### supplier_leaderboard

**Question.** Who are our best and worst suppliers?

```sql
SELECT supplier_name, sourcing_model, region, quality_score, supplier_tier,
       batch_count, sell_through_pct, fill_rate_pct, dead_stock_rate_pct,
       estimated_revenue, estimated_waste_cost
FROM vw_supplier_scorecard
ORDER BY quality_score DESC
LIMIT 20;
```

**Result:** 20 row(s), 11 column(s).

| supplier_name                 | sourcing_model       | region   |   quality_score | supplier_tier     |   batch_count |   sell_through_pct |   fill_rate_pct |   dead_stock_rate_pct |   estimated_revenue |   estimated_waste_cost |
|:------------------------------|:---------------------|:---------|----------------:|:------------------|--------------:|-------------------:|----------------:|----------------------:|--------------------:|-----------------------:|
| Fuller, Vincent and Fernandez | Modern Trade Partner | South    |             100 | Strategic partner |             1 |                100 |             100 |                     0 |                8460 |                      0 |
| Yu-Rodriguez                  | Local Kirana Partner | East     |             100 | Strategic partner |             1 |                100 |             100 |                     0 |                 490 |                      0 |
| Thompson-Turner               | Bulk Kitchen Vendor  | North    |             100 | Strategic partner |             1 |                100 |             100 |                     0 |                1620 |                      0 |
| Williams and Sons             | Prepared-Food Vendor | North    |             100 | Strategic partner |             1 |                100 |             100 |                     0 |                 720 |                      0 |
| Simmons-Mcdaniel              | Bulk Kitchen Vendor  | East     |             100 | Strategic partner |             1 |                100 |             100 |                     0 |                1540 |                      0 |

### supplier_bottom_performers

**Question.** Which suppliers should we be having a conversation with?

```sql
-- Minimum batch count filters out suppliers with too little history to judge -
-- ranking someone bottom on a single batch would be noise, not a finding.
SELECT supplier_name, sourcing_model, quality_score, supplier_tier,
       batch_count, sell_through_pct, dead_stock_rate_pct, estimated_waste_cost
FROM vw_supplier_scorecard
WHERE batch_count >= 2
ORDER BY quality_score ASC
LIMIT 20;
```

**Result:** 20 row(s), 8 column(s).

| supplier_name             | sourcing_model       |   quality_score | supplier_tier   |   batch_count |   sell_through_pct |   dead_stock_rate_pct |   estimated_waste_cost |
|:--------------------------|:---------------------|----------------:|:----------------|--------------:|-------------------:|----------------------:|-----------------------:|
| Smith Group               | Prepared-Food Vendor |               0 | Exit candidate  |             5 |                  0 |                   100 |                 5228.8 |
| Ayers LLC                 | Prepared-Food Vendor |               0 | Exit candidate  |             2 |                  0 |                   100 |                 6404   |
| Cannon-Garcia             | Prepared-Food Vendor |               0 | Exit candidate  |             2 |                  0 |                   100 |                 1203.6 |
| Davis, Sanchez and Mendez | Prepared-Food Vendor |               0 | Exit candidate  |             2 |                  0 |                   100 |                 1591.2 |
| Gray PLC                  | Prepared-Food Vendor |               0 | Exit candidate  |             2 |                  0 |                   100 |                 1533.4 |

### supplier_quality_by_sourcing_model

**Question.** Which sourcing model performs best overall?

```sql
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
```

**Result:** 4 row(s), 7 column(s).

| sourcing_model       |   suppliers |   avg_quality_score |   avg_sell_through_pct |   avg_dead_stock_rate_pct |   estimated_revenue |   estimated_waste_cost |
|:---------------------|------------:|--------------------:|-----------------------:|--------------------------:|--------------------:|-----------------------:|
| Local Kirana Partner |         156 |               38.38 |                  23.24 |                     36.92 |            109126   |               118857   |
| Bulk Kitchen Vendor  |         158 |               38.35 |                  20.98 |                     34.49 |             83129.5 |               100624   |
| Prepared-Food Vendor |         158 |               38.11 |                  23.22 |                     35.81 |            119154   |               109214   |
| Modern Trade Partner |         165 |               37.21 |                  20.34 |                     35.14 |            103799   |                97797.6 |

### supplier_quality_percentiles

**Question.** How is supplier quality distributed?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

|   decile |   suppliers |   min_score |   avg_score |   max_score |
|---------:|------------:|------------:|------------:|------------:|
|        1 |          64 |        0    |        0.02 |        0.22 |
|        2 |          64 |        0.25 |        6.79 |       15    |
|        3 |          64 |       15    |       15.46 |       20    |
|        4 |          64 |       20.2  |       26.87 |       30    |
|        5 |          64 |       30    |       30.61 |       34.53 |

### supplier_waste_contribution

**Question.** Which suppliers account for most of our waste cost?

```sql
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
```

**Result:** 25 row(s), 6 column(s).

| supplier_name              |   estimated_waste_cost |   dead_stock_batches |   batch_count |   running_waste_cost |   cumulative_pct |
|:---------------------------|-----------------------:|---------------------:|--------------:|---------------------:|-----------------:|
| Coleman-Farley             |                8025.6  |                    2 |             2 |               8025.6 |             1.88 |
| Evans, Wright and Mitchell |                7188.75 |                    2 |             4 |              15214.4 |             3.57 |
| Roth-Mathews               |                6688    |                    1 |             1 |              21902.3 |             5.14 |
| Steele Ltd                 |                6480    |                    2 |             3 |              28382.3 |             6.65 |
| Ayers LLC                  |                6404    |                    2 |             2 |              34786.3 |             8.16 |

### supplier_category_matrix

**Question.** Which suppliers are strongest in which categories?

```sql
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
```

**Result:** 40 row(s), 6 column(s).

| sourcing_model      | category        |   batches |   avg_sell_through_pct |   avg_freshness |   estimated_revenue |
|:--------------------|:----------------|----------:|-----------------------:|----------------:|--------------------:|
| Bulk Kitchen Vendor | Seafood         |        22 |                  23.41 |           54.55 |            17633    |
| Bulk Kitchen Vendor | Poultry         |        32 |                  18.33 |           64.06 |            16854    |
| Bulk Kitchen Vendor | Bakery          |        26 |                  41.67 |           58.97 |            10586.7  |
| Bulk Kitchen Vendor | Staples - Pasta |        24 |                  17.36 |            1.02 |             8910    |
| Bulk Kitchen Vendor | Staples - Rice  |        28 |                  12.5  |            1.69 |             7919.16 |

### inactive_suppliers

**Question.** How much of the supply base is onboarded but dormant?

```sql
SELECT
    sourcing_model,
    COUNT(*)                                            AS total_suppliers,
    SUM(is_inactive)                                    AS inactive_suppliers,
    ROUND(100.0 * SUM(is_inactive) / COUNT(*), 2)       AS inactive_rate_pct
FROM dim_supplier
GROUP BY sourcing_model
ORDER BY inactive_rate_pct DESC;
```

**Result:** 4 row(s), 4 column(s).

| sourcing_model       |   total_suppliers |   inactive_suppliers |   inactive_rate_pct |
|:---------------------|------------------:|---------------------:|--------------------:|
| Local Kirana Partner |               256 |                  100 |               39.06 |
| Modern Trade Partner |               262 |                   97 |               37.02 |
| Prepared-Food Vendor |               246 |                   88 |               35.77 |
| Bulk Kitchen Vendor  |               236 |                   78 |               33.05 |

### supplier_post_expiry_leakage

**Question.** Which suppliers' stock ends up in post-expiry orders?

```sql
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
```

**Result:** 20 row(s), 5 column(s).

| supplier_name            | sourcing_model       |   total_orders |   post_expiry_orders |   post_expiry_rate_pct |
|:-------------------------|:---------------------|---------------:|---------------------:|-----------------------:|
| Williams Inc             | Modern Trade Partner |              1 |                    1 |                    100 |
| Rollins-Mclaughlin       | Bulk Kitchen Vendor  |              1 |                    1 |                    100 |
| Rogers-Maldonado         | Bulk Kitchen Vendor  |              1 |                    1 |                    100 |
| Pierce, Walsh and Rogers | Local Kirana Partner |              1 |                    1 |                    100 |
| Martinez PLC             | Local Kirana Partner |              1 |                    1 |                    100 |


---

## 05 Waste Analytics

### waste_summary

**Question.** What is our total waste exposure?

```sql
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
```

**Result:** 1 row(s), 6 column(s).

|   total_batches |   expired_batches |   units_wasted |   estimated_waste_cost |   estimated_at_risk |   waste_rate_pct |
|----------------:|------------------:|---------------:|-----------------------:|--------------------:|-----------------:|
|            1000 |               339 |           6944 |                 426493 |              347178 |            26.92 |

### waste_by_category

**Question.** Where is waste concentrated?

```sql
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
```

**Result:** 10 row(s), 8 column(s).

| category        | temperature_regime   |   shelf_life_days |   batches |   expired_batches |   estimated_waste_cost |   pct_of_total_waste |   waste_as_pct_of_revenue |
|:----------------|:---------------------|------------------:|----------:|------------------:|-----------------------:|---------------------:|--------------------------:|
| Seafood         | CHILLED              |                 2 |        92 |                37 |                91628.4 |                21.48 |                     97.3  |
| Poultry         | CHILLED              |                 2 |       103 |                29 |                64560   |                15.14 |                     88.93 |
| Staples - Pasta | AMBIENT              |               270 |       102 |                33 |                61633.5 |                14.45 |                    162.15 |
| Staples - Rice  | AMBIENT              |               180 |       114 |                38 |                51575.3 |                12.09 |                    124.79 |
| Dairy & Chilled | CHILLED              |                 7 |       103 |                36 |                36542.3 |                 8.57 |                    128.86 |

### waste_pareto

**Question.** Does the 80/20 rule hold for waste?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category        |   waste_cost |   pct_of_waste |   cumulative_pct |   waste_rank |
|:----------------|-------------:|---------------:|-----------------:|-------------:|
| Seafood         |      91628.4 |          21.48 |            21.48 |            1 |
| Poultry         |      64560   |          15.14 |            36.62 |            2 |
| Staples - Pasta |      61633.5 |          14.45 |            51.07 |            3 |
| Staples - Rice  |      51575.3 |          12.09 |            63.17 |            4 |
| Dairy & Chilled |      36542.3 |           8.57 |            71.73 |            5 |

### waste_by_region

**Question.** Is waste a network-wide problem or localised?

```sql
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
```

**Result:** 4 row(s), 6 column(s).

| region   |   batches |   expired_batches |   expiry_rate_pct |   estimated_waste_cost |   avg_waste_risk_score |
|:---------|----------:|------------------:|------------------:|-----------------------:|-----------------------:|
| North    |       256 |                89 |             34.77 |               137669   |                  70.83 |
| West     |       265 |                90 |             33.96 |                99377.1 |                  70.13 |
| East     |       257 |                87 |             33.85 |                98982.9 |                  69.62 |
| South    |       222 |                73 |             32.88 |                90463.5 |                  70.88 |

### dead_stock_vs_expired

**Question.** Is waste driven by no demand, or by demand arriving too late?

```sql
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
```

**Result:** 4 row(s), 5 column(s).

| waste_pattern                        |   batches |   units_remaining |   estimated_waste_cost |   pct_of_batches |
|:-------------------------------------|----------:|------------------:|-----------------------:|-----------------:|
| Partly sold, expired with stock left |       233 |              4157 |                 241680 |             23.3 |
| Never ordered, now expired           |       106 |              2787 |                 184813 |             10.6 |
| Never ordered, still in date         |       247 |              6373 |                      0 |             24.7 |
| Partly sold, still in date           |       414 |              7179 |                      0 |             41.4 |

### lost_revenue_by_category

**Question.** How much revenue did cancellations cost us?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category        |   cancelled_orders |   units_released |   estimated_lost_revenue |   cancellation_rate_pct |
|:----------------|-------------------:|-----------------:|-------------------------:|------------------------:|
| Seafood         |                 37 |              489 |                 107672   |                   34.26 |
| Poultry         |                 40 |              472 |                  84882   |                   39.22 |
| Staples - Rice  |                 49 |             1079 |                  70145.8 |                   40.16 |
| Staples - Pasta |                 30 |              532 |                  47895   |                   34.48 |
| Ready-to-Cook   |                 33 |              657 |                  46004   |                   28.95 |

### total_value_leak

**Question.** What is the combined cost of waste plus lost sales?

```sql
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
```

**Result:** 10 row(s), 6 column(s).

| category        |   waste_cost |   lost_revenue |   total_value_leak |   estimated_revenue |   leak_as_pct_of_revenue |
|:----------------|-------------:|---------------:|-------------------:|--------------------:|-------------------------:|
| Seafood         |      91628.4 |       107672   |           199300   |             94174.7 |                   211.63 |
| Poultry         |      64560   |        84882   |           149442   |             72594   |                   205.86 |
| Staples - Rice  |      51575.3 |        70145.8 |           121721   |             41329.2 |                   294.52 |
| Staples - Pasta |      61633.5 |        47895   |           109528   |             38010   |                   288.16 |
| Ready-to-Cook   |      32720.2 |        46004   |            78724.2 |             45098.7 |                   174.56 |


---

## 06 Category Analysis

### category_scorecard

**Question.** How is every category performing overall?

```sql
SELECT * FROM vw_category_performance ORDER BY estimated_revenue DESC;
```

**Result:** 10 row(s), 23 column(s).

| category        | department     | temperature_regime   |   shelf_life_days |   batch_count |   total_units |   units_sold |   units_remaining |   dead_stock_batches |   total_orders |   sell_through_pct |   waste_rate_pct |   dead_stock_rate_pct |   avg_freshness_score |   avg_waste_risk_score |   avg_inventory_turnover |   estimated_revenue |   estimated_waste_cost |   estimated_lost_revenue |   estimated_gross_profit |   revenue_contribution_pct | abc_class   | xyz_class   |
|:----------------|:---------------|:---------------------|------------------:|--------------:|--------------:|-------------:|------------------:|---------------------:|---------------:|-------------------:|-----------------:|----------------------:|----------------------:|-----------------------:|-------------------------:|--------------------:|-----------------------:|-------------------------:|-------------------------:|---------------------------:|:------------|:------------|
| Seafood         | Meat & Seafood | CHILLED              |                 2 |            92 |          2081 |      428.067 |           1652.93 |                   31 |            108 |              20.57 |            26.33 |                 33.7  |                 51.63 |                  68.78 |                   0.2885 |             94174.7 |                91628.4 |                 107672   |                  22601.9 |                      22.68 | A           | Y           |
| Poultry         | Meat & Seafood | CHILLED              |                 2 |           103 |          2324 |      403.3   |           1920.7  |                   35 |            102 |              17.35 |            19.29 |                 33.98 |                 61.65 |                  63.15 |                   0.3633 |             72594   |                64560   |                  84882   |                  14518.8 |                      17.48 | A           | Y           |
| Ready-to-Cook   | Packaged Fresh | CHILLED              |                 5 |           111 |          2819 |      644.267 |           2174.73 |                   39 |            114 |              22.85 |            24.38 |                 35.14 |                 45.59 |                  70.85 |                   0.3689 |             45098.7 |                32720.2 |                  46004   |                  14431.6 |                      10.86 | A           | Y           |
| Staples - Rice  | Staples        | AMBIENT              |               180 |           114 |          3133 |      635.833 |           2497.17 |                   33 |            122 |              20.29 |            28.78 |                 28.95 |                  1.69 |                  79.13 |                   0.361  |             41329.2 |                51575.3 |                  70145.8 |                   4959.5 |                       9.95 | A           | Y           |
| Staples - Pasta | Staples        | AMBIENT              |               270 |           102 |          2626 |      422.333 |           2203.67 |                   41 |             87 |              16.08 |            30.68 |                 40.2  |                  1.1  |                  79.52 |                   0.351  |             38010   |                61633.5 |                  47895   |                   5701.5 |                       9.15 | A           | Y           |

### abc_classification

**Question.** Which categories carry the revenue?

```sql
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
```

**Result:** 3 row(s), 6 column(s).

| abc_class   |   categories |   estimated_revenue |   pct_of_revenue |   avg_waste_rate_pct |   avg_sell_through_pct |
|:------------|-------------:|--------------------:|-----------------:|---------------------:|-----------------------:|
| A           |            5 |            291206   |            70.12 |                25.89 |                  19.43 |
| B           |            3 |             86319.6 |            20.79 |                29.32 |                  22.85 |
| C           |            2 |             37682.1 |             9.07 |                24.84 |                  19.11 |

### abc_xyz_matrix

**Question.** How should each category be planned?

```sql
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
```

**Result:** 5 row(s), 6 column(s).

| abc_xyz_class   |   categories | category_list                                                |   batches |   estimated_revenue |   avg_safety_stock |
|:----------------|-------------:|:-------------------------------------------------------------|----------:|--------------------:|-------------------:|
| AY              |            5 | Ready-to-Cook,Staples - Rice,Staples - Pasta,Poultry,Seafood |       522 |            291206   |              106.9 |
| BY              |            2 | Bakery,Cut & Ready-to-Eat                                    |       203 |             57962.5 |               91.3 |
| BX              |            1 | Dairy & Chilled                                              |       103 |             28357.1 |               61.1 |
| CX              |            1 | Fresh Vegetables                                             |        91 |             21102.1 |               44.3 |
| CY              |            1 | Fresh Fruits                                                 |        81 |             16580   |               72.6 |

### category_contribution_pareto

**Question.** How concentrated is revenue?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category        |   estimated_revenue |   revenue_contribution_pct |   cumulative_pct |   revenue_rank |
|:----------------|--------------------:|---------------------------:|-----------------:|---------------:|
| Seafood         |             94174.7 |                      22.68 |            22.68 |              1 |
| Poultry         |             72594   |                      17.48 |            40.16 |              2 |
| Ready-to-Cook   |             45098.7 |                      10.86 |            51.02 |              3 |
| Staples - Rice  |             41329.2 |                       9.95 |            60.97 |              4 |
| Staples - Pasta |             38010   |                       9.15 |            70.12 |              5 |

### department_rollup

**Question.** How do departments compare?

```sql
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
```

**Result:** 6 row(s), 8 column(s).

| department          |   categories |   batches |   units_held |   estimated_revenue |   estimated_waste_cost |   avg_sell_through_pct |   avg_freshness |
|:--------------------|-------------:|----------:|-------------:|--------------------:|-----------------------:|-----------------------:|----------------:|
| Meat & Seafood      |            2 |       195 |         4405 |            166769   |               156188   |                  18.96 |           56.64 |
| Staples             |            2 |       216 |         5759 |             79339.2 |               113209   |                  18.18 |            1.4  |
| Fruits & Vegetables |            3 |       277 |         7320 |             66264.6 |                69147.8 |                  20.4  |           52.32 |
| Packaged Fresh      |            1 |       111 |         2819 |             45098.7 |                32720.2 |                  22.85 |           45.59 |
| Bakery              |            1 |        98 |         2726 |             29380   |                18685.3 |                  26.94 |           54.08 |

### category_efficiency_ranking

**Question.** Which categories generate most revenue per unit of waste?

```sql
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
```

**Result:** 10 row(s), 6 column(s).

| category           |   estimated_revenue |   estimated_waste_cost |   revenue_per_waste_rupee |   sell_through_pct |   efficiency_rank |
|:-------------------|--------------------:|-----------------------:|--------------------------:|-------------------:|------------------:|
| Bakery             |             29380   |                18685.3 |                      1.57 |              26.94 |                 1 |
| Fresh Vegetables   |             21102.1 |                14555.6 |                      1.45 |              25.74 |                 2 |
| Ready-to-Cook      |             45098.7 |                32720.2 |                      1.38 |              22.85 |                 3 |
| Poultry            |             72594   |                64560   |                      1.12 |              17.35 |                 4 |
| Cut & Ready-to-Eat |             28582.5 |                27651   |                      1.03 |              22.97 |                 5 |

### food_type_analysis

**Question.** Do dietary segments behave differently?

```sql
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
```

**Result:** 10 row(s), 6 column(s).

| category         | department          |   batches |   avg_demand_score |   avg_fill_rate_pct |   avg_waste_risk |
|:-----------------|:--------------------|----------:|-------------------:|--------------------:|-----------------:|
| Poultry          | Meat & Seafood      |       103 |              51.69 |               20.1  |            63.15 |
| Seafood          | Meat & Seafood      |        92 |              51.64 |               18.01 |            68.78 |
| Bakery           | Bakery              |        98 |              51.47 |               27.81 |            64.62 |
| Fresh Vegetables | Fruits & Vegetables |        91 |              50.78 |               25.18 |            66.48 |
| Staples - Rice   | Staples             |       114 |              50.33 |               20.1  |            79.13 |

### movement_class_by_category

**Question.** Which categories have the most slow-moving stock?

```sql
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
```

**Result:** 10 row(s), 5 column(s).

| category         |   fast_moving |   medium_moving |   slow_moving |   slow_moving_pct |
|:-----------------|--------------:|----------------:|--------------:|------------------:|
| Fresh Fruits     |            19 |              29 |            33 |             40.74 |
| Staples - Pasta  |            19 |              42 |            41 |             40.2  |
| Dairy & Chilled  |            29 |              36 |            38 |             36.89 |
| Fresh Vegetables |            23 |              35 |            33 |             36.26 |
| Ready-to-Cook    |            30 |              42 |            39 |             35.14 |


---

## 07 Operational Kpis

### business_health_scorecard

**Question.** One number for the weekly leadership meeting, plus its components.

```sql
SELECT * FROM vw_business_health;
```

**Result:** 1 row(s), 8 column(s).

|   fill_rate_pct |   waste_rate_pct |   avg_freshness_score |   avg_supplier_quality |   estimated_revenue |   estimated_waste_cost |   estimated_lost_revenue |   business_health_score |
|----------------:|-----------------:|----------------------:|-----------------------:|--------------------:|-----------------------:|-------------------------:|------------------------:|
|            33.9 |            26.92 |                 40.58 |                     38 |              415208 |                 426493 |                   484054 |                   47.81 |

### executive_kpi_summary

**Question.** The headline numbers on one row.

```sql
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
```

**Result:** 1 row(s), 8 column(s).

|   total_batches |   total_orders |   active_suppliers |   active_customers |   estimated_revenue |   estimated_waste_cost |   estimated_lost_revenue |   fill_rate_pct |
|----------------:|---------------:|-------------------:|-------------------:|--------------------:|-----------------------:|-------------------------:|----------------:|
|            1000 |           1000 |                637 |                624 |              415208 |                 426493 |                   484054 |            33.9 |

### fulfilment_funnel

**Question.** Where do orders drop out?

```sql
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
```

**Result:** 3 row(s), 5 column(s).

| status_name   |   orders |   pct_of_orders |   units |   estimated_revenue |
|:--------------|---------:|----------------:|--------:|--------------------:|
| Completed     |      339 |            33.9 | 5298.3  |              415208 |
| Cancelled     |      336 |            33.6 | 5893.27 |                   0 |
| Pending       |      325 |            32.5 | 5442.43 |                   0 |

### action_queue

**Question.** What needs doing, ordered by urgency and value?

```sql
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
```

**Result:** 3 row(s), 5 column(s).

| reorder_recommendation                |   batches |   units_involved |   estimated_value |   avg_waste_risk |
|:--------------------------------------|----------:|-----------------:|------------------:|-----------------:|
| Reorder - below reorder point         |       432 |            10657 |            690451 |            64    |
| Write off - expired                   |       339 |             6944 |            426493 |            90.28 |
| Reorder urgently - no stock available |       229 |             2894 |            206738 |            52.8  |

### dark_store_performance

**Question.** Which dark stores are performing best?

```sql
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
```

**Result:** 25 row(s), 10 column(s).

| dark_store     | zone     | region   |   batches |   units_held |   sell_through_pct |   dead_stock_rate_pct |   estimated_revenue |   estimated_waste_cost |   revenue_rank |
|:---------------|:---------|:---------|----------:|-------------:|-------------------:|----------------------:|--------------------:|-----------------------:|---------------:|
| DS-East-Z1-02  | East-Z1  | East     |        19 |          520 |              47.45 |                 21.05 |             21496.2 |                7235.88 |              1 |
| DS-East-Z2-04  | East-Z2  | East     |        19 |          572 |              25    |                 26.32 |             17138.3 |                9088.3  |              2 |
| DS-North-Z4-02 | North-Z4 | North    |        28 |          750 |              25.09 |                 35.71 |             16850   |                6991    |              3 |
| DS-East-Z2-01  | East-Z2  | East     |        24 |          571 |              27.35 |                 50    |             16680   |               12005.3  |              4 |
| DS-West-Z2-03  | West-Z2  | West     |        26 |          753 |              27.29 |                 34.62 |             13491.7 |                9157.25 |              5 |

### fill_rate_vs_waste_tradeoff

**Question.** Which categories manage BOTH sides of the trade-off well?

```sql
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
```

**Result:** 10 row(s), 4 column(s).

| category           |   fill_rate_pct |   waste_rate_pct | quadrant                            |
|:-------------------|----------------:|-----------------:|:------------------------------------|
| Bakery             |           44.68 |            24.48 | Best - good service, low waste      |
| Fresh Vegetables   |           38.37 |            23.68 | Best - good service, low waste      |
| Ready-to-Cook      |           35.96 |            24.38 | Best - good service, low waste      |
| Cut & Ready-to-Eat |           34.91 |            34.19 | Worst - poor service AND high waste |
| Staples - Pasta    |           34.48 |            30.68 | Worst - poor service AND high waste |

### replenishment_priority_list

**Question.** What should the supply planner order today?

```sql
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
```

**Result:** 25 row(s), 6 column(s).

| category        | dark_store     |   batches_below_reorder_point |   units_short |   avg_safety_stock |   lead_time_days |
|:----------------|:---------------|------------------------------:|--------------:|-------------------:|-----------------:|
| Staples - Rice  | DS-West-Z3-01  |                             4 |        1878.8 |              155.8 |                1 |
| Staples - Rice  | DS-West-Z4-02  |                             4 |        1864.3 |              155.8 |                1 |
| Staples - Rice  | DS-East-Z2-02  |                             4 |        1810.5 |              155.8 |                1 |
| Staples - Pasta | DS-South-Z2-03 |                             5 |        1499.5 |              103   |                1 |
| Staples - Rice  | DS-North-Z3-04 |                             3 |        1408.6 |              155.8 |                1 |

### data_quality_monitor

**Question.** Is the model still internally consistent after the latest load?

```sql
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
```

**Result:** 6 row(s), 2 column(s).

| check_name                           |   violation_count |
|:-------------------------------------|------------------:|
| Orphan order lines (no batch)        |                 0 |
| Batches with no supplier             |                 0 |
| Fulfilled units exceeding stock held |                 0 |
| Negative inventory                   |                 0 |
| Freshness score out of range         |                 0 |
