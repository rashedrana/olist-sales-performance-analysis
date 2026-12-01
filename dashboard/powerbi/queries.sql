-- Olist Sales Performance: queries.sql
-- Real SQL (SQLite-compatible; also runs in DuckDB) over the star-schema
-- CSVs in dashboard/powerbi/data/. Load each CSV as a table of the same
-- name (all columns TEXT, as sqlite3 .import does); the CAST(... AS REAL)
-- wrappers below do the typing. All sales figures use DELIVERED orders
-- only (OrderStatus = 'delivered'), the dashboard's stated scope, unless
-- a query says otherwise. Run with hidden_files/sales-sqlrun.py; results
-- in dashboard/powerbi/sql_results.md. Every result is cross-checked
-- against dashboard/powerbi/QUESTIONS.md and stats_report.txt.

-- Q1. Headline: how big is the business? (QUESTIONS.md Q1)
SELECT
  COUNT(*) AS delivered_orders,
  ROUND(SUM(CAST(ItemRevenue AS REAL)), 2) AS item_revenue,
  ROUND(SUM(CAST(ItemRevenue AS REAL)) / COUNT(*), 2) AS avg_order_value,
  ROUND(AVG(CAST(NULLIF(DeliveryDays, '') AS REAL)), 1) AS avg_delivery_days,
  ROUND(AVG(CAST(NULLIF(ReviewScore, '') AS REAL)), 2) AS avg_review_score,
  ROUND(SUM(CAST(FreightTotal AS REAL)), 2) AS freight_total
FROM FactOrders
WHERE OrderStatus = 'delivered';

-- Q2. Monthly revenue and orders; the Black Friday spike (QUESTIONS.md Q2)
SELECT
  d.YearMonth AS month,
  COUNT(*) AS orders,
  ROUND(SUM(CAST(f.ItemRevenue AS REAL)), 2) AS revenue
FROM FactOrders f
JOIN DimDate d ON d.DateKey = f.DateKey
WHERE f.OrderStatus = 'delivered'
GROUP BY d.YearMonth
ORDER BY d.YearMonth;

-- Q3. Growth by year, and the month cumulative revenue crosses R$10M (QUESTIONS.md Q2, Q12)
WITH monthly AS (
  SELECT d.YearMonth AS month,
         SUM(CAST(f.ItemRevenue AS REAL)) AS revenue
  FROM FactOrders f
  JOIN DimDate d ON d.DateKey = f.DateKey
  WHERE f.OrderStatus = 'delivered'
  GROUP BY d.YearMonth
),
cum AS (
  SELECT month, revenue,
         SUM(revenue) OVER (ORDER BY month) AS cum_revenue
  FROM monthly
)
SELECT month, ROUND(revenue, 2) AS revenue, ROUND(cum_revenue, 2) AS cum_revenue
FROM cum
WHERE cum_revenue >= 10000000
ORDER BY month
LIMIT 1;

-- Q4. Where does the money come from? Top 10 states (QUESTIONS.md Q3, Q9)
SELECT
  f.CustomerState AS state,
  s.StateName AS state_name,
  COUNT(DISTINCT f.OrderID) AS orders,
  ROUND(SUM(CAST(f.ItemRevenue AS REAL)), 2) AS revenue,
  ROUND(100.0 * SUM(CAST(f.ItemRevenue AS REAL)) /
        (SELECT SUM(CAST(ItemRevenue AS REAL)) FROM FactOrders
         WHERE OrderStatus = 'delivered'), 1) AS revenue_share_pct
FROM FactOrders f
JOIN DimState s ON s.StateCode = f.CustomerState
WHERE f.OrderStatus = 'delivered'
GROUP BY f.CustomerState, s.StateName
ORDER BY revenue DESC
LIMIT 10;

-- Q5. What sells? Top 12 categories (QUESTIONS.md Q4)
SELECT
  p.CategoryEN AS category,
  COUNT(*) AS items,
  ROUND(SUM(CAST(i.Price AS REAL)), 2) AS revenue,
  ROUND(100.0 * SUM(CAST(i.Price AS REAL)) /
        (SELECT SUM(CAST(Price AS REAL)) FROM FactOrderItems
         WHERE OrderStatus = 'delivered'), 1) AS revenue_share_pct
FROM FactOrderItems i
JOIN DimProduct p ON p.ProductKey = i.ProductKey
WHERE i.OrderStatus = 'delivered'
GROUP BY p.CategoryEN
ORDER BY revenue DESC
LIMIT 12;

-- Q6. How do customers pay? Payment mix, delivered orders (QUESTIONS.md Q5)
SELECT
  PaymentType AS payment_type,
  COUNT(*) AS payment_rows,
  COUNT(DISTINCT fp.OrderID) AS orders,
  ROUND(SUM(CAST(PaymentValue AS REAL)), 2) AS value_paid,
  ROUND(100.0 * SUM(CAST(PaymentValue AS REAL)) /
        (SELECT SUM(CAST(PaymentValue AS REAL)) FROM FactPayments fp
         JOIN FactOrders fo ON fo.OrderID = fp.OrderID
         WHERE fo.OrderStatus = 'delivered'), 1) AS value_share_pct,
  ROUND(AVG(CAST(Installments AS REAL)), 1) AS avg_installments
FROM FactPayments fp
JOIN FactOrders fo ON fo.OrderID = fp.OrderID
WHERE fo.OrderStatus = 'delivered'
GROUP BY PaymentType
ORDER BY value_paid DESC;

-- Q7. Does slow delivery hurt satisfaction? Review by delivery-time band (QUESTIONS.md Q6)
-- Band definition is prep.py's BUCKETS, reproduced exactly: the bands have
-- GAPS (5,6), (10,11), (15,16), (20,21), (30,31), DeliveryDays is a
-- fractional-day float, so 16,752 delivered orders (17.4%) fall in no band
-- and are excluded here, exactly as in the dashboard's bk cells and in
-- stats_report.txt. A contiguous CASE (<= 10 after <= 5) would silently
-- reassign the gap orders and give different counts.
SELECT band AS delivery_band, COUNT(*) AS orders,
       ROUND(AVG(score), 2) AS avg_review_score
FROM (
  SELECT
    CASE
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 0
       AND CAST(NULLIF(DeliveryDays, '') AS REAL) <= 5 THEN '0-5 days'
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 6
       AND CAST(NULLIF(DeliveryDays, '') AS REAL) <= 10 THEN '6-10 days'
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 11
       AND CAST(NULLIF(DeliveryDays, '') AS REAL) <= 15 THEN '11-15 days'
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 16
       AND CAST(NULLIF(DeliveryDays, '') AS REAL) <= 20 THEN '16-20 days'
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 21
       AND CAST(NULLIF(DeliveryDays, '') AS REAL) <= 30 THEN '21-30 days'
      WHEN CAST(NULLIF(DeliveryDays, '') AS REAL) >= 31 THEN '31+ days'
      ELSE NULL
    END AS band,
    CAST(NULLIF(ReviewScore, '') AS REAL) AS score
  FROM FactOrders
  WHERE OrderStatus = 'delivered' AND NULLIF(ReviewScore, '') IS NOT NULL
    AND NULLIF(DeliveryDays, '') IS NOT NULL
)
WHERE band IS NOT NULL
GROUP BY band
ORDER BY CASE band
  WHEN '0-5 days' THEN 1 WHEN '6-10 days' THEN 2 WHEN '11-15 days' THEN 3
  WHEN '16-20 days' THEN 4 WHEN '21-30 days' THEN 5 WHEN '31+ days' THEN 6
END;

-- Q8. On-time vs late: the punctuality gap (QUESTIONS.md Q6, Q11)
SELECT
  IsLate AS late,
  COUNT(*) AS orders,
  ROUND(AVG(CAST(NULLIF(ReviewScore, '') AS REAL)), 2) AS avg_review_score,
  ROUND(AVG(CAST(NULLIF(DeliveryDays, '') AS REAL)), 1) AS avg_delivery_days
FROM FactOrders
WHERE OrderStatus = 'delivered' AND IsLate IN ('Yes', 'No')
GROUP BY IsLate;

-- Q9. The 2017 -> 2018 revenue bridge by category (QUESTIONS.md Q7, Q19)
-- Zero-filled: every category in DimProduct appears even if it sold in only
-- one of the two years, so the bridge closes exactly on the +R$1,255,223 delta.
WITH yearly AS (
  SELECT p.CategoryEN AS category,
         CAST(SUBSTR(CAST(i.DateKey AS TEXT), 1, 4) AS INTEGER) AS yr,
         SUM(CAST(i.Price AS REAL)) AS revenue
  FROM FactOrderItems i
  JOIN DimProduct p ON p.ProductKey = i.ProductKey
  WHERE i.OrderStatus = 'delivered'
  GROUP BY p.CategoryEN, yr
)
SELECT
  c.CategoryEN AS category,
  ROUND(COALESCE(y17.revenue, 0), 2) AS revenue_2017,
  ROUND(COALESCE(y18.revenue, 0), 2) AS revenue_2018,
  ROUND(COALESCE(y18.revenue, 0) - COALESCE(y17.revenue, 0), 2) AS change
FROM (SELECT DISTINCT CategoryEN FROM DimProduct) c
LEFT JOIN yearly y17 ON y17.category = c.CategoryEN AND y17.yr = 2017
LEFT JOIN yearly y18 ON y18.category = c.CategoryEN AND y18.yr = 2018
ORDER BY change DESC;

-- Q10. Revenue by region (QUESTIONS.md Q8)
SELECT
  s.Region AS region,
  COUNT(DISTINCT f.OrderID) AS orders,
  ROUND(SUM(CAST(f.ItemRevenue AS REAL)), 2) AS revenue,
  ROUND(100.0 * SUM(CAST(f.ItemRevenue AS REAL)) /
        (SELECT SUM(CAST(ItemRevenue AS REAL)) FROM FactOrders
         WHERE OrderStatus = 'delivered'), 1) AS revenue_share_pct
FROM FactOrders f
JOIN DimState s ON s.StateCode = f.CustomerState
WHERE f.OrderStatus = 'delivered'
GROUP BY s.Region
ORDER BY revenue DESC;

-- Q11. Is the state ranking stable? Top 5 states per year (QUESTIONS.md Q10)
WITH yearly AS (
  SELECT CAST(SUBSTR(CAST(DateKey AS TEXT), 1, 4) AS INTEGER) AS yr,
         CustomerState AS state,
         SUM(CAST(ItemRevenue AS REAL)) AS revenue
  FROM FactOrders
  WHERE OrderStatus = 'delivered'
  GROUP BY yr, CustomerState
),
ranked AS (
  SELECT yr, state, revenue,
         RANK() OVER (PARTITION BY yr ORDER BY revenue DESC) AS rnk
  FROM yearly
)
SELECT yr AS year, state, ROUND(revenue, 2) AS revenue, rnk AS rank
FROM ranked
WHERE rnk <= 5
ORDER BY yr, rnk;

-- Q12. Are deliveries keeping the promise? On-time rate by year (QUESTIONS.md Q11)
SELECT
  CAST(SUBSTR(CAST(DateKey AS TEXT), 1, 4) AS INTEGER) AS year,
  COUNT(*) AS delivered_orders,
  ROUND(100.0 * SUM(CASE WHEN IsLate = 'No' THEN 1 ELSE 0 END) / COUNT(*), 1) AS on_time_pct,
  ROUND(100.0 * SUM(CASE WHEN IsLate = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS late_pct
FROM FactOrders
WHERE OrderStatus = 'delivered'
GROUP BY year
ORDER BY year;

-- Q13. The seller side: concentration and the one-item tail (QUESTIONS.md Q14)
WITH seller_rev AS (
  SELECT SellerKey AS seller, SUM(CAST(Price AS REAL)) AS revenue,
         COUNT(*) AS items
  FROM FactOrderItems
  WHERE OrderStatus = 'delivered'
  GROUP BY SellerKey
),
tot AS (SELECT SUM(revenue) AS total FROM seller_rev)
SELECT
  (SELECT COUNT(*) FROM seller_rev) AS sellers_with_sales,
  ROUND((SELECT SUM(revenue) FROM (SELECT revenue FROM seller_rev ORDER BY revenue DESC LIMIT 100)) / total * 100, 1)
    AS top100_share_pct,
  ROUND((SELECT SUM(revenue) FROM (SELECT revenue FROM seller_rev ORDER BY revenue DESC LIMIT 10)) / total * 100, 1)
    AS top10_share_pct,
  (SELECT COUNT(*) FROM seller_rev WHERE items = 1) AS sellers_with_one_item
FROM tot;

-- Q14. Basket size by state: AOV highest and lowest (QUESTIONS.md Q15)
SELECT
  CustomerState AS state,
  COUNT(*) AS orders,
  ROUND(SUM(CAST(ItemRevenue AS REAL)) / COUNT(*), 2) AS avg_order_value
FROM FactOrders
WHERE OrderStatus = 'delivered'
GROUP BY CustomerState
ORDER BY avg_order_value DESC;

-- Q15. The order pipeline: how many orders leak out? (QUESTIONS.md Q18)
-- NOTE: the star schema keeps order status but no approval/carrier
-- timestamps, so the approved (99,281) and shipped (97,658) milestones are
-- NOT derivable here; they come from the raw orders table (see
-- stats_report.txt). This query gives the status counts the model can answer.
SELECT
  OrderStatus AS status,
  COUNT(*) AS orders,
  ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM FactOrders), 1) AS share_pct
FROM FactOrders
GROUP BY OrderStatus
ORDER BY orders DESC;

-- Q16. RFM customer segments (QUESTIONS.md Q21, paper Section 4.7)
-- Delivered orders only, customer_unique_id; ref date = last delivered
-- purchase date + 1 day. R and M scored in quintiles exactly as the paper
-- does (rank-first ordering by value, then customer id; quintile edges at
-- 1 + k*(N-1)/5 on the rank), F in bands (1 order vs 2+).
WITH deliv AS (
  SELECT fo.OrderID, dc.CustomerUniqueID AS cust,
         fo.DateKey, dd.Date AS pdate
  FROM FactOrders fo
  JOIN DimCustomer dc ON dc.CustomerKey = fo.CustomerKey
  JOIN DimDate dd ON dd.DateKey = fo.DateKey
  WHERE fo.OrderStatus = 'delivered'
),
cust_rev AS (
  SELECT d.cust AS cust, SUM(CAST(i.Price AS REAL)) AS monetary
  FROM FactOrderItems i
  JOIN deliv d ON d.OrderID = i.OrderID
  GROUP BY d.cust
),
cust AS (
  SELECT d.cust AS cust,
         COUNT(*) AS freq,
         MAX(d.pdate) AS last_date,
         r.monetary AS monetary
  FROM deliv d
  JOIN cust_rev r ON r.cust = d.cust
  GROUP BY d.cust, r.monetary
),
refd AS (SELECT date(MAX(pdate), '+1 day') AS ref_date,
                COUNT(DISTINCT cust) AS n FROM deliv),
scored AS (
  SELECT c.cust, c.freq, c.monetary,
         CAST(julianday(rd.ref_date) - julianday(c.last_date) AS INTEGER) AS recency_days,
         ROW_NUMBER() OVER (ORDER BY CAST(julianday(rd.ref_date) - julianday(c.last_date) AS INTEGER) ASC, c.cust ASC) AS r_rank,
         ROW_NUMBER() OVER (ORDER BY c.monetary ASC, c.cust ASC) AS m_rank,
         rd.n AS n
  FROM cust c
  CROSS JOIN refd rd
),
quint AS (
  SELECT cust, freq, monetary, recency_days,
    6 - MAX(1, CASE
      WHEN (r_rank - 1) * 5 % (n - 1) = 0 THEN (r_rank - 1) * 5 / (n - 1)
      ELSE (r_rank - 1) * 5 / (n - 1) + 1 END) AS r_score,
    MAX(1, CASE
      WHEN (m_rank - 1) * 5 % (n - 1) = 0 THEN (m_rank - 1) * 5 / (n - 1)
      ELSE (m_rank - 1) * 5 / (n - 1) + 1 END) AS m_score
  FROM scored
),
seg AS (
  SELECT cust, monetary,
    CASE
      WHEN freq >= 2 AND r_score >= 4 AND m_score >= 4 THEN 'Champions'
      WHEN freq >= 2 THEN 'Repeat buyers'
      WHEN m_score >= 4 THEN 'High-value one-off buyers'
      WHEN r_score <= 2 THEN 'Hibernating'
      WHEN r_score >= 4 THEN 'Recent one-off buyers'
      ELSE 'Regular one-off buyers'
    END AS segment
  FROM quint
)
SELECT
  segment,
  COUNT(*) AS customers,
  ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM seg), 1) AS customer_share_pct,
  ROUND(SUM(monetary), 2) AS revenue,
  ROUND(100.0 * SUM(monetary) / (SELECT SUM(monetary) FROM seg), 1) AS revenue_share_pct,
  ROUND(AVG(monetary), 2) AS mean_monetary
FROM seg
GROUP BY segment
ORDER BY customers DESC;
