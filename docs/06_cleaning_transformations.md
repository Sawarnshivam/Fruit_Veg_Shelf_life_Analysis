# Cleaning & Transformation Design

Companion to the generated audit trail at
[`reports/cleaning/transformation_audit.md`](../reports/cleaning/transformation_audit.md).
That file records *what happened on the last run*; this one explains *why the
rules are what they are*.

---

## 1. What cleaning means here

Phase 1 measured this source as structurally immaculate: zero nulls, zero
duplicates, four unique primary keys, zero orphan foreign keys, every date
parseable. So the usual cleaning story — impute the nulls, drop the duplicates,
trim the outliers — does not apply. Writing it up anyway would be inventing work
the data never needed.

What the data does need is four things:

| Need | Why |
|---|---|
| **Type coercion** | Ingestion reads everything as `str` on purpose, so the profiler sees storage reality rather than pandas' guesses |
| **Format standardisation** | Two date formats, 46 phone signatures, newlines in all 1,000 addresses |
| **Semantic validation** | 38 orders reference expired stock — a contradiction that is structurally legal |
| **Context construction** | No category, price, intake date or geography hierarchy exists in the source |

## 2. The governing principle: flag, never filter

Every rule adds a column or retypes one. **None removes a row.** The pipeline
asserts this twice — `validation.assert_row_counts` and
`TransformationLog.assert_no_rows_lost` — and refuses to write output if either
fails.

This matters because the things that look like dirt in this dataset are the
findings:

| Looks like | Actually is | Count |
|---|---|---:|
| Orders against expired stock | Quality-leakage exposure | 38 |
| Batches with no orders | Dead stock — the primary waste signal | 353 |
| Suppliers with no listings | Inactive supply base | 363 |
| Customers with no orders | Dormant demand nodes | 376 |

A pipeline that filtered these would delete the signal the platform exists to
measure, and would flatter its own KPIs while doing it. Waste % would improve
because the wasted stock was deleted.

## 3. Rule catalogue

| Rule | Applies to | What it does | Assumption |
|---|---|---|---|
| **C-01** | All | Coerce to `Int64` / `category`; **raise** rather than null out a bad key | — |
| **C-02** | Dates | Parse against declared formats; assert zero unparsed | — |
| **C-03** | Text | Trim whitespace, fold category case | — |
| **C-04** | `providers.Address` | Flatten newlines, keep original | — |
| **C-05** | `Contact` | Digits + extension + validity flag | — |
| **C-06** | `food_listings` | Drop `Provider_Type`, `Location` after re-verifying | — |
| **C-07** | `food_listings` | Join category, shelf life, price master | A-01, A-02, A-04, A-05 |
| **C-08** | `food_listings` | `Intake_Date = Expiry_Date − Shelf_Life_Days` | A-02b |
| **C-09** | `providers`, `receivers` | Map to sourcing / demand archetype | A-06 |
| **C-10** | `claims` | `Is_Fulfilled` / `Is_Lost` / `Is_Open` | A-06 |
| **C-11** | All | Business-rule flags | SEM-04, SEM-05 |
| **C-12** | `providers` | Region / Zone / Dark Store hierarchy | A-17 |

## 4. Five decisions worth explaining

### 4.1 Coercion raises instead of coercing to null

`pd.to_numeric(..., errors="coerce")` turns a malformed key into `NaN`. The row
survives, the join silently drops it, and a KPI is quietly wrong with nothing in
any log to explain it. C-01 raises instead, naming the offending values.

### 4.2 Dates are parsed against declared formats, never inferred

`claims.Timestamp` mixes `%m-%d-%Y %H:%M` (567 rows) and `%m/%d/%Y %H:%M` (433).
Left to inference, pandas resolves ambiguous values row by row, so part of the
column can be read month-first and part day-first — moving orders by up to
eleven months while row counts, null counts and integrity checks all stay green.

Month-first is proven, not assumed: the first component never exceeds 3, while
the second exceeds 12 on 434 rows. No other reading is arithmetically possible.

### 4.3 Redundant columns are re-verified before removal

Phase 1 measured `Provider_Type` and `Location` as identical to the provider
dimension on 1,000 of 1,000 rows. C-06 re-runs that check at execution time and
**raises if the copies have started to disagree**. Trusting a Phase 1 result on a
future extract would mean dropping the very column that proves something broke.

### 4.4 The geography hash uses `hashlib`, not `hash()`

Python's built-in `hash()` is salted per process. Using it would reassign cities
to zones on every run, so every regional number would change between executions
with no code change — a bug that is close to invisible and would destroy trust
in the entire report. `hashlib.md5` is stable across processes, machines and
Python versions, and a test pins a known city to a known zone.

### 4.5 Demand-side geography is deliberately absent

`receivers.City` overlaps supplier cities on only 5.7% of rows. Building a
hierarchy from it would imply cross-city fulfilment, which a ten-minute delivery
model cannot do. So the column is renamed `Stated_City` to signal it is
descriptive, and no dark-store assignment is derived from it. A test asserts
`Dark_Store` does **not** appear on the receivers table.

## 5. Output

| File | Rows | Columns |
|---|---:|---:|
| `data/interim/providers_clean.csv` | 1,000 | 15 |
| `data/interim/receivers_clean.csv` | 1,000 | 10 |
| `data/interim/food_listings_clean.csv` | 1,000 | 25 |
| `data/interim/claims_clean.csv` | 1,000 | 17 |

Plus `reports/cleaning/transformation_audit.{csv,md}` — 54 rules, of which 14
found nothing to change. Those 14 are reported rather than omitted: a check that
ran clean is evidence, whereas a check that was skipped is a gap, and a report
that hides nil results makes the two indistinguishable.

## 6. What cleaning did not do

Impute missing values (there are none), remove duplicates (there are none), drop
outliers (`Quantity` has none outside the 1.5×IQR fence and 1–50 units is
plausible), filter post-expiry orders or unclaimed batches (both are KPIs), or
resolve receiver geography (it is not resolvable from this data — see limitation
L-03).
