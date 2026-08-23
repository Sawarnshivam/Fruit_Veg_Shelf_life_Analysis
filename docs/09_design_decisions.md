# Design Decisions

The choices worth defending, and what the alternative would have cost.

---

## D-01 · Read raw data as text, not with inferred types

**Alternative:** let pandas infer types at read time.

**Why not.** `claims.Timestamp` mixes `%m-%d-%Y` (567 rows) and `%m/%d/%Y` (433).
Inference resolves ambiguous values row by row, so part of the column is read
month-first and part day-first. Orders move by up to eleven months and every
downstream check stays green — row counts, null counts and referential integrity
all pass. Reading as text means the profiler sees storage reality and the
cleaning layer parses against declared formats with a zero-unparsed assertion.

---

## D-02 · Flag, never filter

**Alternative:** drop the anomalous rows during cleaning.

**Why not.** The anomalies *are* the deliverable. 353 batches with no orders is
the largest value leak in the model; 38 post-expiry orders are a quality-leakage
KPI. Filtering them would delete the signal the platform exists to measure —
and it would flatter the platform's own numbers, because waste rate improves
when you delete the wasted stock.

Enforced by two assertions that refuse to write output if any rule changed a row
count.

---

## D-03 · Even allocation of batch quantity across orders

**Alternative:** weight allocation by customer size or order recency.

**Why not.** Any weighting needs an order-size distribution the source does not
contain, so the weights would be invented rather than measured. Even division is
the only rule available that adds no information.

**Its limits, stated plainly:** batch-level totals are robust, because
allocations always sum to `Quantity` regardless of how orders are really
distributed. Per-order and per-customer figures are not — they assume every
order against a batch is the same size. This is why the dashboards lead with
category and supplier comparisons rather than order-level detail.

---

## D-04 · Derive intake date from shelf life

**Alternative:** assume all stock arrived on the same date, or skip inventory
age entirely.

**Why not.** A single intake date would make age a constant, which is useless. A
missing age would remove freshness, waste risk and the whole shelf-life family.
Deriving `Intake_Date = Expiry_Date − Shelf_Life_Days` makes shelf life the one
lever controlling that entire family, so it can be challenged in one place.

---

## D-05 · Supply-side geography is authoritative

**Alternative:** use receiver city as the fulfilment location.

**Why not.** Receiver city overlaps supplier city on 5.7% of records. Taken
literally, 94.3% of orders cross a city boundary — impossible in a ten-minute
delivery model. Supplier city and listing location agree on 1,000 of 1,000 rows,
so the supply side is internally consistent and the demand side is not.

Receiver city is renamed `Stated_City` to signal it is descriptive, and no
dark-store assignment is derived from it. A test asserts `Dark_Store` does not
exist on the customer table.

---

## D-06 · `hashlib`, not `hash()`, for geography assignment

**Alternative:** Python's built-in `hash()`.

**Why not.** `hash()` is salted per process. Cities would be assigned to
different zones on every run, so every regional number would change between
executions with no code change — a bug that is close to invisible and would
destroy trust in the entire report the first time someone noticed. `hashlib.md5`
is stable across processes, machines and Python versions. A test pins a known
city to a known zone.

---

## D-07 · Two fact tables, never joined directly

**Alternative:** one flat table joining batches to orders.

**Why not.** The grains differ. Flattening repeats `Quantity` once per order
line, so a 50-unit batch with 3 orders reports 150 units of stock. Two facts at
their natural grains, compared through conformed dimensions, is the standard
answer and the correct one.

---

## D-08 · Star schema, not snowflake

**Alternative:** normalise `dim_product` and `dim_location`.

**Why not.** At ten product rows the storage saving is measured in kilobytes,
while the cost — an extra join on every query and an extra relationship hop in
the Power BI model — is paid by every user on every query. The hierarchies are
kept as columns inside the flat dimension, which gives drill-down without the
join cost.

---

## D-09 · Safety stock capped by shelf life

**Alternative:** the textbook `z × σ × √L` formula alone.

**Why not.** The formula knows nothing about expiry. For a volatile two-day
product it will happily recommend a twelve-day buffer, converting a stock-out
problem into a waste problem. The cap `daily demand × shelf life` is the binding
constraint for every perishable category, and the model records whether it bound.

---

## D-10 · Business Health Score is a composite

**Alternative:** report waste rate as the headline number.

**Why not.** Waste can be driven to zero by understocking and fill rate to 100%
by overstocking. Any single metric rewards exactly the behaviour the business
does not want. The composite prices both sides plus freshness and supplier
quality, so it cannot be gamed by trading one against another. A test asserts
that zero waste bought with zero fill rate scores below 75.

---

## D-11 · Declare unsupported metrics rather than omitting them

**Alternative:** leave 30-day rolling, MoM and seasonality out of the catalogue.

**Why not.** Omission is indistinguishable from oversight. Someone would add
them back without the guard, and a 21-day average would ship under a 30-day
label. Defining them and marking them unsupported states the constraint on the
canvas, keeps the catalogue complete, and leaves the code path ready for when
longer history arrives.

---

## D-12 · Every modelled money value is prefixed `Estimated_`

**Alternative:** name them naturally and note the caveat in documentation.

**Why not.** Documentation is not read at the moment a number is acted on. The
prefix travels with the value through the feature tables, the SQL views, the
Excel workbook and the DAX measures, so there is no path by which a modelled
rupee reaches a decision-maker looking like a recorded one. A test asserts every
currency-unit KPI carries the flag.

---

## D-13 · Zero-effect cleaning rules still log

**Alternative:** log only the rules that changed something.

**Why not.** "We checked for whitespace defects and found none" is a finding. A
report that omits nil results makes a check that ran indistinguishable from a
check that never existed — which is precisely the ambiguity an audit log exists
to remove. Fourteen of the 54 rules report zero, and they are listed.

---

## D-14 · Re-verify redundancy at runtime before dropping a column

**Alternative:** trust the Phase 1 measurement that `Provider_Type` matches.

**Why not.** A future extract could drift. Dropping a column that has started to
disagree would destroy the only evidence that anything broke. The check re-runs
on every execution and raises rather than dropping.
