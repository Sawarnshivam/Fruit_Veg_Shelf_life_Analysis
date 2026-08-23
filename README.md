# FreshIQ — Fresh Produce Inventory & Shelf-Life Analytics

An analytics platform built around one question: in quick commerce, how do you
stop throwing away fruit and vegetables without running out of them?

I took a public food-redistribution dataset and rebuilt it as a fresh produce
supply chain — suppliers, inventory batches, dark stores, orders — then built
the whole stack you'd need to actually run the category: profiling, cleaning,
feature engineering, a dimensional model, 57 SQL queries, 71 KPIs, an Excel
dashboard and a Power BI specification.

---

## Why fresh produce

Fruit and veg is the worst category in the shop to manage. Shelf life is
measured in days, margins are thin, demand jumps around, and it's the category
people judge you on. If a crate of spinach misses its window you don't discount
it, you write it off completely. But under-order to avoid that and the customer
opens the app, sees nothing, and next week opens someone else's app instead.

You're stuck between waste and stock-outs, and you can't fix one by ignoring the
other. That tension is what this measures.

## What's in the data

All from `make pipeline` — none of it guessed:

| | |
|---|---|
| **35% of inventory batches were never ordered against** | 353 of 1,000 — the biggest hole in the model |
| **34% of orders were cancelled** | Demand the network saw and didn't convert |
| **38 orders were placed against already-expired stock** | Some up to five days past the date |
| **36% of suppliers never listed anything** | And 38% of customers never ordered |
| **The whole dataset covers 21 days** | March 1–21, 2025 |

That last one mattered more than anything else.

## The honest bit

The source has no prices, no order quantities, no delivery dates, and three
weeks of history. Plenty of projects would quietly fill those gaps and present
the output as fact. So:

- Anything derived from an assumed price is named `Estimated_` — in the tables,
  the SQL, the Excel model and the DAX. No exceptions, and there's a test that
  enforces it.
- Every gap I *could* close is closed by a numbered assumption (`A-01`–`A-17`)
  living in one config file, so you can argue with it and re-run.
- Every gap I *couldn't* close is written down as a limitation.

Seasonality is the clearest case. You can't get a seasonal pattern out of 21
days — you'd need two full cycles. Month-over-month needs more than one month.
Thirty-day rolling demand needs thirty days. So they're not in the dashboards.
The code exists and will light up if longer history arrives, but until then the
report says *"Insufficient history (21 days observed, 30 needed)"* rather than
drawing a line through noise.

A chart built on three weeks that claims to show a season isn't a nice-to-have
that's slightly wrong. It's worse than no chart, because someone will make a
buying decision on it.

## Two things I checked rather than assumed

**The dates.** `claims.Timestamp` arrives in two formats — 567 rows as
`03-05-2025`, 433 as `3/14/2025`. Let pandas work it out and it decides row by
row, so some of your data comes back month-first and some day-first. Orders
shift by up to eleven months and nothing looks wrong: row counts fine, no nulls,
integrity checks green.

Rather than assume US format I checked. The first number never goes above 3; the
second goes above 12 on 434 rows. Only month-first works.

**The duplicate columns.** `food_listings` carries `Provider_Type` and
`Location`, which also live on the provider table. Rather than assume they were
redundant I compared them — identical on 1,000 of 1,000 rows, both. That's what
justified dropping them. The cleaning step re-runs that comparison every time and
refuses to drop anything if the copies have started to disagree.

## What it looks like

![Fill rate versus waste](reports/figures/fill_rate_vs_waste.png)

Every category has to manage both sides of the trade-off. Bakery and Fresh
Vegetables do; Seafood and Poultry don't. And because seafood is ₹220 a unit,
each wasted unit costs nine times what a vegetable does — which is why the
answer isn't "cut the biggest volume".

![Expiry status](reports/figures/expiry_status.png)

![Daily demand](reports/figures/daily_demand_trend.png)

The rolling average starts on day seven rather than being back-filled. A partial
average shown under a 7-day label would misrepresent the start of the series.

## How the data is modelled

Two fact tables — one for inventory batches, one for order lines — sharing the
same dimensions. They're never joined to each other directly: flatten them and a
50-unit batch with 3 orders reports 150 units of stock.

```
    dim_supplier ─┐                         ┌─ dim_customer
    dim_product ──┼─ fact_inventory_batch ──┼─ dim_order_status
    dim_location ─┤            │            └─ fact_order_line
    dim_date ─────┘────────────┴──────────────┘
```

Full ERD and the star-versus-snowflake reasoning: [`docs/04_erd.md`](docs/04_erd.md).

## Running it

```bash
git clone https://github.com/Sawarnshivam/Fresh-Produce-Inventory-Shelf-Life-Analytics.git
cd Fresh-Produce-Inventory-Shelf-Life-Analytics

make setup       # dependencies
make pipeline    # profile → clean → features → database → SQL → analytics
make test        # 187 tests
```

Individual stages: `make profile`, `make clean-data`, `make features`,
`make database`, `make sql`, `make analytics`.

## What gets produced

| Output | What it is |
|---|---|
| [`reports/profiling/`](reports/profiling/data_profiling_report.md) | What's in the data and what's wrong with it |
| [`reports/cleaning/`](reports/cleaning/transformation_audit.md) | Every transformation applied, and why |
| [`reports/sql/`](reports/sql/query_catalogue.md) | 57 queries with live result previews |
| [`reports/figures/`](reports/figures/) | Six charts |
| [`reports/excel/`](reports/excel/) | Seven-sheet workbook with KPI dashboard |
| `data/freshiq.db` | SQLite star schema |
| `data/exports/` | Power BI and Excel feeds |

All the reports are generated by the scripts, so they can't drift from the data.

## Tech stack

| Layer | Tools |
|---|---|
| Pipeline | Python 3.11, pandas, NumPy |
| Database | SQLite (runnable), PostgreSQL notes |
| Charts | Matplotlib, Plotly |
| Reporting | Excel (Power Query, Power Pivot), Power BI (M + DAX) |
| Quality | pytest, ruff, black, mypy |

## Layout

```
data/
  raw/          the four source CSVs, never written to
  interim/      cleaned and enriched
  processed/    ~80 engineered features
  exports/      BI feeds
src/freshiq/
  config/       paths, and every business assumption in one place
  utils/        logging, IO, explicit date parsing
  ingestion/    loading, profiling, integrity, semantic checks
  cleaning/     12 rule families with an audit trail
  features/     allocation, shelf life, demand, ABC/XYZ, replenishment
  database/     schema build, load, query runner
  analytics/    KPI engine and 71 definitions
  reporting/    figures, Excel, generated markdown
sql/            schema, views, 57 queries
powerbi/        M, DAX, 8-page spec, theme
excel/          build guide
docs/           charter, ERD, assumptions, design decisions, interview prep
tests/          187 tests
```

## Documentation

| | |
|---|---|
| [Charter](docs/01_project_charter.md) | Who uses this and what they decide with it |
| [Business understanding](docs/02_business_understanding.md) | Domain mapping and the six problems |
| [Data understanding](docs/03_data_understanding.md) | Data dictionary, column by column |
| [ERD](docs/04_erd.md) | Source model, star schema, star vs snowflake |
| [Assumptions](docs/05_assumptions.md) | A-01 to A-17, and the limits I couldn't assume away |
| [Cleaning design](docs/06_cleaning_transformations.md) | The rules and the reasoning |
| [KPI catalogue](docs/07_kpi_catalogue.md) | All 71, with formula, owner and justification |
| [Architecture](docs/08_architecture.md) | Layers, dependencies, error handling |
| [Design decisions](docs/09_design_decisions.md) | 14 choices and what the alternative cost |
| [Interview prep](docs/10_interview_preparation.md) | 90 questions with answers |
| [Power BI spec](powerbi/docs/REPORT_SPECIFICATION.md) | 8 pages, model, DAX, performance |
| [Excel build guide](excel/docs/BUILD_INSTRUCTIONS.md) | Power Query, Power Pivot, slicers |

## Status

All twelve phases complete. Profiling, cleaning, features, database, SQL,
analytics, Excel, Power BI, KPIs, docs and interview prep.

## What I'd do next

dbt for the SQL layer, which would give lineage and testing for free instead of
my hand-rolled query runner. Incremental loading rather than a full rebuild. A
proper data contract on the raw layer. And an actual demand forecast, once
there's enough history to validate one — which there currently isn't.

## About the data

Four CSVs — providers, receivers, food listings, claims — originally published
for a food-waste management scenario. I've read them as suppliers, dark stores
and customers, inventory batches, and orders.

The mapping works because both problems have the same shape underneath:
perishable stock sitting in batches with a hard expiry, offered to somewhere that
might take it, where some of it moves and the rest goes to zero. Whether you're
rescuing surplus food or selling tomatoes in ten minutes, the thing you're
measuring is the same.

## Licence

MIT
