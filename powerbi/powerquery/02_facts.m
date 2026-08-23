// ===========================================================================
// FreshIQ | Power Query (M) - Fact tables
// ===========================================================================

// === fact_Inventory ========================================================
// Grain: one inventory batch.
let
    Source = Csv.Document(
        File.Contents(FreshIQPath & "..\processed\inventory_features.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Food_ID", Int64.Type},
        {"Provider_ID", Int64.Type},
        {"Category", type text},
        {"Quantity", Int64.Type},
        {"Quantity_Fulfilled", type number},
        {"Inventory_Remaining", type number},
        {"Available_To_Promise", type number},
        {"Order_Count", Int64.Type},
        {"Fulfilled_Order_Count", Int64.Type},
        {"Cancelled_Order_Count", Int64.Type},
        {"Expiry_Date_Parsed", type date},
        {"Intake_Date", type date},
        {"Days_To_Expiry", Int64.Type},
        {"Inventory_Age_Days", Int64.Type},
        {"Expiry_Status", type text},
        {"Is_Expired", type logical},
        {"Is_Near_Expiry", type logical},
        {"Is_Dead_Stock", type logical},
        {"Freshness_Score", type number},
        {"Waste_Risk_Score", type number},
        {"Waste_Risk_Band", type text},
        {"Inventory_Turnover", type number},
        {"Fill_Rate", type number},
        {"Demand_Score", type number},
        {"ABC_Class", type text},
        {"XYZ_Class", type text},
        {"ABC_XYZ_Class", type text},
        {"Movement_Class", type text},
        {"Safety_Stock_Estimate", type number},
        {"Reorder_Point", type number},
        {"Reorder_Recommendation", type text},
        {"Requires_Action", type logical},
        {"Estimated_Revenue", Currency.Type},
        {"Estimated_Waste_Cost", Currency.Type},
        {"Estimated_Lost_Revenue", Currency.Type},
        {"Estimated_Gross_Profit", Currency.Type}
    }),

    // Drop the descriptive columns that only exist to support a dimension.
    // Every column kept on a fact table costs memory in VertiPaq on every
    // single query, and text columns compress worst of all.
    Trimmed = Table.RemoveColumns(Typed, {
        "Expiry_Date_Raw", "Food_Type", "Meal_Type", "Department",
        "Temperature_Regime", "Unit_Price_INR", "Unit_Cost_INR",
        "Gross_Margin_Pct", "Is_Perishable", "Shelf_Life_Days",
        "Near_Expiry_Days", "Planning_Strategy", "Category_List"
    }, MissingField.Ignore),

    // Expiry status ordering for visuals; alphabetical would place "Critical"
    // before "Fresh" and reverse the severity reading.
    WithSort = Table.AddColumn(Trimmed, "Expiry_Sort", each
        if [Expiry_Status] = "Expired" then 1
        else if [Expiry_Status] = "Critical" then 2
        else if [Expiry_Status] = "Near Expiry" then 3
        else 4, Int64.Type),

    Validated = if Table.RowCount(WithSort) = 0
        then error "fact_Inventory loaded zero rows"
        else WithSort
in
    Validated

// === fact_Orders ===========================================================
// Grain: one order line.
let
    Source = Csv.Document(
        File.Contents(FreshIQPath & "..\processed\orders_features.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"Claim_ID", Int64.Type},
        {"Food_ID", Int64.Type},
        {"Receiver_ID", Int64.Type},
        {"Status", type text},
        {"Order_Timestamp", type datetime},
        {"Order_Date", type date},
        {"Order_Hour", Int64.Type},
        {"Order_Day_Part", type text},
        {"Allocated_Quantity", type number},
        {"Quantity_Fulfilled", type number},
        {"Quantity_Lost", type number},
        {"Days_To_Expiry_At_Order", Int64.Type},
        {"Is_Post_Expiry_Order", type logical},
        {"Is_Fulfilled", type logical},
        {"Is_Lost", type logical},
        {"Is_Open", type logical}
    }),
    Selected = Table.SelectColumns(Typed, {
        "Claim_ID", "Food_ID", "Receiver_ID", "Status", "Order_Timestamp",
        "Order_Date", "Order_Hour", "Order_Day_Part", "Allocated_Quantity",
        "Quantity_Fulfilled", "Quantity_Lost", "Days_To_Expiry_At_Order",
        "Is_Post_Expiry_Order", "Is_Fulfilled", "Is_Lost", "Is_Open"
    }, MissingField.Ignore),

    Validated = if Table.RowCount(Selected) = 0
        then error "fact_Orders loaded zero rows"
        else Selected
in
    Validated
