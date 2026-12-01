# Olist Sales Performance — Interactive Dashboard

Project 4 of the Power BI dashboard series. It explores the **Brazilian
E-Commerce Public Dataset by Olist**: R$13.2M of item revenue across 96,478
delivered orders, 27 states, 74 product categories and 2,970 sellers, from
the marketplace's first orders in September 2016 to August 2018. It is also
the data behind research paper #08 of the series (see below).

## Web edition (live, no install)
Open `dashboard/index.html` in a browser (or via GitHub Pages). Features:

- **Period buttons** — All / 2016 / 2017 / 2018, with KPI deltas against the
  previous year (All compares 2018 vs 2017)
- **State and category slicers** — every KPI and chart re-drives from the
  selection; clicking a state or category bar slices the whole page to it
- **Metric switch** — the trend chart flips between item revenue, delivered
  orders and average order value
- **6 KPI cards** — revenue, orders, AOV, average delivery days, average
  review score, freight share of revenue
- The **Black Friday spike** (Nov 2017: R$987,765, +63% more orders than
  October), revenue-by-state and by-category bars, calendar-month
  seasonality, a **delivery-speed vs review-score** bubble chart, the
  payment mix donut (credit card = 78.5% of money paid), weekday/hour
  ordering patterns and the cumulative revenue curve (R$10M crossed in
  May 2018)
- **RFM panel:** a horizontal bar chart plus a segment table answering
  Q21: 93,358 customers split into six RFM segments, from 936 Champions
  (1.0% of customers, mean spend R$326.85) to 35,207 high-value one-off
  buyers who drive 71.2% of revenue
- **A statistics line under every panel:** live-computed from the
  selection (trend slope and R², state rank and share, delivery-vs-review
  correlation, payment-mix change, weekday/hour peak, the R$10M crossing,
  and more), each with a one-line takeaway

## Slicer scope (what follows the slicers, and what does not)

Most panels follow all three slicers (period, customer state, product
category). Three panels are fixed full-dataset comparisons and carry a
visible badge reading "Fixed comparison — ignores slicers by design": the
order funnel (all 99,441 orders), the review word cloud (the full review
corpus) and the RFM panel (all 93,358 customers). Two more panels follow
only some slicers and say so on the panel: the waterfall follows the state
slicer only (period and category do not apply), and the payment donut,
weekday/hour chart and heatmap follow the period and state slicers only
(category does not apply, their data is keyed by year and state).

## Power BI edition (build guide)
Everything needed to rebuild this as a native Power BI report sits in
`dashboard/powerbi/`:

- `powerbi/data/` — star-schema CSVs (3 facts, 5 dimensions; see
  `powerbi/model_diagram.md` and `powerbi/DATA_DICTIONARY.md`):
  **FactOrderItems 112,650 rows** (one row per order item, with price and
  freight), FactOrders 99,441 (one row per order, with delivery and review
  measures), FactPayments 103,886 — **315,977 fact rows in total, the
  largest model of the series so far** — plus DimCustomer, DimSeller,
  DimProduct, DimDate and DimState.
- `powerbi/DAX_measures.md` — all measures, copy-paste ready (revenue,
  freight share, AOV, delivery and on-time %, review score, payment mix and
  installments, YoY and cumulative time intelligence, state/category ranks,
  repeat-customer rate)
- `powerbi/QUESTIONS.md` — 21 business questions, each solved with a
  different Power BI visual type (KPI cards, line, clustered column, bar,
  donut, scatter, waterfall, treemap, filled map, matrix, gauge, area,
  ribbon, decomposition tree, plus a 2026-11-23 retrofit: choropleth,
  category treemap, weekday×hour heatmap, funnel, category waterfall and
  review word cloud, and the RFM horizontal bar chart + segment table),
  with the verified answers
- `powerbi/queries.sql` — 16 SQLite queries over the star-schema CSVs
  answering the headline questions, with results in
  `powerbi/sql_results.md`
- `powerbi/DATA_DICTIONARY.md` — every table, column, type, meaning and
  verified row count, with keys and relationships
- `powerbi/layout_spec.md` — page-by-page layout in modern end-to-end
  project style: slicer header, KPI row, bookmark metric switching,
  drill-through state page, navigation buttons, exact color palette

On a Windows PC with Power BI Desktop: load the CSVs, set the relationships
in `model_diagram.md`, paste the DAX, and place the visuals per the layout spec.

## Behind the dashboard

- `notebooks/sales_key_numbers.ipynb` — a notebook that recomputes every
  headline number (headline, by-year, Black Friday, state/category leaders,
  payment mix, delivery vs review, funnel, RFM segments) from the raw data,
  executed with 0 errors
- `outputs/Sales_KPI_Workbook.xlsx` — an Excel workbook with 5 sheets
  (KPIs, by year with the monthly trend, top 10 states, top 10 categories,
  RFM segments), every number matching the dashboard
- `PIPELINE.md` and `src/etl_pipeline.py` — the ETL documentation and a
  validate-only rebuild: running it reproduces `data.json` (minus the
  `rfm` key, which is appended afterwards) and all 8 star-schema CSVs
  byte-identically from the raw data

## Research paper

This dashboard is the data behind paper #08 of the scientific-report
series: **"Customer Behaviour and Sales Performance in Brazilian
E-Commerce: A Data Analysis of the Olist Marketplace, 2016–2018"** (in
`paper/`, as `paper.md` and as a LaTeX two-column build). The paper covers
the same dataset, the RFM segmentation, and the full analysis; it is not
yet published on Zenodo.

## Data
Brazilian E-Commerce Public Dataset by Olist (Kaggle,
`olistbr/brazilian-ecommerce`, CC BY-NC-SA 4.0) — real, anonymized orders
from the Olist marketplace, 4 Sep 2016 – 17 Oct 2018. Kaggle requires an
account, so the CSVs were downloaded from a public GitHub mirror
(AC020907/olist-ecommerce-analytics-bi, `data/raw/`) and **verified table by
table against the canonical sizes** before use: orders 99,441 · order items
112,650 · payments 103,886 · reviews 99,224 · customers 99,441 · sellers
3,095 · products 32,951 · category translation 71 · geolocation 1,000,163.
The raw files live in this project's `data/` folder; `prep.py` rebuilds
every deliverable from them.

**Scope and limitations, stated openly:**
- All sales figures use **delivered orders only** — 96,478 of 99,441 orders
  (97.0%). The 625 canceled orders and the orders still in transit when the
  dataset was snapshotted (Oct 2018) are excluded, so in this scope purchase
  months run **Sep 2016 – Aug 2018**; Sep–Oct 2018 purchases exist in the raw
  data but had not been delivered yet.
- **2016 is a stub year** (Sep–Dec, 267 delivered orders) and contains a
  near-empty November — a known gap in the source data, kept as-is.
- Revenue is **item price**; freight is measured separately (16.6% on top).
  Total payments across delivered orders (R$15,422,462) reconcile with
  items + freight to within 0.02%.
- Delivery/review figures are order-level; an order containing several
  categories counts once in each of them (and once in All). Review score per
  order is the mean of its review rows — 543 orders carry two rows and 4
  carry three.
- The geolocation table (1,000,163 rows) is ZIP-prefix aggregates with many
  lat/lng samples per prefix; it is included in `data/` for completeness
  but is not part of the star schema and is not charted.
- Delivery-time bands have gaps (5,6), (10,11), (15,16), (20,21), (30,31):
  16,752 delivered orders fall in no band; see `PIPELINE.md`.

## Repository tree

```
.
├── README.md                    # this file (also in dashboard/)
├── README_DE.md                 # German version of this README
├── PIPELINE.md                  # ETL documentation
├── prep.py                      # builds data.json + star schema + stats_report.txt
├── stats_report.txt             # verified headline numbers
├── data/                        # raw Olist CSVs (9 files)
├── dashboard/
│   ├── index.html               # built web edition (from template.html)
│   ├── template.html            # dashboard source
│   ├── data.json                # web aggregates, incl. the rfm key
│   ├── model.html               # Data Model page (star-schema diagram)
│   ├── README.md                # same as the root README
│   └── powerbi/
│       ├── data/                # star-schema CSVs (8 files, 315,977 fact rows)
│       ├── QUESTIONS.md         # 21 business questions with verified answers
│       ├── queries.sql          # 16 SQLite queries
│       ├── sql_results.md       # query results
│       ├── DATA_DICTIONARY.md   # table/column dictionary
│       ├── DAX_measures.md      # copy-paste DAX measures
│       ├── layout_spec.md       # Power BI layout spec
│       └── model_diagram.md     # star-schema diagram
├── notebooks/
│   └── sales_key_numbers.ipynb  # executed notebook, 0 errors
├── outputs/
│   └── Sales_KPI_Workbook.xlsx  # 5-sheet KPI workbook
├── paper/                       # paper #08 (paper.md + LaTeX build)
└── src/
    └── etl_pipeline.py          # ETL validate/rebuild wrapper
```
