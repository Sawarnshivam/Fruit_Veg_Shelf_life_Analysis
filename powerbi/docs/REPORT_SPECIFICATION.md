# Power BI Report Specification

Everything needed to rebuild the FreshIQ report from scratch: model, pages,
visuals, interactions and performance notes.

**Assets in this folder**

| File | Purpose |
|---|---|
| [`../powerquery/01_dimensions.m`](../powerquery/01_dimensions.m) | Dimension queries |
| [`../powerquery/02_facts.m`](../powerquery/02_facts.m) | Fact queries |
| [`../dax/measures.dax`](../dax/measures.dax) | ~60 measures |
| [`../dax/calculated_columns.dax`](../dax/calculated_columns.dax) | Columns and calculated tables |
| [`../theme/freshiq_theme.json`](../theme/freshiq_theme.json) | Report theme |

---

## 1. Model

### 1.1 Tables

| Table | Type | Grain | Rows |
|---|---|---|---:|
| `fact_Inventory` | Fact | One inventory batch | 1,000 |
| `fact_Orders` | Fact | One order line | 1,000 |
| `dim_Product` | Dimension | One category | 10 |
| `dim_Supplier` | Dimension | One supplier | 1,000 |
| `dim_Customer` | Dimension | One demand node | 1,000 |
| `dim_Date` | Dimension | One day | 31 |
| `_Measures` | Measure table | — | 0 |

Create `_Measures` as an empty table (`Enter data`, one dummy column, delete it)
and put every measure there. It keeps the field list navigable — without it,
measures scatter across whichever table they happened to be created on.

### 1.2 Relationships

| From | To | Cardinality | Direction | Active |
|---|---|---|---|:---:|
| `fact_Inventory[Category]` | `dim_Product[Category]` | Many→One | Single | Yes |
| `fact_Inventory[Provider_ID]` | `dim_Supplier[Provider_ID]` | Many→One | Single | Yes |
| `fact_Inventory[Expiry_Date_Parsed]` | `dim_Date[Date]` | Many→One | Single | **No** |
| `fact_Orders[Food_ID]` | `fact_Inventory[Food_ID]` | Many→One | Single | Yes |
| `fact_Orders[Receiver_ID]` | `dim_Customer[Receiver_ID]` | Many→One | Single | Yes |
| `fact_Orders[Order_Date]` | `dim_Date[Date]` | Many→One | Single | Yes |

**Two decisions worth understanding:**

**Single direction, everywhere.** Bi-directional filtering looks convenient and
creates ambiguous filter paths that produce different results depending on
evaluation order. Where cross-filtering is genuinely needed, use
`CROSSFILTER()` inside the one measure that needs it.

**Expiry date is an inactive relationship.** A model can only have one active
path between two tables. Order date is the active one because most analysis is
"what happened on this day". Expiry analysis activates the other path
explicitly:

```dax
Batches Expiring In Period =
CALCULATE(
    [Total Batches],
    USERELATIONSHIP(fact_Inventory[Expiry_Date_Parsed], dim_Date[Date])
)
```

### 1.3 Model settings

- `dim_Date` → **Mark as date table** on `[Date]`
- Sort `Expiry_Status` by `Expiry_Sort`, `Supplier_Tier` by `Tier_Sort`
- Hide every key column (`Food_ID`, `Provider_ID`, `Receiver_ID`) from report view
- Set `Summarize by: None` on all ID and score columns — a summed quality score
  is meaningless and Power BI will happily offer it by default

---

## 2. Design system

| Element | Value |
|---|---|
| Canvas | 1280 × 720, `#f7f7f5` |
| Cards / visuals | `#ffffff`, no border, no shadow |
| Primary text | `#0b0b0b` · Secondary `#52514e` · Muted `#8a8880` |
| Series | `#2a78d6` → `#eb6834` → `#1baf7a` (fixed order, never cycled) |
| Status | good `#0ca30c` · warning `#fab219` · serious `#ec835a` · critical `#d03b3b` |
| Grid | `#e6e5e1`, horizontal only |
| Title 16pt Semibold · Header 12pt · Label 10pt · Callout 32pt Bold |

**Rules that hold on every page:**

1. **Never a dual axis.** Two measures on different scales get two visuals. A
   secondary axis makes the crossover point an artefact of the scaling choice.
2. **Status colour never travels alone.** Always paired with an icon or a text
   label — a colour-blind user must still be able to read severity.
3. **Every ₹ visual carries "(est.)"** in its title or subtitle.
4. Sort bars by value, not alphabetically.
5. No pie charts beyond three slices; no 3-D anything.

---

## 3. Page specifications

Every page carries the same furniture: navigation rail on the left (60px),
slicer row across the top (56px), and the estimate disclaimer in the footer.

---

### Page 1 — Executive Dashboard

**Objective.** Answer "how is the fresh business doing?" in ten seconds, and
show where to look next.

**Layout**

```
┌──┬──────────────────────────────────────────────────────────┐
│  │  Title (dynamic)                          [slicer row]   │
│N ├────────┬────────┬────────┬────────┬────────┬────────────┤
│A │ Health │ Est.   │ Waste  │ Fill   │ Dead   │ Post-exp.  │
│V │ Score  │ Revenue│ Rate % │ Rate % │ Stock% │ Orders     │
│  ├────────┴────────┴────────┼────────┴────────┴────────────┤
│  │  Revenue & waste by      │  Fill rate vs waste rate     │
│  │  category (bar)          │  (scatter, quadrant)         │
│  ├──────────────────────────┼──────────────────────────────┤
│  │  Daily demand trend      │  Top 5 / bottom 5 categories │
│  └──────────────────────────┴──────────────────────────────┘
│     Footer: [Estimate Disclaimer]                          │
└────────────────────────────────────────────────────────────┘
```

**Visuals**

| # | Visual | Fields | Notes |
|---|---|---|---|
| 1 | Card | `[Business Health Score]` | Background bound to `[Health Colour]`; `[Health Band]` as the subtitle so colour is never alone |
| 2 | Card | `[Est. Revenue]` | Title: "Estimated Revenue" |
| 3 | KPI | `[Waste Rate %]` vs target 10% | Direction: lower is better |
| 4 | KPI | `[Fill Rate %]` vs target 95% | Trend axis `dim_Date[Date]` |
| 5 | Card | `[Dead Stock Rate %]` | |
| 6 | Card | `[Post-Expiry Orders]` | Red when > 0 |
| 7 | Clustered bar | Axis `dim_Product[Category]`, values `[Est. Revenue]`, `[Est. Waste Cost]` | Two measures, **same unit (₹)** — a shared axis is correct here |
| 8 | Scatter | X `[Fill Rate %]`, Y `[Est. Waste as % of Revenue]`, size `[Est. Revenue]`, details `Category` | The central trade-off; add constant lines at both medians |
| 9 | Line | Axis `dim_Date[Date]`, values `[Units Ordered]`, `[Rolling 7D Demand]` | Both in units — one axis |
| 10 | Table | Top/bottom 5 by `[Est. Revenue]` | Conditional data bars |

**Dynamic title.** `[Title Executive]` — bind via *Title → fx → Field value*.

**Interactions.** Slicers filter everything. Visual 7 cross-filters 8, 9 and 10.
Visual 8 is set to **highlight, not filter** — a scatter that filters the page on
click hides the context that makes the point comparable.

**Drill through.** Right-click any category → *Category Detail* (page 7).

---

### Page 2 — Inventory Health

**Objective.** Where is stock sitting, and how much of it is moving?

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Units Held]`, `[Units Sold]`, `[Units Remaining]`, `[Sell Through %]` |
| 2 | Stacked bar | Axis `Department` → `Category` (drill down), legend `Expiry_Status`, value `[Total Batches]` |
| 3 | Gauge | `[Stock Availability %]`, target 90% |
| 4 | Matrix | Rows `Category`, columns `Movement_Class`, values `[Total Batches]`, `[Units Remaining]` |
| 5 | Histogram (column) | Axis `Value_Band`, value `[Total Batches]` |
| 6 | Table | Batch detail: `Food_ID`, `Category`, `Quantity`, `Inventory_Remaining`, `Days_To_Expiry`, `[Sell Through %]` |

**Drill down.** Visual 2 has a Department → Category hierarchy. Enable the drill
buttons in the visual header.

**Conditional formatting.** Visual 6: `Days_To_Expiry` as data bars, negative in
`#d03b3b`; `Sell Through %` on a red→green scale.

---

### Page 3 — Shelf-Life Analytics

**Objective.** What needs acting on today, ordered by urgency and value.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Expired Batches]`, `[Near Expiry Batches]`, `[Avg Freshness Score]`, `[Avg Days To Expiry]` |
| 2 | Column | Axis `Expiry_Status` (sorted by `Expiry_Sort`), value `[Total Batches]`, colour by `[Expiry Status Colour]` |
| 3 | Line | Axis `Days_To_Expiry`, value `[Total Batches]` — the runway profile |
| 4 | Scatter | X `Days_To_Expiry`, Y `[Avg Waste Risk Score]`, size `Inventory_Remaining`, details `Category` |
| 5 | **Table: the action list** | `Food_ID`, `Category`, `Dark_Store`, `Days_To_Expiry`, `Inventory_Remaining`, `Waste_Risk_Band`, `Reorder_Recommendation` |
| 6 | Bar | Axis `Category`, value `[Avg Freshness Score]` |

**Visual 5 is the point of this page.** Sort by `Expiry_Sort` then
`Estimated_Waste_Cost` descending. Every row is something a person does today.

**Tooltip page** (`tt_BatchDetail`, 320×240, set *Page information → Tooltip*):
shows batch quantity, intake date, supplier name, freshness and waste risk.
Assign to visuals 4 and 5 via *Format → Tooltip → Report page*.

---

### Page 4 — Demand Analytics

**Objective.** What is being ordered, when, and how reliably.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Total Orders]`, `[Fill Rate %]`, `[Cancellation Rate %]`, `[Avg Daily Demand]` |
| 2 | Line | Axis `dim_Date[Date]`, values `[Units Ordered]`, `[Rolling 7D Demand]` |
| 3 | **Card (text)** | `[Rolling 30D Status]` |
| 4 | Column | Axis `Order_Day_Part`, value `[Total Orders]` |
| 5 | Column | Axis `dim_Date[Day_Name]` (sorted by `Day_Of_Week`), value `[Units Ordered]` |
| 6 | Funnel | `[Total Orders]` → `[Fulfilled Orders]` → by `Status` |
| 7 | Bar | Axis `Category`, value `[Units Ordered]`, with `[Est. Revenue Cumulative %]` as a line — **on a second visual, not a second axis** |

**Visual 3 is deliberate.** It renders the text *"Insufficient history (21 days
observed, 30 needed)"* rather than a number. A 21-day average presented under a
30-day label is the most damaging thing this report could do, and leaving the
tile out entirely would just prompt someone to add it back without the guard.

**Note on the page header:** add a text box reading *"Seasonality and
year-on-year are not shown — 21 days of history cannot support them."* State the
limitation on the canvas, not in a document nobody opens.

---

### Page 5 — Supplier Performance

**Objective.** Who to grow, coach and exit.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Active Suppliers]`, `[Avg Supplier Quality]`, `[Strategic Suppliers]`, `[Exit Candidate Suppliers]` |
| 2 | Bar | Axis `dim_Supplier[Name]` Top 15 by `[Est. Revenue]`, value `Provider_Quality_Score` |
| 3 | Column | Axis `Supplier_Tier` (sorted by `Tier_Sort_Order`), value `[Active Suppliers]` |
| 4 | Scatter | X `Sell_Through_Pct`, Y `Waste_Rate_Pct`, size `[Est. Revenue]`, details `Name` |
| 5 | Matrix | Rows `Sourcing_Model`, columns `Category`, values `[Sell Through %]` |
| 6 | Table | Full scorecard with `[Supplier Rank by Revenue]` |

**Top-N filter.** Visual 2 uses *Filters → Top N → 15 by `[Est. Revenue]`*, not
a slicer. A slicer would let a user select a supplier and then show only that
one in a ranking chart, which is not a ranking.

**Drill through** to `Supplier Detail` (hidden page), keeping `dim_Supplier[Name]`
as the drill-through field. Add a *Back* button (`Insert → Buttons → Back`).

---

### Page 6 — Waste Analytics

**Objective.** Where value is being lost, and which lever fixes it.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Est. Waste Cost]`, `[Waste Rate %]`, `[Est. Lost Revenue]`, `[Est. Total Value Leak]` |
| 2 | Bar | Axis `Category`, value `[Est. Waste Cost]`, sorted descending |
| 3 | Line + column combo | Axis `Category`, column `[Est. Waste Cost]`, line `[Est. Revenue Cumulative %]` — the Pareto |
| 4 | Donut | `Waste_Pattern` (max 4 slices) |
| 5 | Bar | Axis `Region`, values `[Est. Waste Cost]`, `[Est. Lost Revenue]` |
| 6 | Table | Worst 20 batches by `Estimated_Waste_Cost` |

**Visual 3 is the one legitimate combo chart in the report.** A Pareto needs
count and cumulative percentage on the same visual by definition, and the
percentage axis is bounded 0–100 rather than being an arbitrary rescale. That is
the exception, not licence for dual axes elsewhere.

**Visual 4 answers the question that determines the fix:** "never ordered" means
buy less; "ordered too late" means move stock faster. A single waste number
hides which lever to pull.

---

### Page 7 — Category Performance *(also the drill-through target)*

**Objective.** Everything about one category, or all of them side by side.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | Scoped to the drilled category |
| 2 | Matrix | Rows `ABC_Class`, columns `XYZ_Class`, values `[Est. Revenue]` — the planning matrix |
| 3 | Bar | `[Est. Revenue Share %]` by category |
| 4 | Line | Category demand over `dim_Date[Date]` |
| 5 | Table | Batch list for the category |
| 6 | Text box | `Planning_Strategy` for the selected ABC/XYZ class |

**Drill through setup.** *Page information → Allow drill through → dim_Product[Category]*.
Add a Back button top-left. Keep all filters.

**Visual 2 conditional formatting:** background colour scale on `[Est. Revenue]`
using the sequential blue ramp (`#cde2fb` → `#0d366b`). One hue, never a
rainbow — the classes are ordered, and a rainbow implies they are not.

---

### Page 8 — Operations Dashboard

**Objective.** The dark-store lead's morning queue.

| # | Visual | Fields |
|---|---|---|
| 1 | Cards ×4 | `[Batches Requiring Action]`, write-off / reorder / markdown queues |
| 2 | Bar | Axis `Reorder_Recommendation`, value `[Total Batches]` |
| 3 | Map or bar | `Region` / `Zone` / `Dark_Store` hierarchy, value `[Est. Waste Cost]` |
| 4 | **Table: today's queue** | `Food_ID`, `Category`, `Dark_Store`, `Reorder_Recommendation`, `Inventory_Remaining`, `Days_To_Expiry`, `Waste_Risk_Score` |
| 5 | Gauge | `[Stock Availability %]` |
| 6 | Matrix | Rows `Dark_Store`, values `[Total Batches]`, `[Sell Through %]`, `[Est. Waste Cost]` |

**Visual 4 formatting.** Icon set on `Waste_Risk_Band`, row background on
`Expiry_Status = "Expired"`. Sort by urgency then value.

---

## 4. Bookmarks and navigation

### 4.1 Page navigation

`Insert → Buttons → Navigator → Page navigator` in the left rail. It updates
automatically as pages are added, unlike hand-wired bookmark buttons.

Style: 60px rail, `#ffffff`, selected state `#2a78d6` with white text.

### 4.2 Bookmarks

| Bookmark | Purpose | Settings |
|---|---|---|
| `Reset Filters` | Clears all slicers | Data ✓, Display ✗, Current page ✓ |
| `View: Revenue` | Metric selector = revenue | Data ✓ |
| `View: Waste` | Metric selector = waste | Data ✓ |
| `Show Detail Table` | Expands the batch table over the charts | Display ✓, Data ✗ |
| `Hide Detail Table` | Returns to chart view | Display ✓, Data ✗ |

**The setting that matters:** untick *Data* on display-only bookmarks. A bookmark
that captures data state will silently reapply whatever filters were active when
it was saved, which is the single most common cause of "the report shows the
wrong numbers when I click the button".

Use a **field parameter** (`Metric Selector`) rather than bookmark-swapping five
stacked visuals — one visual, five options, and no z-order to maintain.

---

## 5. Interactions

*Format → Edit interactions* on each page:

| Source | Target | Behaviour | Why |
|---|---|---|---|
| Slicers | All | Filter | |
| Category bar | All others | Cross-filter | |
| Scatter plots | All | **Highlight** | Filtering removes the comparison context that makes a scatter readable |
| KPI cards | All | **None** | A card is a headline, not a control |
| Detail tables | All | None | Prevents accidental filtering while scrolling |

---

## 6. Mobile layout

*View → Mobile layout* on every page. Phone canvas is 320×640.

Include per page: the 2 most important cards, one chart, one table. Drop
scatters and matrices entirely — they are unreadable at phone width, and
shrinking them produces a visual nobody can act on.

Order: card → card → chart → table. Set slicers to *Dropdown* rather than list.

---

## 7. Performance

Applied here, and worth checking with *Optimize → Performance analyzer*:

| Practice | Why |
|---|---|
| Derived columns computed in Python, not DAX | A DAX calculated column is stored uncompressed and evaluated at refresh; an upstream column compresses in VertiPaq |
| Only needed columns imported | Every column costs memory on every query; text columns compress worst |
| Single-direction relationships | Bi-directional filters create ambiguous paths and force the engine to expand filter context |
| `DIVIDE()` over `/` | Avoids error-handling overhead and `#DIV/0!` |
| Measures in `_Measures`, not on tables | Navigability, not performance — but it stops duplicate definitions appearing on two tables |
| `Auto date/time` **disabled** | *Options → Data Load → Time intelligence*. It silently creates a hidden date table per date column; with several date columns that is several redundant tables |
| Aggregations pre-built in Python | `category_summary.csv` is 10 rows against 1,000 — the visual scans the small table |

**Refresh.** Data source is CSV exports from `data/exports/` and
`data/processed/`. Re-run `make analytics`, then *Home → Refresh* in Power BI.

---

## 8. Accessibility

- Every status colour ships with an icon or text label
- Alt text on every visual (*Format → General → Alt text*)
- Tab order set explicitly (*View → Selection → Tab order*)
- Series palette validated for colour-vision deficiency: worst adjacent-pair
  separation ΔE 9.1, above the ΔE 8 threshold
- All text meets 4.5:1 contrast against its background
