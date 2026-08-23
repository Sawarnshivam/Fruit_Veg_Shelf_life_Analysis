# FreshIQ - KPI Catalogue

> **Generated artefact.** Produced by `scripts/06_run_analytics.py` from `freshiq.analytics.catalogue`. The definitions below are the same objects that compute the values, so documentation and calculation cannot drift.

- **Generated:** 2026-08-23 05:38:39
- **Indicators defined:** 71
- **Computed:** 68
- **Declared unsupported:** 3
- **Modelled (estimated) values:** 12

---

## How to read this

**`(est.)` means modelled, not measured.** The source data contains no price, cost or margin column, so every monetary KPI is derived from the price master in `freshiq.config.settings` under assumptions A-04 and A-05. Relative comparisons between categories and suppliers are trustworthy, because a proportional error in the price master cancels out of any ranking. Absolute rupee totals are only as good as that price master.

**Unsupported KPIs are defined but not published.** The observation window spans 21 days. Rather than quietly returning a partial figure under a full label, these return no value and state why. The code path exists and will populate if longer history arrives.

**Every KPI names an owner.** A metric nobody owns is a metric nobody acts on.

---

## Declared unsupported

| KPI | Why not published |
|---|---|
| **Rolling 30-Day Demand** | The observation window spans 21 days. This metric needs a longer series to be meaningful, so it is defined but not published. |
| **Demand Growth %** | The observation window spans 21 days. This metric needs a longer series to be meaningful, so it is defined but not published. |
| **Seasonality Index** | Seasonality requires at least two full cycles. The window covers 21 days, so no seasonal claim can be made. Day-part analysis is published instead, which the data does support. |

---


## Financial

### Total Estimated Revenue (est.)

**Current value:** `₹415,208` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity_Fulfilled x Unit_Price_INR)` |
| **Definition** | Modelled revenue from all fulfilled order lines. |
| **Why it matters** | The top line. Every other financial KPI is read relative to it. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Gross Profit (est.)

**Current value:** `₹95,059` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity_Fulfilled x (Price - Cost))` |
| **Definition** | Modelled margin earned on fulfilled units. |
| **Why it matters** | Fresh produce runs on thin margins; revenue growth that does not reach profit usually means it was bought with markdowns. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Gross Margin % (est.)

**Current value:** `22.9%` (informational)

| | |
|---|---|
| **Formula** | `Gross Profit / Revenue x 100` |
| **Definition** | Modelled margin rate across the whole book. |
| **Why it matters** | Shows whether the category mix is shifting toward or away from margin. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Inventory Value (est.)

**Current value:** `₹1,643,832` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity x Unit_Cost_INR)` |
| **Definition** | Modelled landed cost of all stock brought into the network. |
| **Why it matters** | The capital tied up in stock, and the ceiling on what can be lost. |
| **Owner** | Business Head |
| **Direction** | neutral |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Waste Cost (est.)

**Current value:** `₹426,493` (informational)

| | |
|---|---|
| **Formula** | `SUM(Inventory_Remaining x Unit_Cost) WHERE expired` |
| **Definition** | Modelled cost of stock that expired unsold. |
| **Why it matters** | Money already lost. Unlike lost revenue this is cash spent with nothing to show for it. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Lost Revenue (est.)

**Current value:** `₹484,054` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity_Lost x Unit_Price)` |
| **Definition** | Modelled revenue forgone on cancelled orders. |
| **Why it matters** | Demand the network saw and failed to convert - the cost of the understocking side of the trade-off. |
| **Owner** | Supply Planner |
| **Direction** | lower is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Value at Risk (est.)

**Current value:** `₹347,178` (informational)

| | |
|---|---|
| **Formula** | `SUM(Inventory_Remaining x Unit_Cost) WHERE near expiry` |
| **Definition** | Modelled cost of stock close to expiry but not yet lost. |
| **Why it matters** | The forward-looking half of waste. This is still recoverable through markdown or transfer, which is precisely why it is separated from realised waste. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Total Value Leak (est.)

**Current value:** `₹910,547` (informational)

| | |
|---|---|
| **Formula** | `Waste Cost + Lost Revenue` |
| **Definition** | Combined cost of both failure modes. |
| **Why it matters** | Waste and stock-outs pull in opposite directions, so they must be read together. Cutting one by inflating the other is not an improvement. |
| **Owner** | Business Head |
| **Direction** | lower is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Estimated Revenue per Batch (est.)

**Current value:** `₹415` (informational)

| | |
|---|---|
| **Formula** | `Revenue / Batch count` |
| **Definition** | Average modelled revenue per inventory batch. |
| **Why it matters** | Normalises revenue for intake volume when comparing periods. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | Yes - see A-04/A-05 |

### Waste Cost as % of Revenue (est.)

**Current value:** `102.7%` (above target · target 15%)

| | |
|---|---|
| **Formula** | `Waste Cost / Revenue x 100` |
| **Definition** | Waste expressed against the revenue it accompanies. |
| **Why it matters** | The scale-free version of waste cost - lets a small category with a waste problem show up next to a large one. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | Yes - see A-04/A-05 |


## Inventory

### Total Units Held

**Current value:** `25,794` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity)` |
| **Definition** | All units brought into the network. |
| **Why it matters** | The denominator for every rate-based inventory metric, and the ceiling on how much value can be either earned or lost. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Units Sold

**Current value:** `5,298` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity_Fulfilled)` |
| **Definition** | Units against fulfilled orders (A-16). |
| **Why it matters** | Actual throughput of the network - what genuinely moved, as opposed to what was ordered or reserved. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Inventory Remaining

**Current value:** `20,496` (informational)

| | |
|---|---|
| **Formula** | `SUM(Quantity - Quantity_Fulfilled)` |
| **Definition** | Units still held. |
| **Why it matters** | What is left to sell, and what is exposed to expiry. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Inventory Utilisation %

**Current value:** `20.5%` (below target · target 60%)

| | |
|---|---|
| **Formula** | `Units Sold / Units Held x 100` |
| **Definition** | Share of intake that converted to sales. |
| **Why it matters** | The headline efficiency measure. Low utilisation means the buy was wrong, not that demand was weak. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Inventory Turnover

**Current value:** `0.38` (informational)

| | |
|---|---|
| **Formula** | `Units Sold / Average Inventory` |
| **Definition** | How many times stock cycled during the period. |
| **Why it matters** | In fresh produce, turnover is survival: stock that does not turn becomes waste rather than simply sitting there. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Available to Promise

**Current value:** `15,053` (informational)

| | |
|---|---|
| **Formula** | `Quantity - Fulfilled - Reserved` |
| **Definition** | Units that could still be committed to a new order. |
| **Why it matters** | What the app can safely show as in stock. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Stock Availability %

**Current value:** `64.6%` (below target · target 90%)

| | |
|---|---|
| **Formula** | `Batches with ATP > 0 / All batches x 100` |
| **Definition** | Share of batches that can still serve demand. |
| **Why it matters** | The customer-facing view of availability. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Dead Stock Batches

**Current value:** `353` (informational)

| | |
|---|---|
| **Formula** | `COUNT(batches with zero orders)` |
| **Definition** | Batches that attracted no order at all. |
| **Why it matters** | The single largest value leak in this dataset at 35% of batches. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Dead Stock Rate %

**Current value:** `35.3%` (above target · target 10%)

| | |
|---|---|
| **Formula** | `Dead batches / All batches x 100` |
| **Definition** | Share of intake that never moved. |
| **Why it matters** | Directly measures buying accuracy, independent of volume. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Inventory Age

**Current value:** `49.0 d` (informational)

| | |
|---|---|
| **Formula** | `AVG(as-of date - Intake_Date)` |
| **Definition** | Mean age of stock on hand (derived via A-02b). |
| **Why it matters** | Ageing stock is pre-waste. Rising age predicts a waste spike. |
| **Owner** | Supply Planner |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Days on Hand

**Current value:** `4.4 d` (informational)

| | |
|---|---|
| **Formula** | `Inventory Remaining / Daily sales rate` |
| **Definition** | How long current stock would last at the observed rate. |
| **Why it matters** | Compared against shelf life, tells you whether stock can physically sell before it expires. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Sell-Out Rate %

**Current value:** `14.3%` (informational)

| | |
|---|---|
| **Formula** | `Batches at 100% utilisation / All batches x 100` |
| **Definition** | Share of batches that sold out completely. |
| **Why it matters** | A high sell-out rate alongside a high cancellation rate is the classic signature of systematic under-buying. |
| **Owner** | Category Manager |
| **Direction** | neutral |
| **Modelled?** | No, measured |


## Shelf Life

### Average Shelf Life

**Current value:** `51.0 d` (informational)

| | |
|---|---|
| **Formula** | `AVG(Shelf_Life_Days)` |
| **Definition** | Mean catalogue shelf life (A-02). |
| **Why it matters** | Sets the pace the whole operation has to run at. |
| **Owner** | Category Manager |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Average Days to Expiry

**Current value:** `2.0 d` (informational)

| | |
|---|---|
| **Formula** | `AVG(Expiry_Date - as-of date)` |
| **Definition** | Mean remaining life across stock. |
| **Why it matters** | How much runway the network has before decisions become urgent. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Average Freshness Score

**Current value:** `40.6` (below target · target 60score)

| | |
|---|---|
| **Formula** | `AVG(remaining life / total life x 100)` |
| **Definition** | Mean remaining life as a share of total life. |
| **Why it matters** | Comparable across categories in a way raw days never are: 1 of 2 days and 90 of 180 are the same 50%. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Expired Batches

**Current value:** `339` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Days_To_Expiry < 0)` |
| **Definition** | Batches past their expiry date. |
| **Why it matters** | Requires a write-off decision today - this is a compliance action, not a commercial choice. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Near Expiry Batches

**Current value:** `257` (informational)

| | |
|---|---|
| **Formula** | `COUNT(within category near-expiry window)` |
| **Definition** | Batches inside their markdown window. |
| **Why it matters** | The last chance to recover value before it becomes waste. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Near Expiry Inventory

**Current value:** `5,328` (informational)

| | |
|---|---|
| **Formula** | `SUM(Inventory_Remaining) WHERE near expiry` |
| **Definition** | Units needing action within their markdown window. |
| **Why it matters** | Sizes the markdown decision in units rather than batches. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Critical Stock %

**Current value:** `13.0%` (informational)

| | |
|---|---|
| **Formula** | `Batches with <= 1 day left / All batches x 100` |
| **Definition** | Share of stock needing action within 24 hours. |
| **Why it matters** | The intraday triage queue. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Waste Risk Score

**Current value:** `70.3` (informational)

| | |
|---|---|
| **Formula** | `Weighted: time pressure, unsold share, perishability` |
| **Definition** | Composite 0-100 triage score. |
| **Why it matters** | Orders the operational to-do list by where value is most likely to be lost next. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Life Consumed %

**Current value:** `59.4%` (informational)

| | |
|---|---|
| **Formula** | `AVG(age / shelf life x 100)` |
| **Definition** | How much of its life stock has used up. |
| **Why it matters** | The mirror of freshness, in the form inventory ageing reports use. |
| **Owner** | Supply Planner |
| **Direction** | lower is better |
| **Modelled?** | No, measured |


## Demand

### Total Orders

**Current value:** `1,000` (informational)

| | |
|---|---|
| **Formula** | `COUNT(order lines)` |
| **Definition** | All order lines raised in the window. |
| **Why it matters** | The raw demand signal and the denominator for fill rate, cancellation rate and every other conversion metric. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Fulfilled Orders

**Current value:** `339` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Status = Completed)` |
| **Definition** | Orders that completed. |
| **Why it matters** | Converted demand - the numerator of fill rate and the only orders that actually consume stock and recognise revenue. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Fill Rate %

**Current value:** `33.9%` (below target · target 95%)

| | |
|---|---|
| **Formula** | `Fulfilled orders / Total orders x 100` |
| **Definition** | Share of demand actually served. |
| **Why it matters** | The customer-facing half of the central trade-off. In quick commerce a stock-out does not just lose one basket, it teaches a repeat customer to open a competitor's app. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Cancellation Rate %

**Current value:** `33.6%` (above target · target 5%)

| | |
|---|---|
| **Formula** | `Cancelled orders / Total orders x 100` |
| **Definition** | Share of demand lost after being raised. |
| **Why it matters** | Demand the network saw and could not convert - the most recoverable kind of lost sale. |
| **Owner** | Supply Planner |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Open Order Rate %

**Current value:** `32.5%` (informational)

| | |
|---|---|
| **Formula** | `Pending orders / Total orders x 100` |
| **Definition** | Share still in flight. |
| **Why it matters** | Sizes the committed-but-unshipped book, which is stock that cannot be promised to anyone else. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Claim Success Rate %

**Current value:** `50.2%` (below target · target 90%)

| | |
|---|---|
| **Formula** | `Fulfilled / (Fulfilled + Cancelled) x 100` |
| **Definition** | Conversion once an order reaches a terminal state. |
| **Why it matters** | Excludes still-open orders, so it does not penalise a healthy pipeline the way raw fill rate does. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Average Orders per Batch

**Current value:** `1.55` (informational)

| | |
|---|---|
| **Formula** | `Total orders / Batches with orders` |
| **Definition** | Demand depth per batch. |
| **Why it matters** | Distinguishes broad shallow demand from narrow deep demand. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Average Demand Score

**Current value:** `50.0` (informational)

| | |
|---|---|
| **Formula** | `Percentile blend of claim rate and sell-through` |
| **Definition** | Composite 0-100 demand strength. |
| **Why it matters** | Comparable across categories with very different absolute volumes. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Fast Moving Items

**Current value:** `254` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Order_Count >= 2)` |
| **Definition** | Batches with repeat demand. |
| **Why it matters** | Candidates for deeper buying - demand has been demonstrated more than once, so it is unlikely to be a fluke. |
| **Owner** | Category Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Slow Moving Items

**Current value:** `353` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Order_Count = 0)` |
| **Definition** | Batches with no demand. |
| **Why it matters** | Candidates for reduced intake or delisting - stock that ties up capital and shelf space while generating nothing. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Daily Demand

**Current value:** `792` (informational)

| | |
|---|---|
| **Formula** | `SUM(Allocated_Quantity) / Days observed` |
| **Definition** | Mean units ordered per day. |
| **Why it matters** | The base rate for reorder point and safety stock. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Peak Daily Demand

**Current value:** `1,256` (informational)

| | |
|---|---|
| **Formula** | `MAX(daily units)` |
| **Definition** | Busiest observed day. |
| **Why it matters** | Capacity has to be sized for the peak, not the average - planning to the mean guarantees failing on the busiest day. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Rolling 7-Day Demand

**Current value:** `760` (informational)

| | |
|---|---|
| **Formula** | `7-day moving average of units ordered` |
| **Definition** | Smoothed demand over a full week. |
| **Why it matters** | Removes day-of-week noise without hiding the trend. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Rolling 30-Day Demand

**Current value:** `insufficient history` (unsupported)

| | |
|---|---|
| **Formula** | `30-day moving average of units ordered` |
| **Definition** | Smoothed demand over a month. |
| **Why it matters** | Would be the planning baseline for ambient staples. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Demand Growth %

**Current value:** `insufficient history` (unsupported)

| | |
|---|---|
| **Formula** | `Period-over-period change in units ordered` |
| **Definition** | Direction of travel for demand. |
| **Why it matters** | Separates a genuine trend from a good week. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Seasonality Index

**Current value:** `insufficient history` (unsupported)

| | |
|---|---|
| **Formula** | `Period demand / annual average` |
| **Definition** | Calendar seasonality factor. |
| **Why it matters** | Would drive seasonal buying plans. |
| **Owner** | Category Manager |
| **Direction** | neutral |
| **Modelled?** | No, measured |


## Supplier

### Active Suppliers

**Current value:** `637` (informational)

| | |
|---|---|
| **Formula** | `COUNT(suppliers with >= 1 batch)` |
| **Definition** | Suppliers who actually supplied. |
| **Why it matters** | The real supply base rather than the onboarded list - onboarding that never produced a delivery is cost without benefit. |
| **Owner** | Supplier Quality Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Inactive Supplier %

**Current value:** `36.3%` (informational)

| | |
|---|---|
| **Formula** | `Suppliers with no batches / All suppliers x 100` |
| **Definition** | Share of the supply base that is dormant. |
| **Why it matters** | Onboarding effort that produced nothing - 36% here. |
| **Owner** | Supplier Quality Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Average Provider Quality Score

**Current value:** `38.0` (below target · target 65score)

| | |
|---|---|
| **Formula** | `Weighted: sell-through, waste, fulfilment, freshness` |
| **Definition** | Mean quality score across active suppliers. |
| **Why it matters** | A supplier whose stock rots destroys margin as surely as one who delivers late, and no punctuality metric would ever show it. |
| **Owner** | Supplier Quality Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Strategic Partner Suppliers

**Current value:** `75` (informational)

| | |
|---|---|
| **Formula** | `COUNT(quality score > 75)` |
| **Definition** | Top-tier suppliers. |
| **Why it matters** | Where to concentrate volume - these suppliers have earned deeper commitments. |
| **Owner** | Supplier Quality Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Exit Candidate Suppliers

**Current value:** `361` (informational)

| | |
|---|---|
| **Formula** | `COUNT(quality score <= 40)` |
| **Definition** | Bottom-tier suppliers. |
| **Why it matters** | Where to stop buying, or to open a performance conversation before the next order lands. |
| **Owner** | Supplier Quality Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Supplier Sell-Through %

**Current value:** `21.9%` (informational)

| | |
|---|---|
| **Formula** | `AVG(units sold / units supplied x 100)` |
| **Definition** | Mean sell-through across active suppliers. |
| **Why it matters** | Whether supplier stock actually moves once it arrives. |
| **Owner** | Supplier Quality Manager |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Post-Expiry Orders

**Current value:** `38` (above target · target 0)

| | |
|---|---|
| **Formula** | `COUNT(order date > batch expiry)` |
| **Definition** | Orders raised against already-expired stock. |
| **Why it matters** | Either expired stock is reaching customers or two clocks disagree. Both readings matter, so the count is published rather than filtered. |
| **Owner** | Supplier Quality Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Post-Expiry Order Rate %

**Current value:** `3.8%` (above target · target 0%)

| | |
|---|---|
| **Formula** | `Post-expiry orders / Total orders x 100` |
| **Definition** | Quality-leakage rate. |
| **Why it matters** | The scale-free version, comparable across suppliers of any size. |
| **Owner** | Supplier Quality Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |


## Waste

### Waste Rate %

**Current value:** `26.9%` (above target · target 10%)

| | |
|---|---|
| **Formula** | `Expired unsold units / Total units x 100` |
| **Definition** | Share of intake lost to expiry. |
| **Why it matters** | The headline waste number. Counts only expired stock - unsold stock still in date is at risk, not lost, and conflating them overstates waste with stock that may yet sell. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Units Wasted

**Current value:** `6,944` (informational)

| | |
|---|---|
| **Formula** | `SUM(Inventory_Remaining) WHERE expired` |
| **Definition** | Units lost to expiry. |
| **Why it matters** | The absolute scale of the problem, in the units an operations team actually handles. |
| **Owner** | Category Manager |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Batches at Critical Waste Risk

**Current value:** `438` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Waste_Risk_Score > 80)` |
| **Definition** | Batches most likely to be lost next. |
| **Why it matters** | The forward-looking waste queue: these can still be saved, which is what separates them from waste already realised. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Waste Recovery Opportunity % (est.)

**Current value:** `44.9%` (informational)

| | |
|---|---|
| **Formula** | `At-risk value / (At-risk + Realised waste) x 100` |
| **Definition** | Share of total exposure still recoverable. |
| **Why it matters** | Separates the part of the problem that can still be acted on from the part that is already sunk. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | higher is better |
| **Modelled?** | Yes - see A-04/A-05 |


## Category

### Active Categories

**Current value:** `10` (informational)

| | |
|---|---|
| **Formula** | `COUNT(DISTINCT Category)` |
| **Definition** | Categories in the assortment. |
| **Why it matters** | Assortment breadth, and the denominator for any per-category average. |
| **Owner** | Category Manager |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Top Category Revenue Share % (est.)

**Current value:** `22.7%` (informational)

| | |
|---|---|
| **Formula** | `MAX(category revenue) / Total revenue x 100` |
| **Definition** | Concentration in the largest category. |
| **Why it matters** | High concentration means a single category failure hits the whole book. |
| **Owner** | Business Head |
| **Direction** | neutral |
| **Modelled?** | Yes - see A-04/A-05 |

### A-Class Categories

**Current value:** `5` (informational)

| | |
|---|---|
| **Formula** | `COUNT(ABC class = A)` |
| **Definition** | Categories carrying ~70% of revenue. |
| **Why it matters** | Where planning attention belongs. |
| **Owner** | Category Manager |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Predictable (X-Class) Categories

**Current value:** `2` (informational)

| | |
|---|---|
| **Formula** | `COUNT(XYZ class = X)` |
| **Definition** | Categories with stable, plannable demand. |
| **Why it matters** | These can be planned tightly; Z-class categories are where buffer stock actually earns its cost. |
| **Owner** | Supply Planner |
| **Direction** | higher is better |
| **Modelled?** | No, measured |


## Operations

### Business Health Score

**Current value:** `47.8` (below target · target 75score)

| | |
|---|---|
| **Formula** | `0.30 fill + 0.30 (100-waste) + 0.20 freshness + 0.20 supplier` |
| **Definition** | Weighted composite of the four things that matter together. |
| **Why it matters** | Waste can be driven to zero by understocking and fill rate to 100% by overstocking. A single headline metric rewards exactly that. The composite cannot be gamed by trading one against another. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Batches Requiring Action

**Current value:** `1,000` (informational)

| | |
|---|---|
| **Formula** | `COUNT(Requires_Action)` |
| **Definition** | Batches with an open recommendation. |
| **Why it matters** | The size of today's operational queue. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Write-Off Queue

**Current value:** `339` (informational)

| | |
|---|---|
| **Formula** | `COUNT(recommendation = write off)` |
| **Definition** | Batches needing a write-off. |
| **Why it matters** | A compliance action rather than a commercial choice, so it is worked before anything else in the queue. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | lower is better |
| **Modelled?** | No, measured |

### Reorder Queue

**Current value:** `661` (informational)

| | |
|---|---|
| **Formula** | `COUNT(recommendation contains reorder)` |
| **Definition** | Batches below reorder point. |
| **Why it matters** | Today's buying list, sized directly from safety stock and lead time. |
| **Owner** | Supply Planner |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Markdown Queue

**Current value:** `0` (informational)

| | |
|---|---|
| **Formula** | `COUNT(recommendation = mark down)` |
| **Definition** | Batches to discount today. |
| **Why it matters** | The last chance to recover part of the value before it becomes a total write-off - a discounted sale beats a bin. |
| **Owner** | Dark Store Ops Lead |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Dark Stores

**Current value:** `64` (informational)

| | |
|---|---|
| **Formula** | `COUNT(DISTINCT Dark_Store)` |
| **Definition** | Fulfilment locations in the network. |
| **Why it matters** | Network footprint, and the denominator for per-store comparisons. Derived via assumption A-17 rather than observed in the source. |
| **Owner** | Business Head |
| **Direction** | neutral |
| **Modelled?** | No, measured |

### Active Customers

**Current value:** `624` (informational)

| | |
|---|---|
| **Formula** | `COUNT(customers with >= 1 order)` |
| **Definition** | Demand nodes that ordered. |
| **Why it matters** | The real customer base rather than the registered list - the gap between the two is a retention problem hiding in a headline number. |
| **Owner** | Business Head |
| **Direction** | higher is better |
| **Modelled?** | No, measured |

### Dormant Customer %

**Current value:** `37.6%` (informational)

| | |
|---|---|
| **Formula** | `Customers with no orders / All customers x 100` |
| **Definition** | Share of registered customers who never ordered. |
| **Why it matters** | 38% here - a retention problem hiding inside a registration number. |
| **Owner** | Business Head |
| **Direction** | lower is better |
| **Modelled?** | No, measured |
