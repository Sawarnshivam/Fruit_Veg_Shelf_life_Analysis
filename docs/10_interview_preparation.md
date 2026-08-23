# Interview Preparation

Questions a hiring manager for an analytics, MIS, BA or supply-chain role would
actually ask about this project, with answers grounded in what was built.

The strongest answers here are the ones where the honest response is "the data
couldn't support that, so I didn't do it." Those are the ones that separate an
analyst from someone who produces charts.

---

## 1. Technical questions (30)

### Data profiling & quality

**1. Walk me through how you profiled this data.**
Two passes. Structural first: per-column completeness, cardinality, candidate
keys, format signatures, IQR outliers, plus cross-table referential integrity.
That told me the source is immaculate — zero nulls, zero duplicates, four unique
PKs, zero orphan keys.

Then a semantic pass, which is the one that mattered: is this data *fit for the
question*? That surfaced eight findings, three of them critical — no order
quantity, no price data, and only 21 days of history. A purely structural
profile would have declared this dataset perfect and I'd have built the wrong
thing.

**2. What is format-signature analysis and why use it?**
Mask digits to `#` and letters to `@`. `03-05-2025 05:26` becomes
`##-##-#### ##:##`. A thousand messy strings collapse to a handful of shapes, so
mixed encodings are obvious instead of needing you to spot them by eye.

It found two date formats in `Timestamp` and 25 phone formats in `Contact`. It
also needed tuning — it initially flagged `Completed` vs `Pending` as
inconsistent because they differ in length. I restricted it to columns that are
digit-bearing and *templated* (many values drawn from few shapes), which cleanly
separates phone numbers from free-text addresses.

**3. The source had no nulls and no duplicates. What did you actually clean?**
I refused to invent a null-handling exercise. What the data genuinely needed was
type coercion, format standardisation, semantic validation and building the
business context the source lacks — 12 rule families, 54 applications.

The honest framing is a strength in an interview, not a weakness. Claiming I
imputed missing values would be fabricating work, and anyone who opened the
profiling report would see the completeness column read 100% everywhere.

**4. How did you handle the mixed date formats?**
Parsed against an ordered list of declared formats, then asserted zero unparsed.
Critically, I *proved* the month-first reading rather than assuming US
convention: across 1,000 rows the first component never exceeds 3 while the
second exceeds 12 on 434 rows. Only month-first is arithmetically consistent.

**5. Why is inferred date parsing dangerous here?**
Because it fails silently. `pd.to_datetime` resolves ambiguous values
independently, so part of the column reads month-first and part day-first.
Orders move by up to eleven months, and row counts, null counts and integrity
checks all stay green. There is no downstream check that would catch it.

**6. Why read every column as a string?**
Type inference is a cleaning decision. Made at read time it hides the defects
profiling exists to find. Reading as text means the profiler sees exactly what is
stored, and coercion becomes an explicit, logged, testable step.

**7. What's a candidate key versus a primary key?**
A candidate key is *syntactically* unique and complete. A primary key is a
candidate key that is also semantically stable. `providers.Address` is unique
across 1,000 rows, so it is a candidate key — but it is unique by accident, not
by design. The profiler distinguishes them and says "do not key on it".

**8. You found 38 orders against expired stock. Why keep them?**
Because either expired stock reached customers — a food-safety and quality-cost
exposure — or the two date columns run on different clocks. The data cannot
distinguish those, and both readings matter. Dropping them would delete a
quality KPI and quietly improve my own numbers. They are flagged, excluded from
freshness-at-fulfilment averages, and reported as a named metric.

**9. How do you distinguish a data defect from a business finding?**
An orphan foreign key is a defect: the model is broken. A parent row with no
children is a finding: the business has dead stock. My integrity checker reports
them in separate fields for exactly that reason. Conflating them leads to
"cleaning" away 35% of the dataset.

**10. What made you re-verify the redundant columns at runtime?**
Phase 1 measured `Provider_Type` matching the supplier dimension on 1,000 of
1,000 rows, which is what licensed dropping it. But a future extract could drift,
and dropping a column that has started to disagree destroys the only evidence
something broke. The check re-runs every execution and raises rather than
dropping.

### Feature engineering

**11. The claims table has no quantity. How did you compute fill rate?**
An explicit allocation rule (A-16): batch quantity divided evenly across the
order lines raised against it, with Completed consuming stock, Pending reserving
it and Cancelled releasing it.

**12. Why even division rather than something weighted?**
Any weighting needs an order-size distribution the source doesn't have, so the
weights would be invented. Even division adds no information that isn't there.

**13. What are the limits of that rule?**
Batch-level totals are robust — allocations always sum to `Quantity` regardless
of how orders are really distributed, and I assert that invariant in code and in
tests. Per-order and per-customer figures are not robust: they assume every
order against a batch is the same size. That's why the dashboards lead with
category and supplier comparisons rather than order-level detail.

**14. Why is freshness a percentage rather than days remaining?**
Because raw days aren't comparable across categories. A salad with 1 of 2 days
left and rice with 90 of 180 are both at 50% of life — the same urgency. Ranking
them by days would say the rice is fine and the salad is critical, which would
send stock to the bin.

**15. Explain your waste risk score.**
Weighted composite: 50% time pressure, 30% unsold share, 20% perishability. The
weights are a judgement, stated in the code rather than buried. It is a triage
*ordering*, not a probability — its job is to tell an ops lead which pallet to
walk to first.

**16. Walk me through ABC and XYZ.**
ABC is Pareto on cumulative revenue: A ≤70%, B ≤90%, C the rest. XYZ is
coefficient of variation of daily demand: X <0.5, Y <1.0, Z above.

Crossing them is what makes it actionable. AX — high value, predictable — plan
tightly with minimal buffer. AZ — high value, erratic — this is where safety
stock earns its cost. CZ — low value, unpredictable — a delisting conversation.
Neither dimension alone tells a planner what to do.

**17. You found a bug in your ABC logic. What was it?**
I classified on cumulative share *including* each item, so any category that
alone exceeded 70% was demoted to B — the single largest contributor, the one
that most needs A treatment. Correct behaviour tests the cumulative share
*preceding* the item. A test I wrote caught it.

**18. How did you compute safety stock?**
`z × σ × √L` at a 95% service level, then capped by `daily demand × shelf life`.

**19. Why the cap?**
Because the textbook formula knows nothing about expiry. For a volatile two-day
product it will recommend a twelve-day buffer, which converts a stock-out
problem into a waste problem. The cap is the binding constraint for every
perishable category, and I record whether it bound.

**20. Why is Business Health Score a composite?**
Because a single metric is gameable. Waste goes to zero by understocking; fill
rate hits 100% by overstocking. Either headline rewards exactly the wrong
behaviour. The composite weights fill rate 30, inverse waste 30, freshness 20
and supplier quality 20, so you cannot win it by sacrificing one dimension. I
have a test asserting that zero waste bought with zero fill rate scores below 75.

### Engineering

**21. How is the project structured?**
Layered, one direction: config → utils → ingestion → cleaning → features →
{database, analytics} → reporting. Dependencies run strictly downward. When the
cleaning layer needed date parsing that lived in `ingestion.semantics`, I moved
it to `utils.date_utils` rather than importing upward.

**22. Where do business rules live?**
One module, `config/settings.py`, every constant under a numbered assumption
(A-01…A-17). Changing a price is a one-line edit and a re-run. No magic numbers
anywhere else.

**23. What does your pipeline do on bad data?**
Stops. A key that won't parse raises rather than becoming NaN — a null key
silently vanishes at the next join with nothing in any log. Same for unparseable
dates, unmapped categories, drifted columns, changed row counts and broken
allocation invariants.

**24. How do you test analytics code?**
Two families. Behavioural tests pin invariants: allocation conserves quantity, no
rows lost, geography deterministic. Regression tests pin the measured facts of
this source: 1,000 rows per table, 38 post-expiry orders, 353 dead-stock
batches. If a refresh changes those, the documented findings are stale and the
tests are the alarm.

**25. Which test do you value most?**
The reconciliation test that asserts the SQL view and the Python module compute
Business Health Score identically. Two implementations of one KPI is precisely
how a dashboard and a report end up disagreeing in front of an executive.

**26. Why hashlib rather than hash()?**
`hash()` is salted per process, so city-to-zone assignment would change on every
run and every regional number with it — with no code change to point at. Nearly
invisible, and it would destroy trust in the whole report. A test pins a known
city to a known zone.

**27. How do you keep documentation from going stale?**
Generate it. The profiling report, cleaning audit, SQL catalogue and KPI
catalogue are all emitted by scripts. The KPI catalogue is rendered from the
same objects that compute the values, so a definition and its documentation are
literally the same thing.

**28. How do you know your 57 SQL queries work?**
A script executes every one against the built database and exits non-zero if any
fails or returns no rows. SQL that was never run isn't a deliverable. A test
runs the same check.

**29. What's in your data-quality monitor?**
Six integrity checks run after every load — orphan order lines, batches with no
supplier, fulfilled units exceeding stock held, negative inventory, out-of-range
scores, order dates outside the observation window. All must return zero.

**30. What would you do differently with more time?**
Incremental loading instead of full rebuild; a proper great-expectations style
contract on the raw layer; and dbt for the SQL transformations, which would give
lineage and testing for free rather than my hand-rolled runner.

---

## 2. Business questions (20)

**1. What is this project actually for?**
Making the waste-versus-availability trade-off in fresh produce measurable and
attributable, so a category manager can act on it instead of relying on instinct.

**2. Why is fresh produce the hardest category?**
Shortest shelf life, thinnest margins, most volatile demand, and it's the
category customers judge the brand on. A batch that misses its window is a 100%
loss — no markdown is deep enough. And a stock-out doesn't just lose one basket;
in a category people buy several times a week it teaches them to open a
competitor's app.

**3. What's the single biggest finding?**
35% of inventory batches were never ordered against at all. 353 of 1,000. That's
the largest value leak in the model, and it is a buying problem, not a demand
problem.

**4. Waste is 27% and fill rate is 34%. What does that tell you?**
That both sides are failing simultaneously, which rules out the easy diagnosis.
If waste were high and fill rate high, you'd say over-buying. If both were low,
under-buying. Both bad at once points at allocation — the right total volume in
the wrong places — which is why the dashboards break it out by category, supplier
and dark store.

**5. Where would you start?**
The quadrant chart. Bakery and Fresh Vegetables manage both sides well; Seafood
and Poultry have the worst waste per unit. Seafood at ₹220 a unit means each
wasted unit costs nine times a vegetable unit — so I'd start there on value at
risk, not on volume.

**6. How would you reduce waste without hurting availability?**
Not with a blanket cut. Use the ABC/XYZ matrix: tighten buying on CZ items where
both value and predictability are low, and hold buffer only on AZ items where
the value justifies the risk. Then markdown discipline on the near-expiry queue,
which is value still recoverable rather than already lost.

**7. Why separate waste already realised from waste at risk?**
Because they need different actions and different owners. Realised waste is a
write-off — sunk, a compliance step. At-risk stock is a markdown decision, still
recoverable. Reporting one number hides which of those you're looking at.

**8. How do you rank suppliers?**
A composite: 35% sell-through, 30% waste avoidance, 20% fulfilment, 15%
freshness. All outcome-based, because the source has no service-level fields.

**9. Why not just rank on delivery punctuality?**
Because a supplier whose stock consistently expires unsold destroys margin just
as surely as one who delivers late, and no punctuality metric would ever show
it. Outcomes catch both.

**10. Why are inactive suppliers unscored rather than scored zero?**
They have no outcomes to be judged on. Scoring them zero would rank them
alongside genuinely poor performers and would drag the network average down with
suppliers who simply never traded. NULL is the honest value.

**11. 36% of suppliers never listed anything. Is that a problem?**
It's onboarding cost with no return. Whether it's a problem depends on whether
they were onboarded for optionality or expected to trade. Either way it's a
number worth putting in front of the person who owns supplier acquisition.

**12. What would you tell the category manager tomorrow morning?**
Three things: 339 batches are already expired and need writing off today; Seafood
and Poultry carry the worst waste per unit and are where the money is; and 35% of
what we bought never sold at all, which is a buying accuracy problem rather than
a demand problem.

**13. How would you measure whether an intervention worked?**
Business Health Score, because it can't be gamed by fixing one dimension at the
expense of another. Then the components underneath to see *how* it moved.

**14. Your health score is 47.8. Is that bad?**
It's in the "Critical" band, and yes — but the honest caveat is that it's one
21-day snapshot with no baseline. The score's value is as a tracking number, not
as a verdict on a single reading.

**15. Why is seasonality missing?**
Because 21 days of data cannot support it. Seasonality needs at least two full
cycles. I defined the metric, marked it unsupported and made the report say so,
rather than drawing a curve through three weeks of noise.

**16. A stakeholder insists on that seasonality chart. What do you do?**
Show them the arithmetic: one partial month, one year, zero complete 30-day
windows. Then offer what the data does support — day-part patterns and weekday
effects, which are real. If they still want it, the answer is to get more
history, not to draw the chart.

**17. How confident are you in the rupee figures?**
Confident in the *relative* comparison, not the absolute. A proportional error in
the price master cancels out of any ranking, so "Seafood wastes more value than
Vegetables" is solid. The headline total is only as good as the assumed prices,
which is why every such field is prefixed `Estimated_` and the dashboards lead
with contribution share.

**18. Who uses this and for what decision?**
Category manager — what to stock and how deep. Supply planner — what to order
today. Dark-store lead — what to mark down or write off this shift. Supplier
quality manager — who to grow or exit. Business head — where to focus the week.
Every KPI names an owner, because a metric nobody owns is a metric nobody acts on.

**19. What's the ROI of this project?**
On the modelled numbers, waste cost is ₹426k against ₹415k of revenue. Even a
10% reduction in dead stock is material against that. But I'd present it as
"here is what's measurable and what it would take to move it" rather than a
guaranteed saving — I don't have the pricing accuracy to promise a number.

**20. What are the limits of this analysis?**
Four, all documented: 21 days of history rules out anything seasonal; no price
data means every financial figure is modelled; no order quantity means fulfilled
volume is allocated rather than measured; and receiver geography doesn't
reconcile, so no cross-city analysis is possible.

---

## 3. SQL questions (15)

**1. Why two fact tables instead of one flat table?**
Different grains. Flattening repeats batch `Quantity` once per order line, so a
50-unit batch with 3 orders reports 150 units. They share conformed dimensions
and are never joined directly for aggregation.

**2. Write a query for the top 5 categories by waste with cumulative share.**
```sql
WITH category_waste AS (
    SELECT p.category, SUM(b.estimated_waste_cost) AS waste_cost
    FROM fact_inventory_batch b
    JOIN dim_product p ON p.product_key = b.product_key
    GROUP BY p.category
)
SELECT category, waste_cost,
       ROUND(100.0 * SUM(waste_cost) OVER (ORDER BY waste_cost DESC)
             / SUM(waste_cost) OVER (), 2) AS cumulative_pct
FROM category_waste
ORDER BY waste_cost DESC
LIMIT 5;
```

**3. Difference between RANK, DENSE_RANK and ROW_NUMBER?**
On ties: `RANK` skips (1,2,2,4), `DENSE_RANK` doesn't (1,2,2,3), `ROW_NUMBER`
never ties (1,2,3,4). For a supplier leaderboard I use `DENSE_RANK` — two
suppliers on the same score should share a rank without creating a gap.

**4. How do you compute a rolling 7-day average?**
```sql
AVG(quantity_ordered) OVER (
    ORDER BY full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
)
```
With a guard: I null it until seven full days exist behind the row. A two-day
average under a seven-day label is worse than no number.

**5. Why `ROWS` rather than `RANGE`?**
`ROWS` counts physical rows; `RANGE` groups by value. With a gap-filled daily
series they agree, but `ROWS` is explicit about the intent and doesn't change
behaviour if duplicate dates ever appear.

**6. When would you use a CTE over a subquery?**
Readability, and when the same intermediate result is needed more than once. My
Pareto queries build the aggregate in a CTE and then window over it — as a
subquery it would need repeating.

**7. LAG and LEAD — give an example from this project.**
Day-over-day demand change: `LAG` for yesterday to compute the delta, `LEAD` for
tomorrow so a reader can see whether a spike reverted.

**8. What does `SUM(...) OVER ()` with an empty window do?**
Totals the whole partition, so you can compute a percentage of total on the same
row without a self-join. I use it for `pct_of_batches` throughout.

**9. Why `NULLIF` in your denominators?**
`NULLIF(x, 0)` turns a zero denominator into NULL, so the division yields NULL
rather than an error or infinity. NULL propagates honestly; zero would read as
"the rate is zero", which is a different claim.

**10. How do you find orphaned records?**
`LEFT JOIN` the parent and filter `WHERE parent.key IS NULL`. It's the third
check in my `data_quality_monitor` query, which runs after every load and must
return zero.

**11. Which indexes did you create and why?**
Every foreign key (SQLite doesn't create them automatically), plus
`expiry_date_key` and `order_timestamp` for range scans, plus partial indexes on
`is_dead_stock` and `requires_action` — those filter to a small subset and are
hit by the operational dashboards constantly.

**12. What's a partial index?**
An index with a `WHERE` clause, covering only rows matching a predicate. My
`is_dead_stock = 1` index covers 353 rows instead of 1,000 — smaller, faster,
and it's exactly the population the waste dashboard queries.

**13. How do you compute percentiles?**
`NTILE(n) OVER (ORDER BY column)`. I use `NTILE(4)` for freshness quartiles per
category and `NTILE(10)` for supplier quality deciles. Deciles show shape; a mean
would hide whether the supply base splits into two groups.

**14. What constraints did you put in the schema?**
Business rules, not just types: `quantity_fulfilled <= quantity_units` because
stock can't be sold twice; `is_fulfilled + is_lost + is_open = 1` so an order
can't be two things; `unit_cost <= unit_price` to catch an inverted price
master. Tests assert each one actually rejects the bad row.

**15. Star or snowflake, and why?**
Star. At ten product rows the normalisation saves kilobytes while costing an
extra join on every query and an extra hop in the Power BI model. Hierarchies
stay as columns inside the flat dimension, so drill-down works without the join.

---

## 4. Power BI questions (15)

**1. How is your model structured?**
Star. Two fact tables, four dimensions, a dedicated `_Measures` table, all
relationships single-direction many-to-one.

**2. Why single-direction relationships?**
Bi-directional filtering creates ambiguous filter paths that resolve differently
depending on evaluation order. Where cross-filtering is genuinely needed I use
`CROSSFILTER()` scoped to the one measure that needs it.

**3. You have two date relationships. How does that work?**
Only one can be active — order date, since most analysis is "what happened
today". The expiry-date relationship is inactive and activated explicitly with
`USERELATIONSHIP()` inside the measures that need it.

**4. DIVIDE versus the `/` operator?**
`DIVIDE` takes a third argument returned on a zero denominator, and it's
optimised for the case. `/` produces infinity symbols across the report.

**5. Calculated column or measure — how do you choose?**
A column if the value belongs to the row and you need it on an axis or a slicer;
a measure if it aggregates. And before either: can it be computed upstream? A
DAX calculated column is stored uncompressed and evaluated at refresh, so most
of my derived fields are computed in Python where they compress in VertiPaq.

**6. What is row context versus filter context?**
Row context is the current row during a column or iterator evaluation. Filter
context is the set of filters applied by slicers, visuals and `CALCULATE`.
`CALCULATE` is what converts one to the other via context transition.

**7. Explain your rolling 7-day measure.**
`DATESINPERIOD` over the last 7 days with `AVERAGEX` across the dates. The
important part is the guard: it compares the window start against the first
observed date and returns BLANK until a full window exists.

**8. What does your rolling 30-day measure return?**
BLANK, with a companion text measure rendering "Insufficient history (21 days
observed, 30 needed)". I specified the tile rather than omitting it, so nobody
adds it back without the guard.

**9. Why does the model have an empty `_Measures` table?**
Navigability. Without it, measures scatter across whichever table they were
created on and the field list becomes unusable. It's convention, not performance.

**10. How do bookmarks work, and what's the common trap?**
They capture visual state. The trap is leaving *Data* ticked on a display-only
bookmark — it then silently reapplies whatever filters were active when it was
saved. That's the number one cause of "the report shows wrong numbers when I
click the button". Display-only bookmarks get Data unticked.

**11. Bookmarks or field parameters for switching measures?**
Field parameters. One visual with five options beats five stacked visuals with a
z-order to maintain and five bookmarks to keep in sync.

**12. How do you set up drill-through?**
Enable it on the target page and add the drill-through field. I drill from
category on the executive page to a category detail page, with a Back button and
filters retained.

**13. Three performance optimisations you applied.**
Derived columns computed in Python rather than DAX so they compress; only needed
columns imported, since every column costs memory on every query and text
compresses worst; and `Auto date/time` disabled — it silently creates a hidden
date table per date column.

**14. How do you make a report accessible?**
Status colour never travels alone — always with an icon or label. Alt text on
every visual, explicit tab order, and a palette validated for colour-vision
deficiency: worst adjacent-pair separation ΔE 9.1 against a threshold of 8.

**15. When is a dual-axis chart acceptable?**
Almost never — the crossover point becomes an artefact of the scaling choice
rather than anything in the data. I have exactly one in the whole report: the
Pareto on the waste page, where count and cumulative percentage belong together
by definition and the percentage axis is bounded 0–100 rather than arbitrarily
rescaled.

---

## 5. Excel questions (10)

**1. Power Query or formulas for data prep?**
Power Query. It's repeatable, refreshable and auditable. A formula chain across
a sheet is none of those and breaks the moment someone inserts a row.

**2. How do you make a workbook portable?**
Parameterise the path. I hold the export folder in a named cell and reference it
from every query, so the workbook moves between machines without editing each
query.

**3. XLOOKUP versus INDEX/MATCH?**
XLOOKUP is cleaner, handles a not-found default natively and searches in either
direction. INDEX/MATCH is the compatible fallback for older Excel. I document
both — you can't assume the audience's version.

**4. Why is VLOOKUP a problem?**
It can only search rightward and it breaks silently when a column is inserted,
because the column index is positional. INDEX/MATCH and XLOOKUP reference
columns by identity.

**5. SUMIFS versus SUMPRODUCT?**
SUMIFS is faster and more readable for straightforward criteria. SUMPRODUCT is
for conditions SUMIFS can't express — array logic, OR across columns.

**6. What is Power Pivot for?**
A proper data model inside Excel: multiple related tables, DAX measures, and no
duplicating data with lookups. It's the same VertiPaq engine as Power BI.

**7. How do you connect one slicer to multiple pivots?**
Slicer → Report Connections, then tick every pivot it should drive. Missing this
is the classic bug — half the page stops responding and the dashboard looks
broken.

**8. Which conditional formatting mistake do you see most?**
Applying the same colour scale to metrics that run in opposite directions. High
freshness is good; high waste is bad. One scale across both inverts the meaning
of half the sheet.

**9. How do you build a dynamic title?**
Concatenate the filter selection into a cell:
`="Performance — " & IF($B$3="", "all categories", $B$3)`. Without it a
screenshot of a filtered dashboard is ambiguous about what it shows.

**10. How do you keep a workbook fast?**
Load queries as connection-only plus data model rather than to sheets, avoid
volatile functions (`OFFSET`, `INDIRECT`, `NOW`) in large ranges, and aggregate
upstream — my category sheet is 10 rows because the aggregation happened in
Python.

---

## 6. Behavioural questions (STAR)

### "Tell me about a time you found a significant problem in data."

**Situation.** Profiling the source for FreshIQ, everything structural came back
clean — no nulls, no duplicates, perfect referential integrity.

**Task.** Confirm it was ready to build on.

**Action.** I ran a second pass asking whether the data was fit for the
*questions*, not just well-formed. It found the order table has no quantity
column, no table has a price, and the whole dataset spans 21 days. I graded each
by severity with its implication and a resolution, and traced each one to a
numbered assumption or a declared limitation.

**Result.** Three critical findings that would otherwise have surfaced halfway
through building the dashboards. The 21-day finding changed the KPI design
entirely — three metrics are now defined but explicitly unsupported instead of
quietly wrong.

**Reflection.** The structural profile said "perfect". A less careful pass would
have built a seasonality page on three weeks of data.

---

### "Tell me about a time you pushed back on a requirement."

**Situation.** The brief asked for seasonality indicators, 30-day rolling demand
and demand growth.

**Task.** Deliver the analysis, or explain why not.

**Action.** I showed the arithmetic: 21 days gives zero complete 30-day windows,
one partial month and one year — no seasonal cycle at all. Rather than dropping
the requirement I implemented the code paths, marked them unsupported with the
reason, and made the report render "Insufficient history (21 days observed, 30
needed)". I also delivered what the data *does* support — day-part and weekday
patterns.

**Result.** The requirement is visibly addressed rather than silently missing,
the constraint is stated on the dashboard rather than in a document, and the
code will populate automatically when longer history arrives.

**Reflection.** Refusing to build something is only a good answer if you also
show what you built instead.

---

### "Tell me about a mistake you made."

**Situation.** Building the fill-rate-versus-waste quadrant chart.

**Task.** Show which categories manage both sides of the trade-off.

**Action.** I rendered it and looked at it, and found I'd labelled the corners
backwards — the low-waste, high-service corner was labelled "worst". The colour
validator had passed it because colour wasn't the problem. I fixed it by moving
direction onto the axis labels, where it can't drift toward whichever corner
happens to be empty.

**Result.** Corrected before it shipped. It also changed my habit: I now render
and view every chart rather than trusting that correct code means a correct
chart.

**Reflection.** An automated check validates what it was built to validate. It
said nothing about whether the annotation was true.

---

### "Tell me about a time you had to make an assumption."

**Situation.** No order quantity anywhere in the source, but fill rate,
turnover, revenue and waste cost all depend on it.

**Task.** Produce those metrics without inventing data.

**Action.** I defined an explicit allocation rule — batch quantity split evenly
across its orders — gave it a number (A-16), put it in one config module,
implemented it in one function, and asserted the invariant that allocations
always sum back to batch quantity. I documented exactly what it makes robust
(batch totals) and what it doesn't (per-order figures).

**Result.** Every dependent metric became computable, and any reviewer can find
the rule, challenge it and change it in one place.

**Reflection.** The alternative — quietly assuming one order equals one unit —
would have produced the same charts with none of the traceability.

---

## 7. Hiring manager discussion points

Things worth steering the conversation toward.

**The honesty story is the differentiator.** Most portfolio projects would have
filled the price and quantity gaps silently and produced a prettier dashboard.
This one names every gap, closes what can be closed with a numbered assumption,
and declares what can't. The `Estimated_` prefix travelling all the way through
to the DAX measures is the concrete evidence of that discipline.

**Findings are earned, not assumed.** Month-first date parsing is proven from
the data. Dropping the redundant columns is licensed by a measured 0/1000
mismatch, re-verified at runtime. Neither is a convention I inherited.

**The tests encode judgement, not just correctness.** Every KPI must name an
owner and justify itself; every currency metric must be flagged as modelled;
three specific metrics can never be published. Those tests caught real problems —
an off-by-one in ABC classification, three justifications too thin to be useful.

**Two implementations reconcile.** SQL and Python compute the health score
identically, asserted by a test. That's the bug that otherwise surfaces in a
meeting when two people quote different numbers.

**Everything runs.** 57 SQL queries executed on every build, 187 tests, six
pipeline stages, `make pipeline` end to end. Nothing here is a screenshot of
something that worked once.

**What I'd do next.** dbt for the SQL layer to get lineage and testing for free;
incremental rather than full rebuild; a formal data contract on the raw layer;
and a genuine forecast once there's enough history to validate one.
