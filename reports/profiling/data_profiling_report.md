# FreshIQ - Data Profiling Report

> **Generated artefact.** Produced by `scripts/01_profile_raw_data.py`; do not edit by hand. Re-run the script to refresh every figure below.

- **Generated:** 2026-08-23 05:38:35
- **Datasets profiled:** 4
- **Total rows:** 4,000 across 25 columns

---

## 1. Executive summary

### 1.1 Structural quality

| Check | Result | Verdict |
|---|---|:---:|
| Missing values (all tables) | 0 nulls, 0 blanks, 0 sentinel values | ✅ |
| Duplicate rows | 0 | ✅ |
| Primary key uniqueness | 4 of 4 keys unique and complete | ✅ |
| Referential integrity | 0 orphan foreign keys across 3 relationships | ✅ |
| Date parseability | 0 unparsed after explicit format handling | ✅ |

The source is **structurally immaculate**. That is itself the most important finding: it is characteristic of synthetically generated data, and it means the cleaning effort in this project is not about repairing nulls and duplicates. It is about **type coercion, format standardisation, semantic validation and the construction of the business context the source does not carry.** Reporting an imaginary null-handling exercise here would be dishonest.

### 1.2 Fitness for purpose

Structural cleanliness does not imply analytical readiness. The semantic profile raised **3 critical**, **4 high** and **1 informational** findings that materially constrain what can honestly be built. They are detailed in section 4 and each one drives a documented assumption.

| Code | Severity | Finding |
|---|---|---|
| `SEM-01` | 🔴 CRITICAL | Observation window too short for the requested time-series metrics |
| `SEM-06` | 🔴 CRITICAL | Orders carry no quantity - fulfilled volume is not directly observable |
| `SEM-07` | 🔴 CRITICAL | No price, cost or margin data exists in the source |
| `SEM-02` | 🟠 HIGH | Order timestamps arrive in mixed date formats |
| `SEM-04` | 🟠 HIGH | Orders raised against stock that had already expired |
| `SEM-08` | 🟠 HIGH | No intake date - inventory age and days-on-hand are not directly observable |
| `SEM-09` | 🟠 HIGH | Geography does not reconcile between supply and demand |
| `SEM-05` | 🔵 INFO | A third of inventory batches attract no order at all |

---

## 2. Dataset profiles

### 2.1 `providers`

- **Shape:** 1,000 rows x 6 columns
- **Memory:** 435.1 KB
- **Duplicate rows:** 0
- **Candidate keys:** `Provider_ID`, `Address`, `Contact`

| Column | Inferred Type | Complete % | Distinct | Card. | Key? | Business Meaning |
|---|---|---:|---:|---:|:---:|---|
| `Provider_ID` | numeric | 100.0 | 1,000 | 100.0% | PK | Surrogate key for a supplier. Becomes Supplier_Key in the star schema. |
| `Name` | identifier/free-text | 100.0 | 973 | 97.3% |  | Registered trading name of the supplier (farm, mandi agent, FPO or vendor). |
| `Type` | categorical | 100.0 | 4 | 0.4% |  | Sourcing archetype. Drives lead time, minimum order quantity and quality expectations. |
| `Address` | identifier/free-text | 100.0 | 1,000 | 100.0% |  | Free-text pickup address. Multi-line; operationally useful, analytically inert. |
| `City` | identifier/free-text | 100.0 | 963 | 96.3% |  | Supplier city. Anchors the whole geography hierarchy (see SEM-09). |
| `Contact` | identifier/free-text | 100.0 | 1,000 | 100.0% |  | Supplier phone number. Operational contactability, not an analytical measure. |

**Numeric distribution**

| Column | Min | P25 | Median | P75 | Max | Mean | Std | IQR Outliers | Negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Provider_ID` | 1.00 | 250.75 | 500.50 | 750.25 | 1,000.00 | 500.50 | 288.82 | 0 | 0 |

**Format signatures** (`#` = digit, `@` = letter)

`Contact` - 25 distinct shapes:

| Signature | Rows |
|---|---:|
| `(###)###-####` | 86 |
| `###-###-####` | 77 |
| `##########` | 76 |
| `###.###.####` | 72 |
| `###-###-####@#####` | 52 |
| `+#-###-###-####@###` | 48 |
| `###-###-###-####@###` | 47 |
| `###-###-###-####` | 45 |
| `###-###-###-####@####` | 45 |
| `###-###-###-####@#####` | 43 |


**Findings**

- `Provider_ID` - Unique and complete, and named as a key - suitable primary key.
- `Name` - High cardinality (973 distinct over 1000 rows = 97.3%) - unusable as a report grouping without a roll-up hierarchy.
- `Address` - Unique and complete, so a *syntactic* candidate key - but this is a descriptive attribute that happens to be unique at this row count, not a stable identifier. Do not key on it.
- `Address` - High cardinality (1000 distinct over 1000 rows = 100.0%) - unusable as a report grouping without a roll-up hierarchy.
- `City` - High cardinality (963 distinct over 1000 rows = 96.3%) - unusable as a report grouping without a roll-up hierarchy.
- `Contact` - Unique and complete, so a *syntactic* candidate key - but this is a descriptive attribute that happens to be unique at this row count, not a stable identifier. Do not key on it.
- `Contact` - 25 distinct format signatures - inconsistent encoding, parse explicitly rather than by inference.
- `Contact` - High cardinality (1000 distinct over 1000 rows = 100.0%) - unusable as a report grouping without a roll-up hierarchy.

---

### 2.2 `receivers`

- **Shape:** 1,000 rows x 5 columns
- **Memory:** 328.1 KB
- **Duplicate rows:** 0
- **Candidate keys:** `Receiver_ID`, `Contact`

| Column | Inferred Type | Complete % | Distinct | Card. | Key? | Business Meaning |
|---|---|---:|---:|---:|:---:|---|
| `Receiver_ID` | numeric | 100.0 | 1,000 | 100.0% | PK | Surrogate key for a demand node. Becomes Customer_Key in the star schema. |
| `Name` | identifier/free-text | 100.0 | 992 | 99.2% |  | Name of the ordering entity. |
| `Type` | categorical | 100.0 | 4 | 0.4% |  | Demand archetype: bulk institutional buyer, dark-store replenishment or retail consumer. |
| `City` | identifier/free-text | 100.0 | 966 | 96.6% |  | Stated city of the demand node. Descriptive only - does not reconcile with supply (SEM-09). |
| `Contact` | identifier/free-text | 100.0 | 1,000 | 100.0% |  | Demand-node phone number. |

**Numeric distribution**

| Column | Min | P25 | Median | P75 | Max | Mean | Std | IQR Outliers | Negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Receiver_ID` | 1.00 | 250.75 | 500.50 | 750.25 | 1,000.00 | 500.50 | 288.82 | 0 | 0 |

**Format signatures** (`#` = digit, `@` = letter)

`Contact` - 21 distinct shapes:

| Signature | Rows |
|---|---:|
| `(###)###-####` | 89 |
| `##########` | 88 |
| `###-###-####` | 80 |
| `###.###.####` | 74 |
| `(###)###-####@#####` | 51 |
| `###-###-###-####` | 48 |
| `###-###-###-####@###` | 46 |
| `(###)###-####@###` | 46 |
| `###-###-###-####@#####` | 43 |
| `(###)###-####@####` | 43 |


**Findings**

- `Receiver_ID` - Unique and complete, and named as a key - suitable primary key.
- `Name` - High cardinality (992 distinct over 1000 rows = 99.2%) - unusable as a report grouping without a roll-up hierarchy.
- `City` - High cardinality (966 distinct over 1000 rows = 96.6%) - unusable as a report grouping without a roll-up hierarchy.
- `Contact` - Unique and complete, so a *syntactic* candidate key - but this is a descriptive attribute that happens to be unique at this row count, not a stable identifier. Do not key on it.
- `Contact` - 21 distinct format signatures - inconsistent encoding, parse explicitly rather than by inference.
- `Contact` - High cardinality (1000 distinct over 1000 rows = 100.0%) - unusable as a report grouping without a roll-up hierarchy.

---

### 2.3 `food_listings`

- **Shape:** 1,000 rows x 9 columns
- **Memory:** 562.3 KB
- **Duplicate rows:** 0
- **Candidate keys:** `Food_ID`

| Column | Inferred Type | Complete % | Distinct | Card. | Key? | Business Meaning |
|---|---|---:|---:|---:|:---:|---|
| `Food_ID` | numeric | 100.0 | 1,000 | 100.0% | PK | Surrogate key for one inventory batch. Grain of the inventory fact table. |
| `Food_Name` | categorical | 100.0 | 10 | 1.0% |  | Merchandising category (10 values). Reinterpreted as the produce category. |
| `Quantity` | numeric | 100.0 | 50 | 5.0% |  | Units available in the batch. The only volume measure in the entire source. |
| `Expiry_Date` | temporal | 100.0 | 15 | 1.5% |  | Batch expiry. The single anchor for all shelf-life analytics. |
| `Provider_ID` | numeric | 100.0 | 637 | 63.7% |  | Foreign key to the supplying vendor. |
| `Provider_Type` | categorical | 100.0 | 4 | 0.4% |  | Supplier archetype, denormalised onto the batch. Verified redundant. |
| `Location` | categorical | 100.0 | 624 | 62.4% |  | Stocking location of the batch. Equal to provider city on every row. |
| `Food_Type` | categorical | 100.0 | 3 | 0.3% |  | Dietary classification: Vegetarian / Vegan / Non-Vegetarian. |
| `Meal_Type` | categorical | 100.0 | 4 | 0.4% |  | Day-part the item is merchandised for. Proxy for demand seasonality within a day. |

**Numeric distribution**

| Column | Min | P25 | Median | P75 | Max | Mean | Std | IQR Outliers | Negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Food_ID` | 1.00 | 250.75 | 500.50 | 750.25 | 1,000.00 | 500.50 | 288.82 | 0 | 0 |
| `Quantity` | 1.00 | 13.00 | 26.00 | 39.00 | 50.00 | 25.79 | 14.61 | 0 | 0 |
| `Provider_ID` | 1.00 | 241.00 | 498.50 | 752.00 | 1,000.00 | 497.50 | 291.68 | 0 | 0 |

**Findings**

- `Food_ID` - Unique and complete, and named as a key - suitable primary key.
- `Location` - High cardinality (624 distinct over 1000 rows = 62.4%) - unusable as a report grouping without a roll-up hierarchy.

---

### 2.4 `claims`

- **Shape:** 1,000 rows x 5 columns
- **Memory:** 310.1 KB
- **Duplicate rows:** 0
- **Candidate keys:** `Claim_ID`

| Column | Inferred Type | Complete % | Distinct | Card. | Key? | Business Meaning |
|---|---|---:|---:|---:|:---:|---|
| `Claim_ID` | numeric | 100.0 | 1,000 | 100.0% | PK | Surrogate key for one order line. Grain of the order fact table. |
| `Food_ID` | numeric | 100.0 | 647 | 64.7% |  | Foreign key to the inventory batch being ordered against. |
| `Receiver_ID` | numeric | 100.0 | 624 | 62.4% |  | Foreign key to the ordering demand node. |
| `Status` | categorical | 100.0 | 3 | 0.3% |  | Order lifecycle state: Completed (fulfilled), Pending (open), Cancelled (lost). |
| `Timestamp` | temporal | 100.0 | 976 | 97.6% |  | Order placement datetime. The only event clock in the model. |

**Numeric distribution**

| Column | Min | P25 | Median | P75 | Max | Mean | Std | IQR Outliers | Negatives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Claim_ID` | 1.00 | 250.75 | 500.50 | 750.25 | 1,000.00 | 500.50 | 288.82 | 0 | 0 |
| `Food_ID` | 1.00 | 233.75 | 504.50 | 762.00 | 999.00 | 502.16 | 292.46 | 0 | 0 |
| `Receiver_ID` | 1.00 | 256.00 | 480.50 | 742.25 | 1,000.00 | 492.44 | 284.49 | 0 | 0 |

**Format signatures** (`#` = digit, `@` = letter)

`Timestamp` - 4 distinct shapes:

| Signature | Rows |
|---|---:|
| `##-##-#### ##:##` | 566 |
| `#/##/#### ##:##` | 233 |
| `#/##/#### #:##` | 200 |
| `#-##-#### #:##` | 1 |


**Findings**

- `Claim_ID` - Unique and complete, and named as a key - suitable primary key.
- `Timestamp` - 4 distinct format signatures - inconsistent encoding, parse explicitly rather than by inference.

---

## 3. Relationships and referential integrity

| Child | FK | Parent | Cardinality | Orphans | Unreferenced parents |
|---|---|---|:---:|---:|---:|
| `food_listings` | `Provider_ID` | `providers` | 1:N | 0 (0.0%) | 363 (36.3%) |
| `claims` | `Food_ID` | `food_listings` | 1:N | 0 (0.0%) | 353 (35.3%) |
| `claims` | `Receiver_ID` | `receivers` | 1:N | 0 (0.0%) | 376 (37.6%) |

**Interpretation**

- `food_listings.Provider_ID` -> `providers.Provider_ID`: Which supplier put this stock into the network. A provider with no listings is an onboarded-but-inactive supplier.
- `claims.Food_ID` -> `food_listings.Food_ID`: Which inventory batch an order was raised against. A listing with no claims is unsold stock heading for waste.
- `claims.Receiver_ID` -> `receivers.Receiver_ID`: Which demand node raised the order. A receiver with no claims is a dormant customer or dark store.

### 3.1 Denormalisation drift

| Child attribute | Parent attribute | Rows compared | Mismatches | Redundant? |
|---|---|---:|---:|:---:|
| `Provider_Type` | `Type` | 1,000 | 0 | yes |
| `Location` | `City` | 1,000 | 0 | yes |

- `Provider_Type`: Redundant copy - drop from the fact table and source from the dimension via the surrogate key.
- `Location`: Redundant copy - drop from the fact table and source from the dimension via the surrogate key.

---

## 4. Semantic findings

### 4.1 Temporal coverage

| Series | First | Last | Span (days) | Distinct days | Unparsed |
|---|---|---|---:|---:|---:|
| claims | 2025-03-01 00:09:00 | 2025-03-21 06:12:00 | 21 | 21 | 0 |
| expiry | 2025-03-16 00:00:00 | 2025-03-30 00:00:00 | 15 | 15 | 0 |

### 4.2 Findings detail

#### 🔴 CRITICAL `SEM-01` - Observation window too short for the requested time-series metrics

**What was observed.** Order activity spans only 21 calendar days (2025-03-01 to 2025-03-21), across 21 distinct days. Expiry dates span 15 days (2025-03-16 to 2025-03-30).

**Why it matters.** A 30-day rolling demand metric would be undefined for most of the series, and month-over-month, year-over-year and seasonality indicators are not computable at all. Publishing them anyway would present noise as trend.

**How it is handled.** Scope time-series KPIs to what the window supports: daily and 3/7-day rolling demand only. Build the 14/30-day windows into the code path so they populate when more history arrives, but surface them as 'insufficient history' rather than as zero. Seasonality is reported as a documented limitation, not a chart.

#### 🔴 CRITICAL `SEM-06` - Orders carry no quantity - fulfilled volume is not directly observable

**What was observed.** claims_data.csv records that an order happened (1000 rows) but not how much was ordered. food_listings_data.csv holds Quantity at the batch level only.

**Why it matters.** Fill Rate, Inventory Turnover, Inventory Remaining, Revenue and Waste Cost all require a fulfilled quantity. Without an explicit allocation rule, every one of those KPIs is undefined.

**How it is handled.** Adopt a declared allocation rule: batch Quantity is divided evenly across the claims raised against that batch, with completed claims consuming stock and cancelled claims releasing it. The rule is implemented in one place, versioned as assumption A-16, and shown on the dashboard so no consumer mistakes it for a measured value.

#### 🔴 CRITICAL `SEM-07` - No price, cost or margin data exists in the source

**What was observed.** None of the four tables carries a monetary column, yet the brief requires Estimated Revenue, Estimated Waste Cost and Estimated Lost Revenue.

**Why it matters.** Every financial KPI is a modelled figure, not a measured one. Presenting modelled rupees as actuals would be the single most damaging error this project could make.

**How it is handled.** Maintain an explicit, externally-visible price master keyed on category (freshiq.config.settings.CATEGORY_SPECS, assumptions A-04/A-05). Prefix every derived monetary field with 'Estimated' and repeat the caveat in the dashboard footer.

#### 🟠 HIGH `SEM-02` - Order timestamps arrive in mixed date formats

**What was observed.** claims.Timestamp mixes %m-%d-%Y %H:%M (567 rows), %m/%d/%Y %H:%M (433 rows).

**Why it matters.** Any loader that relies on type inference will parse part of the column as month-first and part as day-first, silently relocating orders by up to eleven months.

**How it is handled.** Parse against an explicit ordered format list and assert a zero unparsed count. Both observed formats are month-first, confirmed by the presence of values with a day component above 12 in the second position.

#### 🟠 HIGH `SEM-04` - Orders raised against stock that had already expired

**What was observed.** 38 of 1000 orders (3.8%) carry a timestamp after the expiry date of the batch they reference, by up to 5 days. Status split: {'Cancelled': 16, 'Pending': 12, 'Completed': 10}.

**Why it matters.** Either expired stock is reaching customers - a food-safety and quality-cost exposure - or the two date columns are recorded against different clocks. Both readings change the waste and quality KPIs materially, so the ambiguity cannot be ignored.

**How it is handled.** Retain the rows, flag them with an explicit `Is_Post_Expiry_Order` indicator, and exclude them from freshness-at-fulfilment averages while reporting them as a named quality-leakage KPI. Never silently drop them: the count is itself the business finding.

#### 🟠 HIGH `SEM-08` - No intake date - inventory age and days-on-hand are not directly observable

**What was observed.** food_listings_data.csv records Expiry_Date but no goods-receipt or listing date, so the age of a batch cannot be measured.

**Why it matters.** Inventory Age, Days on Hand and Freshness Score have no anchor.

**How it is handled.** Derive intake as Expiry_Date minus the category shelf life (assumption A-02), which makes shelf life the single lever controlling the whole age family and keeps it reviewable.

#### 🟠 HIGH `SEM-09` - Geography does not reconcile between supply and demand

**What was observed.** Provider city and listing location agree on every row, but receiver cities overlap provider cities on only a small fraction of records, and cities are near-unique across the master data.

**Why it matters.** Orders appear to be fulfilled across cities, which is impossible in a ten-minute delivery model, and city is too granular to group on (roughly one city per supplier).

**How it is handled.** Treat the supply side as the geographic source of truth and derive a Dark Store / Zone / Region hierarchy from provider city via a deterministic hash-based assignment (assumption A-17). Receiver city is retained as a descriptive attribute only and is never used as a fulfilment location.

#### 🔵 INFO `SEM-05` - A third of inventory batches attract no order at all

**What was observed.** 353 of 1000 listings (35.3%) are never referenced by any claim, representing 9,160 units of unsold stock.

**Why it matters.** This is not a data defect - it is the core business problem the platform exists to measure. It becomes the denominator of the waste rate and the primary driver of Estimated Waste Cost.

**How it is handled.** Model as dead stock rather than as missing data. Every one of these rows is a real observation of demand failure.

---

## 5. Conclusion

The four source tables form a clean, fully-connected relational model with no missing values, no duplicates and no orphan keys. They are ready to load without repair work.

They are **not** ready to answer the business questions in the brief without additional context. Order quantity, price, cost and intake date do not exist in the source, and the observation window is too short for monthly or seasonal analysis. Each gap is closed by a single, named, centrally-configured assumption rather than by an inline guess, so that any figure on the final dashboard can be traced back to either a measured value or a stated business rule.
