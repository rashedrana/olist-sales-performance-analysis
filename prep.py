#!/usr/bin/env python3
"""Data prep for Project 4, Olist Sales Performance dashboard.
Builds: powerbi/data/*.csv (star schema), dashboard/data.json (web aggregates),
and stats_report.txt (verified numbers for QUESTIONS.md).
Sales scope for the web edition + headline stats: DELIVERED orders only
(96,478 of 99,441). Star-schema facts keep ALL rows with an OrderStatus column.
"""
import pandas as pd, numpy as np, json, os, collections

ROOT = os.path.expanduser('~/workspace/olist-sales-performance-analysis')
RAW = ROOT + '/data'
OUT = ROOT + '/dashboard/powerbi/data'
os.makedirs(OUT, exist_ok=True)
R = lambda f, **kw: pd.read_csv(os.path.join(RAW, f), **kw)

orders   = R('olist_orders_dataset.csv')
items    = R('olist_order_items_dataset.csv')
payments = R('olist_order_payments_dataset.csv')
reviews  = R('olist_order_reviews_dataset.csv', usecols=['order_id','review_score'])
revmsg   = R('olist_order_reviews_dataset.csv', usecols=['order_id','review_comment_message'])
customers= R('olist_customers_dataset.csv')
sellers  = R('olist_sellers_dataset.csv')
products = R('olist_products_dataset.csv')
trans    = R('product_category_name_translation.csv')

for c in ['order_purchase_timestamp','order_approved_at','order_delivered_carrier_date',
          'order_delivered_customer_date','order_estimated_delivery_date']:
    orders[c] = pd.to_datetime(orders[c], errors='coerce')

# category translation
tr = dict(zip(trans['product_category_name'], trans['product_category_name_english']))
products['CategoryEN'] = products['product_category_name'].map(tr)
products['CategoryEN'] = products['CategoryEN'].fillna(products['product_category_name']).fillna('unknown')
items = items.merge(products[['product_id','CategoryEN']], on='product_id', how='left')
items['CategoryEN'] = items['CategoryEN'].fillna('unknown')

orders = orders.merge(customers[['customer_id','customer_unique_id','customer_state','customer_city']],
                      on='customer_id', how='left')
orders['DeliveryDays']  = (orders['order_delivered_customer_date'] - orders['order_purchase_timestamp']).dt.total_seconds()/86400
orders['EstimatedDays'] = (orders['order_estimated_delivery_date'] - orders['order_purchase_timestamp']).dt.total_seconds()/86400
orders['IsLate'] = np.where(orders['order_status'].eq('delivered'),
                            (orders['order_delivered_customer_date'] > orders['order_estimated_delivery_date']).astype(float), np.nan)
rev_by_order = reviews.groupby('order_id')['review_score'].mean()
orders['ReviewScore'] = orders['order_id'].map(rev_by_order)
pay_by_order = payments.groupby('order_id').agg(PaymentTotal=('payment_value','sum'),
                                                 PaymentRows=('payment_value','size'),
                                                 MaxInstallments=('payment_installments','max')).reset_index()
orders = orders.merge(pay_by_order, on='order_id', how='left')
it_by_order = items.groupby('order_id').agg(ItemCount=('order_item_id','size'),
                                            ItemRevenue=('price','sum'),
                                            FreightTotal=('freight_value','sum')).reset_index()
orders = orders.merge(it_by_order, on='order_id', how='left')

DELIV = orders['order_status'].eq('delivered')
dorders = orders[DELIV].copy()
ditems  = items[items['order_id'].isin(set(dorders['order_id']))].copy()

# ================= STAR SCHEMA =================
cust_key = {cid:i+1 for i,cid in enumerate(sorted(customers['customer_id']))}
sell_key = {sid:i+1 for i,sid in enumerate(sorted(sellers['seller_id']))}
prod_key = {pid:i+1 for i,pid in enumerate(sorted(products['product_id']))}

dmin = orders['order_purchase_timestamp'].min().normalize()
dmax = orders['order_delivered_customer_date'].max().normalize()
dates = pd.date_range(dmin, dmax, freq='D')
dimdate = pd.DataFrame({'Date': dates})
dimdate['DateKey'] = dimdate['Date'].dt.strftime('%Y%m%d').astype(int)
dimdate['Date'] = dimdate['Date'].dt.strftime('%Y-%m-%d')
d0 = pd.to_datetime(dimdate['Date'])
dimdate['Year'] = d0.dt.year; dimdate['Month'] = d0.dt.month
dimdate['MonthName'] = d0.dt.strftime('%b'); dimdate['YearMonth'] = d0.dt.strftime('%Y-%m')
dimdate['Quarter'] = d0.dt.quarter; dimdate['YearQuarter'] = d0.dt.strftime('%Y') + '-Q' + d0.dt.quarter.astype(str)
dimdate['WeekdayNumber'] = d0.dt.weekday + 1; dimdate['Weekday'] = d0.dt.strftime('%a')
dimdate['IsWeekend'] = (d0.dt.weekday >= 5).map({True:'Yes', False:'No'})
dimdate.to_csv(OUT+'/DimDate.csv', index=False)

dimcust = customers.copy()
dimcust['CustomerKey'] = dimcust['customer_id'].map(cust_key)
dimcust = dimcust.rename(columns={'customer_id':'CustomerID','customer_unique_id':'CustomerUniqueID',
    'customer_city':'CustomerCity','customer_state':'CustomerState','customer_zip_code_prefix':'CustomerZipPrefix'})
dimcust[['CustomerKey','CustomerID','CustomerUniqueID','CustomerCity','CustomerState','CustomerZipPrefix']].to_csv(OUT+'/DimCustomer.csv', index=False)

dimsell = sellers.copy()
dimsell['SellerKey'] = dimsell['seller_id'].map(sell_key)
dimsell = dimsell.rename(columns={'seller_id':'SellerID','seller_city':'SellerCity','seller_state':'SellerState','seller_zip_code_prefix':'SellerZipPrefix'})
dimsell[['SellerKey','SellerID','SellerCity','SellerState','SellerZipPrefix']].to_csv(OUT+'/DimSeller.csv', index=False)

dimprod = products.copy()
dimprod['ProductKey'] = dimprod['product_id'].map(prod_key)
dimprod = dimprod.rename(columns={'product_id':'ProductID','product_category_name':'CategoryPT','CategoryEN':'CategoryEN',
    'product_weight_g':'WeightG','product_length_cm':'LengthCm','product_height_cm':'HeightCm','product_width_cm':'WidthCm'})
dimprod[['ProductKey','ProductID','CategoryPT','CategoryEN','WeightG','LengthCm','HeightCm','WidthCm']].to_csv(OUT+'/DimProduct.csv', index=False)

STATE_NAMES = {'AC':('Acre','North'),'AL':('Alagoas','Northeast'),'AM':('Amazonas','North'),'AP':('Amapá','North'),
 'BA':('Bahia','Northeast'),'CE':('Ceará','Northeast'),'DF':('Distrito Federal','Central-West'),
 'ES':('Espírito Santo','Southeast'),'GO':('Goiás','Central-West'),'MA':('Maranhão','Northeast'),
 'MG':('Minas Gerais','Southeast'),'MS':('Mato Grosso do Sul','Central-West'),'MT':('Mato Grosso','Central-West'),
 'PA':('Pará','North'),'PB':('Paraíba','Northeast'),'PE':('Pernambuco','Northeast'),'PI':('Piauí','Northeast'),
 'PR':('Paraná','South'),'RJ':('Rio de Janeiro','Southeast'),'RN':('Rio Grande do Norte','Northeast'),
 'RO':('Rondônia','North'),'RR':('Roraima','North'),'RS':('Rio Grande do Sul','South'),
 'SC':('Santa Catarina','South'),'SE':('Sergipe','Northeast'),'SP':('São Paulo','Southeast'),'TO':('Tocantins','North')}
dimstate = pd.DataFrame([{'StateCode':k,'StateName':v[0],'Region':v[1]} for k,v in sorted(STATE_NAMES.items())])
dimstate.to_csv(OUT+'/DimState.csv', index=False)

fo = orders.copy()
fo['DateKey'] = fo['order_purchase_timestamp'].dt.strftime('%Y%m%d').astype(int)
fo['CustomerKey'] = fo['customer_id'].map(cust_key)
fact_orders = pd.DataFrame({
    'OrderID': fo['order_id'], 'DateKey': fo['DateKey'], 'CustomerKey': fo['CustomerKey'],
    'CustomerState': fo['customer_state'], 'OrderStatus': fo['order_status'],
    'ItemCount': fo['ItemCount'], 'ItemRevenue': fo['ItemRevenue'].round(2), 'FreightTotal': fo['FreightTotal'].round(2),
    'PaymentTotal': fo['PaymentTotal'].round(2), 'PaymentRows': fo['PaymentRows'], 'MaxInstallments': fo['MaxInstallments'],
    'ReviewScore': fo['ReviewScore'].round(2), 'DeliveryDays': fo['DeliveryDays'].round(2),
    'EstimatedDays': fo['EstimatedDays'].round(2),
    'IsLate': fo['IsLate'].map({1.0:'Yes', 0.0:'No'})})
fact_orders.to_csv(OUT+'/FactOrders.csv', index=False)

fi = items.merge(orders[['order_id','order_purchase_timestamp','customer_id','customer_state','order_status']],
                 on='order_id', how='left')
fi = fi.merge(sellers[['seller_id','seller_state']], on='seller_id', how='left')
fact_items = pd.DataFrame({
    'OrderID': fi['order_id'], 'OrderItemSeq': fi['order_item_id'],
    'DateKey': fi['order_purchase_timestamp'].dt.strftime('%Y%m%d').astype(int),
    'CustomerKey': fi['customer_id'].map(cust_key), 'SellerKey': fi['seller_id'].map(sell_key),
    'ProductKey': fi['product_id'].map(prod_key), 'CustomerState': fi['customer_state'],
    'SellerState': fi['seller_state'], 'OrderStatus': fi['order_status'],
    'Price': fi['price'].round(2), 'FreightValue': fi['freight_value'].round(2)})
fact_items.to_csv(OUT+'/FactOrderItems.csv', index=False)

fp = payments.merge(orders[['order_id','order_purchase_timestamp','customer_id']], on='order_id', how='left')
fact_payments = pd.DataFrame({
    'OrderID': fp['order_id'], 'PaymentSeq': fp['payment_sequential'],
    'DateKey': fp['order_purchase_timestamp'].dt.strftime('%Y%m%d').astype(int),
    'CustomerKey': fp['customer_id'].map(cust_key), 'PaymentType': fp['payment_type'],
    'Installments': fp['payment_installments'], 'PaymentValue': fp['payment_value'].round(2)})
fact_payments.to_csv(OUT+'/FactPayments.csv', index=False)

star_counts = {t: len(pd.read_csv(OUT+'/'+t)) for t in
               ['DimDate.csv','DimCustomer.csv','DimSeller.csv','DimProduct.csv','DimState.csv','FactOrders.csv','FactOrderItems.csv','FactPayments.csv']}

# ================= WEB AGGREGATES (delivered scope) =================
dorders['Year'] = dorders['order_purchase_timestamp'].dt.year
dorders['MonthIdx'] = (dorders['order_purchase_timestamp'].dt.year-2016)*12 + dorders['order_purchase_timestamp'].dt.month - 9  # 2016-09 = 0
MONTHS = pd.period_range('2016-09','2018-08', freq='M')  # delivered scope: Sep-Oct 2018 purchases were still in transit at the snapshot
assert len(MONTHS) == 24
ditems = ditems.merge(dorders[['order_id','customer_state','Year','MonthIdx']], on='order_id', how='left')

cat_rev = ditems.groupby('CategoryEN')['price'].sum().sort_values(ascending=False)
TOPCATS = list(cat_rev.head(12).index)
def cat_bucket(c): return c if c in TOPCATS else 'Other'
ditems['CatBucket'] = ditems['CategoryEN'].map(cat_bucket)
# order -> set of category buckets (for order-level attribution)
ord_cats = ditems.groupby('order_id')['CatBucket'].apply(lambda s: sorted(set(s))).to_dict()

BUCKETS = [(0,5),(6,10),(11,15),(16,20),(21,30),(31,10**9)]
def bucket_idx(days):
    if pd.isna(days): return -1
    for i,(lo,hi) in enumerate(BUCKETS):
        if lo <= days <= hi: return i
    return -1

cells = {}
def cell_key(y, s, c): return f"{y}|{s}|{c}"
def get_cell(y, s, c):
    k = cell_key(y, s, c)
    if k not in cells:
        cells[k] = dict(rev=0.0, freight=0.0, items=0, orders=0, dsum=0.0, dcnt=0,
                        ssum=0.0, scnt=0, late=0, mrev=[0.0]*24, mord=[0]*24,
                        bk=[[0.0,0] for _ in range(6)])
    return cells[k]

# item-level measures
for (y, st, cb), g in ditems.groupby(['Year','customer_state','CatBucket']):
    for yy in ('ALL', str(y)):
        cl = get_cell(yy, st, cb); cl['rev'] += g['price'].sum(); cl['freight'] += g['freight_value'].sum(); cl['items'] += len(g)
        clA = get_cell(yy, 'ALL', cb); clA['rev'] += g['price'].sum(); clA['freight'] += g['freight_value'].sum(); clA['items'] += len(g)
        clB = get_cell(yy, st, 'ALL'); clB['rev'] += g['price'].sum(); clB['freight'] += g['freight_value'].sum(); clB['items'] += len(g)
        clC = get_cell(yy, 'ALL', 'ALL'); clC['rev'] += g['price'].sum(); clC['freight'] += g['freight_value'].sum(); clC['items'] += len(g)
# monthly item revenue per (year-scope is global month idx; attribute to order's own year cell and ALL)
for (mi, st, cb), g in ditems.groupby(['MonthIdx','customer_state','CatBucket']):
    y = 2016 + (mi + 8)//12
    for yy in ('ALL', str(y)):
        for s_, c_ in ((st, cb), ('ALL', cb), (st, 'ALL'), ('ALL','ALL')):
            get_cell(yy, s_, c_)['mrev'][mi] += g['price'].sum()
# order-level measures
for oid, o in dorders.set_index('order_id').iterrows():
    y, st = o['Year'], o['customer_state']; mi = int(o['MonthIdx'])
    cats = ord_cats.get(oid, ['Other'])
    for yy in ('ALL', str(y)):
        for c_ in cats + ['ALL']:
            for s_ in (st, 'ALL'):
                cl = get_cell(yy, s_, c_)
                cl['orders'] += 1; cl['mord'][mi] += 1
                if not pd.isna(o['DeliveryDays']):
                    cl['dsum'] += o['DeliveryDays']; cl['dcnt'] += 1
                    b = bucket_idx(o['DeliveryDays'])
                    if b >= 0 and not pd.isna(o['ReviewScore']):
                        cl['bk'][b][0] += o['ReviewScore']; cl['bk'][b][1] += 1
                if not pd.isna(o['ReviewScore']): cl['ssum'] += o['ReviewScore']; cl['scnt'] += 1
                if o['IsLate'] == 1.0: cl['late'] += 1

for cl in cells.values():
    cl['rev'] = round(cl['rev'],2); cl['freight'] = round(cl['freight'],2); cl['dsum'] = round(cl['dsum'],2); cl['ssum'] = round(cl['ssum'],2)
    cl['mrev'] = [round(v,2) for v in cl['mrev']]
    cl['bk'] = [[round(a,2), b] for a,b in cl['bk']]

# payments cube (delivered orders): year|state -> type -> stats
dpay = payments[payments['order_id'].isin(set(dorders['order_id']))].merge(
    dorders[['order_id','customer_state','Year']], on='order_id', how='left')
pay = {}
for (y, st, t), g in dpay.groupby(['Year','customer_state','payment_type']):
    for yy in ('ALL', str(y)):
        for s_ in (st, 'ALL'):
            k = f"{yy}|{s_}"; pay.setdefault(k, {})
            e = pay[k].setdefault(t, dict(value=0.0, orders=0, inst=0, rows=0))
            e['value'] += g['payment_value'].sum(); e['orders'] += g['order_id'].nunique()
            e['inst'] += g['payment_installments'].sum(); e['rows'] += len(g)
for k in pay:
    for t in pay[k]: pay[k][t]['value'] = round(pay[k][t]['value'],2)

# weekday / hour cube (delivered orders)
wh = {}
dorders['Weekday'] = dorders['order_purchase_timestamp'].dt.weekday
dorders['Hour'] = dorders['order_purchase_timestamp'].dt.hour
for (y, st), g in dorders.groupby(['Year','customer_state']):
    for yy in ('ALL', str(y)):
        for s_ in (st, 'ALL'):
            k = f"{yy}|{s_}"; e = wh.setdefault(k, dict(weekday=[0]*7, hour=[0]*24))
            e['weekday'] = [a+int(b) for a,b in zip(e['weekday'], g['Weekday'].value_counts().reindex(range(7), fill_value=0))]
            e['hour'] = [a+int(b) for a,b in zip(e['hour'], g['Hour'].value_counts().reindex(range(24), fill_value=0))]

# retrofit aggregates (Q15-Q20: choropleth / treemap / heatmap / funnel / waterfall / word cloud)
ALLCATS = list(cat_rev.index)  # all 74 categories, revenue-desc
ALLSTATES = sorted(dorders['customer_state'].dropna().unique())
# full category revenue per year-scope x state-scope (treemap + waterfall read this)
_gcs = ditems.groupby(['Year','customer_state','CategoryEN'])['price'].sum()
_gyc = ditems.groupby(['Year','CategoryEN'])['price'].sum()
_gsc = ditems.groupby(['customer_state','CategoryEN'])['price'].sum()
def _cat_arr(series):
    d = series.to_dict() if series is not None else {}
    return [round(float(d.get(c, 0.0)), 2) for c in ALLCATS]
catFull = {}
for yy in ('ALL','2016','2017','2018'):
    for st in ['ALL'] + ALLSTATES:
        if yy == 'ALL' and st == 'ALL': s = cat_rev
        elif yy == 'ALL': s = _gsc.loc[st] if st in _gsc.index.get_level_values(0) else None
        elif st == 'ALL': s = _gyc.loc[int(yy)] if int(yy) in _gyc.index.get_level_values(0) else None
        else:
            key = (int(yy), st)
            s = _gcs.loc[key] if key in _gcs.index else None
        catFull[f"{yy}|{st}"] = _cat_arr(s)
# weekday x hour matrix per year-scope x state-scope (heatmap)
whMatrix = {}
def _whm(k):
    if k not in whMatrix: whMatrix[k] = [[0]*24 for _ in range(7)]
    return whMatrix[k]
for (y, st), g in dorders.groupby(['Year','customer_state']):
    cnt = g.groupby(['Weekday','Hour']).size()
    for yy in ('ALL', str(y)):
        for s_ in (st, 'ALL'):
            m = _whm(f"{yy}|{s_}")
            for (wd, hr), n in cnt.items(): m[int(wd)][int(hr)] += int(n)
# order pipeline over ALL orders (funnel; milestone timestamps + status counts)
funnel = dict(
    created=int(len(orders)),
    approved=int(orders['order_approved_at'].notna().sum()),
    shipped=int(orders['order_delivered_carrier_date'].notna().sum()),
    delivered=int((orders['order_status'] == 'delivered').sum()),
    canceled=int((orders['order_status'] == 'canceled').sum()))
# word frequencies in delivered orders' written review comments (word cloud)
import re as _re
STOP_PT = set('''de a o que e do da em um para com nao não uma os no se na por pelo as dos como mas foi ao ele das tem à seu sua ou quando muito há nos já está eu também só pela pelo até isso ela entre era depois sem mesmo aos ter seus quem nas me esse eles estão você tinha foram essa num nem suas meu às minha têm numa pelos elas havia seja qual será nós tenho lhe deles essas esses esta dele vocês vos lhes ser são este estes esta estas esse esses essa essas aquele aqueles aquela aquelas isto aquilo nuns numas dum duma mais pois porém apenas ainda pra pro tá ta né ai aí lá cá'''.split())
_msgs = revmsg[revmsg['order_id'].isin(set(dorders['order_id']))]['review_comment_message'].fillna('').str.strip()
_msgs = _msgs[_msgs != '']
_wc = collections.Counter()
for _msg in _msgs.str.lower():
    for _w in _re.findall(r'[a-zà-ÿ]{3,}', _msg):
        if _w not in STOP_PT: _wc[_w] += 1
wordcloud = {'comments': int(len(_msgs)), 'distinct': int(len(_wc)),
             'words': [{'w': w, 'n': int(n)} for w, n in _wc.most_common(40)]}

states_present = sorted(dorders['customer_state'].dropna().unique())
data = {
 'months': [str(m) for m in MONTHS],
 'monthLabels': [m.strftime('%b %y') for m in MONTHS],
 'years': [2016,2017,2018],
 'states': states_present,
 'stateNames': {s: STATE_NAMES[s][0] for s in states_present},
 'regions': {s: STATE_NAMES[s][1] for s in states_present},
 'categories': TOPCATS + ['Other'],
 'cells': cells, 'payments': pay, 'weekdayHour': wh,
 'allCategories': ALLCATS, 'catFull': catFull, 'whMatrix': whMatrix,
 'funnel': funnel, 'wordCloud': wordcloud,
}
with open(ROOT+'/dashboard/data.json','w') as f: json.dump(data, f, separators=(',',':'), default=lambda x: int(x) if isinstance(x, np.integer) else float(x))
print('data.json bytes:', os.path.getsize(ROOT+'/dashboard/data.json'), '| cells:', len(cells))

# ================= STATS FOR QUESTIONS =================
S = []
def p(*a): S.append(' '.join(str(x) for x in a))
trev = ditems['price'].sum(); tfreight = ditems['freight_value'].sum()
nord = len(dorders)
p('== HEADLINE (delivered scope) ==')
p(f'orders_delivered={nord} of {len(orders)} total | canceled={int((orders.order_status=="canceled").sum())} | items={len(ditems)}')
p(f'item_revenue=R$ {trev:,.2f} | freight=R$ {tfreight:,.2f} | freight_share={tfreight/trev*100:.1f}%')
p(f'AOV (rev/orders)=R$ {trev/nord:,.2f} | avg items/order={len(ditems)/nord:.2f}')
p(f'avg delivery days={dorders.DeliveryDays.mean():.1f} | median={dorders.DeliveryDays.median():.1f} | avg review={dorders.ReviewScore.mean():.2f}')
p(f'late rate={dorders.IsLate.mean()*100:.1f}% | on-time={(1-dorders.IsLate.mean())*100:.1f}%')
p('== BY YEAR ==')
for y in (2016,2017,2018):
    g = dorders[dorders.Year==y]; gi = ditems[ditems.Year==y]
    p(f'{y}: orders={len(g)} rev=R$ {gi.price.sum():,.0f} AOV=R$ {gi.price.sum()/len(g):,.2f} deliv={g.DeliveryDays.mean():.1f}d review={g.ReviewScore.mean():.2f} late={g.IsLate.mean()*100:.1f}%')
p('== MONTHLY (orders, revenue) ==')
mo = dorders.groupby('MonthIdx').size(); mr = ditems.groupby('MonthIdx')['price'].sum()
for i in range(24):
    p(f'{MONTHS[i]}: orders={int(mo.get(i,0))} rev=R$ {mr.get(i,0):,.0f}')
peak = int(mr.idxmax()); p(f'peak revenue month={MONTHS[peak]} R$ {mr.max():,.0f}; peak orders month={MONTHS[int(mo.idxmax())]} {int(mo.max())}')
nov17 = (2017-2016)*12 + 11 - 9; oct17 = nov17-1
p(f'Black Friday check: Nov-2017 orders={int(mo.get(nov17,0))} vs Oct-2017={int(mo.get(oct17,0))} ({(mo.get(nov17,0)/mo.get(oct17,1)-1)*100:+.0f}%); Nov-2017 rev=R$ {mr.get(nov17,0):,.0f} vs Oct R$ {mr.get(oct17,0):,.0f}')
cum = mr.cumsum(); cross = [MONTHS[i] for i in range(24) if cum.get(i,0) >= 1e7]
p(f'cumulative revenue crosses R$10M in: {cross[0] if cross else "never"}')
p('== STATES ==')
sr = ditems.groupby('customer_state')['price'].sum().sort_values(ascending=False)
so = dorders.groupby('customer_state').size().sort_values(ascending=False)
for s in sr.index:
    p(f'{s}: rev=R$ {sr[s]:,.0f} ({sr[s]/trev*100:.1f}%) orders={int(so[s])}')
p(f'SP share of revenue={sr.get("SP",0)/trev*100:.1f}% | top3 states share={sr.head(3).sum()/trev*100:.1f}% | states present={len(sr)}')
reg = ditems.assign(Region=ditems['customer_state'].map(lambda s: STATE_NAMES[s][1])).groupby('Region')['price'].sum().sort_values(ascending=False)
for r_, v in reg.items(): p(f'region {r_}: R$ {v:,.0f} ({v/trev*100:.1f}%)')
dd = dorders.groupby('customer_state')['DeliveryDays'].mean().sort_values()
p('delivery days by state fastest:', {k: round(v,1) for k,v in dd.head(3).items()}, '| slowest:', {k: round(v,1) for k,v in dd.tail(3).items()})
fs = ditems.groupby('customer_state').apply(lambda g: g['freight_value'].sum()/g['price'].sum()*100, include_groups=False).sort_values(ascending=False)
p('freight share by state highest:', {k: round(v,1) for k,v in fs.head(3).items()}, '| lowest:', {k: round(v,1) for k,v in fs.tail(3).items()})
p('== STATE RANK BY YEAR (revenue) ==')
for y in (2016,2017,2018):
    r_ = ditems[ditems.Year==y].groupby('customer_state')['price'].sum().sort_values(ascending=False)
    p(y, 'top5:', {k: round(v/trev*0+ v,0) for k,v in r_.head(5).items()}, '| ranks:', {s: int(r_.index.get_loc(s))+1 for s in ['SP','RJ','MG','RS','PR'] if s in r_.index})
p('== CATEGORIES ==')
for cname, v in cat_rev.items(): p(f'cat {cname}: R$ {v:,.0f} ({v/trev*100:.1f}%)')
p(f'top category={cat_rev.index[0]} {cat_rev.iloc[0]/trev*100:.1f}% | top10 share={cat_rev.head(10).sum()/trev*100:.1f}% | categories total={len(cat_rev)}')
cat_orders = ditems.groupby('CategoryEN')['order_id'].nunique().sort_values(ascending=False)
p('top cat by orders:', {k: int(v) for k,v in cat_orders.head(3).items()})
cat_review = ditems.merge(dorders[['order_id','ReviewScore']], on='order_id').groupby('CategoryEN')['ReviewScore'].mean()
cat_cnt = ditems.groupby('CategoryEN')['order_id'].nunique()
elig = cat_review[cat_cnt>=500].sort_values(ascending=False)
p('best reviewed cats (>=500 orders):', {k: round(v,2) for k,v in elig.head(3).items()}, '| worst:', {k: round(v,2) for k,v in elig.tail(3).items()})
p('== PAYMENTS (delivered scope) ==')
pt = dpay.groupby('payment_type').agg(value=('payment_value','sum'), rows=('payment_value','size'),
                                      orders=('order_id','nunique'), inst=('payment_installments','mean'))
tot_pay = pt['value'].sum()
for t, r_ in pt.sort_values('value', ascending=False).iterrows():
    p(f'{t}: value=R$ {r_["value"]:,.0f} ({r_["value"]/tot_pay*100:.1f}%) orders={int(r_["orders"])} ({r_["orders"]/nord*100:.1f}%) avg installments={r_["inst"]:.1f} avg ticket=R$ {r_["value"]/r_["rows"]:,.2f}')
cc = dpay[dpay.payment_type=='credit_card']
p(f'credit card: orders with >1 installment share={(cc.payment_installments>1).mean()*100:.0f}% | max installments={int(cc.payment_installments.max())} | value share paid in 1 installment={cc[cc.payment_installments==1].payment_value.sum()/cc.payment_value.sum()*100:.0f}%')
p('== DELIVERY vs REVIEW ==')
ontime = dorders[dorders.IsLate==0]; late = dorders[dorders.IsLate==1]
p(f'on-time: n={len(ontime)} avg review={ontime.ReviewScore.mean():.2f} avg days={ontime.DeliveryDays.mean():.1f} | late: n={len(late)} avg review={late.ReviewScore.mean():.2f} avg days={late.DeliveryDays.mean():.1f}')
for i,(lo,hi) in enumerate(BUCKETS):
    g = dorders[(dorders.DeliveryDays>=lo)&(dorders.DeliveryDays<=hi)]
    p(f'bucket {lo}-{hi if hi<1e8 else "+"}: orders={len(g)} avg review={g.ReviewScore.mean():.2f}')
sd = dorders['ReviewScore'].round().value_counts(normalize=True).sort_index()
p('review score distribution %:', {int(k): round(v*100,1) for k,v in sd.items()})
p('5-star share of reviewed orders:', f'{(dorders.ReviewScore==5).mean()*100:.1f}% (of orders with a review, n={dorders.ReviewScore.notna().sum()})')
p('== CUSTOMERS ==')
per_person = dorders.groupby('customer_unique_id').size()
p(f'unique people (delivered scope)={len(per_person)} | repeat buyers={(per_person>1).sum()} | repeat rate={(per_person>1).mean()*100:.1f}% | max orders by one person={int(per_person.max())}')
p('== SELLERS ==')
sel_rev = ditems.groupby('seller_id')['price'].sum().sort_values(ascending=False)
p(f'sellers with delivered sales={len(sel_rev)} of {len(sellers)} | top1=R$ {sel_rev.iloc[0]:,.0f} ({sel_rev.iloc[0]/trev*100:.1f}%) | top10 share={sel_rev.head(10).sum()/trev*100:.1f}% | top100 share={sel_rev.head(100).sum()/trev*100:.1f}%')
sel_items = ditems.groupby('seller_id').size()
p(f'sellers with exactly 1 item sold: {(sel_items==1).sum()} ({(sel_items==1).mean()*100:.0f}%)')
p('== WEEKDAY / HOUR (delivered orders) ==')
wd = dorders['Weekday'].value_counts().reindex(range(7))
p('weekday Mon..Sun orders:', [int(v) for v in wd], '| busiest hour:', int(dorders['Hour'].value_counts().idxmax()), 'with', int(dorders['Hour'].value_counts().max()), 'orders')
p('hour distribution:', [int(v) for v in dorders['Hour'].value_counts().reindex(range(24), fill_value=0)])
p('== WATERFALL 2017->2018 category contributions ==')
c17 = ditems[ditems.Year==2017].groupby('CategoryEN')['price'].sum(); c18 = ditems[ditems.Year==2018].groupby('CategoryEN')['price'].sum()
bridge = (c18 - c17).fillna(0).sort_values(ascending=False)
p(f'2017 rev=R$ {c17.sum():,.0f} -> 2018 rev=R$ {c18.sum():,.0f} (delta {c18.sum()-c17.sum():+,.0f}); note 2018 = Jan-Oct only')
p('top gains:', {k: round(v,0) for k,v in bridge.head(4).items()}, '| top declines:', {k: round(v,0) for k,v in bridge.tail(3).items()})
p('== DECOMPOSITION ==')
se = reg.get('Southeast',0)
p(f'Southeast share={se/trev*100:.1f}% | SP within Southeast={sr.get("SP",0)/se*100:.1f}% | top category within SP: ')
sp_items = ditems[ditems.customer_state=='SP']
spc = sp_items.groupby('CategoryEN')['price'].sum().sort_values(ascending=False)
p({k: f'R$ {v:,.0f} ({v/sp_items.price.sum()*100:.1f}%)' for k,v in spc.head(3).items()})
p('== MISC ==')
p(f'canceled share of all orders={625/99441*100:.1f}% | orders with no items at all={99441-98666}')
p(f'avg freight per order=R$ {tfreight/nord:,.2f} | AOV incl freight=R$ {(trev+tfreight)/nord:,.2f}')
p(f'2017 calendar-month seasonality (rev): ', {MONTHS[i].strftime('%b'): round(mr.get(i,0),0) for i in range(4,16)})
p('star schema rows:', star_counts)

p('== RETROFIT Q15-Q20 ==')
p(f'funnel: created={funnel["created"]} approved={funnel["approved"]} shipped={funnel["shipped"]} delivered={funnel["delivered"]} canceled={funnel["canceled"]}')
p(f'funnel pct of created: approved={funnel["approved"]/funnel["created"]*100:.1f}% shipped={funnel["shipped"]/funnel["created"]*100:.1f}% delivered={funnel["delivered"]/funnel["created"]*100:.1f}% canceled={funnel["canceled"]/funnel["created"]*100:.1f}%')
_cf = dict(zip(ALLCATS, catFull['ALL|ALL']))
_top15 = sum(list(_cf.values())[:15]); _oth = trev - _top15
p(f'treemap: top15 share={_top15/trev*100:.1f}% | other 59 cats=R$ {_oth:,.0f} ({_oth/trev*100:.1f}%)')
_aov = (sr / so).sort_values(ascending=False)
p('AOV by state highest:', {k: round(v,2) for k,v in _aov.head(4).items()}, '| lowest:', {k: round(v,2) for k,v in _aov.tail(4).items()})
p(f'states under 1% revenue share: {int((sr/trev*100<1).sum())} | bottom-24 combined=R$ {sr.sort_values().head(24).sum():,.0f} vs SP=R$ {sr["SP"]:,.0f}')
_m = whMatrix['ALL|ALL']; _peak = max((v, wd, hr) for wd, row in enumerate(_m) for hr, v in enumerate(row))
p(f'heatmap peak: weekday={_peak[1]} hour={_peak[2]} orders={_peak[0]} | weekend share={sum(sum(r) for r in _m[5:])/sum(sum(r) for r in _m)*100:.1f}% | 09-18h share={sum(sum(r[9:19]) for r in _m)/sum(sum(r) for r in _m)*100:.1f}% | 00-05h share={sum(sum(r[0:6]) for r in _m)/sum(sum(r) for r in _m)*100:.1f}%')
_d17 = dict(zip(ALLCATS, catFull['2017|ALL'])); _d18 = dict(zip(ALLCATS, catFull['2018|ALL']))
_dl = sorted(((c, _d18[c]-_d17[c]) for c in ALLCATS), key=lambda t: -t[1])
_g5 = _dl[:5]; _l3 = _dl[-3:]; _rest = _dl[5:-3]
p('waterfall (correct zero-filled bridge): gains5:', {k: round(v,0) for k,v in _g5}, '| losses3:', {k: round(v,0) for k,v in _l3},
  f'| other {len(_rest)} cats net={sum(v for _,v in _rest):+,.0f} | bridge check={sum(v for _,v in _g5)+sum(v for _,v in _l3)+sum(v for _,v in _rest):+,.0f} vs delta={sum(_d18.values())-sum(_d17.values()):+,.0f}')
p('categories present in only one of 2017/2018:', [c for c in ALLCATS if (_d17[c]==0) != (_d18[c]==0)])
p(f'wordcloud: comments={wordcloud["comments"]} distinct={wordcloud["distinct"]} top15:', [(w["w"], w["n"]) for w in wordcloud["words"][:15]])

with open(ROOT+'/stats_report.txt','w') as f: f.write('\n'.join(S))
print('\n'.join(S))
