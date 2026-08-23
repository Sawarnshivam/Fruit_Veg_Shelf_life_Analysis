// ===========================================================================
// FreshIQ | Power Query (M) - Dimension tables
// ---------------------------------------------------------------------------
// Paste each block into Home > Transform data > New Source > Blank Query >
// Advanced Editor.
//
// Two conventions run through every query here:
//   1. Types are declared explicitly. Power BI's inference will turn a
//      category code into a date and strip a leading zero from an ID, and it
//      does so silently.
//   2. Every query validates its row count and raises rather than loading an
//      empty table. A report that silently shows zero is worse than one that
//      refuses to refresh.
// ===========================================================================

// ---------------------------------------------------------------------------
// Parameter: FreshIQPath
// Create as Home > Manage Parameters > New. Text, e.g.
//   C:\FreshIQ\data\exports\
// Parameterising this is what lets the same .pbix move between machines.
// ---------------------------------------------------------------------------

// === dim_Product ===========================================================
let
    Source = Csv.Document(
        File.Contents(FreshIQPath & "category_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Category", type text},
        {"Department", type text},
        {"Temperature_Regime", type text},
        {"Shelf_Life_Days", Int64.Type},
        {"ABC_Class", type text},
        {"XYZ_Class", type text}
    }),
    Selected = Table.SelectColumns(Typed, {
        "Category", "Department", "Temperature_Regime",
        "Shelf_Life_Days", "ABC_Class", "XYZ_Class"
    }),
    Deduped = Table.Distinct(Selected, {"Category"}),

    // Sort order for the temperature regime, so visuals read FRESH -> AMBIENT
    // rather than alphabetically. Set this column as "Sort by column" on
    // Temperature_Regime in the model.
    WithSort = Table.AddColumn(Deduped, "Regime_Sort", each
        if [Temperature_Regime] = "FRESH" then 1
        else if [Temperature_Regime] = "CHILLED" then 2
        else 3, Int64.Type),

    Validated = if Table.RowCount(WithSort) = 0
        then error "dim_Product loaded zero rows - has the pipeline been run?"
        else WithSort
in
    Validated

// === dim_Supplier ==========================================================
let
    Source = Csv.Document(
        File.Contents(FreshIQPath & "supplier_scorecard.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Provider_ID", Int64.Type},
        {"Name", type text},
        {"Type", type text},
        {"Sourcing_Model", type text},
        {"Region", type text},
        {"Zone", type text},
        {"Dark_Store", type text},
        {"Provider_Quality_Score", type number},
        {"Supplier_Tier", type text},
        {"Supplier_Rank", Int64.Type}
    }),

    // Tier ordering for the axis; alphabetical would put "Exit candidate"
    // first and read as though it were the best outcome.
    WithSort = Table.AddColumn(Typed, "Tier_Sort", each
        if [Supplier_Tier] = "Strategic partner" then 1
        else if [Supplier_Tier] = "Reliable" then 2
        else if [Supplier_Tier] = "Needs coaching" then 3
        else 4, Int64.Type),

    Validated = if Table.RowCount(WithSort) = 0
        then error "dim_Supplier loaded zero rows"
        else WithSort
in
    Validated

// === dim_Date ==============================================================
// Generated rather than imported, so that days with no orders exist. A date
// table built from observed dates alone silently skips quiet days, and every
// rolling average is then computed across calendar gaps.
let
    StartDate = #date(2025, 3, 1),
    EndDate   = #date(2025, 3, 31),
    DayCount  = Duration.Days(EndDate - StartDate) + 1,
    Dates     = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    AsTable   = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),
    Typed     = Table.TransformColumnTypes(AsTable, {{"Date", type date}}),

    WithParts = Table.AddColumn(Typed, "Date_Key", each
        Date.Year([Date]) * 10000 + Date.Month([Date]) * 100 + Date.Day([Date]),
        Int64.Type),
    WithYear  = Table.AddColumn(WithParts, "Year", each Date.Year([Date]), Int64.Type),
    WithMonth = Table.AddColumn(WithYear, "Month_Name",
        each Date.ToText([Date], "MMM yyyy"), type text),
    WithMonthNo = Table.AddColumn(WithMonth, "Month_Number",
        each Date.Month([Date]), Int64.Type),
    WithDay   = Table.AddColumn(WithMonthNo, "Day_Name",
        each Date.DayOfWeekName([Date]), type text),
    WithDayNo = Table.AddColumn(WithDay, "Day_Of_Week",
        each Date.DayOfWeek([Date], Day.Monday), Int64.Type),
    WithWeekend = Table.AddColumn(WithDayNo, "Is_Weekend",
        each Date.DayOfWeek([Date], Day.Monday) >= 5, type logical),

    // The observation-window flag makes limitation SEM-01 enforceable in DAX
    // rather than a note in the documentation. Measures test this instead of
    // silently averaging across days that carry no data.
    WithWindow = Table.AddColumn(WithWeekend, "Is_In_Observation_Window",
        each [Date] >= #date(2025, 3, 1) and [Date] <= #date(2025, 3, 21),
        type logical)
in
    WithWindow
