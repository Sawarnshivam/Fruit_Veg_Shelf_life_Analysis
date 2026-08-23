-- ===========================================================================
-- FreshIQ - Fresh Produce Inventory & Shelf-Life Analytics
-- Dimensional model: star schema
-- ---------------------------------------------------------------------------
-- Target engine : SQLite 3.35+ (runnable with zero install)
-- PostgreSQL    : see sql/ddl/postgres_notes.sql for the dialect differences
--
-- Design notes
-- ------------
-- * TWO fact tables at their natural grains (inventory batch, order line).
--   They are never joined directly to each other for aggregation: doing so
--   fans batch Quantity out across order lines and multiplies stock. They are
--   compared through conformed dimensions instead, which is the entire point
--   of dimensional modelling.
--
-- * Surrogate integer keys on every dimension, with the natural key retained
--   so any row can be traced back to the source CSV.
--
-- * Date keys are YYYYMMDD integers - they sort and join as integers while
--   staying readable in a raw query result.
--
-- * Every monetary column is prefixed Estimated_. The source contains no price
--   or cost data (finding SEM-07); these are modelled from assumptions A-04
--   and A-05 and must never be presented as recorded figures.
-- ===========================================================================

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS vw_business_health;
DROP VIEW  IF EXISTS vw_daily_demand;
DROP VIEW  IF EXISTS vw_supplier_scorecard;
DROP VIEW  IF EXISTS vw_category_performance;
DROP VIEW  IF EXISTS vw_expiry_watchlist;
DROP VIEW  IF EXISTS vw_inventory_health;
DROP TABLE IF EXISTS fact_order_line;
DROP TABLE IF EXISTS fact_inventory_batch;
DROP TABLE IF EXISTS dim_order_status;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_supplier;
DROP TABLE IF EXISTS dim_location;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_date;

-- ===========================================================================
-- DIMENSIONS
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- dim_date
-- Generated rather than derived from observed dates, so that days with no
-- activity still exist. Without them, a daily demand series silently skips
-- quiet days and every rolling average is computed across calendar gaps.
--
-- is_in_observation_window makes limitation SEM-01 structural instead of
-- editorial: a 30-day rolling measure can test this flag and return
-- "insufficient history" rather than a misleading partial average.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key                 INTEGER PRIMARY KEY,          -- YYYYMMDD
    full_date                DATE    NOT NULL UNIQUE,
    day_of_week              INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    day_name                 TEXT    NOT NULL,
    day_of_month             INTEGER NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    week_of_year             INTEGER NOT NULL CHECK (week_of_year BETWEEN 1 AND 53),
    month_number             INTEGER NOT NULL CHECK (month_number BETWEEN 1 AND 12),
    month_name               TEXT    NOT NULL,
    quarter                  INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year                     INTEGER NOT NULL,
    is_weekend               INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    is_in_observation_window INTEGER NOT NULL CHECK (is_in_observation_window IN (0, 1))
);

-- ---------------------------------------------------------------------------
-- dim_product
-- Deliberately flat (star, not snowflake). Department -> Category is kept as
-- columns rather than a separate table: at ten rows the normalisation saves
-- nothing measurable while costing an extra join on every single query and an
-- extra relationship hop in the Power BI model.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_product (
    product_key         INTEGER PRIMARY KEY,
    food_name           TEXT    NOT NULL UNIQUE,           -- natural key
    category            TEXT    NOT NULL,
    department          TEXT    NOT NULL,
    temperature_regime  TEXT    NOT NULL
                        CHECK (temperature_regime IN ('FRESH', 'CHILLED', 'AMBIENT')),
    shelf_life_days     INTEGER NOT NULL CHECK (shelf_life_days > 0),
    near_expiry_days    INTEGER NOT NULL CHECK (near_expiry_days >= 0),
    unit_price_inr      REAL    NOT NULL CHECK (unit_price_inr > 0),   -- A-04, modelled
    unit_cost_inr       REAL    NOT NULL CHECK (unit_cost_inr  > 0),   -- A-05, modelled
    gross_margin_pct    REAL    NOT NULL CHECK (gross_margin_pct BETWEEN 0 AND 1),
    is_perishable       INTEGER NOT NULL CHECK (is_perishable IN (0, 1)),
    CHECK (near_expiry_days <= shelf_life_days),
    CHECK (unit_cost_inr <= unit_price_inr)
);

-- ---------------------------------------------------------------------------
-- dim_location
-- Derived hierarchy (A-17). Supplier city is authoritative; the source's 963
-- distinct cities across 1,000 suppliers cannot group, so Region/Zone/Dark
-- Store are assigned deterministically by hash. These are reporting
-- conveniences, not real catchments - see limitation L-04.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_location (
    location_key INTEGER PRIMARY KEY,
    city         TEXT NOT NULL UNIQUE,                     -- natural key
    dark_store   TEXT NOT NULL,
    zone         TEXT NOT NULL,
    region       TEXT NOT NULL
                 CHECK (region IN ('North', 'South', 'East', 'West'))
);

-- ---------------------------------------------------------------------------
-- dim_supplier
-- quality_score is NULL for suppliers who never listed stock: they cannot be
-- scored on outcomes that never occurred. NULL is the honest value - zero
-- would rank them alongside genuinely poor performers.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_supplier (
    supplier_key        INTEGER PRIMARY KEY,
    provider_id         INTEGER NOT NULL UNIQUE,           -- natural key
    supplier_name       TEXT    NOT NULL,
    supplier_type       TEXT    NOT NULL,
    sourcing_model      TEXT    NOT NULL,
    city                TEXT,
    location_key        INTEGER,
    contact_normalised  TEXT,
    is_contact_valid    INTEGER NOT NULL DEFAULT 0 CHECK (is_contact_valid IN (0, 1)),
    is_inactive         INTEGER NOT NULL DEFAULT 0 CHECK (is_inactive IN (0, 1)),
    quality_score       REAL    CHECK (quality_score BETWEEN 0 AND 100),
    supplier_rank       INTEGER,
    supplier_tier       TEXT,
    FOREIGN KEY (location_key) REFERENCES dim_location (location_key)
);

-- ---------------------------------------------------------------------------
-- dim_customer
-- stated_city is descriptive ONLY. It overlaps supplier cities on 5.7% of
-- records, so treating it as a fulfilment location would imply the cross-city
-- delivery a ten-minute model cannot perform (limitation L-03). There is
-- deliberately no location_key here.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_customer (
    customer_key     INTEGER PRIMARY KEY,
    receiver_id      INTEGER NOT NULL UNIQUE,              -- natural key
    customer_name    TEXT    NOT NULL,
    customer_type    TEXT    NOT NULL,
    demand_archetype TEXT    NOT NULL,
    stated_city      TEXT,
    is_dormant       INTEGER NOT NULL DEFAULT 0 CHECK (is_dormant IN (0, 1))
);

-- ---------------------------------------------------------------------------
-- dim_order_status
-- A three-row dimension rather than a text column, because it carries the
-- derived booleans that nearly every measure depends on. Defining "fulfilled"
-- in one place means a future decision to reclassify Pending changes one row,
-- not fifty measures.
-- ---------------------------------------------------------------------------
CREATE TABLE dim_order_status (
    status_key   INTEGER PRIMARY KEY,
    status_name  TEXT    NOT NULL UNIQUE,
    is_fulfilled INTEGER NOT NULL CHECK (is_fulfilled IN (0, 1)),
    is_lost      INTEGER NOT NULL CHECK (is_lost      IN (0, 1)),
    is_open      INTEGER NOT NULL CHECK (is_open      IN (0, 1)),
    CHECK (is_fulfilled + is_lost + is_open = 1)           -- exactly one applies
);

-- ===========================================================================
-- FACTS
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- fact_inventory_batch
-- Grain: one inventory batch (one row of food_listings_data.csv).
-- Periodic-snapshot style: measures describe the batch's position as of the
-- anchored reporting date (A-07), not a running total.
-- ---------------------------------------------------------------------------
CREATE TABLE fact_inventory_batch (
    batch_key                  INTEGER PRIMARY KEY,
    food_id                    INTEGER NOT NULL UNIQUE,    -- natural key
    product_key                INTEGER NOT NULL,
    supplier_key               INTEGER NOT NULL,
    location_key               INTEGER NOT NULL,
    intake_date_key            INTEGER NOT NULL,
    expiry_date_key            INTEGER NOT NULL,

    -- Measured
    quantity_units             INTEGER NOT NULL CHECK (quantity_units >= 0),

    -- Derived from the allocation rule (A-16)
    quantity_fulfilled         REAL    NOT NULL DEFAULT 0 CHECK (quantity_fulfilled >= 0),
    quantity_reserved          REAL    NOT NULL DEFAULT 0 CHECK (quantity_reserved  >= 0),
    quantity_lost              REAL    NOT NULL DEFAULT 0 CHECK (quantity_lost      >= 0),
    inventory_remaining        REAL    NOT NULL DEFAULT 0 CHECK (inventory_remaining >= 0),
    available_to_promise       REAL    NOT NULL DEFAULT 0,

    -- Demand
    order_count                INTEGER NOT NULL DEFAULT 0 CHECK (order_count >= 0),
    fulfilled_order_count      INTEGER NOT NULL DEFAULT 0,
    cancelled_order_count      INTEGER NOT NULL DEFAULT 0,
    pending_order_count        INTEGER NOT NULL DEFAULT 0,

    -- Shelf life
    days_to_expiry             INTEGER NOT NULL,
    inventory_age_days         INTEGER NOT NULL,
    expiry_status              TEXT    NOT NULL
                               CHECK (expiry_status IN
                                     ('Expired', 'Critical', 'Near Expiry', 'Fresh')),
    is_expired                 INTEGER NOT NULL CHECK (is_expired     IN (0, 1)),
    is_near_expiry             INTEGER NOT NULL CHECK (is_near_expiry IN (0, 1)),
    freshness_score            REAL    NOT NULL CHECK (freshness_score  BETWEEN 0 AND 100),
    waste_risk_score           REAL    NOT NULL CHECK (waste_risk_score BETWEEN 0 AND 100),
    waste_risk_band            TEXT,

    -- Performance
    inventory_utilisation_pct  REAL    NOT NULL DEFAULT 0,
    inventory_turnover         REAL    NOT NULL DEFAULT 0,
    sell_through_rate          REAL    NOT NULL DEFAULT 0,
    claim_rate                 REAL    NOT NULL DEFAULT 0,
    fill_rate                  REAL    NOT NULL DEFAULT 0,
    demand_score               REAL,

    -- Classification
    abc_class                  TEXT CHECK (abc_class IN ('A', 'B', 'C')),
    xyz_class                  TEXT CHECK (xyz_class IN ('X', 'Y', 'Z')),
    abc_xyz_class              TEXT,
    movement_class             TEXT,
    is_dead_stock              INTEGER NOT NULL DEFAULT 0 CHECK (is_dead_stock IN (0, 1)),

    -- Replenishment
    safety_stock_estimate      REAL,
    reorder_point              REAL,
    reorder_recommendation     TEXT,
    requires_action            INTEGER NOT NULL DEFAULT 0,

    -- Estimated financials - ALL MODELLED (A-04, A-05). Never present as actual.
    estimated_revenue          REAL NOT NULL DEFAULT 0,
    estimated_inventory_value  REAL NOT NULL DEFAULT 0,
    estimated_gross_profit     REAL NOT NULL DEFAULT 0,
    estimated_waste_cost       REAL NOT NULL DEFAULT 0,
    estimated_waste_at_risk    REAL NOT NULL DEFAULT 0,
    estimated_lost_revenue     REAL NOT NULL DEFAULT 0,

    FOREIGN KEY (product_key)     REFERENCES dim_product  (product_key),
    FOREIGN KEY (supplier_key)    REFERENCES dim_supplier (supplier_key),
    FOREIGN KEY (location_key)    REFERENCES dim_location (location_key),
    FOREIGN KEY (intake_date_key) REFERENCES dim_date     (date_key),
    FOREIGN KEY (expiry_date_key) REFERENCES dim_date     (date_key),

    -- Stock cannot be sold twice: what shipped can never exceed what was held.
    CHECK (quantity_fulfilled <= quantity_units)
);

-- ---------------------------------------------------------------------------
-- fact_order_line
-- Grain: one order line (one row of claims_data.csv).
-- Transaction fact: one row per demand event, immutable once recorded.
-- ---------------------------------------------------------------------------
CREATE TABLE fact_order_line (
    order_line_key           INTEGER PRIMARY KEY,
    claim_id                 INTEGER NOT NULL UNIQUE,      -- natural key
    batch_key                INTEGER NOT NULL,
    customer_key             INTEGER NOT NULL,
    status_key               INTEGER NOT NULL,
    order_date_key           INTEGER NOT NULL,

    order_timestamp          TIMESTAMP NOT NULL,
    order_hour               INTEGER NOT NULL CHECK (order_hour BETWEEN 0 AND 23),
    order_day_part           TEXT,

    -- Derived by the allocation rule (A-16), not measured
    allocated_quantity       REAL NOT NULL CHECK (allocated_quantity >= 0),
    quantity_fulfilled       REAL NOT NULL DEFAULT 0,
    quantity_lost            REAL NOT NULL DEFAULT 0,
    quantity_reserved        REAL NOT NULL DEFAULT 0,

    days_to_expiry_at_order  INTEGER,
    -- Retained deliberately: these 38 rows are a quality-leakage KPI, not dirt.
    is_post_expiry_order     INTEGER NOT NULL DEFAULT 0
                             CHECK (is_post_expiry_order IN (0, 1)),

    estimated_line_revenue   REAL NOT NULL DEFAULT 0,      -- modelled
    estimated_lost_revenue   REAL NOT NULL DEFAULT 0,      -- modelled

    FOREIGN KEY (batch_key)      REFERENCES fact_inventory_batch (batch_key),
    FOREIGN KEY (customer_key)   REFERENCES dim_customer         (customer_key),
    FOREIGN KEY (status_key)     REFERENCES dim_order_status     (status_key),
    FOREIGN KEY (order_date_key) REFERENCES dim_date             (date_key)
);

-- ===========================================================================
-- INDEXES
-- Every foreign key is indexed (SQLite does not create them automatically), plus
-- the columns that carry range scans and the flags that filter the operational
-- dashboards.
-- ===========================================================================

CREATE INDEX idx_batch_product      ON fact_inventory_batch (product_key);
CREATE INDEX idx_batch_supplier     ON fact_inventory_batch (supplier_key);
CREATE INDEX idx_batch_location     ON fact_inventory_batch (location_key);
CREATE INDEX idx_batch_expiry_date  ON fact_inventory_batch (expiry_date_key);
CREATE INDEX idx_batch_intake_date  ON fact_inventory_batch (intake_date_key);
CREATE INDEX idx_batch_expiry_status ON fact_inventory_batch (expiry_status);
CREATE INDEX idx_batch_abc_xyz      ON fact_inventory_batch (abc_class, xyz_class);
CREATE INDEX idx_batch_dead_stock   ON fact_inventory_batch (is_dead_stock)
                                    WHERE is_dead_stock = 1;
CREATE INDEX idx_batch_action       ON fact_inventory_batch (requires_action)
                                    WHERE requires_action = 1;

CREATE INDEX idx_order_batch        ON fact_order_line (batch_key);
CREATE INDEX idx_order_customer     ON fact_order_line (customer_key);
CREATE INDEX idx_order_status       ON fact_order_line (status_key);
CREATE INDEX idx_order_date         ON fact_order_line (order_date_key);
CREATE INDEX idx_order_timestamp    ON fact_order_line (order_timestamp);
CREATE INDEX idx_order_post_expiry  ON fact_order_line (is_post_expiry_order)
                                    WHERE is_post_expiry_order = 1;

CREATE INDEX idx_supplier_quality   ON dim_supplier (quality_score);
CREATE INDEX idx_supplier_location  ON dim_supplier (location_key);
CREATE INDEX idx_location_region    ON dim_location (region, zone, dark_store);
CREATE INDEX idx_date_full          ON dim_date (full_date);
