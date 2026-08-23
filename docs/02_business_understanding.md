# Business Understanding

## 1. The domain reinterpretation

The source data was generated for a **food redistribution** system: charitable providers
list surplus food, and receivers claim it. FreshIQ reads the same four tables as a
**quick-commerce fresh produce supply chain**.

This is not a cosmetic rename. It works because the two domains share an identical
underlying structure: *perishable stock, held in batches with a hard expiry, offered to
demand nodes, where some offers convert and the remainder decays to zero value.* Every
metric that matters in food rescue — how fast stock moves, how much expires unclaimed,
which sources supply reliably — is the same metric that matters in quick commerce.

| Source concept | FreshIQ concept | Why the mapping holds |
|---|---|---|
| `providers` | **Suppliers** — farms, mandi agents, FPOs, vendors | Both are upstream entities that inject perishable stock into the network and can be scored on reliability |
| `receivers` | **Demand nodes** — dark stores and customers | Both are downstream entities that consume stock and generate demand signal |
| `food_listings` | **SKU inventory batches** | Both are a quantity of a perishable good with a hard expiry date, sourced from one supplier |
| `claims` | **Orders** | Both are a demand event raised against a specific batch, with a lifecycle state |
| `Status` | **Order lifecycle** | `Completed` = fulfilled; `Pending` = open/reserved; `Cancelled` = lost demand |

### Reading the type columns commercially

`Provider.Type` and `Receiver.Type` are not decorative — they carry real supply-chain
meaning once reinterpreted, which is why they drive lead time and service assumptions:

| Raw value | FreshIQ archetype | Operational implication |
|---|---|---|
| Supermarket | Modern Trade Partner | High volume, reliable, standardised quality |
| Grocery Store | Local Kirana Partner | Short lead time, small lots, variable quality |
| Restaurant | Prepared-Food Vendor | Very short shelf life, day-part sensitive |
| Catering Service | Bulk Kitchen Vendor | Large lots, high wastage exposure if unsold |
| NGO / Charity | Institutional / Community Bulk Buyer | Large, predictable, low-frequency demand |
| Shelter | Dark Store Replenishment | Internal network transfer, not end-customer demand |
| Individual | Retail Consumer | Small basket, high frequency, high volatility |

## 2. The six business problems, and how FreshIQ answers each

### 2.1 Short shelf life
Fresh produce loses value continuously from the moment of intake, and the loss is not
linear — the last day of shelf life carries almost no realisable value.

**Answered by:** Days to Expiry, Expiry Status, Near Expiry Flag, Freshness Score,
Inventory Age. **Decision enabled:** what to mark down today, and how hard.

### 2.2 High wastage
**35.3% of batches in this dataset are never ordered against at all** — 353 of 1,000
listings, measured, not estimated. That is the single largest value leak in the model.

**Answered by:** Waste %, Estimated Waste Cost, Waste Risk Score, Slow Moving Flag.
**Decision enabled:** which categories and suppliers to reduce intake from.

### 2.3 Frequent stock-outs
The mirror image of wastage. Every cancelled order is demand the network saw and failed
to convert, and in this dataset **33.6% of orders are cancelled**.

**Answered by:** Fill Rate, Claim Success Rate, Estimated Lost Revenue, Stock
Availability. **Decision enabled:** where to raise safety stock despite the waste risk.

### 2.4 Supplier quality issues
Supplier performance is invisible unless it is scored. A supplier whose stock
consistently expires unsold is destroying margin even if every delivery arrives on time.

**Answered by:** Provider Quality Score, Supplier Ranking, supplier-level Waste % and
Fill Rate, post-expiry order rate. **Decision enabled:** who to grow, coach or exit.

### 2.5 Demand uncertainty
**Answered by:** Demand Score, rolling 3/7-day demand, XYZ classification (which is
precisely a measure of demand *predictability*), Fast/Slow Moving flags.
**Decision enabled:** which SKUs can be planned tightly and which need a buffer.

### 2.6 Inventory imbalance
**Answered by:** Inventory Utilisation %, Inventory Turnover, ABC classification,
Reorder Recommendation, Safety Stock Estimate. **Decision enabled:** rebalancing depth
across categories.

## 3. The central trade-off

Waste and availability pull in opposite directions. Any analyst can reduce waste to near
zero by understocking, and any analyst can reach a 100% fill rate by overstocking. Doing
**both at once** is the actual job, and it is why FreshIQ does not report a single
headline number.

The **Business Health Score** exists for this reason. It is a weighted composite that
cannot be gamed by sacrificing one dimension for another:

| Component | Weight | Guards against |
|---|---:|---|
| Fill Rate | 30% | Cutting waste by starving the shelf |
| Waste Rate (inverted) | 30% | Buying fill rate with rotting stock |
| Freshness | 20% | Hitting both by selling stock at the end of its life |
| Supplier Quality | 20% | Hitting all three on the back of unsustainable suppliers |

The weights are an explicit business assumption (A-15), validated at import to sum to
1.0, and are meant to be argued about by the business rather than accepted silently.

## 4. What this dataset can and cannot support

Honesty about scope is part of the deliverable. Stated plainly:

**Supported.** Batch-level inventory analytics, shelf-life and expiry analytics, supplier
scoring and ranking, category performance, ABC/XYZ classification, fill-rate and
cancellation analysis, daily and 3/7-day demand trends.

**Not supported, and not faked.** Seasonality, month-over-month and year-over-year
comparison, demand forecasting with validated accuracy, price elasticity, basket
analysis, and delivery-time or route metrics. The 21-day window and the absence of price
and quantity columns are the binding constraints, and both are documented in
`docs/05_assumptions.md` rather than papered over.
