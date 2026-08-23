"""Shelf-life and freshness features.

The heart of a fresh-produce platform. Everything here is measured relative to
a fixed as-of date (assumption A-07) rather than the wall clock, so that two
runs of the pipeline a week apart produce identical numbers.

Freshness is modelled as **remaining life as a proportion of total life**, which
makes a tomato with 1 of 4 days left and a bag of rice with 45 of 180 days left
directly comparable. Comparing raw days-to-expiry across those two would tell
you the rice is fine and the tomato is fine, when in fact one is at 25% of life
and the other at 25% - the same urgency, expressed on wildly different scales.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from freshiq.config.settings import SETTINGS
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Expiry status bands, evaluated in order. The first match wins.
EXPIRY_STATUS_ORDER: tuple[str, ...] = (
    "Expired",
    "Critical",
    "Near Expiry",
    "Fresh",
)


def add_shelf_life_features(
    listings: pd.DataFrame, as_of: date | None = None
) -> pd.DataFrame:
    """Attach days-to-expiry, age, expiry status and freshness to each batch."""
    result = listings.copy()
    as_of_ts = pd.Timestamp(as_of or SETTINGS.as_of_date)

    expiry = pd.to_datetime(result["Expiry_Date_Parsed"])
    intake = pd.to_datetime(result["Intake_Date"])

    result["Days_To_Expiry"] = (expiry - as_of_ts).dt.days
    result["Inventory_Age_Days"] = (as_of_ts - intake).dt.days
    result["Is_Expired"] = result["Days_To_Expiry"] < 0

    # Near-expiry threshold is category-specific: one day left means something
    # very different for cut salad than for a sack of rice.
    result["Is_Near_Expiry"] = (~result["Is_Expired"]) & (
        result["Days_To_Expiry"] <= result["Near_Expiry_Days"]
    )

    result["Expiry_Status"] = np.select(
        [
            result["Is_Expired"],
            result["Days_To_Expiry"] <= 1,
            result["Is_Near_Expiry"],
        ],
        ["Expired", "Critical", "Near Expiry"],
        default="Fresh",
    )

    # Remaining life as a share of total life, clipped to [0, 1]. Expressed as a
    # proportion so that categories with different shelf lives are comparable.
    life_fraction = result["Days_To_Expiry"] / result["Shelf_Life_Days"]
    result["Freshness_Score"] = (life_fraction.clip(lower=0, upper=1) * 100).round(2)

    # Age as a share of life - the mirror of freshness, kept because inventory
    # ageing reports are conventionally expressed this way.
    result["Life_Consumed_Pct"] = (
        (result["Inventory_Age_Days"] / result["Shelf_Life_Days"]).clip(0, 1) * 100
    ).round(2)

    logger.info(
        "Shelf life as of %s: %d expired, %d critical, %d near expiry, %d fresh",
        as_of_ts.date(),
        int((result["Expiry_Status"] == "Expired").sum()),
        int((result["Expiry_Status"] == "Critical").sum()),
        int((result["Expiry_Status"] == "Near Expiry").sum()),
        int((result["Expiry_Status"] == "Fresh").sum()),
    )
    return result


def add_waste_risk_score(listings: pd.DataFrame) -> pd.DataFrame:
    """Score each batch 0-100 on how likely its remaining stock is to be wasted.

    Three factors, weighted:

    * **Time pressure (50%)** - how little life is left. The dominant driver.
    * **Demand shortfall (30%)** - how much of the batch is still unsold.
    * **Perishability (20%)** - ambient staples tolerate delay; chilled fresh
      does not.

    The weights are a judgement, stated here rather than buried, and the
    resulting score is a *triage ordering* rather than a probability. Its job is
    to tell an operations lead which pallet to walk to first.
    """
    result = listings.copy()

    time_pressure = 1 - (result["Freshness_Score"] / 100)
    unsold_share = 1 - (
        result["Quantity_Fulfilled"].fillna(0) / result["Quantity"].replace(0, np.nan)
    )
    unsold_share = unsold_share.fillna(1).clip(0, 1)
    perishability = result["Is_Perishable"].map({True: 1.0, False: 0.3}).astype(float)

    result["Waste_Risk_Score"] = (
        ((0.50 * time_pressure + 0.30 * unsold_share + 0.20 * perishability) * 100)
        .clip(0, 100)
        .round(2)
    )

    result["Waste_Risk_Band"] = pd.cut(
        result["Waste_Risk_Score"],
        bins=[-0.01, 40, 60, 80, 100],
        labels=["Low", "Medium", "High", "Critical"],
    )
    logger.info(
        "Waste risk: %s",
        result["Waste_Risk_Band"].value_counts().to_dict(),
    )
    return result
