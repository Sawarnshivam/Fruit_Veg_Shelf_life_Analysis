# Data Understanding & Data Dictionary

All figures on this page are **measured** from `data/raw/` by
`scripts/01_profile_raw_data.py`. Nothing here is estimated. Re-run the script to
regenerate the underlying evidence in `reports/profiling/`.

---

## 1. Model at a glance

| Table | Rows | Cols | Primary key | Grain | Role |
|---|---:|---:|---|---|---|
| `providers_data.csv` | 1,000 | 6 | `Provider_ID` | One supplier | Dimension |
| `receivers_data.csv` | 1,000 | 5 | `Receiver_ID` | One demand node | Dimension |
| `food_listings_data.csv` | 1,000 | 9 | `Food_ID` | One inventory batch | Fact (inventory) |
| `claims_data.csv` | 1,000 | 5 | `Claim_ID` | One order line | Fact (transaction) |

Two fact tables at different grains, sharing conformed dimensions — a textbook candidate
for a star schema (see `docs/04_erd.md`).

---

## 2. `providers_data.csv` → **Supplier**

| Column | Type | Business meaning | Completeness | Distinct | Notes |
|---|---|---|---:|---:|---|
| `Provider_ID` | int | Supplier surrogate key | 100% | 1,000 | **PK.** Unique, complete, key-named |
| `Name` | string | Registered trading name | 100% | 973 | 27 shared names — different entities, same trading name |
| `Type` | category | Sourcing archetype | 100% | 4 | Supermarket / Grocery Store / Restaurant / Catering Service |
| `Address` | string | Pickup address | 100% | 1,000 | Multi-line (embedded `\n` on **every** row) — must be quoted on export |
| `City` | string | Supplier city | 100% | 963 | ⚠️ Near-unique; unusable as a grouping without a roll-up |
| `Contact` | string | Phone number | 100% | 1,000 | ⚠️ **25 distinct format signatures**; 42 values begin with `-` |

**Issues.** `City` at 963 distinct values over 1,000 rows is effectively a row
identifier, not a dimension — any "sales by city" report would return one row per
supplier. `Contact` mixes `(###)###-####`, `###.###.####`, `##########`,
`+#-###-###-####x###` and twenty-one other shapes. Neither is a defect to *repair*; both
require a **derived** attribute (a geography hierarchy, a normalised phone) to be usable.

---

## 3. `receivers_data.csv` → **Demand Node**

| Column | Type | Business meaning | Completeness | Distinct | Notes |
|---|---|---|---:|---:|---|
| `Receiver_ID` | int | Demand-node surrogate key | 100% | 1,000 | **PK** |
| `Name` | string | Ordering entity name | 100% | 992 | |
| `Type` | category | Demand archetype | 100% | 4 | NGO / Charity / Shelter / Individual |
| `City` | string | Stated city | 100% | 966 | ⚠️ Overlaps supplier cities on only **5.7%** of values |
| `Contact` | string | Phone number | 100% | 1,000 | ⚠️ 21 distinct format signatures |

**Issues.** Receiver `City` is the more serious of the two geography problems. If taken
literally, 94.3% of orders are fulfilled from a supplier in a *different city* — an
impossibility in a ten-minute delivery model. The resolution (A-17) is to treat the
**supply side as the geographic source of truth** and demote receiver city to a
descriptive attribute that is never used as a fulfilment location.

---

## 4. `food_listings_data.csv` → **Inventory Batch** (fact)

| Column | Type | Business meaning | Completeness | Distinct | Notes |
|---|---|---|---:|---:|---|
| `Food_ID` | int | Batch surrogate key | 100% | 1,000 | **PK** |
| `Food_Name` | category | Merchandising category | 100% | 10 | Reinterpreted as produce category (A-01) |
| `Quantity` | int | Units in the batch | 100% | 50 | Range 1–50, mean 25.8, **no IQR outliers** |
| `Expiry_Date` | date | Batch expiry | 100% | 15 | Single format `M/D/YYYY`; 2025-03-16 → 2025-03-30 |
| `Provider_ID` | int | → `providers` | 100% | 637 | **FK**, 0 orphans |
| `Provider_Type` | category | Supplier archetype | 100% | 4 | ⚠️ **Redundant** — matches `providers.Type` on 1000/1000 |
| `Location` | string | Stocking location | 100% | 624 | ⚠️ **Redundant** — equals `providers.City` on 1000/1000 |
| `Food_Type` | category | Dietary classification | 100% | 3 | Vegetarian / Vegan / Non-Vegetarian |
| `Meal_Type` | category | Day-part | 100% | 4 | Breakfast / Lunch / Dinner / Snacks |

**The two redundancy findings are load-bearing.** Because `Provider_Type` and `Location`
were *proven* to agree with the provider dimension on every single row (0 mismatches out
of 1,000, both checks), they can be dropped from the fact table and sourced by join. That
is the difference between a star schema designed on evidence and one designed on faith —
had either shown drift, the source of truth would have had to be settled first.

**Category taxonomy (A-01).** The ten `Food_Name` values are assigned a temperature
regime, because temperature regime — not food type — is what actually drives shelf life
and replenishment cadence:

| `Food_Name` | Category | Regime | Shelf life | ASP (₹) |
|---|---|---|---:|---:|
| Fruits | Fresh Fruits | FRESH | 5 d | 60 |
| Vegetables | Fresh Vegetables | FRESH | 4 d | 35 |
| Salad | Cut & Ready-to-Eat | CHILLED | 2 d | 45 |
| Dairy | Dairy & Chilled | CHILLED | 7 d | 55 |
| Bread | Bakery | FRESH | 3 d | 40 |
| Chicken | Poultry | CHILLED | 2 d | 180 |
| Fish | Seafood | CHILLED | 2 d | 220 |
| Soup | Ready-to-Cook | CHILLED | 5 d | 70 |
| Rice | Staples – Rice | AMBIENT | 180 d | 65 |
| Pasta | Staples – Pasta | AMBIENT | 270 d | 90 |

The ambient/perishable spread is deliberate: it gives shelf-life analytics a meaningful
contrast rather than ten near-identical categories.

---

## 5. `claims_data.csv` → **Order Line** (fact)

| Column | Type | Business meaning | Completeness | Distinct | Notes |
|---|---|---|---:|---:|---|
| `Claim_ID` | int | Order-line surrogate key | 100% | 1,000 | **PK** |
| `Food_ID` | int | → `food_listings` | 100% | 647 | **FK**, 0 orphans |
| `Receiver_ID` | int | → `receivers` | 100% | 624 | **FK**, 0 orphans |
| `Status` | category | Lifecycle state | 100% | 3 | Completed 339 / Cancelled 336 / Pending 325 |
| `Timestamp` | datetime | Order placement | 100% | — | ⚠️ **Mixed formats**; 2025-03-01 → 2025-03-21 |

**The `Timestamp` format mix is the one genuine parsing hazard in the dataset:**

| Format | Rows |
|---|---:|
| `%m-%d-%Y %H:%M` | 567 |
| `%m/%d/%Y %H:%M` | 433 |

Month-first ordering is **proven, not assumed**: across all 1,000 rows the first
component never exceeds 3, while the second exceeds 12 on 434 rows. Only a month-first
reading is consistent with that. A loader relying on `pd.to_datetime` inference would
resolve the two shapes independently and silently relocate hundreds of orders by up to
eleven months.

**No quantity column.** `claims` records *that* an order occurred, never *how much*. This
is the most consequential gap in the source and is resolved by the allocation rule
(A-16).

---

## 6. Relationships

| Child | FK | Parent | Card. | Orphans | Unreferenced parents |
|---|---|---|:---:|---:|---:|
| `food_listings` | `Provider_ID` | `providers` | 1:N | **0** | 363 (36.3%) |
| `claims` | `Food_ID` | `food_listings` | 1:N | **0** | 353 (35.3%) |
| `claims` | `Receiver_ID` | `receivers` | 1:N | **0** | 376 (37.6%) |

Referential integrity is perfect. The unreferenced-parent counts are **not defects** —
they are the business problem itself, and the profiler reports them separately for
exactly that reason:

- **353 batches never ordered against** → dead stock, the denominator of Waste %
- **363 suppliers with no listings** → onboarded but inactive supply base
- **376 demand nodes with no orders** → dormant customers

A pipeline that "cleaned" these away would delete the finding the platform exists to
surface.

---

## 7. What the source does not contain

| Missing | Needed for | Resolution |
|---|---|---|
| Order quantity | Fill Rate, Turnover, Revenue | Allocation rule (A-16) |
| Price / cost / margin | All monetary KPIs | Price master (A-04, A-05) |
| Goods-receipt date | Inventory Age, Freshness | Derived from expiry − shelf life (A-02) |
| Geography hierarchy | Any regional reporting | Derived from supplier city (A-17) |
| History beyond 21 days | Seasonality, MoM, YoY | **Not resolvable — declared as a limitation** |

The first four gaps are closed by named, centrally-configured assumptions. The fifth
cannot be closed by any assumption, and so is reported as a limitation instead of being
filled with fabricated history.
