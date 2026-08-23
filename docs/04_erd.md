# Entity Relationship & Dimensional Model

Three models are presented: the **source model** as it arrives, the **target star
schema** the analytics layer is built on, and a **snowflake comparison** explaining why
the star was chosen.

---

## 1. Source model (as-is)

The four tables form a clean, fully-connected relational model. Both foreign-key paths
converge on `food_listings`, which makes it the hub of the source model.

```mermaid
erDiagram
    PROVIDERS ||--o{ FOOD_LISTINGS : "supplies"
    FOOD_LISTINGS ||--o{ CLAIMS : "is ordered via"
    RECEIVERS ||--o{ CLAIMS : "places"

    PROVIDERS {
        int    Provider_ID  PK "1,000 rows - unique, complete"
        string Name            "973 distinct"
        string Type            "4 values - sourcing archetype"
        string Address         "multi-line free text"
        string City            "963 distinct - too granular to group"
        string Contact         "25 format signatures"
    }

    RECEIVERS {
        int    Receiver_ID  PK "1,000 rows - unique, complete"
        string Name            "992 distinct"
        string Type            "4 values - demand archetype"
        string City            "966 distinct - 5.7% overlap with supply"
        string Contact         "21 format signatures"
    }

    FOOD_LISTINGS {
        int    Food_ID       PK "1,000 rows - one inventory batch"
        string Food_Name        "10 categories"
        int    Quantity         "1-50 units, no outliers"
        date   Expiry_Date      "M/D/YYYY - 15 distinct dates"
        int    Provider_ID   FK "0 orphans"
        string Provider_Type    "REDUNDANT - 0/1000 mismatch vs provider"
        string Location         "REDUNDANT - 0/1000 mismatch vs provider city"
        string Food_Type        "3 values"
        string Meal_Type        "4 values"
    }

    CLAIMS {
        int      Claim_ID    PK "1,000 rows - one order line"
        int      Food_ID     FK "0 orphans - 647 distinct batches"
        int      Receiver_ID FK "0 orphans - 624 distinct nodes"
        string   Status         "Completed / Pending / Cancelled"
        datetime Timestamp      "MIXED FORMATS - 2 shapes"
    }
```

### Structural problems with using this model directly

| # | Problem | Consequence |
|---|---|---|
| 1 | Two grains (batch, order line) in one flat join | Fan-out: joining them multiplies `Quantity` across order lines and double-counts stock |
| 2 | `Provider_Type` and `Location` denormalised onto the fact | Update anomalies; two places to change one truth |
| 3 | No date dimension | No fiscal calendar, no day-of-week analysis, no gap-filling for days with zero orders |
| 4 | No conformed geography | `City` at 96% cardinality cannot group |
| 5 | No surrogate keys for slowly-changing attributes | A supplier changing type would silently rewrite history |

---

## 2. Target star schema (to-be)

Two fact tables at their natural grains, sharing conformed dimensions. Fan-out is
eliminated because the two facts are never joined directly — they are compared through
shared dimensions, which is the entire point of dimensional modelling.

```mermaid
erDiagram
    DIM_DATE       ||--o{ FACT_INVENTORY_BATCH : "expiry / intake"
    DIM_PRODUCT    ||--o{ FACT_INVENTORY_BATCH : ""
    DIM_SUPPLIER   ||--o{ FACT_INVENTORY_BATCH : ""
    DIM_LOCATION   ||--o{ FACT_INVENTORY_BATCH : ""

    DIM_DATE       ||--o{ FACT_ORDER_LINE : "order date"
    DIM_CUSTOMER   ||--o{ FACT_ORDER_LINE : ""
    DIM_ORDER_STATUS ||--o{ FACT_ORDER_LINE : ""
    FACT_INVENTORY_BATCH ||--o{ FACT_ORDER_LINE : "batch ordered"

    FACT_INVENTORY_BATCH {
        int     Batch_Key           PK
        int     Product_Key         FK
        int     Supplier_Key        FK
        int     Location_Key        FK
        int     Intake_Date_Key     FK "derived A-02"
        int     Expiry_Date_Key     FK
        int     Quantity_Units         "measured"
        int     Quantity_Claimed       "derived A-16"
        int     Inventory_Remaining    "derived"
        int     Shelf_Life_Days        "assumed A-02"
        int     Days_To_Expiry         "derived"
        int     Inventory_Age_Days     "derived"
        decimal Estimated_Revenue      "modelled A-04"
        decimal Estimated_Waste_Cost   "modelled A-05"
        decimal Freshness_Score        "derived"
        decimal Waste_Risk_Score       "derived"
        string  ABC_Class              "derived A-08"
        string  XYZ_Class              "derived A-09"
    }

    FACT_ORDER_LINE {
        int      Order_Line_Key   PK
        int      Batch_Key        FK
        int      Customer_Key     FK
        int      Order_Date_Key   FK
        int      Status_Key       FK
        datetime Order_Timestamp     "measured"
        int      Allocated_Quantity  "derived A-16"
        int      Days_To_Expiry_At_Order "derived"
        bool     Is_Post_Expiry_Order    "derived - SEM-04"
        bool     Is_Fulfilled            "derived"
        decimal  Estimated_Line_Revenue  "modelled A-04"
        decimal  Estimated_Lost_Revenue  "modelled A-04"
    }

    DIM_PRODUCT {
        int     Product_Key      PK
        string  Food_Name           "natural key"
        string  Category            "A-01"
        string  Department          "A-01"
        string  Temperature_Regime  "A-01"
        int     Shelf_Life_Days     "A-02"
        int     Near_Expiry_Days    "A-03"
        decimal Unit_Price_INR      "A-04"
        decimal Unit_Cost_INR       "A-05"
        bool    Is_Perishable
    }

    DIM_SUPPLIER {
        int     Supplier_Key   PK
        int     Provider_ID       "natural key"
        string  Supplier_Name
        string  Supplier_Type     "raw"
        string  Sourcing_Model    "mapped"
        string  Contact_Normalised
        bool    Is_Contact_Valid
        int     Lead_Time_Days    "A-11"
    }

    DIM_CUSTOMER {
        int    Customer_Key  PK
        int    Receiver_ID      "natural key"
        string Customer_Name
        string Customer_Type    "raw"
        string Demand_Archetype "mapped"
        string Stated_City      "descriptive only - SEM-09"
    }

    DIM_LOCATION {
        int    Location_Key PK
        string City            "natural key - supply side"
        string Dark_Store      "derived A-17"
        string Zone            "derived A-17"
        string Region          "derived A-17"
    }

    DIM_DATE {
        int    Date_Key     PK "YYYYMMDD"
        date   Full_Date
        int    Day_Of_Week
        string Day_Name
        bool   Is_Weekend
        int    Week_Of_Year
        int    Month_Number
        string Month_Name
        int    Quarter
        int    Year
        bool   Is_In_Observation_Window "guards SEM-01"
    }

    DIM_ORDER_STATUS {
        int    Status_Key  PK
        string Status_Name    "Completed / Pending / Cancelled"
        bool   Is_Fulfilled
        bool   Is_Lost
        bool   Is_Open
    }
```

### Design decisions

**Why two fact tables rather than one.** The batch grain and the order-line grain are
genuinely different. Flattening them would repeat `Quantity` once per order line — a
batch of 50 units with 3 orders against it would report 150 units of stock. Keeping them
separate and conforming the dimensions is the only correct answer.

**Why `Provider_Type` and `Location` are dropped from the fact.** Because they were
*measured* to agree with the provider dimension on 1,000 of 1,000 rows. Evidence, not
convention, licenses the removal.

**Why `DIM_ORDER_STATUS` is a dimension and not a string.** It carries three derived
boolean flags used by nearly every measure. Encoding them once in a dimension keeps the
definition of "fulfilled" in exactly one place — if the business later reclassifies
`Pending`, one row changes and every KPI follows.

**Why `Is_In_Observation_Window` exists on `DIM_DATE`.** It makes the SEM-01 limitation
structural rather than editorial. A rolling-30-day measure can test the flag and return
"insufficient history" instead of a misleading number.

**Why `Is_Post_Expiry_Order` is a column, not a filter.** The 38 post-expiry orders are a
finding to report, not rows to discard. Flagging preserves the count as a KPI while
letting freshness averages exclude them.

---

## 3. Star vs snowflake

The star schema above deliberately keeps `DIM_PRODUCT` and `DIM_LOCATION` flat. A
snowflake would normalise them:

```mermaid
erDiagram
    DIM_DEPARTMENT ||--o{ DIM_CATEGORY : ""
    DIM_CATEGORY   ||--o{ DIM_PRODUCT_SF : ""
    DIM_REGION     ||--o{ DIM_ZONE : ""
    DIM_ZONE       ||--o{ DIM_DARK_STORE : ""
    DIM_DARK_STORE ||--o{ DIM_LOCATION_SF : ""
    DIM_PRODUCT_SF ||--o{ FACT_INVENTORY_BATCH_SF : ""
    DIM_LOCATION_SF ||--o{ FACT_INVENTORY_BATCH_SF : ""
```

| Criterion | Star (chosen) | Snowflake |
|---|---|---|
| Joins for "waste by department" | 1 | 3 |
| Storage | Slightly higher (repeated text) | Lower |
| Power BI / DAX behaviour | Optimal — VertiPaq compresses repeated strings well; single-hop relationships | Extra hops slow filter propagation |
| Excel Power Pivot | Simple, flat, pivot-friendly | Awkward for end users |
| Update anomaly risk | Higher in principle | Lower |
| Comprehensibility for business users | High | Low |

**Decision: star.** At 1,000 rows per table the storage saving from snowflaking is
negligible (kilobytes), while the cost — extra relationship hops in the Power BI model
and a harder-to-navigate field list for business users — is paid on every single query
and by every user. Snowflaking is justified when a dimension is genuinely large or shared
across many models; neither applies here. The hierarchies (Department → Category, Region
→ Zone → Dark Store) are preserved as **columns within the flat dimension**, which gives
users natural drill-down without any of the join cost.

---

## 4. Physical implementation notes

| Aspect | Approach |
|---|---|
| Target engine | SQLite (runnable, zero-install), with PostgreSQL DDL notes |
| Surrogate keys | Integer, generated at load; natural keys retained for traceability |
| Date keys | `YYYYMMDD` integers — the standard choice, sorts and joins as an integer |
| Indexes | On every FK, plus `Expiry_Date_Key` and `Order_Timestamp` for range scans |
| Constraints | PK, FK, `NOT NULL` on keys and measures, `CHECK` on status and score ranges |
| Views | One per analytical theme, so SQL and Power BI share a definition |
| Materialised views | Not applicable in SQLite; the Postgres notes cover them for scale |

Detail follows in Phase 4 (`sql/ddl/schema.sql`).
