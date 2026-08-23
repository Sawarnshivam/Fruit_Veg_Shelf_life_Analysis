# Excel Dashboard — Build Instructions

`scripts/06_run_analytics.py` generates
[`reports/excel/FreshIQ_Dashboard.xlsx`](../../reports/excel/FreshIQ_Dashboard.xlsx)
with seven sheets, formatting and conditional rules already applied. This guide
covers the parts that **cannot** be scripted through OpenPyXL — Power Query,
Power Pivot, PivotTables, slicers and timelines — so the workbook can be rebuilt
or extended by hand.

> **A note before you start.** The generated workbook already contains the KPI
> dashboard and flat data. Everything below is about turning that into an
> *interactive* model. If you only need the numbers, the generated file is
> finished as it stands.

---

## 1. What the generated workbook contains

| Sheet | Grain | Rows | Purpose |
|---|---|---:|---|
| `KPI Dashboard` | one KPI | 71 | Cards grouped by domain, with status colouring |
| `Category Summary` | one category | 10 | Category manager's landing table |
| `Supplier Scorecard` | one supplier | 250 | Ranked, active suppliers only |
| `Expiry Watchlist` | one batch | 200 | Today's action list, urgency ordered |
| `ABC XYZ Matrix` | one class | 5 | Planning strategy per class |
| `Waste Analysis` | one pattern | 4 | Waste split by root cause |
| `Daily Demand` | one day | 21 | Daily series with 7-day rolling |

The data sheets are **flat and unaggregated on purpose**. Pre-pivoting them in
code would lock you into the questions I happened to think of; a flat table lets
you ask your own.

---

## 2. Power Query — the data layer

### 2.1 Connect to the CSV exports

Rather than working off the workbook's own sheets, point Power Query at
`data/exports/`. That way a pipeline re-run refreshes the workbook with one
click instead of a rebuild.

`Data → Get Data → From File → From Folder` → select `data/exports/`.

### 2.2 The M query for the inventory table

`Data → Get Data → Launch Power Query Editor → New Source → Blank Query →
Advanced Editor`, then paste:

```m
let
    // Parameterised so the workbook moves between machines without edits.
    SourceFolder = Excel.CurrentWorkbook(){[Name="ExportPath"]}[Content]{0}[Column1],
    Source = Csv.Document(
        File.Contents(SourceFolder & "category_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),

    // Type explicitly. Letting Excel infer is what turns a category code into a
    // date and a leading-zero ID into a number.
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Category", type text},
        {"Department", type text},
        {"Temperature_Regime", type text},
        {"Shelf_Life_Days", Int64.Type},
        {"Batches", Int64.Type},
        {"Units_Held", Int64.Type},
        {"Units_Sold", type number},
        {"Units_Remaining", type number},
        {"Estimated_Revenue", Currency.Type},
        {"Estimated_Waste_Cost", Currency.Type},
        {"Estimated_Lost_Revenue", Currency.Type},
        {"Sell_Through_Pct", type number},
        {"Dead_Stock_Rate_Pct", type number},
        {"Fill_Rate_Pct", type number},
        {"Avg_Freshness", type number},
        {"ABC_Class", type text},
        {"XYZ_Class", type text}
    }),

    // Guard rail: fail loudly on a bad refresh rather than silently loading a
    // half-empty table into a dashboard someone is about to present.
    Validated = if Table.RowCount(Typed) = 0
                then error "category_summary.csv loaded zero rows - check the pipeline ran"
                else Typed
in
    Validated
```

Create a named cell `ExportPath` on a `Config` sheet holding the absolute path
to `data/exports/` (with a trailing separator). Repeat the pattern for
`supplier_scorecard.csv`, `expiry_watchlist.csv` and `daily_demand.csv`.

### 2.3 Load destination

Load each query as **Connection only + Add to Data Model**. Loading to a sheet
as well duplicates the data in the file and doubles the refresh time.

---

## 3. Power Pivot — the model

### 3.1 Relationships

In `Power Pivot → Manage → Diagram View`:

| From | To | Cardinality |
|---|---|---|
| `Expiry_Watchlist[Category]` | `Category_Summary[Category]` | Many → One |
| `Supplier_Scorecard[Region]` | `Geography[Region]` | Many → One |
| `Daily_Demand[Order_Date]` | `Calendar[Date]` | Many → One |

### 3.2 The calendar table

Power Pivot needs a marked date table for any time intelligence. Create it with
a DAX calculated table:

```dax
Calendar =
VAR MinDate = MIN(Daily_Demand[Order_Date])
VAR MaxDate = MAX(Daily_Demand[Order_Date])
RETURN
ADDCOLUMNS(
    CALENDAR(MinDate, MaxDate),
    "Year",        YEAR([Date]),
    "Month",       FORMAT([Date], "mmm yyyy"),
    "MonthNumber", MONTH([Date]),
    "Day",         DAY([Date]),
    "DayName",     FORMAT([Date], "ddd"),
    "WeekdayNo",   WEEKDAY([Date], 2),
    "IsWeekend",   WEEKDAY([Date], 2) > 5
)
```

Then `Design → Mark as Date Table → Date`.

> **On time intelligence.** The window is 21 days. `TOTALYTD`, `SAMEPERIODLASTYEAR`
> and every month-over-month pattern will return blank or misleading values here.
> The calendar exists so the model is correct when longer history arrives, not so
> those measures can be used today.

### 3.3 Core measures

```dax
Total Estimated Revenue  := SUM(Category_Summary[Estimated_Revenue])
Total Estimated Waste    := SUM(Category_Summary[Estimated_Waste_Cost])
Total Units Held         := SUM(Category_Summary[Units_Held])
Total Units Sold         := SUM(Category_Summary[Units_Sold])

Sell Through %           := DIVIDE([Total Units Sold], [Total Units Held], 0)
Waste as % of Revenue    := DIVIDE([Total Estimated Waste], [Total Estimated Revenue], 0)

-- DIVIDE, never "/". A zero denominator returns the third argument instead of
-- filling the report with #DIV/0!.
```

---

## 4. PivotTables and PivotCharts

| # | Sheet | Rows | Values | Chart |
|---|---|---|---|---|
| 1 | Exec | `Category` | `[Total Estimated Revenue]`, `[Waste as % of Revenue]` | Clustered bar |
| 2 | Exec | `Expiry_Status` | Count of batches | Column |
| 3 | Inventory | `Department` → `Category` | `[Sell Through %]` | Bar, drill enabled |
| 4 | Supplier | `Supplier_Tier` → `Name` | `Provider_Quality_Score` | Bar, Top 20 filter |
| 5 | Demand | `Order_Date` | `Quantity_Ordered` | Line |

**Chart rules worth honouring** (they match the Python figures so the two read
as one system):

- **Never a secondary axis.** Two measures on different scales get two charts.
  A dual axis makes the crossover point an artefact of the scaling choice.
- Remove chart borders and gridlines; keep axes recessive.
- Sort bars by value, not alphabetically.
- No 3-D, no pie charts beyond three slices.

---

## 5. Slicers and timeline

`Insert → Slicer` on `Category`, `Department`, `Temperature_Regime`, `ABC_Class`
and `Region`.

`Insert → Timeline` on `Calendar[Date]`.

Then — and this is the step people miss — `Slicer → Report Connections` and tick
**every** PivotTable the slicer should drive. A slicer wired to only one pivot
looks broken to the user, because half the page stops responding.

Position slicers in a single row across the top. Set `Columns = 4` in
`Slicer Settings` so they read horizontally rather than as tall lists.

---

## 6. Dynamic KPI cards

Named ranges plus formulas, so the cards recalculate with the slicers.

### 6.1 Named ranges

`Formulas → Name Manager → New`:

| Name | Refers to |
|---|---|
| `KPI_Data` | `='KPI Dashboard'!$B$5:$D$80` |
| `Category_Data` | `='Category Summary'!$A$1:$U$11` |
| `ExportPath` | `=Config!$B$2` |

### 6.2 Card formulas

```excel
' XLOOKUP - preferred where available (Excel 2021 / 365)
=XLOOKUP("Business Health Score", KPI_Data[Name], KPI_Data[Value], "not found")

' INDEX/MATCH - the compatible equivalent for older Excel
=INDEX(KPI_Data[Value], MATCH("Business Health Score", KPI_Data[Name], 0))

' Estimated revenue for the selected category
=SUMIFS(Category_Summary[Estimated_Revenue],
        Category_Summary[Category], $B$3)

' Batches needing action
=COUNTIFS(Expiry_Watchlist[Expiry_Status], "Expired") +
 COUNTIFS(Expiry_Watchlist[Expiry_Status], "Critical")

' Waste rate with a guard - never let a divide-by-zero reach a dashboard
=IFERROR(SUMIFS(Category_Summary[Estimated_Waste_Cost],
                Category_Summary[Category], $B$3)
       / SUMIFS(Category_Summary[Estimated_Revenue],
                Category_Summary[Category], $B$3), 0)

' Dynamic title that states the filter, so a screenshot is never ambiguous
="Fresh produce performance — " & IF($B$3="", "all categories", $B$3)
```

### 6.3 Card formatting

- Value: 28pt bold, `#0B0B0B`
- Label: 10pt, `#52514E`
- Card fill: `#F4F7FB`, no border, generous padding
- **Any card showing currency gets the suffix "(est.)"** — the source has no
  price data and a modelled rupee must never look like a recorded one.

---

## 7. Conditional formatting

Already applied by the generator, but to rebuild:

| Column | Rule | Scale |
|---|---|---|
| `Avg_Freshness`, `Sell_Through_Pct` | 3-colour scale | red → yellow → green |
| `Estimated_Waste_Cost`, `Waste_Risk_Score` | 3-colour scale | green → yellow → red |
| `Expiry_Status` | Cell rule, equals `"Expired"` | red fill |
| `Days_To_Expiry` | Data bars | negative in red |

Note the two colour scales run in **opposite directions**. Freshness high is
good; waste high is bad. Applying one scale to both is the most common Excel
dashboard error and it inverts the meaning of half the sheet.

---

## 8. Refresh

1. Re-run `make analytics` to regenerate `data/exports/`
2. In Excel: `Data → Refresh All`
3. Check the `Config` sheet's `Last Refreshed` cell: `=NOW()` formatted as
   `dd mmm yyyy hh:mm`

If a query fails, the validation step in §2.2 raises a named error rather than
loading an empty table — which is the point. A dashboard that silently shows
zero is worse than one that refuses to open.
