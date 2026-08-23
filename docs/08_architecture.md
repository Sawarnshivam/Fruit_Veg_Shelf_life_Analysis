# Architecture

## 1. Shape of the thing

A layered batch pipeline. Data moves in one direction, each layer has one job,
and nothing skips a layer.

```
data/raw/*.csv                  immutable source, never written to
        │
        ▼
  ingestion/     loader · profiler · integrity · semantics
        │        ─ reads everything as str so inference cannot hide defects
        ▼
  cleaning/      12 rule families, every one logged to an audit trail
        │        ─ flags, never filters: no row is ever dropped
        ▼
data/interim/    typed, standardised, enriched
        │
        ▼
  features/      allocation · inventory · shelf life · demand
        │        classification · replenishment · financial · supplier · health
        ▼
data/processed/  ~80 engineered columns, analytics-ready
        │
        ├──────────────► database/    star schema → data/freshiq.db
        │                             ─ 57 SQL queries, all executed on build
        │
        └──────────────► analytics/   71 KPIs · summary tables
                                │
                                ▼
                         reporting/   figures · Excel · markdown reports
                                │
                                ▼
                    data/exports/     Power BI and Excel feeds
```

## 2. Why it is layered this way

**Raw is immutable.** `data/raw/` is never written to by anything. Every
artefact downstream can be deleted and rebuilt from it in one command. That is
what makes a result reproducible rather than a lucky state of someone's laptop.

**Ingestion reads everything as text.** Type inference is a *cleaning* decision,
and letting pandas guess at read time hides exactly the defects profiling exists
to find — mixed date formats become two silently different interpretations, and
IDs with leading zeros lose them before anyone sees the column.

**Cleaning flags, it never filters.** The 353 unclaimed batches, 38 post-expiry
orders and 376 dormant customers are findings, not dirt. The pipeline asserts
row counts twice and refuses to write output if any rule dropped a row.

**Features enrich, they never aggregate.** The feature layer stays at batch and
order-line grain. Aggregation belongs in the analytics layer or in SQL, so the
same detail can answer questions nobody has asked yet.

**Business rules live in config, not in code.** Every price, shelf life,
threshold and weight sits in `freshiq/config/settings.py` under a numbered
assumption. Changing one is a one-line edit and a re-run, not a search through
scattered literals.

## 3. Module responsibilities

| Module | Responsibility | Depends on |
|---|---|---|
| `config` | Paths and every business assumption | — |
| `utils` | Logging, IO, explicit date parsing | `config` |
| `ingestion` | Load, profile, check integrity and fitness | `config`, `utils` |
| `cleaning` | Deterministic transformations with an audit log | `config`, `utils`, `ingestion` |
| `features` | Business feature engineering | `config`, `utils`, `cleaning` |
| `database` | Schema construction, loading, query execution | `config`, `features` |
| `analytics` | KPI engine, catalogue, summary tables | `config`, `features` |
| `reporting` | Figures, Excel, generated markdown | `analytics`, `features` |

Dependencies run strictly downward. `cleaning` imports from `ingestion` for the
drift check, but nothing imports upward — which is why date parsing was moved
out of `ingestion.semantics` into `utils.date_utils` once `cleaning` needed it.

## 4. Entry points

| Script | Phase | Produces |
|---|---|---|
| `01_profile_raw_data.py` | 1 | `reports/profiling/` |
| `02_clean_data.py` | 2 | `data/interim/`, `reports/cleaning/` |
| `03_engineer_features.py` | 3 | `data/processed/` |
| `04_build_database.py` | 4 | `data/freshiq.db` |
| `05_run_sql_queries.py` | 5 | `reports/sql/` |
| `06_run_analytics.py` | 6 | `data/exports/`, `reports/figures/`, `reports/excel/` |

`make pipeline` runs all six in order.

## 5. Error handling

The pipeline **stops** rather than degrading. Each of these raises:

| Condition | Where | Why stopping is right |
|---|---|---|
| A key will not parse as an integer | `cleaning.coercion` | Coercing to null loses the row at the next join, with nothing in any log |
| A date matches no declared format | `utils.date_utils` | A silently dropped date biases every date-based KPI |
| A category has no price entry | `cleaning.enrichment` | Its rows would vanish from every financial metric |
| A denormalised column has drifted | `cleaning.redundancy` | Dropping it would destroy the evidence something broke |
| Any rule changed a row count | `cleaning.validation` | Cleaning must never filter |
| Allocation does not conserve quantity | `features.allocation` | Stock would be invented or destroyed |
| A foreign key does not resolve | `database.builder` | A half-loaded model still answers queries, wrongly |
| Any SQL query fails | `scripts/05` | Untested SQL is not a deliverable |

## 6. Testing

**187 tests**, in two families.

*Behavioural* tests pin what must hold for any input: allocation conserves
quantity, no rows lost, geography is deterministic, unsupported windows return
NA rather than zero.

*Regression* tests pin the measured characteristics of this specific source —
1,000 rows per table, 38 post-expiry orders, 353 dead-stock batches, 0 unparsed
dates. If a data refresh changes any of these, the documented findings are stale
and the tests are the alarm.

Two tests do a job no other check does: they reconcile the SQL and Python
implementations of Business Health Score and category revenue. Two independent
implementations of one KPI is exactly how a dashboard and a report end up
disagreeing in front of an executive.
