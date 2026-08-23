"""The FreshIQ KPI catalogue: 55 defined indicators.

Each entry states what it measures, how it is computed, why a business would
care, and who owns the decision it informs. A metric nobody owns is a metric
nobody acts on, so the owner field is mandatory rather than decorative.

Financial KPIs are flagged ``is_estimated=True`` because the source carries no
price or cost data. Time-series KPIs that the 21-day window cannot support are
defined but flagged ``supported=False`` with the reason recorded, so the
catalogue stays complete without the dashboard telling a lie.
"""

from __future__ import annotations

import pandas as pd

from freshiq.analytics.kpi import KPI, Direction, Domain, KPIRegistry
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

_NO_HISTORY = (
    "The observation window spans 21 days. This metric needs a longer series "
    "to be meaningful, so it is defined but not published."
)


def _inv(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return data["inventory"]


def _ord(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return data["orders"]


def _sup(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return data["suppliers"]


def _cus(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return data["customers"]


def _pct(numerator: float, denominator: float) -> float | None:
    """Safe percentage."""
    return 100.0 * numerator / denominator if denominator else None


def build_registry() -> KPIRegistry:  # noqa: PLR0915 - a catalogue is inherently long
    """Construct the full KPI catalogue."""
    registry = KPIRegistry()
    add = registry.register

    # -- Financial ----------------------------------------------------------
    add(
        KPI(
            "total_estimated_revenue",
            "Total Estimated Revenue",
            Domain.FINANCIAL,
            "INR",
            "SUM(Quantity_Fulfilled x Unit_Price_INR)",
            "Modelled revenue from all fulfilled order lines.",
            "The top line. Every other financial KPI is read relative to it.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Revenue"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_gross_profit",
            "Estimated Gross Profit",
            Domain.FINANCIAL,
            "INR",
            "SUM(Quantity_Fulfilled x (Price - Cost))",
            "Modelled margin earned on fulfilled units.",
            "Fresh produce runs on thin margins; revenue growth that does not reach "
            "profit usually means it was bought with markdowns.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Gross_Profit"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_margin_pct",
            "Estimated Gross Margin %",
            Domain.FINANCIAL,
            "%",
            "Gross Profit / Revenue x 100",
            "Modelled margin rate across the whole book.",
            "Shows whether the category mix is shifting toward or away from margin.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct(
                _inv(d)["Estimated_Gross_Profit"].sum(),
                _inv(d)["Estimated_Revenue"].sum(),
            ),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_inventory_value",
            "Estimated Inventory Value",
            Domain.FINANCIAL,
            "INR",
            "SUM(Quantity x Unit_Cost_INR)",
            "Modelled landed cost of all stock brought into the network.",
            "The capital tied up in stock, and the ceiling on what can be lost.",
            "Business Head",
            Direction.NEUTRAL,
            lambda d: float(_inv(d)["Estimated_Inventory_Value"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_waste_cost",
            "Estimated Waste Cost",
            Domain.FINANCIAL,
            "INR",
            "SUM(Inventory_Remaining x Unit_Cost) WHERE expired",
            "Modelled cost of stock that expired unsold.",
            "Money already lost. Unlike lost revenue this is cash spent with nothing "
            "to show for it.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Waste_Cost"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_lost_revenue",
            "Estimated Lost Revenue",
            Domain.FINANCIAL,
            "INR",
            "SUM(Quantity_Lost x Unit_Price)",
            "Modelled revenue forgone on cancelled orders.",
            "Demand the network saw and failed to convert - the cost of the "
            "understocking side of the trade-off.",
            "Supply Planner",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Lost_Revenue"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "estimated_value_at_risk",
            "Estimated Value at Risk",
            Domain.FINANCIAL,
            "INR",
            "SUM(Inventory_Remaining x Unit_Cost) WHERE near expiry",
            "Modelled cost of stock close to expiry but not yet lost.",
            "The forward-looking half of waste. This is still recoverable through "
            "markdown or transfer, which is precisely why it is separated from "
            "realised waste.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Waste_At_Risk"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "total_value_leak",
            "Estimated Total Value Leak",
            Domain.FINANCIAL,
            "INR",
            "Waste Cost + Lost Revenue",
            "Combined cost of both failure modes.",
            "Waste and stock-outs pull in opposite directions, so they must be read "
            "together. Cutting one by inflating the other is not an improvement.",
            "Business Head",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Total_Value_Leak"].sum()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "revenue_per_batch",
            "Estimated Revenue per Batch",
            Domain.FINANCIAL,
            "INR",
            "Revenue / Batch count",
            "Average modelled revenue per inventory batch.",
            "Normalises revenue for intake volume when comparing periods.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Estimated_Revenue"].mean()),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "waste_cost_ratio",
            "Waste Cost as % of Revenue",
            Domain.FINANCIAL,
            "%",
            "Waste Cost / Revenue x 100",
            "Waste expressed against the revenue it accompanies.",
            "The scale-free version of waste cost - lets a small category with a "
            "waste problem show up next to a large one.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(
                _inv(d)["Estimated_Waste_Cost"].sum(),
                _inv(d)["Estimated_Revenue"].sum(),
            ),
            is_estimated=True,
            target=15.0,
        )
    )

    # -- Inventory ----------------------------------------------------------
    add(
        KPI(
            "total_units_held",
            "Total Units Held",
            Domain.INVENTORY,
            "count",
            "SUM(Quantity)",
            "All units brought into the network.",
            "The denominator for every rate-based inventory metric, and the ceiling "
            "on how much value can be either earned or lost.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(_inv(d)["Quantity"].sum()),
        )
    )
    add(
        KPI(
            "units_sold",
            "Units Sold",
            Domain.INVENTORY,
            "count",
            "SUM(Quantity_Fulfilled)",
            "Units against fulfilled orders (A-16).",
            "Actual throughput of the network - what genuinely moved, as opposed to "
            "what was ordered or reserved.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Quantity_Fulfilled"].sum()),
        )
    )
    add(
        KPI(
            "inventory_remaining",
            "Inventory Remaining",
            Domain.INVENTORY,
            "count",
            "SUM(Quantity - Quantity_Fulfilled)",
            "Units still held.",
            "What is left to sell, and what is exposed to expiry.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(_inv(d)["Inventory_Remaining"].sum()),
        )
    )
    add(
        KPI(
            "inventory_utilisation_pct",
            "Inventory Utilisation %",
            Domain.INVENTORY,
            "%",
            "Units Sold / Units Held x 100",
            "Share of intake that converted to sales.",
            "The headline efficiency measure. Low utilisation means the buy was "
            "wrong, not that demand was weak.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct(
                _inv(d)["Quantity_Fulfilled"].sum(), _inv(d)["Quantity"].sum()
            ),
            target=60.0,
        )
    )
    add(
        KPI(
            "inventory_turnover",
            "Inventory Turnover",
            Domain.INVENTORY,
            "ratio",
            "Units Sold / Average Inventory",
            "How many times stock cycled during the period.",
            "In fresh produce, turnover is survival: stock that does not turn "
            "becomes waste rather than simply sitting there.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Inventory_Turnover"].mean()),
        )
    )
    add(
        KPI(
            "available_to_promise",
            "Available to Promise",
            Domain.INVENTORY,
            "count",
            "Quantity - Fulfilled - Reserved",
            "Units that could still be committed to a new order.",
            "What the app can safely show as in stock.",
            "Dark Store Ops Lead",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Available_To_Promise"].sum()),
        )
    )
    add(
        KPI(
            "stock_availability_pct",
            "Stock Availability %",
            Domain.INVENTORY,
            "%",
            "Batches with ATP > 0 / All batches x 100",
            "Share of batches that can still serve demand.",
            "The customer-facing view of availability.",
            "Dark Store Ops Lead",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct((_inv(d)["Available_To_Promise"] > 0).sum(), len(_inv(d))),
            target=90.0,
        )
    )
    add(
        KPI(
            "dead_stock_batches",
            "Dead Stock Batches",
            Domain.INVENTORY,
            "count",
            "COUNT(batches with zero orders)",
            "Batches that attracted no order at all.",
            "The single largest value leak in this dataset at 35% of batches.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Is_Dead_Stock"].sum()),
        )
    )
    add(
        KPI(
            "dead_stock_rate_pct",
            "Dead Stock Rate %",
            Domain.INVENTORY,
            "%",
            "Dead batches / All batches x 100",
            "Share of intake that never moved.",
            "Directly measures buying accuracy, independent of volume.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(_inv(d)["Is_Dead_Stock"].sum(), len(_inv(d))),
            target=10.0,
        )
    )
    add(
        KPI(
            "avg_inventory_age",
            "Average Inventory Age",
            Domain.INVENTORY,
            "days",
            "AVG(as-of date - Intake_Date)",
            "Mean age of stock on hand (derived via A-02b).",
            "Ageing stock is pre-waste. Rising age predicts a waste spike.",
            "Supply Planner",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Inventory_Age_Days"].mean()),
        )
    )
    add(
        KPI(
            "avg_days_on_hand",
            "Average Days on Hand",
            Domain.INVENTORY,
            "days",
            "Inventory Remaining / Daily sales rate",
            "How long current stock would last at the observed rate.",
            "Compared against shelf life, tells you whether stock can physically "
            "sell before it expires.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(
                _inv(d)["Days_On_Hand"].replace([float("inf")], None).mean()
            ),
        )
    )
    add(
        KPI(
            "sell_out_rate_pct",
            "Sell-Out Rate %",
            Domain.INVENTORY,
            "%",
            "Batches at 100% utilisation / All batches x 100",
            "Share of batches that sold out completely.",
            "A high sell-out rate alongside a high cancellation rate is the classic "
            "signature of systematic under-buying.",
            "Category Manager",
            Direction.NEUTRAL,
            lambda d: _pct(
                (_inv(d)["Inventory_Utilisation_Pct"] >= 100).sum(), len(_inv(d))
            ),
        )
    )

    # -- Shelf life ---------------------------------------------------------
    add(
        KPI(
            "avg_shelf_life",
            "Average Shelf Life",
            Domain.SHELF_LIFE,
            "days",
            "AVG(Shelf_Life_Days)",
            "Mean catalogue shelf life (A-02).",
            "Sets the pace the whole operation has to run at.",
            "Category Manager",
            Direction.NEUTRAL,
            lambda d: float(_inv(d)["Shelf_Life_Days"].mean()),
        )
    )
    add(
        KPI(
            "avg_days_to_expiry",
            "Average Days to Expiry",
            Domain.SHELF_LIFE,
            "days",
            "AVG(Expiry_Date - as-of date)",
            "Mean remaining life across stock.",
            "How much runway the network has before decisions become urgent.",
            "Dark Store Ops Lead",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Days_To_Expiry"].mean()),
        )
    )
    add(
        KPI(
            "avg_freshness_score",
            "Average Freshness Score",
            Domain.SHELF_LIFE,
            "score",
            "AVG(remaining life / total life x 100)",
            "Mean remaining life as a share of total life.",
            "Comparable across categories in a way raw days never are: 1 of 2 days "
            "and 90 of 180 are the same 50%.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Freshness_Score"].mean()),
            target=60.0,
        )
    )
    add(
        KPI(
            "expired_batches",
            "Expired Batches",
            Domain.SHELF_LIFE,
            "count",
            "COUNT(Days_To_Expiry < 0)",
            "Batches past their expiry date.",
            "Requires a write-off decision today - this is a compliance action, not "
            "a commercial choice.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Is_Expired"].sum()),
        )
    )
    add(
        KPI(
            "near_expiry_batches",
            "Near Expiry Batches",
            Domain.SHELF_LIFE,
            "count",
            "COUNT(within category near-expiry window)",
            "Batches inside their markdown window.",
            "The last chance to recover value before it becomes waste.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Is_Near_Expiry"].sum()),
        )
    )
    add(
        KPI(
            "near_expiry_units",
            "Near Expiry Inventory",
            Domain.SHELF_LIFE,
            "count",
            "SUM(Inventory_Remaining) WHERE near expiry",
            "Units needing action within their markdown window.",
            "Sizes the markdown decision in units rather than batches.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(
                _inv(d).loc[_inv(d)["Is_Near_Expiry"], "Inventory_Remaining"].sum()
            ),
        )
    )
    add(
        KPI(
            "critical_stock_pct",
            "Critical Stock %",
            Domain.SHELF_LIFE,
            "%",
            "Batches with <= 1 day left / All batches x 100",
            "Share of stock needing action within 24 hours.",
            "The intraday triage queue.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(
                (_inv(d)["Expiry_Status"] == "Critical").sum(), len(_inv(d))
            ),
        )
    )
    add(
        KPI(
            "avg_waste_risk_score",
            "Average Waste Risk Score",
            Domain.SHELF_LIFE,
            "score",
            "Weighted: time pressure, unsold share, perishability",
            "Composite 0-100 triage score.",
            "Orders the operational to-do list by where value is most likely to be "
            "lost next.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Waste_Risk_Score"].mean()),
        )
    )
    add(
        KPI(
            "life_consumed_pct",
            "Average Life Consumed %",
            Domain.SHELF_LIFE,
            "%",
            "AVG(age / shelf life x 100)",
            "How much of its life stock has used up.",
            "The mirror of freshness, in the form inventory ageing reports use.",
            "Supply Planner",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Life_Consumed_Pct"].mean()),
        )
    )

    # -- Demand -------------------------------------------------------------
    add(
        KPI(
            "total_orders",
            "Total Orders",
            Domain.DEMAND,
            "count",
            "COUNT(order lines)",
            "All order lines raised in the window.",
            "The raw demand signal and the denominator for fill rate, cancellation "
            "rate and every other conversion metric.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(len(_ord(d))),
        )
    )
    add(
        KPI(
            "fulfilled_orders",
            "Fulfilled Orders",
            Domain.DEMAND,
            "count",
            "COUNT(Status = Completed)",
            "Orders that completed.",
            "Converted demand - the numerator of fill rate and the only orders that "
            "actually consume stock and recognise revenue.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_ord(d)["Is_Fulfilled"].sum()),
        )
    )
    add(
        KPI(
            "fill_rate_pct",
            "Fill Rate %",
            Domain.DEMAND,
            "%",
            "Fulfilled orders / Total orders x 100",
            "Share of demand actually served.",
            "The customer-facing half of the central trade-off. In quick commerce a "
            "stock-out does not just lose one basket, it teaches a repeat customer "
            "to open a competitor's app.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct(_ord(d)["Is_Fulfilled"].sum(), len(_ord(d))),
            target=95.0,
        )
    )
    add(
        KPI(
            "cancellation_rate_pct",
            "Cancellation Rate %",
            Domain.DEMAND,
            "%",
            "Cancelled orders / Total orders x 100",
            "Share of demand lost after being raised.",
            "Demand the network saw and could not convert - the most recoverable "
            "kind of lost sale.",
            "Supply Planner",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(_ord(d)["Is_Lost"].sum(), len(_ord(d))),
            target=5.0,
        )
    )
    add(
        KPI(
            "open_order_rate_pct",
            "Open Order Rate %",
            Domain.DEMAND,
            "%",
            "Pending orders / Total orders x 100",
            "Share still in flight.",
            "Sizes the committed-but-unshipped book, which is stock that cannot be "
            "promised to anyone else.",
            "Dark Store Ops Lead",
            Direction.NEUTRAL,
            lambda d: _pct(_ord(d)["Is_Open"].sum(), len(_ord(d))),
        )
    )
    add(
        KPI(
            "claim_success_rate_pct",
            "Claim Success Rate %",
            Domain.DEMAND,
            "%",
            "Fulfilled / (Fulfilled + Cancelled) x 100",
            "Conversion once an order reaches a terminal state.",
            "Excludes still-open orders, so it does not penalise a healthy pipeline "
            "the way raw fill rate does.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct(
                _ord(d)["Is_Fulfilled"].sum(),
                _ord(d)["Is_Fulfilled"].sum() + _ord(d)["Is_Lost"].sum(),
            ),
            target=90.0,
        )
    )
    add(
        KPI(
            "avg_orders_per_batch",
            "Average Orders per Batch",
            Domain.DEMAND,
            "ratio",
            "Total orders / Batches with orders",
            "Demand depth per batch.",
            "Distinguishes broad shallow demand from narrow deep demand.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(
                _inv(d).loc[~_inv(d)["Is_Dead_Stock"], "Order_Count"].mean()
            ),
        )
    )
    add(
        KPI(
            "avg_demand_score",
            "Average Demand Score",
            Domain.DEMAND,
            "score",
            "Percentile blend of claim rate and sell-through",
            "Composite 0-100 demand strength.",
            "Comparable across categories with very different absolute volumes.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Demand_Score"].mean()),
        )
    )
    add(
        KPI(
            "fast_moving_batches",
            "Fast Moving Items",
            Domain.DEMAND,
            "count",
            "COUNT(Order_Count >= 2)",
            "Batches with repeat demand.",
            "Candidates for deeper buying - demand has been demonstrated more than "
            "once, so it is unlikely to be a fluke.",
            "Category Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_inv(d)["Is_Fast_Moving"].sum()),
        )
    )
    add(
        KPI(
            "slow_moving_batches",
            "Slow Moving Items",
            Domain.DEMAND,
            "count",
            "COUNT(Order_Count = 0)",
            "Batches with no demand.",
            "Candidates for reduced intake or delisting - stock that ties up capital "
            "and shelf space while generating nothing.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Is_Slow_Moving"].sum()),
        )
    )
    add(
        KPI(
            "avg_daily_demand",
            "Average Daily Demand",
            Domain.DEMAND,
            "count",
            "SUM(Allocated_Quantity) / Days observed",
            "Mean units ordered per day.",
            "The base rate for reorder point and safety stock.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(d["daily_demand"]["Quantity_Ordered"].mean()),
        )
    )
    add(
        KPI(
            "peak_daily_demand",
            "Peak Daily Demand",
            Domain.DEMAND,
            "count",
            "MAX(daily units)",
            "Busiest observed day.",
            "Capacity has to be sized for the peak, not the average - planning to "
            "the mean guarantees failing on the busiest day.",
            "Dark Store Ops Lead",
            Direction.NEUTRAL,
            lambda d: float(d["daily_demand"]["Quantity_Ordered"].max()),
        )
    )
    add(
        KPI(
            "rolling_7d_demand",
            "Rolling 7-Day Demand",
            Domain.DEMAND,
            "count",
            "7-day moving average of units ordered",
            "Smoothed demand over a full week.",
            "Removes day-of-week noise without hiding the trend.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(d["daily_demand"]["Rolling_7D_Demand"].dropna().iloc[-1]),
        )
    )
    add(
        KPI(
            "rolling_30d_demand",
            "Rolling 30-Day Demand",
            Domain.DEMAND,
            "count",
            "30-day moving average of units ordered",
            "Smoothed demand over a month.",
            "Would be the planning baseline for ambient staples.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: None,
            supported=False,
            unsupported_reason=_NO_HISTORY,
        )
    )
    add(
        KPI(
            "demand_growth_pct",
            "Demand Growth %",
            Domain.DEMAND,
            "%",
            "Period-over-period change in units ordered",
            "Direction of travel for demand.",
            "Separates a genuine trend from a good week.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: None,
            supported=False,
            unsupported_reason=_NO_HISTORY,
        )
    )
    add(
        KPI(
            "seasonality_index",
            "Seasonality Index",
            Domain.DEMAND,
            "ratio",
            "Period demand / annual average",
            "Calendar seasonality factor.",
            "Would drive seasonal buying plans.",
            "Category Manager",
            Direction.NEUTRAL,
            lambda d: None,
            supported=False,
            unsupported_reason=(
                "Seasonality requires at least two full cycles. The window covers "
                "21 days, so no seasonal claim can be made. Day-part analysis is "
                "published instead, which the data does support."
            ),
        )
    )

    # -- Supplier -----------------------------------------------------------
    add(
        KPI(
            "active_suppliers",
            "Active Suppliers",
            Domain.SUPPLIER,
            "count",
            "COUNT(suppliers with >= 1 batch)",
            "Suppliers who actually supplied.",
            "The real supply base rather than the onboarded list - onboarding that "
            "never produced a delivery is cost without benefit.",
            "Supplier Quality Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float((~_sup(d)["Is_Inactive_Supplier"]).sum()),
        )
    )
    add(
        KPI(
            "inactive_supplier_pct",
            "Inactive Supplier %",
            Domain.SUPPLIER,
            "%",
            "Suppliers with no batches / All suppliers x 100",
            "Share of the supply base that is dormant.",
            "Onboarding effort that produced nothing - 36% here.",
            "Supplier Quality Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(_sup(d)["Is_Inactive_Supplier"].sum(), len(_sup(d))),
        )
    )
    add(
        KPI(
            "avg_supplier_quality",
            "Average Provider Quality Score",
            Domain.SUPPLIER,
            "score",
            "Weighted: sell-through, waste, fulfilment, freshness",
            "Mean quality score across active suppliers.",
            "A supplier whose stock rots destroys margin as surely as one who "
            "delivers late, and no punctuality metric would ever show it.",
            "Supplier Quality Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_sup(d)["Provider_Quality_Score"].dropna().mean()),
            target=65.0,
        )
    )
    add(
        KPI(
            "strategic_suppliers",
            "Strategic Partner Suppliers",
            Domain.SUPPLIER,
            "count",
            "COUNT(quality score > 75)",
            "Top-tier suppliers.",
            "Where to concentrate volume - these suppliers have earned deeper "
            "commitments.",
            "Supplier Quality Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float((_sup(d)["Supplier_Tier"] == "Strategic partner").sum()),
        )
    )
    add(
        KPI(
            "exit_candidate_suppliers",
            "Exit Candidate Suppliers",
            Domain.SUPPLIER,
            "count",
            "COUNT(quality score <= 40)",
            "Bottom-tier suppliers.",
            "Where to stop buying, or to open a performance conversation before the "
            "next order lands.",
            "Supplier Quality Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float((_sup(d)["Supplier_Tier"] == "Exit candidate").sum()),
        )
    )
    add(
        KPI(
            "supplier_sell_through_pct",
            "Supplier Sell-Through %",
            Domain.SUPPLIER,
            "%",
            "AVG(units sold / units supplied x 100)",
            "Mean sell-through across active suppliers.",
            "Whether supplier stock actually moves once it arrives.",
            "Supplier Quality Manager",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(_sup(d)["Sell_Through_Pct"].dropna().mean()),
        )
    )
    add(
        KPI(
            "post_expiry_order_count",
            "Post-Expiry Orders",
            Domain.SUPPLIER,
            "count",
            "COUNT(order date > batch expiry)",
            "Orders raised against already-expired stock.",
            "Either expired stock is reaching customers or two clocks disagree. "
            "Both readings matter, so the count is published rather than filtered.",
            "Supplier Quality Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_ord(d)["Is_Post_Expiry_Order"].sum()),
            target=0.0,
        )
    )
    add(
        KPI(
            "post_expiry_rate_pct",
            "Post-Expiry Order Rate %",
            Domain.SUPPLIER,
            "%",
            "Post-expiry orders / Total orders x 100",
            "Quality-leakage rate.",
            "The scale-free version, comparable across suppliers of any size.",
            "Supplier Quality Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(_ord(d)["Is_Post_Expiry_Order"].sum(), len(_ord(d))),
            target=0.0,
        )
    )

    # -- Waste --------------------------------------------------------------
    add(
        KPI(
            "waste_rate_pct",
            "Waste Rate %",
            Domain.WASTE,
            "%",
            "Expired unsold units / Total units x 100",
            "Share of intake lost to expiry.",
            "The headline waste number. Counts only expired stock - unsold stock "
            "still in date is at risk, not lost, and conflating them overstates "
            "waste with stock that may yet sell.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(
                _inv(d).loc[_inv(d)["Is_Expired"], "Inventory_Remaining"].sum(),
                _inv(d)["Quantity"].sum(),
            ),
            target=10.0,
        )
    )
    add(
        KPI(
            "wasted_units",
            "Units Wasted",
            Domain.WASTE,
            "count",
            "SUM(Inventory_Remaining) WHERE expired",
            "Units lost to expiry.",
            "The absolute scale of the problem, in the units an operations team "
            "actually handles.",
            "Category Manager",
            Direction.LOWER_IS_BETTER,
            lambda d: float(
                _inv(d).loc[_inv(d)["Is_Expired"], "Inventory_Remaining"].sum()
            ),
        )
    )
    add(
        KPI(
            "batches_at_critical_risk",
            "Batches at Critical Waste Risk",
            Domain.WASTE,
            "count",
            "COUNT(Waste_Risk_Score > 80)",
            "Batches most likely to be lost next.",
            "The forward-looking waste queue: these can still be saved, which is "
            "what separates them from waste already realised.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float((_inv(d)["Waste_Risk_Band"] == "Critical").sum()),
        )
    )
    add(
        KPI(
            "waste_recovery_opportunity_pct",
            "Waste Recovery Opportunity %",
            Domain.WASTE,
            "%",
            "At-risk value / (At-risk + Realised waste) x 100",
            "Share of total exposure still recoverable.",
            "Separates the part of the problem that can still be acted on from the "
            "part that is already sunk.",
            "Dark Store Ops Lead",
            Direction.HIGHER_IS_BETTER,
            lambda d: _pct(
                _inv(d)["Estimated_Waste_At_Risk"].sum(),
                _inv(d)["Estimated_Waste_At_Risk"].sum()
                + _inv(d)["Estimated_Waste_Cost"].sum(),
            ),
            is_estimated=True,
        )
    )

    # -- Category -----------------------------------------------------------
    add(
        KPI(
            "category_count",
            "Active Categories",
            Domain.CATEGORY,
            "count",
            "COUNT(DISTINCT Category)",
            "Categories in the assortment.",
            "Assortment breadth, and the denominator for any per-category average.",
            "Category Manager",
            Direction.NEUTRAL,
            lambda d: float(_inv(d)["Category"].nunique()),
        )
    )
    add(
        KPI(
            "top_category_share_pct",
            "Top Category Revenue Share %",
            Domain.CATEGORY,
            "%",
            "MAX(category revenue) / Total revenue x 100",
            "Concentration in the largest category.",
            "High concentration means a single category failure hits the whole book.",
            "Business Head",
            Direction.NEUTRAL,
            lambda d: float(
                _inv(d)
                .groupby("Category", observed=True)["Estimated_Revenue"]
                .sum()
                .max()
                / _inv(d)["Estimated_Revenue"].sum()
                * 100
            ),
            is_estimated=True,
        )
    )
    add(
        KPI(
            "a_class_categories",
            "A-Class Categories",
            Domain.CATEGORY,
            "count",
            "COUNT(ABC class = A)",
            "Categories carrying ~70% of revenue.",
            "Where planning attention belongs.",
            "Category Manager",
            Direction.NEUTRAL,
            lambda d: float(
                _inv(d).loc[_inv(d)["ABC_Class"] == "A", "Category"].nunique()
            ),
        )
    )
    add(
        KPI(
            "predictable_categories",
            "Predictable (X-Class) Categories",
            Domain.CATEGORY,
            "count",
            "COUNT(XYZ class = X)",
            "Categories with stable, plannable demand.",
            "These can be planned tightly; Z-class categories are where buffer stock "
            "actually earns its cost.",
            "Supply Planner",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(
                _inv(d).loc[_inv(d)["XYZ_Class"] == "X", "Category"].nunique()
            ),
        )
    )

    # -- Operations ---------------------------------------------------------
    add(
        KPI(
            "business_health_score",
            "Business Health Score",
            Domain.OPERATIONS,
            "score",
            "0.30 fill + 0.30 (100-waste) + 0.20 freshness + 0.20 supplier",
            "Weighted composite of the four things that matter together.",
            "Waste can be driven to zero by understocking and fill rate to 100% by "
            "overstocking. A single headline metric rewards exactly that. The "
            "composite cannot be gamed by trading one against another.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: float(d["health"]["Business_Health_Score"]),
            target=75.0,
        )
    )
    add(
        KPI(
            "batches_requiring_action",
            "Batches Requiring Action",
            Domain.OPERATIONS,
            "count",
            "COUNT(Requires_Action)",
            "Batches with an open recommendation.",
            "The size of today's operational queue.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(_inv(d)["Requires_Action"].sum()),
        )
    )
    add(
        KPI(
            "write_off_queue",
            "Write-Off Queue",
            Domain.OPERATIONS,
            "count",
            "COUNT(recommendation = write off)",
            "Batches needing a write-off.",
            "A compliance action rather than a commercial choice, so it is worked "
            "before anything else in the queue.",
            "Dark Store Ops Lead",
            Direction.LOWER_IS_BETTER,
            lambda d: float(
                (_inv(d)["Reorder_Recommendation"] == "Write off - expired").sum()
            ),
        )
    )
    add(
        KPI(
            "reorder_queue",
            "Reorder Queue",
            Domain.OPERATIONS,
            "count",
            "COUNT(recommendation contains reorder)",
            "Batches below reorder point.",
            "Today's buying list, sized directly from safety stock and lead time.",
            "Supply Planner",
            Direction.NEUTRAL,
            lambda d: float(
                _inv(d)["Reorder_Recommendation"]
                .str.contains("Reorder", na=False)
                .sum()
            ),
        )
    )
    add(
        KPI(
            "markdown_queue",
            "Markdown Queue",
            Domain.OPERATIONS,
            "count",
            "COUNT(recommendation = mark down)",
            "Batches to discount today.",
            "The last chance to recover part of the value before it becomes a total "
            "write-off - a discounted sale beats a bin.",
            "Dark Store Ops Lead",
            Direction.NEUTRAL,
            lambda d: float(
                _inv(d)["Reorder_Recommendation"]
                .str.contains("Mark down", na=False)
                .sum()
            ),
        )
    )
    add(
        KPI(
            "dark_store_count",
            "Dark Stores",
            Domain.OPERATIONS,
            "count",
            "COUNT(DISTINCT Dark_Store)",
            "Fulfilment locations in the network.",
            "Network footprint, and the denominator for per-store comparisons. "
            "Derived via assumption A-17 rather than observed in the source.",
            "Business Head",
            Direction.NEUTRAL,
            lambda d: float(_sup(d)["Dark_Store"].nunique()),
        )
    )
    add(
        KPI(
            "active_customers",
            "Active Customers",
            Domain.OPERATIONS,
            "count",
            "COUNT(customers with >= 1 order)",
            "Demand nodes that ordered.",
            "The real customer base rather than the registered list - the gap "
            "between the two is a retention problem hiding in a headline number.",
            "Business Head",
            Direction.HIGHER_IS_BETTER,
            lambda d: float((~_cus(d)["Is_Dormant_Customer"]).sum()),
        )
    )
    add(
        KPI(
            "dormant_customer_pct",
            "Dormant Customer %",
            Domain.OPERATIONS,
            "%",
            "Customers with no orders / All customers x 100",
            "Share of registered customers who never ordered.",
            "38% here - a retention problem hiding inside a registration number.",
            "Business Head",
            Direction.LOWER_IS_BETTER,
            lambda d: _pct(_cus(d)["Is_Dormant_Customer"].sum(), len(_cus(d))),
        )
    )

    logger.info("KPI catalogue built: %d indicators", len(registry.kpis))
    return registry
