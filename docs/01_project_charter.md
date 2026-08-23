# FreshIQ — Project Charter

**Project:** FreshIQ – Fresh Produce Inventory & Shelf-Life Analytics
**Phase:** 1 of 12 — Foundation, Business & Data Understanding
**Status:** Complete

---

## 1. Why this project exists

Fresh fruit and vegetables are the hardest category in quick commerce. They carry the
shortest shelf life, the thinnest margins and the most volatile demand of anything in
the catalogue, and they are simultaneously the category customers judge the brand on.
Get it wrong in one direction and stock rots in the dark store; get it wrong in the
other and the customer opens the app to an empty shelf.

The economics are unforgiving. A batch of leafy greens that misses its selling window
is a **100% loss** — there is no markdown deep enough and no second chance. Meanwhile a
stock-out does not merely forfeit that basket; in a category people buy several times a
week, it teaches the customer to open a competitor's app instead.

FreshIQ exists to make that trade-off **measurable, attributable and actionable** rather
than a matter of an experienced buyer's instinct.

## 2. Objectives

| # | Objective | How success is measured |
|---|---|---|
| O1 | Reduce avoidable wastage | Waste % and Estimated Waste Cost trending down, by category and supplier |
| O2 | Improve inventory turnover | Turnover ratio up without a rise in stock-outs |
| O3 | Make supplier quality visible | Every supplier carries a comparable Quality Score |
| O4 | Optimise replenishment | Reorder recommendations with safety stock sized to a stated service level |
| O5 | Improve fulfilment | Fill Rate and Claim Success Rate up; lost demand quantified in rupees |
| O6 | Improve demand planning | Demand Score and rolling demand at the granularity the data honestly supports |

## 3. Scope

**In scope.** End-to-end analytics platform over the four supplied source tables:
profiling, cleaning, feature engineering, dimensional modelling, a SQL analytical layer,
a Python pipeline, an Excel dashboard, a Power BI report specification, a KPI catalogue,
and full documentation.

**Out of scope.** Live system integration, real-time streaming, price optimisation
modelling, route/delivery optimisation, and any forecast that requires history the source
does not contain (see the limitation in §6).

## 4. Users and the decisions they make

The platform is designed backwards from decisions, not forwards from available columns.
Each persona below has a decision, a cadence, and the specific metric that informs it.

| Persona | Decision they own | Cadence | Primary metrics |
|---|---|---|---|
| **Category Manager** — Fruits & Vegetables | What to stock, in what depth, at what price point | Daily | Category Contribution %, ABC/XYZ class, Waste %, Estimated Revenue |
| **Supply Planner** | How much to order from whom, and when | Daily | Reorder Recommendation, Safety Stock, Demand Score, Days to Expiry |
| **Dark Store Ops Lead** | What to mark down, move or write off *today* | Intraday | Near Expiry Inventory, Expiry Status, Inventory Age, Waste Risk Score |
| **Supplier Quality Manager** | Which suppliers to grow, coach or exit | Weekly | Provider Quality Score, Supplier Ranking, post-expiry order rate |
| **Business Head** | Where to focus the week | Weekly | Business Health Score, Fill Rate, Waste Cost, Inventory Turnover |

## 5. Deliverables by phase

| Phase | Brief step | Deliverable |
|---|---|---|
| 1 | 1 | Profiling engine, profiling report, ERD, charter, assumptions register |
| 2 | 2 | Cleaning pipeline with a transformation audit log |
| 3 | 3 | ~28 engineered business features |
| 4 | 4 | Star schema DDL, views, indexes, constraints |
| 5 | 5 | 50+ executable business SQL queries |
| 6 | 6 | Python analytics pipeline, KPI engine, exports |
| 7 | 7 | Excel dashboard and build instructions |
| 8 | 8 | Power BI: M, DAX, 8 page specifications, theme |
| 9 | 9 | 50+ KPI definitions with business justification |
| 10 | 10 | GitHub README |
| 11 | 11 | Architecture, data dictionary, design decisions |
| 12 | 12 | Interview preparation pack |

## 6. Known limitation, declared up front

Order activity in the source spans **21 days** (2025-03-01 to 2025-03-21). This is a hard
mathematical ceiling on what the platform can claim:

- 3-day and 7-day rolling demand: **supported**
- 14-day and 30-day rolling demand: **coded, but reported as insufficient history**
- Month-over-month, year-over-year, seasonality: **not computable**

The project deliberately does **not** fabricate history to fill these gaps. A dashboard
that renders a seasonality chart from 21 days of data is worse than one that says the
data cannot support it, because the first misleads a decision-maker and the second
informs them. See `docs/05_assumptions.md` §Limitations.

## 7. Principles

1. **Modelled numbers are labelled as modelled.** Anything derived from an assumed price
   or an allocation rule carries an `Estimated_` prefix, everywhere, without exception.
2. **One assumption, one place.** Business constants live in
   `src/freshiq/config/settings.py` under `A-xx` identifiers, and nowhere else.
3. **Generated artefacts are generated.** The profiling report is emitted by a script, so
   it cannot drift from the data it describes.
4. **Findings are graded.** Every data issue carries a severity, an implication and a
   resolution — not just a count.
