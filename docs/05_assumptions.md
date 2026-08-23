# Assumptions Register

Every number FreshIQ reports is either **measured** from the source or **derived from a
numbered assumption below**. There is no third category.

Assumptions live in code at `src/freshiq/config/settings.py`, not in prose, so that
changing one is a one-line edit followed by a pipeline re-run — never a hunt through
scattered literals.

**Reading the table.** *Impact* states what breaks or shifts if the assumption is wrong.
*Evidence* states what in the data motivated it. An assumption with no evidence and high
impact is the kind that sinks an analysis, and none of those are accepted here.

---

## 1. Register

### Category & product assumptions

| ID | Assumption | Value | Evidence | Impact if wrong |
|---|---|---|---|---|
| **A-01** | The 10 `Food_Name` values are merchandising categories, assigned a temperature regime | FRESH / CHILLED / AMBIENT | 10 values, 81–114 rows each — category-like, not SKU-like | Category reporting mislabelled; no numeric impact |
| **A-02** | Category shelf life | 2–270 days by category | None in source — external domain knowledge | **High.** Drives intake date, inventory age, freshness and near-expiry. The single most leveraged assumption in the project |
| **A-03** | Near-expiry (markdown) window | 1–45 days by category | Industry practice | Medium. Shifts the near-expiry population |
| **A-04** | Average selling price per unit | ₹35–₹220 by category | None in source (SEM-07) | **High.** All revenue and lost-revenue figures scale linearly |
| **A-05** | Category gross margin | 12%–35% | Indian quick-commerce norms | **High.** Drives unit cost, hence all waste cost |

### Operational assumptions

| ID | Assumption | Value | Evidence | Impact if wrong |
|---|---|---|---|---|
| **A-06** | `Status` maps to a lifecycle: Completed = fulfilled, Cancelled = lost, Pending = open | 3 states | Values are self-describing | Medium. Reclassifying `Pending` moves ~32.5% of orders |
| **A-07** | Reporting "as-of" date is anchored to the last observed order, not the wall clock | 2025-03-21 | Max observed `Timestamp` | Low, but essential for reproducibility — a wall-clock anchor would make every run's KPIs differ |
| **A-08** | ABC cut-offs on cumulative revenue | A ≤70%, B ≤90%, C rest | Standard Pareto practice | Low. Class boundaries shift; ranking order does not |
| **A-09** | XYZ cut-offs on coefficient of variation | X <0.5, Y <1.0, Z ≥1.0 | Standard practice | Low |
| **A-10** | Service level 95% (z = 1.65) | 95% | Quick-commerce norm for fresh | Medium. Scales safety stock |
| **A-11** | Lead time by regime | FRESH/CHILLED 1 d, AMBIENT 3 d | Fresh is sourced daily | Medium. Scales reorder point |
| **A-12** | Rolling demand windows | 3, 7, 14, 30 days | — | See Limitations |
| **A-13** | Fast/slow movement thresholds | Fast ≥2 orders, Slow = 0 orders | Median orders per claimed batch = 1 | Low |
| **A-14** | Currency is INR | ₹ | Indian quick-commerce context | Presentational only |
| **A-15** | Business Health Score weights | 30/30/20/20 | Balances waste against availability (see §3 of business doc) | Medium. Validated at import to sum to 1.0 |

### Derivation rules — the three that matter most

| ID | Assumption | Rule | Impact |
|---|---|---|---|
| **A-16** | **Order quantity allocation** | A batch's `Quantity` is divided evenly across all order lines raised against that batch. `Completed` consumes stock; `Cancelled` releases it; `Pending` reserves it | **Critical.** Fill Rate, Turnover, Revenue and Waste Cost are all undefined without it |
| **A-02b** | **Intake date derivation** | `Intake_Date = Expiry_Date − Shelf_Life_Days` | **High.** Makes shelf life the single lever controlling the whole inventory-age family |
| **A-17** | **Geography hierarchy** | Supplier `City` is the geographic source of truth. Dark Store / Zone / Region are derived from it by deterministic hash. Receiver `City` is descriptive only and never used as a fulfilment location | **High for reporting shape**, none for totals |

---

## 2. The three assumptions worth challenging

Not all assumptions are equal. If a reviewer has time to interrogate only three:

**A-16 (allocation).** Even division is the most defensible rule available without order
quantities, but it is still a rule. It assumes every order against a batch is the same
size. A reviewer should ask what happens under a skewed distribution — the answer is that
batch-level totals are unaffected (they always sum to `Quantity`), but per-order revenue
and per-customer metrics would shift. Totals are robust; the distribution is not.

**A-04/A-05 (price and margin).** Every rupee in this project is modelled. The *relative*
comparison between categories is far more trustworthy than any absolute figure, because
ranking survives a proportional error in the price master while absolutes do not. This is
why the dashboards emphasise contribution share and ranking over headline rupee values.

**A-02 (shelf life).** It sets intake date, which sets inventory age, which sets
freshness, which feeds the Business Health Score. An error here propagates further than
anywhere else in the model. It is deliberately expressed as one number per category so
that it can be challenged in one place.

---

## 3. Limitations — gaps no assumption can close

These are **not** resolved by assumption. They are reported as constraints.

### L-01 · Observation window (21 days) — SEM-01

Order activity spans 2025-03-01 to 2025-03-21. Expiry dates span 2025-03-16 to
2025-03-30. The arithmetic consequence:

| Metric | Status | Reason |
|---|---|---|
| Daily demand | ✅ Supported | 21 distinct days observed |
| 3-day rolling | ✅ Supported | 19 complete windows |
| 7-day rolling | ✅ Supported | 15 complete windows |
| 14-day rolling | ⚠️ Coded, reported as insufficient | 8 complete windows — too few to be stable |
| 30-day rolling | ❌ Not computable | 0 complete windows |
| Month-over-month | ❌ Not computable | 1 partial month observed |
| Year-over-year | ❌ Not computable | 1 year observed |
| Seasonality | ❌ Not computable | Needs ≥2 full cycles |

**Decision:** the 14/30-day code paths are implemented and will populate automatically if
more history arrives, but they render as *"insufficient history"* rather than as zero or
as a partial average dressed up as a full one. `DIM_DATE.Is_In_Observation_Window` makes
this enforceable in DAX and SQL rather than relying on a footnote.

`Meal_Type` (Breakfast / Lunch / Dinner / Snacks) is used as the **only** seasonality-like
dimension the data genuinely supports — an intra-day day-part pattern, not a calendar one.

### L-02 · No measured financials — SEM-07
Every monetary figure carries an `Estimated_` prefix in the data model, the SQL layer,
the Excel workbook and the Power BI measures. The caveat is repeated in the dashboard
footer, not buried in documentation.

### L-03 · Geography does not reconcile — SEM-09
Receiver city overlaps supplier city on only 5.7% of records. Taken literally, 94.3% of
orders would cross city boundaries — impossible in ten-minute delivery. Supply-side
geography is therefore authoritative, and **no cross-city fulfilment metric is reported**
because the underlying data cannot support one.

### L-04 · Small master-data cardinality
963 distinct supplier cities across 1,000 suppliers means roughly one supplier per city.
The derived Dark Store / Zone / Region hierarchy (A-17) makes reporting possible, but the
groupings are structural conveniences, not real catchments. No claim about genuine
regional performance differences is made.

---

## 4. Traceability

| Finding | Assumptions it drives | Where implemented |
|---|---|---|
| SEM-01 | A-12, L-01 | `DIM_DATE.Is_In_Observation_Window` |
| SEM-02 | — | `semantics.CLAIM_TS_FORMATS`, explicit parsing |
| SEM-04 | A-06 | `Is_Post_Expiry_Order` flag |
| SEM-05 | A-13 | Waste % denominator |
| SEM-06 | **A-16** | Allocation rule |
| SEM-07 | **A-04, A-05** | `CATEGORY_SPECS` price master |
| SEM-08 | **A-02, A-02b** | Intake-date derivation |
| SEM-09 | **A-17**, L-03 | `DIM_LOCATION` hierarchy |
