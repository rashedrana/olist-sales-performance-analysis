# Data Dictionary: Olist Sales Performance star schema

Star schema for the Power BI package (`dashboard/powerbi/data/`). Source:
Brazilian E-Commerce Public Dataset by Olist (Kaggle, CC BY-NC-SA 4.0).
All files are CSVs with a header row; money is in Brazilian reais (R$),
rounded to 2 dp. **Scope of the sales figures: delivered orders only**
(96,478 of 99,441), but the facts keep **all** rows with an `OrderStatus`
column, so the scope is applied in the DAX measures, not by deleting rows.

Total fact rows: **315,977** (FactOrders 99,441 + FactOrderItems 112,650 +
FactPayments 103,886). Row counts below were verified against the files.

## Dimensions

### DimDate: 774 rows, day grain, 2016-09-04 → 2018-10-17

| Column | Type | Meaning |
|---|---|---|
| Date | date (YYYY-MM-DD) | Calendar date |
| DateKey | integer (YYYYMMDD) | **PK**; join key for the facts |
| Year | integer | Calendar year (2016–2018) |
| Month | integer | Calendar month (1–12) |
| MonthName | text | Abbreviated month (`Sep`, `Oct`, …) |
| YearMonth | text (YYYY-MM) | Year-month, e.g. `2017-11` |
| Quarter | integer | Calendar quarter (1–4) |
| YearQuarter | text | e.g. `2016-Q3` |
| WeekdayNumber | integer | ISO weekday, Monday = 1 … Sunday = 7 |
| Weekday | text | Abbreviated weekday (`Mon` … `Sun`) |
| IsWeekend | Yes/No | `Yes` for Saturday and Sunday |

### DimCustomer: 99,441 rows

| Column | Type | Meaning |
|---|---|---|
| CustomerKey | integer | **PK**; surrogate key, assigned by sorted CustomerID |
| CustomerID | text (32 hex chars) | Source customer id (one per order row in the source; the same person can hold several) |
| CustomerUniqueID | text (32 hex chars) | Person-level id, the key for repeat-purchase and RFM analysis (96,096 distinct people in the source; 93,358 with a delivered order) |
| CustomerCity | text | Customer city (lowercase, as in the source) |
| CustomerState | text (2 letters) | Customer state code, e.g. `SP` |
| CustomerZipPrefix | integer | 5-digit ZIP prefix |

### DimSeller: 3,095 rows

| Column | Type | Meaning |
|---|---|---|
| SellerKey | integer | **PK**; surrogate key, assigned by sorted SellerID |
| SellerID | text (32 hex chars) | Source seller id |
| SellerCity | text | Seller city (lowercase, as in the source) |
| SellerState | text (2 letters) | Seller state code |
| SellerZipPrefix | integer | 5-digit ZIP prefix |

### DimProduct: 32,951 rows, 74 categories

| Column | Type | Meaning |
|---|---|---|
| ProductKey | integer | **PK**; surrogate key, assigned by sorted ProductID |
| ProductID | text (32 hex chars) | Source product id |
| CategoryPT | text | Product category in Portuguese, as in the source |
| CategoryEN | text | Category translated to English via the source's translation table; `unknown` where the source has none (610 products) |
| WeightG | number | Product weight in grams (empty where the source has none) |
| LengthCm | number | Product length in cm |
| HeightCm | number | Product height in cm |
| WidthCm | number | Product width in cm |

### DimState: 27 rows

| Column | Type | Meaning |
|---|---|---|
| StateCode | text (2 letters) | **PK**; state code, e.g. `SP` |
| StateName | text | State name in English, e.g. `São Paulo` |
| Region | text | IBGE region: North, Northeast, Central-West, Southeast, South |

## Facts

### FactOrders: 99,441 rows, one per order

| Column | Type | Meaning |
|---|---|---|
| OrderID | text (32 hex chars) | Source order id |
| DateKey | integer | FK → DimDate; **purchase date** of the order |
| CustomerKey | integer | FK → DimCustomer |
| CustomerState | text (2 letters) | Customer state at order time (denormalised for slicing) |
| OrderStatus | text | `delivered` (96,478) · `shipped` (1,107) · `canceled` (625) · `unavailable` (609) · `invoiced` (314) · `processing` (301) · `created` (5) · `approved` (2) |
| ItemCount | number | Items in the order (empty for the 775 orders with no items at all) |
| ItemRevenue | R$ (2 dp) | Sum of item prices in the order; empty when the order has no items |
| FreightTotal | R$ (2 dp) | Sum of item freight values in the order |
| PaymentTotal | R$ (2 dp) | Sum of payment values for the order (empty when the order has no payments) |
| PaymentRows | number | Number of payment rows for the order |
| MaxInstallments | number | Largest installment count among the order's payments |
| ReviewScore | number (2 dp) | Mean review score for the order (empty for the 646 delivered orders with no review); 543 orders carry two review rows and 4 carry three, which are averaged |
| DeliveryDays | number (2 dp) | Delivered date − purchase timestamp, in days (empty for 8 delivered orders whose delivered date is missing in the source) |
| EstimatedDays | number (2 dp) | Estimated delivery date − purchase timestamp, in days |
| IsLate | Yes/No | `Yes` when the order arrived after its estimated date (delivered orders only; 7,826 late) |

### FactOrderItems: 112,650 rows, one per order item

| Column | Type | Meaning |
|---|---|---|
| OrderID | text (32 hex chars) | Source order id |
| OrderItemSeq | integer | Item sequence within the order (1-based) |
| DateKey | integer | FK → DimDate; purchase date of the parent order |
| CustomerKey | integer | FK → DimCustomer |
| SellerKey | integer | FK → DimSeller |
| ProductKey | integer | FK → DimProduct |
| CustomerState | text (2 letters) | Customer state (denormalised) |
| SellerState | text (2 letters) | Seller state (denormalised) |
| OrderStatus | text | Status of the parent order (`delivered` for 110,197 rows) |
| Price | R$ (2 dp) | Item price, the revenue measure |
| FreightValue | R$ (2 dp) | Freight charged for the item |

### FactPayments: 103,886 rows, one per payment

| Column | Type | Meaning |
|---|---|---|
| OrderID | text (32 hex chars) | Source order id |
| PaymentSeq | integer | Payment sequence within the order (1-based) |
| DateKey | integer | FK → DimDate; purchase date of the parent order |
| CustomerKey | integer | FK → DimCustomer |
| PaymentType | text | `credit_card` · `boleto` · `voucher` · `debit_card` · `not_defined` |
| Installments | integer | Number of installments for this payment (0 for boleto/voucher/debit where the source stores 0/1) |
| PaymentValue | R$ (2 dp) | Value of this payment |

## Relationships

- DimDate (DateKey) → FactOrders, FactOrderItems, FactPayments (DateKey), many-to-one.
- DimCustomer (CustomerKey) → FactOrders, FactOrderItems, FactPayments (CustomerKey), many-to-one.
- DimSeller (SellerKey) → FactOrderItems (SellerKey), many-to-one.
- DimProduct (ProductKey) → FactOrderItems (ProductKey), many-to-one.
- DimState (StateCode) → FactOrders / FactOrderItems (CustomerState), many-to-one; also DimCustomer.CustomerState and DimSeller.SellerState.
- FactOrders (OrderID) → FactOrderItems, FactPayments (OrderID), one-to-many.

## Notes and known quirks

- The geolocation table (1,000,163 ZIP-prefix rows) is **not** in the model: it is
  ZIP-prefix aggregates with many lat/lng samples per prefix. It ships in the
  project's `data/` folder for completeness.
- `FactOrders.DeliveryDays` is rounded to 2 dp; that moves a few dozen orders
  across a delivery-band edge versus the raw timestamps (see PIPELINE.md).
- Delivery-time bands have gaps (see PIPELINE.md): 16,752 delivered orders sit
  in no band.
- Approved (99,281) and shipped (97,658) funnel milestones come from the raw
  orders table's timestamps and are **not** derivable from this schema, which
  keeps no approval/carrier timestamps.
- The RFM segmentation (QUESTIONS.md Q21) is computed from delivered orders by
  `customer_unique_id`; it is not a table in this schema, the segment table
  lives in `dashboard/data.json` under `rfm` and in `paper/analysis_results.json`.
