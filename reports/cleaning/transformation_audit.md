# FreshIQ - Cleaning & Transformation Audit

> **Generated artefact.** Produced by `scripts/02_clean_data.py`; do not edit by hand.

- **Generated:** 2026-08-23 05:38:35
- **Rules applied:** 54
- **Row-level modifications:** 36,961
- **Rules with no effect:** 14

---

## 1. The governing principle: flag, never filter

Phase 1 established that this source is structurally immaculate - no nulls, no duplicates, no orphan keys. What look like defects are business findings: 353 batches attract no order, 38 orders reference expired stock, 376 demand nodes never order.

A pipeline that dropped those rows would delete the exact signal this platform exists to surface, while flattering its own KPIs. So every rule below either retypes, standardises, enriches or **flags**. None removes a row, and the pipeline asserts this before it will write anything.

| Table | Rows in | Rows out |
|---|---:|---:|
| `providers` | 1,000 | 1,000 |
| `receivers` | 1,000 | 1,000 |
| `food_listings` | 1,000 | 1,000 |
| `claims` | 1,000 | 1,000 |

---

## 2. Rules applied, by family

| Rule | Description | Applications | Rows affected |
|---|---|---:|---:|
| `C-01` | Type coercion - raw strings to integers and categories | 19 | 19,000 |
| `C-02` | Date parsing against explicitly declared formats | 5 | 5,000 |
| `C-03` | Whitespace and letter-case normalisation | 14 | 0 |
| `C-04` | Multi-line address flattening | 1 | 1,000 |
| `C-05` | Phone number normalisation and validity flagging | 2 | 1,831 |
| `C-06` | Removal of denormalised columns, re-verified at runtime | 2 | 2,000 |
| `C-07` | Category taxonomy, shelf-life and price master join | 1 | 1,000 |
| `C-08` | Goods-receipt date derivation | 1 | 1,000 |
| `C-09` | Supplier and demand archetype mapping | 2 | 2,000 |
| `C-10` | Order lifecycle flag derivation | 1 | 1,000 |
| `C-11` | Business-rule flagging (post-expiry, dead stock, dormancy) | 4 | 1,130 |
| `C-12` | Geography hierarchy derivation | 2 | 2,000 |

### Rules that found nothing to change

These ran and reported a nil result. That is a finding in its own right: a check that ran clean is evidence, whereas a check that was skipped is a gap, and a report that omits nil results makes the two indistinguishable.

| Rule | Table | Column | Check |
|---|---|---|---|
| `C-03` | `providers` | `Name` | Strip leading/trailing whitespace |
| `C-03` | `providers` | `Type` | Strip leading/trailing whitespace |
| `C-03` | `providers` | `City` | Strip leading/trailing whitespace |
| `C-03` | `providers` | `Contact` | Strip leading/trailing whitespace |
| `C-03` | `receivers` | `Name` | Strip leading/trailing whitespace |
| `C-03` | `receivers` | `Type` | Strip leading/trailing whitespace |
| `C-03` | `receivers` | `City` | Strip leading/trailing whitespace |
| `C-03` | `receivers` | `Contact` | Strip leading/trailing whitespace |
| `C-03` | `food_listings` | `Food_Name` | Strip leading/trailing whitespace |
| `C-03` | `food_listings` | `Provider_Type` | Strip leading/trailing whitespace |
| `C-03` | `food_listings` | `Location` | Strip leading/trailing whitespace |
| `C-03` | `food_listings` | `Food_Type` | Strip leading/trailing whitespace |
| `C-03` | `food_listings` | `Meal_Type` | Strip leading/trailing whitespace |
| `C-03` | `claims` | `Status` | Strip leading/trailing whitespace |

---

## 3. Full audit trail

| # | Rule | Table | Column | Transformation | Affected | Assumption | Note |
|---:|---|---|---|---|---:|---|---|
| 1 | `C-01` | `providers` | `Provider_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 2 | `C-03` | `providers` | `Name` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 3 | `C-03` | `providers` | `Type` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 4 | `C-03` | `providers` | `City` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 5 | `C-03` | `providers` | `Contact` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 6 | `C-04` | `providers` | `Address` | Collapse embedded newlines to single line | 1,000 | - | Original retained in Address_Original |
| 7 | `C-05` | `providers` | `Contact` | Normalise phone to digits, split extension, flag validity | 919 | - | 1000 input formats reduced to digit strings; 47 fail the 10-15 digit plausibility check |
| 8 | `C-09` | `providers` | `Type` | Map to Sourcing_Model | 1,000 | A-06 | 4 archetypes: Bulk Kitchen Vendor, Local Kirana Partner, Modern Trade Partner, Prepared-Food Vendor |
| 9 | `C-12` | `providers` | `City` | Derive Region / Zone / Dark_Store hierarchy | 1,000 | A-17 | 963 cities mapped to 64 dark stores, 16 zones, 4 regions. Deterministic (hashlib), reproducible across runs. |
| 10 | `C-01` | `providers` | `Type` | Convert to category dtype | 1,000 | - | 4 distinct levels |
| 11 | `C-01` | `providers` | `Sourcing_Model` | Convert to category dtype | 1,000 | - | 4 distinct levels |
| 12 | `C-01` | `receivers` | `Receiver_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 13 | `C-03` | `receivers` | `Name` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 14 | `C-03` | `receivers` | `Type` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 15 | `C-03` | `receivers` | `City` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 16 | `C-03` | `receivers` | `Contact` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 17 | `C-05` | `receivers` | `Contact` | Normalise phone to digits, split extension, flag validity | 912 | - | 1000 input formats reduced to digit strings; 0 fail the 10-15 digit plausibility check |
| 18 | `C-09` | `receivers` | `Type` | Map to Demand_Archetype | 1,000 | A-06 | 4 archetypes: Community Bulk Buyer, Dark Store Replenishment, Institutional Bulk Buyer, Retail Consumer |
| 19 | `C-12` | `receivers` | `City` | Rename City to Stated_City | 1,000 | A-17 | Renamed to signal it is descriptive only. Supply-side geography is authoritative; this column is never a fulfilment location. |
| 20 | `C-01` | `receivers` | `Type` | Convert to category dtype | 1,000 | - | 4 distinct levels |
| 21 | `C-01` | `receivers` | `Demand_Archetype` | Convert to category dtype | 1,000 | - | 4 distinct levels |
| 22 | `C-01` | `food_listings` | `Food_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 23 | `C-01` | `food_listings` | `Quantity` | Coerce to Int64 | 1,000 | - | All values parsed |
| 24 | `C-01` | `food_listings` | `Provider_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 25 | `C-03` | `food_listings` | `Food_Name` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 26 | `C-03` | `food_listings` | `Provider_Type` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 27 | `C-03` | `food_listings` | `Location` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 28 | `C-03` | `food_listings` | `Food_Type` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 29 | `C-03` | `food_listings` | `Meal_Type` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 30 | `C-02` | `food_listings` | `Expiry_Date` | Parse to datetime against explicit formats | 1,000 | - | 0 unparsed. Format mix - %m/%d/%Y: 1000 rows |
| 31 | `C-02` | `food_listings` | `Expiry_Date` | Rename raw string column to Expiry_Date_Raw | 1,000 | - | Raw text retained for traceability; Expiry_Date is now the typed calendar date derived from it. |
| 32 | `C-02` | `food_listings` | `Expiry_Date_Parsed` | Derive calendar parts (Expiry_Date_Key, day, week, weekend) | 1,000 | - | Range 2025-03-16 to 2025-03-30 |
| 33 | `C-06` | `food_listings` | `Provider_Type` | Drop denormalised copy of Type | 1,000 | - | Re-verified at runtime: 0 mismatches over 1000 rows. Sourced via join instead. |
| 34 | `C-06` | `food_listings` | `Location` | Drop denormalised copy of City | 1,000 | - | Re-verified at runtime: 0 mismatches over 1000 rows. Sourced via join instead. |
| 35 | `C-07` | `food_listings` | `Food_Name` | Join category taxonomy, shelf life and price master | 1,000 | A-01, A-02, A-04, A-05 | 10 categories mapped to department, temperature regime, shelf life and price |
| 36 | `C-08` | `food_listings` | `Intake_Date` | Derive Intake_Date = Expiry_Date - Shelf_Life_Days | 1,000 | A-02b | Range 2024-06-19 to 2025-03-28. Derived, not observed. |
| 37 | `C-01` | `food_listings` | `Food_Name` | Convert to category dtype | 1,000 | - | 10 distinct levels |
| 38 | `C-01` | `food_listings` | `Category` | Convert to category dtype | 1,000 | - | 10 distinct levels |
| 39 | `C-01` | `food_listings` | `Department` | Convert to category dtype | 1,000 | - | 6 distinct levels |
| 40 | `C-01` | `food_listings` | `Temperature_Regime` | Convert to category dtype | 1,000 | - | 3 distinct levels |
| 41 | `C-01` | `food_listings` | `Food_Type` | Convert to category dtype | 1,000 | - | 3 distinct levels |
| 42 | `C-01` | `food_listings` | `Meal_Type` | Convert to category dtype | 1,000 | - | 4 distinct levels |
| 43 | `C-01` | `claims` | `Claim_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 44 | `C-01` | `claims` | `Food_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 45 | `C-01` | `claims` | `Receiver_ID` | Coerce to Int64 | 1,000 | - | All values parsed |
| 46 | `C-03` | `claims` | `Status` | Strip leading/trailing whitespace | 0 | - | No defects found |
| 47 | `C-02` | `claims` | `Timestamp` | Parse to datetime against explicit formats | 1,000 | - | 0 unparsed. Format mix - %m-%d-%Y %H:%M: 567 rows; %m/%d/%Y %H:%M: 433 rows |
| 48 | `C-02` | `claims` | `Order_Timestamp` | Derive calendar parts (Order_Date_Key, day, week, weekend) | 1,000 | - | Range 2025-03-01 to 2025-03-21 |
| 49 | `C-10` | `claims` | `Status` | Derive Is_Fulfilled / Is_Lost / Is_Open | 1,000 | A-06 | 339 fulfilled, 336 lost, 325 open |
| 50 | `C-01` | `claims` | `Status` | Convert to category dtype | 1,000 | - | 3 distinct levels |
| 51 | `C-11` | `claims` | `Is_Post_Expiry_Order` | Flag orders raised against already-expired stock | 38 | SEM-04 | 38 orders up to 5 days past expiry. Retained and flagged - the count is the business finding. |
| 52 | `C-11` | `food_listings` | `Is_Dead_Stock` | Flag batches with no orders against them | 353 | SEM-05 | 353 batches (35.3%) holding 9,160 units. The core waste signal, not a data defect. |
| 53 | `C-11` | `providers` | `Is_Inactive_Supplier` | Flag unreferenced providers records | 363 | - | 363 of 1000 (36.3%) never referenced |
| 54 | `C-11` | `receivers` | `Is_Dormant_Customer` | Flag unreferenced receivers records | 376 | - | 376 of 1000 (37.6%) never referenced |

---

## 4. What cleaning did *not* do

| Not done | Why |
|---|---|
| Impute missing values | There are none. 100% completeness across all 25 columns. |
| Remove duplicates | There are none. Zero duplicate rows in all four tables. |
| Drop outliers | `Quantity` has zero values outside the 1.5xIQR fence; the range 1-50 is operationally plausible. |
| Filter post-expiry orders | The 38 rows are a quality-leakage KPI, not dirt. |
| Filter unclaimed batches | The 353 rows are the primary waste signal. |
| Resolve receiver geography | It cannot be resolved from this data. Declared as limitation L-03 instead. |

Claiming any of these would be fabricating work the data did not require. The honest statement is that this source needed retyping, reformatting and enrichment - not repair.
