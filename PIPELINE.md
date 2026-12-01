# ETL Pipeline: Olist Sales Performance

How the project's derived artifacts are built from the raw Olist data, and how
to rebuild them. The pipeline is `prep.py` (the project's one-file builder);
`src/etl_pipeline.py` is a thin wrapper that runs it in a scratch copy and
compares the result with the committed files, it does not rewrite the pipeline.

## Source → extract → transform → load

| Stage | What happens | Code |
|---|---|---|
| Source | Brazilian E-Commerce Public Dataset by Olist (Kaggle, CC BY-NC-SA 4.0), downloaded from a public GitHub mirror and verified table by table against the canonical Kaggle release | `data/*.csv` |
| Extract | Read the eight raw tables the pipeline uses: orders (99,441), order items (112,650), order payments (103,886), order reviews (99,224), customers (99,441), sellers (3,095), products (32,951), product-category translation (71). The geolocation table (1,000,163 ZIP-prefix rows) is shipped in `data/` for completeness but is **not** read and is not part of the star schema. | `prep.py` (top) |
| Transform | Translate product categories from Portuguese to English (`unknown` where the source has none; 610 products); merge customers into orders; derive DeliveryDays, EstimatedDays and the IsLate flag; per-order ItemCount, ItemRevenue, FreightTotal and PaymentTotal; build the star schema and the web aggregates (below). | `prep.py` |
| Load | Write the 8 star-schema CSVs, `dashboard/data.json` and `stats_report.txt`. The `rfm` key in `data.json` is appended afterwards by `hidden_files/sales-rfm.py`, which recomputes the RFM segments and asserts them against `paper/analysis_results.json`. | `prep.py` + `sales-rfm.py` |

## Verified row counts

| Table | Rows | Grain / note |
|---|---|---|
| DimDate | 774 | day grain, 2016-09-04 → 2018-10-17 |
| DimCustomer | 99,441 | one row per customer_id |
| DimSeller | 3,095 | one row per seller_id |
| DimProduct | 32,951 | one row per product_id, 74 categories |
| DimState | 27 | Brazilian states, 5 regions |
| FactOrders | 99,441 | one row per order, **all** statuses |
| FactOrderItems | 112,650 | one row per order item |
| FactPayments | 103,886 | one row per payment |
| **Fact total** | **315,977** | |

## Transform rules (verified)

- **Delivered scope.** Every sales figure uses delivered orders only: 96,478 of
  99,441 (97.0%). The facts keep **all** rows with an `OrderStatus` column, so
  canceled and in-flight analysis stays possible; the scope is applied in the
  measures, not by deleting rows.
- **Time.** MonthIdx 0 = 2016-09; the delivered view runs 24 months, Sep 2016 –
  Aug 2018. 2016 is a stub year (Sep–Dec, 267 delivered orders) with a
  near-empty November, a known gap in the source kept as-is.
- **Money.** Item revenue is item price only; freight is tracked separately
  (R$2,198,276, 16.6% on top of item revenue). Money is rounded to 2 dp in
  the facts and in `data.json`. Payments across delivered orders total
  R$15,422,462, reconciling with items + freight to within 0.02%.
- **Reviews.** Review score per order is the mean of its review rows (543 orders
  carry two rows). 95,832 delivered orders have a review.
- **Categories.** Web cells bucket items into the top 12 categories by revenue
  plus `Other`; an order with items in several categories counts once in each
  bucket (and once in `All`). The full 74-category revenue per year/state lives
  in `data.json` as `catFull`.
- **Delivery-time bands.** The bands in QUESTIONS.md Q6 and in the dashboard's
  bubble chart are prep.py's `BUCKETS`, and they have **gaps**: (5,6), (10,11),
  (15,16), (20,21), (30,31). DeliveryDays is a fractional-day float, so 16,752
  delivered orders (17.4%) fall in no band. The band table covers 79,718 orders;
  the `bk` cells count reviewed orders only. Do not "fix" the bands to be
  contiguous without also changing QUESTIONS.md Q6 and the dashboard, the
  published numbers use the gapped definition.
- **Rounding in the facts.** `FactOrders` rounds DeliveryDays and ReviewScore to
  2 dp. That moves a few dozen orders across a delivery-band edge (band counts
  from the star schema differ from the raw-data counts by up to ~90 per band)
  and shifts nothing else: every headline number reproduces exactly.
- **RFM.** Delivered orders only, `customer_unique_id`; ref date = last delivered
  purchase date + 1 day (30 Aug 2018); R and M scored in quintiles
  (rank-first, qcut 5; recent = high R score); F in bands (1 order vs 2+,
  because 97.0% of customers ordered exactly once). Segments: Champions,
  Repeat buyers, High-value one-off buyers, Hibernating, Recent one-off buyers,
  Regular one-off buyers (see QUESTIONS.md Q21). Note: `paper/analysis.py`'s
  `segment()` function uses different rules and labels and does **not**
  reproduce the published segments; the Table 3 rules in the paper (and in
  `sales-rfm.py`) are the ones that do, exactly.
- **Funnel.** Approved (99,281) and shipped (97,658) come from the raw orders
  table's timestamps; the star schema keeps order status but no
  approval/carrier timestamps, so those two milestones are not derivable from
  the facts (see `queries.sql` Q15).

## Rebuild / validate

```bash
python src/etl_pipeline.py --validate-only   # rebuild in a scratch copy, compare, write nothing
python src/etl_pipeline.py --out-dir DIR     # write the rebuilt artifacts under DIR
```

Validate result (2026-12-01): **OK**. The `prep.py` rebuild reproduces
`data.json` (minus the `rfm` key, which is appended afterwards) and all 8
star-schema CSVs **byte-identically**, and `stats_report.txt` identically
apart from the repr quirk below; the `rfm` key matches
`paper/analysis_results.json` exactly (6 segments, 93,358 customers,
R$13,221,498.11).

## Environment quirks (documented, not hidden)

1. The committed `prep.py` calls `groupby(...).apply(..., include_groups=False)`,
   a pandas >= 2.2 keyword. This machine has pandas 2.1.4, so the validate run
   applies that one-word compat patch (drop the keyword) to the **scratch copy
   only**; the committed `prep.py` is untouched and the patch changes no value.
2. The committed `stats_report.txt` was written with NumPy 2.x, which prints
   `np.float64(12046.0)` inside dicts; this machine's NumPy 1.x prints
   `12046.0`. Same numbers, 4 lines differ cosmetically.
3. `prep.py` does not read the geolocation table, so the scratch copy omits it;
   the rebuild is unaffected.
