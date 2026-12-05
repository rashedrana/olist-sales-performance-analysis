#!/usr/bin/env python3
"""Full analysis for the Olist sales paper (series #08).

Every number printed in the paper comes out of this script, computed from
the raw CSVs in ../data. Outputs: analysis_results.json + figures/*.png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.expanduser("~/workspace/olist-sales-performance-analysis")
RAW = os.path.join(ROOT, "data")
PAPER = os.path.join(ROOT, "paper")
FIG = os.path.join(PAPER, "figures")
os.makedirs(FIG, exist_ok=True)
R = {}

def load(f, **kw):
    return pd.read_csv(os.path.join(RAW, f), **kw)

orders = load("olist_orders_dataset.csv")
items = load("olist_order_items_dataset.csv")
payments = load("olist_order_payments_dataset.csv")
reviews = load("olist_order_reviews_dataset.csv")
customers = load("olist_customers_dataset.csv")
sellers = load("olist_sellers_dataset.csv")
products = load("olist_products_dataset.csv")
trans = load("product_category_name_translation.csv")
geo = load("olist_geolocation_dataset.csv")

R["table_rows"] = {
    "orders": len(orders), "order_items": len(items), "order_payments": len(payments),
    "order_reviews": len(reviews), "customers": len(customers), "sellers": len(sellers),
    "products": len(products), "geolocation": len(geo),
    "category_translation": len(trans),
}
R["fact_tables_total_rows"] = len(orders) + len(items) + len(payments)

for c in ["order_purchase_timestamp", "order_approved_at",
          "order_delivered_carrier_date", "order_delivered_customer_date",
          "order_estimated_delivery_date"]:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

R["purchase_range"] = [str(orders.order_purchase_timestamp.min()),
                       str(orders.order_purchase_timestamp.max())]
R["order_status_counts"] = orders.order_status.value_counts().to_dict()
R["total_orders"] = len(orders)

# ---------- category names ----------
tr = dict(zip(trans.product_category_name, trans.product_category_name_english))
products["cat_en"] = products.product_category_name.map(tr)
products["cat_en"] = products["cat_en"].fillna(
    products.product_category_name).fillna("unknown")
items = items.merge(products[["product_id", "cat_en"]], on="product_id", how="left")
items["cat_en"] = items["cat_en"].fillna("unknown")
R["n_categories"] = int(products.cat_en.nunique())
R["n_products"] = int(products.product_id.nunique())
R["n_sellers_total"] = int(sellers.seller_id.nunique())
R["n_customer_rows"] = int(customers.customer_id.nunique())
R["n_unique_customers"] = int(customers.customer_unique_id.nunique())

# ---------- delivered scope ----------
deliv = orders[orders.order_status == "delivered"].copy()
R["delivered_orders"] = len(deliv)
ditems = items[items.order_id.isin(deliv.order_id)].copy()
R["delivered_items"] = len(ditems)
R["item_revenue"] = float(ditems.price.sum())
R["freight_revenue"] = float(ditems.freight_value.sum())
R["freight_share_pct"] = 100 * R["freight_revenue"] / (
    R["item_revenue"] + R["freight_revenue"])
R["aov_items_only"] = R["item_revenue"] / len(deliv)
R["items_per_order"] = len(ditems) / len(deliv)

# monthly trend (delivered)
deliv["month"] = deliv.order_purchase_timestamp.dt.to_period("M")
mrev = ditems.groupby(ditems.order_id.map(
    deliv.set_index("order_id")["month"])).price.sum()
mord = deliv.groupby("month").size()
monthly = pd.DataFrame({"orders": mord, "revenue": mrev}).dropna()
monthly.index = monthly.index.astype(str)
R["monthly"] = {k: {"orders": int(v.orders), "revenue": round(float(v.revenue), 2)}
                for k, v in monthly.iterrows()}
peak_o = monthly.orders.idxmax(); peak_r = monthly.revenue.idxmax()
R["peak_month_orders"] = [peak_o, int(monthly.loc[peak_o, "orders"])]
R["peak_month_revenue"] = [peak_r, round(float(monthly.loc[peak_r, "revenue"]), 2)]
nov17 = monthly.loc["2017-11"]; oct17 = monthly.loc["2017-10"]
R["black_friday"] = {
    "nov17_orders": int(nov17.orders), "oct17_orders": int(oct17.orders),
    "orders_growth_pct": round(100 * (nov17.orders / oct17.orders - 1), 1),
    "nov17_revenue": round(float(nov17.revenue), 2),
    "oct17_revenue": round(float(oct17.revenue), 2),
    "revenue_growth_pct": round(100 * (nov17.revenue / oct17.revenue - 1), 1)}
yr = deliv.assign(year=deliv.order_purchase_timestamp.dt.year)
yrev = ditems.groupby(ditems.order_id.map(
    deliv.set_index("order_id").order_purchase_timestamp.dt.year)).price.sum()
R["by_year"] = {str(y): {"orders": int((yr.year == y).sum()),
                         "revenue": round(float(yrev.get(y, 0)), 2)}
                for y in sorted(yr.year.dropna().unique())}

# ---------- categories ----------
cat = ditems.groupby("cat_en").agg(items=("price", "size"),
                                   revenue=("price", "sum"),
                                   avg_price=("price", "mean"),
                                   freight=("freight_value", "sum"))
cat["share_pct"] = 100 * cat.revenue / cat.revenue.sum()
cat = cat.sort_values("revenue", ascending=False)
R["top_categories"] = {k: {"items": int(v["items"]),
                           "revenue": round(float(v.revenue), 2),
                           "avg_price": round(float(v.avg_price), 2),
                           "share_pct": round(float(v.share_pct), 1)}
                       for k, v in cat.head(12).iterrows()}
R["top3_category_share_pct"] = round(float(cat.head(3).share_pct.sum()), 1)
R["top10_category_share_pct"] = round(float(cat.head(10).share_pct.sum()), 1)

# ---------- geography ----------
deliv = deliv.merge(customers[["customer_id", "customer_state",
                               "customer_unique_id"]],
                    on="customer_id", how="left")
st = deliv.groupby("customer_state").agg(orders=("order_id", "nunique"))
st_rev = ditems.groupby(ditems.order_id.map(
    deliv.set_index("order_id")["customer_state"])).price.sum()
st["revenue"] = st_rev
st = st.sort_values("revenue", ascending=False)
R["customer_states"] = {k: {"orders": int(v.orders),
                            "revenue": round(float(v.revenue), 2)}
                        for k, v in st.iterrows()}
R["sp_share_pct"] = round(100 * float(st.loc["SP", "revenue"]) /
                          R["item_revenue"], 1)
R["top3_states_share_pct"] = round(100 * float(st.head(3).revenue.sum()) /
                                   R["item_revenue"], 1)
sel = sellers.seller_state.value_counts()
R["seller_states_top"] = {k: int(v) for k, v in sel.head(8).items()}
R["seller_sp_share_pct"] = round(100 * float(sel.get("SP", 0)) / len(sellers), 1)
R["n_states_customers"] = int(deliv.customer_state.nunique())
R["n_states_sellers"] = int(sellers.seller_state.nunique())

# delivery days by customer state (delivered, valid dates)
deliv["delivery_days"] = (deliv.order_delivered_customer_date -
                          deliv.order_purchase_timestamp).dt.total_seconds() / 86400
deliv["estimated_days"] = (deliv.order_estimated_delivery_date -
                           deliv.order_purchase_timestamp).dt.total_seconds() / 86400
deliv["delay_days"] = (deliv.order_delivered_customer_date -
                       deliv.order_estimated_delivery_date).dt.total_seconds() / 86400
dv = deliv.dropna(subset=["delivery_days"])
R["delivery"] = {
    "mean_days": round(float(dv.delivery_days.mean()), 1),
    "median_days": round(float(dv.delivery_days.median()), 1),
    "p90_days": round(float(dv.delivery_days.quantile(0.9)), 1),
    "mean_estimated_days": round(float(dv.estimated_days.mean()), 1),
    "late_share_pct": round(100 * float((dv.delay_days > 0).mean()), 1),
    "mean_delay_late_days": round(float(dv.loc[dv.delay_days > 0, "delay_days"].mean()), 1),
    "mean_early_days": round(float(-dv.loc[dv.delay_days <= 0, "delay_days"].mean()), 1),
}
dst = dv.groupby("customer_state").delivery_days.agg(["mean", "size"])
dst = dst[dst["size"] >= 200].sort_values("mean")
R["delivery_days_by_state"] = {k: round(float(v["mean"]), 1)
                               for k, v in dst.iterrows()}
R["delivery_fastest_state"] = [dst.index[0], round(float(dst["mean"].iloc[0]), 1)]
R["delivery_slowest_state"] = [dst.index[-1], round(float(dst["mean"].iloc[-1]), 1)]
dmonth = dv.assign(m=dv.order_purchase_timestamp.dt.to_period("M")).groupby("m").agg(
    actual=("delivery_days", "mean"), estimated=("estimated_days", "mean"),
    late=("delay_days", lambda s: 100 * (s > 0).mean()), n=("order_id", "size"))
dmonth = dmonth[dmonth.n >= 100]
R["delivery_monthly"] = {str(k): {"actual": round(float(v.actual), 1),
                                  "estimated": round(float(v.estimated), 1),
                                  "late_pct": round(float(v.late), 1)}
                         for k, v in dmonth.iterrows()}

# ---------- payments (delivered orders) ----------
dpay = payments[payments.order_id.isin(deliv.order_id)].copy()
R["payment_rows_delivered"] = len(dpay)
pt = dpay.groupby("payment_type").agg(n_rows=("payment_value", "size"),
                                      value=("payment_value", "sum"))
pt["rows_share_pct"] = 100 * pt["n_rows"] / pt["n_rows"].sum()
pt["value_share_pct"] = 100 * pt["value"] / pt["value"].sum()
R["payment_types"] = {k: {"rows": int(v["n_rows"]), "value": round(float(v["value"]), 2),
                          "rows_share_pct": round(float(v["rows_share_pct"]), 1),
                          "value_share_pct": round(float(v["value_share_pct"]), 1)}
                      for k, v in pt.iterrows()}
R["payment_total_delivered"] = float(dpay.payment_value.sum())
cc = dpay[dpay.payment_type == "credit_card"]
R["credit_card"] = {
    "mean_installments": round(float(cc.payment_installments.mean()), 2),
    "share_1_instalment_pct": round(100 * float((cc.payment_installments == 1).mean()), 1),
    "share_10plus_pct": round(100 * float((cc.payment_installments >= 10).mean()), 1),
    "max_installments": int(cc.payment_installments.max()),
    "installment_dist_pct": {str(k): round(100 * float(v), 1) for k, v in
                             (cc.payment_installments.value_counts(normalize=True)
                              .sort_index().items())},
}
multi = dpay.groupby("order_id").payment_type.nunique()
R["orders_multi_payment_pct"] = round(100 * float((multi > 1).mean()), 1)
R["orders_with_voucher_pct"] = round(
    100 * float(dpay[dpay.payment_type == "voucher"].order_id.nunique()) / len(deliv), 1)

# ---------- reviews ----------
drev = reviews[reviews.order_id.isin(deliv.order_id)].copy()
R["review_rows_delivered"] = len(drev)
R["orders_with_review_pct"] = round(
    100 * drev.order_id.nunique() / len(deliv), 1)
rd = drev.review_score.value_counts(normalize=True).sort_index()
R["review_dist_pct"] = {str(k): round(100 * float(v), 1) for k, v in rd.items()}
R["review_mean"] = round(float(drev.review_score.mean()), 2)
ord_rev = drev.groupby("order_id").review_score.mean()
dv2 = dv.set_index("order_id").copy()
dv2["review"] = ord_rev
dv2 = dv2.dropna(subset=["review"])
dv2["late"] = dv2.delay_days > 0
R["review_by_lateness"] = {
    "on_time_mean": round(float(dv2.loc[~dv2.late, "review"].mean()), 2),
    "late_mean": round(float(dv2.loc[dv2.late, "review"].mean()), 2),
    "on_time_n": int((~dv2.late).sum()), "late_n": int(dv2.late.sum()),
}
def bucket(d):
    if d <= 0: return "on time / early"
    if d <= 3: return "1-3 days late"
    if d <= 7: return "4-7 days late"
    if d <= 14: return "8-14 days late"
    return ">14 days late"
dv2["bucket"] = dv2.delay_days.map(bucket)
order_b = ["on time / early", "1-3 days late", "4-7 days late",
           "8-14 days late", ">14 days late"]
bg = dv2.groupby("bucket").review.agg(["mean", "size"]).reindex(order_b)
R["review_by_delay_bucket"] = {k: {"mean": round(float(v["mean"]), 2),
                                   "n": int(v["size"])}
                               for k, v in bg.iterrows()}
R["review_delay_corr"] = round(
    float(dv2[["delay_days", "review"]].corr(method="spearman").iloc[0, 1]), 3)
dd = dv2.assign(db=pd.cut(dv2.delivery_days, [0, 7, 14, 21, 28, 200],
                          labels=["<=7d", "8-14d", "15-21d", "22-28d", ">28d"]))
R["review_by_delivery_days"] = {
    str(k): round(float(v), 2)
    for k, v in dd.groupby("db", observed=True).review.mean().items()}

# ---------- RFM (delivered; customer_unique_id) ----------
cust_rev = ditems.groupby(ditems.order_id.map(
    deliv.set_index("order_id")["customer_unique_id"])).price.sum()
cust_orders = deliv.groupby("customer_unique_id").order_id.nunique()
cust_last = deliv.groupby("customer_unique_id").order_purchase_timestamp.max()
ref_date = deliv.order_purchase_timestamp.max() + pd.Timedelta(days=1)
rfm = pd.DataFrame({"R_days": (ref_date - cust_last).dt.days,
                    "F": cust_orders, "M": cust_rev}).dropna()
R["rfm_customers"] = len(rfm)
R["repeat_rate_pct"] = round(100 * float((rfm.F > 1).mean()), 1)
R["rfm_summary"] = {
    "median_recency_days": float(rfm.R_days.median()),
    "max_frequency": int(rfm.F.max()),
    "mean_monetary": round(float(rfm.M.mean()), 2),
    "median_monetary": round(float(rfm.M.median()), 2),
}
def qscore(s, ascending=True):
    r = s.rank(method="first")
    q = pd.qcut(r, 5, labels=[1, 2, 3, 4, 5]).astype(int)
    return q if ascending else 6 - q
rfm["R_score"] = qscore(rfm.R_days, ascending=False)
rfm["F_score"] = qscore(rfm.F, ascending=True)
rfm["M_score"] = qscore(rfm.M, ascending=True)
def segment(r):
    if r.R_score >= 4 and r.F_score >= 4 and r.M_score >= 4: return "Champions"
    if r.F_score >= 4: return "Loyal customers"
    if r.M_score >= 4 and r.F_score >= 2: return "Big spenders"
    if r.R_score >= 4 and r.F_score <= 2: return "New and promising"
    if r.R_score <= 2 and r.F_score >= 3: return "At risk"
    if r.R_score <= 2 and r.F_score <= 2: return "Hibernating"
    return "Regular customers"
rfm["segment"] = rfm.apply(segment, axis=1)
seg = rfm.groupby("segment").agg(customers=("M", "size"), revenue=("M", "sum"),
                                 mean_monetary=("M", "mean"))
seg["customer_share_pct"] = 100 * seg.customers / seg.customers.sum()
seg["revenue_share_pct"] = 100 * seg.revenue / seg.revenue.sum()
seg = seg.sort_values("customers", ascending=False)
R["rfm_segments"] = {k: {"customers": int(v.customers),
                         "customer_share_pct": round(float(v.customer_share_pct), 1),
                         "revenue": round(float(v.revenue), 2),
                         "revenue_share_pct": round(float(v.revenue_share_pct), 1),
                         "mean_monetary": round(float(v.mean_monetary), 2)}
                     for k, v in seg.iterrows()}

# sellers activity (delivered items)
dsel = ditems.groupby("seller_id").agg(items=("price", "size"),
                                       revenue=("price", "sum"))
R["sellers_active_delivered"] = len(dsel)
R["seller_revenue_top10_share_pct"] = round(
    100 * float(dsel.revenue.nlargest(10).sum()) / R["item_revenue"], 1)
R["seller_median_items"] = float(dsel["items"].median())

with open(os.path.join(PAPER, "analysis_results.json"), "w") as f:
    json.dump(R, f, indent=1, default=str)
print(json.dumps({k: R[k] for k in ["table_rows", "fact_tables_total_rows",
                                    "purchase_range", "total_orders",
                                    "delivered_orders", "item_revenue",
                                    "peak_month_orders", "rfm_customers",
                                    "repeat_rate_pct"]}, indent=1, default=str))

# ================= FIGURES =================
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.edgecolor": "#444444", "axes.linewidth": 0.8,
                     "axes.titlesize": 10, "axes.titleweight": "bold"})
ACC = "#1f5fa6"; ACC2 = "#c05621"; GRY = "#8a8a8a"

def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG, name), dpi=220)
    plt.close(fig); print("fig", name)

idx = pd.PeriodIndex(list(R["monthly"].keys()), freq="M").to_timestamp()
mo = [R["monthly"][k]["orders"] for k in R["monthly"]]
mr = [R["monthly"][k]["revenue"] / 1e6 for k in R["monthly"]]
fig, ax1 = plt.subplots(figsize=(7.0, 3.6))
ax1.bar(idx, mo, width=24, color=ACC, alpha=0.85, label="Delivered orders")
ax1.set_ylabel("Delivered orders"); ax1.set_xlabel("Purchase month")
ax2 = ax1.twinx(); ax2.plot(idx, mr, color=ACC2, lw=1.8, marker="o", ms=3,
                             label="Item revenue")
ax2.set_ylabel("Item revenue (R$ million)")
ax1.set_title("Monthly delivered orders and item revenue, Sep 2016 - Oct 2018")
save(fig, "fig1_monthly_trend.png")

top = cat.head(10).iloc[::-1]
fig, ax = plt.subplots(figsize=(7.0, 3.8))
ax.barh([c.replace("_", " ") for c in top.index], top.revenue / 1e6, color=ACC)
ax.set_xlabel("Item revenue (R$ million)")
ax.set_title("Item revenue by product category, top 10 (delivered orders)")
for i, v in enumerate(top.revenue / 1e6):
    ax.text(v + 0.03, i, f"{v:.2f}", va="center", fontsize=8)
save(fig, "fig2_categories.png")

stt = st.head(12).iloc[::-1]
fig, ax = plt.subplots(figsize=(7.0, 3.8))
ax.barh(stt.index, stt.orders, color=ACC)
ax.set_xlabel("Delivered orders")
ax.set_title("Delivered orders by customer state, top 12")
save(fig, "fig3_customer_states.png")

fig, ax = plt.subplots(figsize=(7.0, 3.4))
ax.barh(list(R["delivery_days_by_state"].keys()),
        list(R["delivery_days_by_state"].values()), color=ACC2)
ax.set_xlabel("Mean delivery time (days from purchase)")
ax.set_title("Mean delivery time by customer state (states with >= 200 orders)")
save(fig, "fig4_delivery_by_state.png")

ptd = pt.reindex(["credit_card", "boleto", "voucher", "debit_card", "not_defined"])
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4))
labels = [x.replace("_", " ") for x in ptd.index]
axes[0].bar(labels, ptd["rows_share_pct"], color=ACC)
axes[0].set_ylabel("% of payment rows"); axes[0].set_title("Payment rows")
axes[1].bar(labels, ptd["value_share_pct"], color=ACC2)
axes[1].set_ylabel("% of payment value"); axes[1].set_title("Payment value")
for a in axes:
    a.tick_params(axis="x", rotation=30, labelsize=8)
fig.suptitle("Payment methods in delivered orders", fontweight="bold")
save(fig, "fig5_payments.png")

inst = cc.payment_installments.value_counts().sort_index()
inst = inst[inst.index <= 12]
fig, ax = plt.subplots(figsize=(7.0, 3.2))
ax.bar(inst.index.astype(str), 100 * inst / len(cc), color=ACC)
ax.set_xlabel("Number of instalments (credit card)")
ax.set_ylabel("% of credit-card payments")
ax.set_title("Credit-card instalment distribution")
save(fig, "fig6_installments.png")

dm = dmonth
fig, ax = plt.subplots(figsize=(7.0, 3.6))
x = dm.index.astype(str)
ax.plot(x, dm.actual, marker="o", ms=3, lw=1.6, color=ACC, label="Actual")
ax.plot(x, dm.estimated, marker="s", ms=3, lw=1.6, color=GRY,
        label="Estimated at purchase")
ax.set_ylabel("Mean days from purchase")
ax.set_xlabel("Purchase month"); ax.legend(frameon=False)
ax.tick_params(axis="x", rotation=45, labelsize=7)
ax.set_title("Actual vs estimated delivery time by month")
save(fig, "fig7_delivery_trend.png")

fig, ax = plt.subplots(figsize=(7.0, 3.4))
scores = [1, 2, 3, 4, 5]
vals = [R["review_dist_pct"][str(s)] for s in scores]
ax.bar([str(s) for s in scores], vals, color=ACC)
ax.set_xlabel("Review score"); ax.set_ylabel("% of reviews")
ax.set_title("Distribution of review scores (delivered orders)")
for i, v in enumerate(vals):
    ax.text(i, v + 1, f"{v:.1f}%", ha="center", fontsize=8)
save(fig, "fig8_review_dist.png")

bgx = bg.reindex(order_b)
fig, ax = plt.subplots(figsize=(7.0, 3.4))
ax.bar([b.replace(" / ", "/\n") for b in order_b], bgx["mean"], color=ACC2)
ax.set_ylabel("Mean review score"); ax.set_ylim(0, 5)
ax.set_title("Mean review score by delivery delay")
for i, v in enumerate(bgx["mean"]):
    ax.text(i, v + 0.12, f"{v:.2f}", ha="center", fontsize=8)
save(fig, "fig9_review_delay.png")

segp = seg.iloc[::-1]
fig, ax = plt.subplots(figsize=(7.0, 3.8))
ax.barh(segp.index, segp.customer_share_pct, color=ACC)
ax.set_xlabel("% of customers")
ax.set_title("RFM customer segments (delivered orders)")
for i, v in enumerate(segp.customer_share_pct):
    ax.text(v + 0.4, i, f"{v:.1f}%", va="center", fontsize=8)
save(fig, "fig10_rfm.png")

print("DONE")
