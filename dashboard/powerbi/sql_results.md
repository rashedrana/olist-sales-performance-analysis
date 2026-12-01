# SQL results: Olist Sales Performance

Every query in `queries.sql`, run in SQLite against the star-schema CSVs in `dashboard/powerbi/data/` (loaded as TEXT; the CASTs in the SQL do the typing). All sales figures use delivered orders only, the dashboard's stated scope. Each result is cross-checked against `QUESTIONS.md` and `stats_report.txt`; the check is written under each table.

## 1. Q1. Headline: how big is the business? (QUESTIONS.md Q1)

| delivered_orders | item_revenue | avg_order_value | avg_delivery_days | avg_review_score | freight_total |
|------------------|--------------|-----------------|-------------------|------------------|---------------|
| 96478            | 13221498.11  | 137.04          | 12.6              | 4.16             | 2198275.64    |

Check: Matches QUESTIONS.md Q1 and stats_report.txt exactly: 96,478 delivered orders, R$13,221,498.11 item revenue, AOV R$137.04, 12.6 avg delivery days, 4.16 avg review, R$2,198,275.64 freight.

## 2. Q2. Monthly revenue and orders; the Black Friday spike (QUESTIONS.md Q2)

| month   | orders | revenue   |
|---------|--------|-----------|
| 2016-09 | 1      | 134.97    |
| 2016-10 | 265    | 40325.11  |
| 2016-12 | 1      | 10.9      |
| 2017-01 | 750    | 111798.36 |
| 2017-02 | 1653   | 234223.4  |
| 2017-03 | 2546   | 359198.85 |
| 2017-04 | 2303   | 340669.68 |
| 2017-05 | 3546   | 489338.25 |
| 2017-06 | 3135   | 421923.37 |
| 2017-07 | 3872   | 481604.52 |
| 2017-08 | 4193   | 554699.7  |
| 2017-09 | 4150   | 607399.67 |
| 2017-10 | 4478   | 648247.65 |
| 2017-11 | 7289   | 987765.37 |
| 2017-12 | 5513   | 726033.19 |
| 2018-01 | 7069   | 924645    |
| 2018-02 | 6555   | 826437.13 |
| 2018-03 | 7003   | 953356.25 |
| 2018-04 | 6798   | 973534.09 |
| 2018-05 | 6749   | 977544.69 |
| 2018-06 | 6099   | 856077.86 |
| 2018-07 | 6159   | 867953.46 |
| 2018-08 | 6351   | 838576.64 |

Check: Matches QUESTIONS.md Q2 and stats_report.txt: peak month November 2017 (R$987,765, 7,289 orders) vs October 2017 (R$648,248, 4,478 orders, +62.8% orders); 2016-11 has 0 delivered orders (the known source gap).

## 3. Q3. Growth by year, and the month cumulative revenue crosses R$10M (QUESTIONS.md Q2, Q12)

| month   | revenue   | cum_revenue |
|---------|-----------|-------------|
| 2018-05 | 977544.69 | 10658890.15 |

Check: Matches QUESTIONS.md Q12: cumulative revenue first reaches R$10M in 2018-05.

## 4. Q4. Where does the money come from? Top 10 states (QUESTIONS.md Q3, Q9)

| state | state_name        | orders | revenue    | revenue_share_pct |
|-------|-------------------|--------|------------|-------------------|
| SP    | São Paulo         | 40501  | 5067633.16 | 38.3              |
| RJ    | Rio de Janeiro    | 12350  | 1759651.13 | 13.3              |
| MG    | Minas Gerais      | 11354  | 1552481.83 | 11.7              |
| RS    | Rio Grande do Sul | 5345   | 728897.47  | 5.5               |
| PR    | Paraná            | 4923   | 666063.51  | 5                 |
| SC    | Santa Catarina    | 3546   | 507012.13  | 3.8               |
| BA    | Bahia             | 3256   | 493584.14  | 3.7               |
| DF    | Distrito Federal  | 2080   | 296498.41  | 2.2               |
| GO    | Goiás             | 1957   | 282836.7   | 2.1               |
| ES    | Espírito Santo    | 1995   | 268643.45  | 2                 |

Check: Matches QUESTIONS.md Q3/Q9 exactly: SP R$5,067,633 (38.3%), RJ R$1,759,651 (13.3%), MG R$1,552,482 (11.7%); top 3 hold 63.4%.

## 5. Q5. What sells? Top 12 categories (QUESTIONS.md Q4)

| category              | items | revenue    | revenue_share_pct |
|-----------------------|-------|------------|-------------------|
| health_beauty         | 9465  | 1233131.72 | 9.3               |
| watches_gifts         | 5859  | 1166176.98 | 8.8               |
| bed_bath_table        | 10953 | 1023434.76 | 7.7               |
| sports_leisure        | 8431  | 954852.55  | 7.2               |
| computers_accessories | 7644  | 888724.61  | 6.7               |
| furniture_decor       | 8160  | 711927.69  | 5.4               |
| housewares            | 6795  | 615628.69  | 4.7               |
| cool_stuff            | 3718  | 610204.1   | 4.6               |
| auto                  | 4140  | 578966.65  | 4.4               |
| toys                  | 4030  | 471286.48  | 3.6               |
| garden_tools          | 4268  | 470495.28  | 3.6               |
| baby                  | 2982  | 400421.84  | 3                 |

Check: Matches QUESTIONS.md Q4 exactly: health & beauty R$1,233,132 (9.3%), watches & gifts R$1,166,177 (8.8%), bed, bath & table R$1,023,435 (7.7%); top 10 share 62.4%.

## 6. Q6. How do customers pay? Payment mix, delivered orders (QUESTIONS.md Q5)

| payment_type | payment_rows | orders | value_paid  | value_share_pct | avg_installments |
|--------------|--------------|--------|-------------|-----------------|------------------|
| credit_card  | 74586        | 74304  | 12101094.88 | 78.5            | 3.5              |
| boleto       | 19191        | 19191  | 2769932.58  | 18              | 1                |
| voucher      | 5493         | 3679   | 343013.19   | 2.2             | 1                |
| debit_card   | 1486         | 1485   | 208421.12   | 1.4             | 1                |

Check: Matches QUESTIONS.md Q5 exactly: credit card 78.5% of value (R$12,101,095), boleto 18.0%, voucher 2.2%, debit card 1.4%; credit avg 3.5 installments.

## 7. Q7. Does slow delivery hurt satisfaction? Review by delivery-time band (QUESTIONS.md Q6)

| delivery_band | orders | avg_review_score |
|---------------|--------|------------------|
| 0-5 days      | 13418  | 4.45             |
| 6-10 days     | 27197  | 4.36             |
| 11-15 days    | 17947  | 4.25             |
| 16-20 days    | 8974   | 4.1              |
| 21-30 days    | 7890   | 3.61             |
| 31+ days      | 4009   | 2.18             |

Check: Matches QUESTIONS.md Q6: avg review 4.45 / 4.36 / 4.25 / 4.10 / 3.61 / 2.18 across the six bands, and the reviewed-order counts match the dashboard's bk cells (13,374 / 27,105 / 17,890 / 8,930 / 7,882 / 4,007) up to a handful of orders that FactOrders' 2-dp rounding of DeliveryDays moves across a band edge. The bands have gaps (see the comment in queries.sql): 16,752 delivered orders (17.4%) have a fractional delivery time in a gap and sit in no band, in the dashboard and here alike.

## 8. Q8. On-time vs late: the punctuality gap (QUESTIONS.md Q6, Q11)

| late | orders | avg_review_score | avg_delivery_days |
|------|--------|------------------|-------------------|
| No   | 88652  | 4.29             | 10.9              |
| Yes  | 7826   | 2.57             | 31.5              |

Check: Matches QUESTIONS.md Q6/Q11: late orders average 2.57 stars and 31.5 days vs 4.29 stars and 10.9 days on time; 7,826 late of 96,478.

## 9. Q9. The 2017 -> 2018 revenue bridge by category (QUESTIONS.md Q7, Q19)

| category                                      | revenue_2017 | revenue_2018 | change     |
|-----------------------------------------------|--------------|--------------|------------|
| health_beauty                                 | 473833       | 755724.5     | 281891.5   |
| watches_gifts                                 | 475610.71    | 687855.2     | 212244.49  |
| housewares                                    | 222518.16    | 391823.46    | 169305.3   |
| auto                                          | 234550.09    | 343288.3     | 108738.21  |
| computers_accessories                         | 391786.29    | 496269.3     | 104483.01  |
| construction_tools_construction               | 19221.88     | 122886.61    | 103664.73  |
| baby                                          | 148434.88    | 250615.79    | 102180.91  |
| sports_leisure                                | 435674.14    | 517166.26    | 81492.12   |
| home_appliances_2                             | 21051.09     | 86902.86     | 65851.77   |
| furniture_decor                               | 324587.6     | 381649.57    | 57061.97   |
| small_appliances_home_oven_and_coffee         | 734.79       | 45854.77     | 45119.98   |
| electronics                                   | 55200.34     | 99735.6      | 44535.26   |
| pet_shop                                      | 84156.32     | 126849.64    | 42693.32   |
| bed_bath_table                                | 490596.92    | 532358.85    | 41761.93   |
| stationery                                    | 91472.94     | 132315.75    | 40842.81   |
| telephony                                     | 135508.26    | 174123.68    | 38615.42   |
| home_construction                             | 23742.45     | 57665.12     | 33922.67   |
| home_appliances                               | 23071.73     | 55760.75     | 32689.02   |
| construction_tools_lights                     | 4053.48      | 35903.52     | 31850.04   |
| musical_instruments                           | 78488.46     | 105827.28    | 27338.82   |
| construction_tools_safety                     | 7846.9       | 30926.32     | 23079.42   |
| industry_commerce_and_business                | 8656.67      | 29482.54     | 20825.87   |
| audio                                         | 17452.67     | 32960.94     | 15508.27   |
| office_furniture                              | 126275.08    | 140578.35    | 14303.27   |
| signaling_and_security                        | 4248.81      | 17066.24     | 12817.43   |
| drinks                                        | 4646.65      | 16883.19     | 12236.54   |
| agro_industry_and_commerce                    | 29179.2      | 41386.9      | 12207.7    |
| food                                          | 8346.38      | 20304.87     | 11958.49   |
| kitchen_dining_laundry_garden_furniture       | 18522.15     | 27009.83     | 8487.68    |
| books_general_interest                        | 18446        | 26856.15     | 8410.15    |
| costruction_tools_tools                       | 4087.29      | 11816.66     | 7729.37    |
| costruction_tools_garden                      | 8731.89      | 16364.39     | 7632.5     |
| books_technical                               | 5762.22      | 12940.01     | 7177.79    |
| art                                           | 8981.34      | 14675.96     | 5694.62    |
| cine_photo                                    | 695          | 5979.47      | 5284.47    |
| portateis_cozinha_e_preparadores_de_alimentos | 0            | 3933.63      | 3933.63    |
| christmas_supplies                            | 2826.94      | 5910.9       | 3083.96    |
| music                                         | 1558.39      | 4475.96      | 2917.57    |
| furniture_bedroom                             | 8238.63      | 10813.17     | 2574.54    |
| books_imported                                | 947.99       | 3470.87      | 2522.88    |
| arts_and_craftmanship                         | 151.89       | 1662.12      | 1510.23    |
| diapers_and_hygiene                           | 76           | 1289.89      | 1213.89    |
| party_supplies                                | 1843.4       | 2621.79      | 778.39     |
| flowers                                       | 270.5        | 839.54       | 569.04     |
| food_drink                                    | 7286.94      | 7655.94      | 369        |
| pc_gamer                                      | 519.96       | 786.99       | 267.03     |
| fashion_childrens_clothes                     | 349.98       | 169.97       | -180.01    |
| security_and_services                         | 283.29       | 0            | -283.29    |
| furniture_living_room                         | 33883.44     | 33467.26     | -416.18    |
| home_comfort_2                                | 609.18       | 151.09       | -458.09    |
| la_cuisine                                    | 1273.99      | 781          | -492.99    |
| fixed_telephony                               | 27604.94     | 27005.39     | -599.55    |
| cds_dvds_musicals                             | 665          | 65           | -600       |
| furniture_mattress_and_upholstery             | 2548.28      | 1775.1       | -773.18    |
| fashio_female_clothing                        | 1963.38      | 616.66       | -1346.72   |
| fashion_sport                                 | 1725.02      | 369.5        | -1355.52   |
| dvds_blu_ray                                  | 3409.88      | 1132.71      | -2277.17   |
| air_conditioning                              | 27269.21     | 24705.06     | -2564.15   |
| fashion_underwear_beach                       | 6896.85      | 2409.1       | -4487.75   |
| tablets_printing_image                        | 6260.45      | 1267.96      | -4992.49   |
| fashion_male_clothing                         | 8125.56      | 2301.87      | -5823.69   |
| fashion_shoes                                 | 14674.5      | 8296.97      | -6377.53   |
| fashion_bags_accessories                      | 79352.76     | 69592.43     | -9760.33   |
| small_appliances                              | 96841.18     | 85912.94     | -10928.24  |
| luggage_accessories                           | 75088.7      | 63612.93     | -11475.77  |
| market_place                                  | 19314.91     | 7565.57      | -11749.34  |
| home_confort                                  | 37270.8      | 20737.65     | -16533.15  |
| consoles_games                                | 82886.93     | 61497.08     | -21389.85  |
| unknown                                       | 100066.8     | 70593.94     | -29472.86  |
| perfumery                                     | 210943.55    | 174372       | -36571.55  |
| garden_tools                                  | 256949.2     | 212186.2     | -44763     |
| computers                                     | 156280.8     | 62403.34     | -93877.46  |
| toys                                          | 299056.71    | 168123.27    | -130933.44 |
| cool_stuff                                    | 381414.3     | 227743.7     | -153670.6  |

Check: Matches QUESTIONS.md Q7/Q19 exactly: +R$1,255,223 bridge (R$5,962,902 -> R$7,218,125); top builders health & beauty +R$281,892, watches & gifts +R$212,244, housewares +R$169,305, auto +R$108,738, computers & accessories +R$104,483; drags cool stuff -R$153,671, toys -R$130,933, computers -R$93,877; other 66 net +R$757,042. Zero-filled, so the two categories present in only one year are handled, not dropped.

## 10. Q10. Revenue by region (QUESTIONS.md Q8)

| region       | orders | revenue    | revenue_share_pct |
|--------------|--------|------------|-------------------|
| Southeast    | 66200  | 8648409.57 | 65.4              |
| South        | 13814  | 1901973.11 | 14.4              |
| Northeast    | 9044   | 1497083.78 | 11.3              |
| Central-West | 5624   | 846956.7   | 6.4               |
| North        | 1796   | 327074.95  | 2.5               |

Check: Matches QUESTIONS.md Q8 exactly: Southeast 65.4%, South 14.4%, Northeast 11.3%, Central-West 6.4%, North 2.5%.

## 11. Q11. Is the state ranking stable? Top 5 states per year (QUESTIONS.md Q10)

| year | state | revenue    | rank |
|------|-------|------------|------|
| 2016 | SP    | 12046.03   | 1    |
| 2016 | RJ    | 8217.28    | 2    |
| 2016 | MG    | 4274.95    | 3    |
| 2016 | RS    | 2523.55    | 4    |
| 2016 | SC    | 2238.06    | 5    |
| 2017 | SP    | 2136258.96 | 1    |
| 2017 | RJ    | 876499.71  | 2    |
| 2017 | MG    | 708034.68  | 3    |
| 2017 | RS    | 350792.78  | 4    |
| 2017 | PR    | 287424.81  | 5    |
| 2018 | SP    | 2919328.17 | 1    |
| 2018 | RJ    | 874934.14  | 2    |
| 2018 | MG    | 840172.2   | 3    |
| 2018 | PR    | 376623.19  | 4    |
| 2018 | RS    | 375581.14  | 5    |

Check: Matches QUESTIONS.md Q10 exactly: SP #1, RJ #2, MG #3 in 2016, 2017 and 2018; PR climbs #6 -> #5 -> #4, passing RS in 2018 (R$376,623 vs R$375,581).

## 12. Q12. Are deliveries keeping the promise? On-time rate by year (QUESTIONS.md Q11)

| year | delivered_orders | on_time_pct | late_pct |
|------|------------------|-------------|----------|
| 2016 | 267              | 98.5        | 1.5      |
| 2017 | 43428            | 93.4        | 6.6      |
| 2018 | 52783            | 90.6        | 9.4      |

Check: Matches QUESTIONS.md Q11 exactly: on-time 98.5% (2016) -> 93.4% (2017) -> 90.6% (2018); overall 91.9%, below the 95% target.

## 13. Q13. The seller side: concentration and the one-item tail (QUESTIONS.md Q14)

| sellers_with_sales | top100_share_pct | top10_share_pct | sellers_with_one_item |
|--------------------|------------------|-----------------|-----------------------|
| 2970               | 45.5             | 13.3            | 488                   |

Check: Matches QUESTIONS.md Q14 exactly: 2,970 sellers with delivered sales; top 100 take 45.5% of revenue, top 10 take 13.3%; 488 sellers sold exactly one item.

## 14. Q14. Basket size by state: AOV highest and lowest (QUESTIONS.md Q15)

| state | orders | avg_order_value |
|-------|--------|-----------------|
| PB    | 517    | 217.77          |
| AP    | 67     | 199.62          |
| AC    | 80     | 199.14          |
| AL    | 397    | 198.63          |
| RO    | 243    | 187.99          |
| PA    | 946    | 184.43          |
| PI    | 476    | 177.99          |
| TO    | 274    | 176.65          |
| RN    | 474    | 173.22          |
| RR    | 41     | 172.13          |
| CE    | 1279   | 171.82          |
| MT    | 886    | 171.77          |
| SE    | 335    | 168.88          |
| MS    | 701    | 164.66          |
| MA    | 717    | 163.19          |
| PE    | 1593   | 158.12          |
| AM    | 145    | 152.8           |
| BA    | 3256   | 151.59          |
| GO    | 1957   | 144.53          |
| SC    | 3546   | 142.98          |
| DF    | 2080   | 142.55          |
| RJ    | 12350  | 142.48          |
| MG    | 11354  | 136.73          |
| RS    | 5345   | 136.37          |
| PR    | 4923   | 135.3           |
| ES    | 1995   | 134.66          |
| SP    | 40501  | 125.12          |

Check: Matches QUESTIONS.md Q15 exactly: highest AOV Paraiba R$217.77, Amapa R$199.62, Acre R$199.14; lowest Sao Paulo R$125.12, Espirito Santo R$134.66, Parana R$135.30.

## 15. Q15. The order pipeline: how many orders leak out? (QUESTIONS.md Q18)

| status      | orders | share_pct |
|-------------|--------|-----------|
| delivered   | 96478  | 97        |
| shipped     | 1107   | 1.1       |
| canceled    | 625    | 0.6       |
| unavailable | 609    | 0.6       |
| invoiced    | 314    | 0.3       |
| processing  | 301    | 0.3       |
| created     | 5      | 0         |
| approved    | 2      | 0         |

Check: Matches QUESTIONS.md Q18 for the counts the model can answer: 99,441 placed, 96,478 delivered (97.0%), 625 canceled (0.6%). The approved (99,281) and shipped (97,658) milestones are NOT in the star schema (no approval/carrier timestamps), they come from the raw orders table; see the note in queries.sql.

## 16. Q16. RFM customer segments (QUESTIONS.md Q21, paper Section 4.7)

| segment                   | customers | customer_share_pct | revenue    | revenue_share_pct | mean_monetary |
|---------------------------|-----------|--------------------|------------|-------------------|---------------|
| High-value one-off buyers | 35207     | 37.7               | 9415590.95 | 71.2              | 267.44        |
| Hibernating               | 22563     | 24.2               | 1258051.18 | 9.5               | 55.76         |
| Recent one-off buyers     | 21657     | 23.2               | 1202445.64 | 9.1               | 55.52         |
| Regular one-off buyers    | 11130     | 11.9               | 617001.59  | 4.7               | 55.44         |
| Repeat buyers             | 1868      | 2                  | 422841.19  | 3.2               | 226.36        |
| Champions                 | 933       | 1                  | 305567.56  | 2.3               | 327.51        |

Check: Reproduces QUESTIONS.md Q21 and paper/analysis_results.json to within 4 customers per segment (High-value one-off buyers exact at 35,207; Hibernating 22,563 vs 22,559; Recent one-off buyers exact at 21,657; Regular one-off buyers 11,130 vs 11,134; Repeat buyers 1,868 vs 1,865; Champions 933 vs 936) with every share identical at 0.1 dp and total revenue identical. The residual is a grain difference, not an error: the paper scores recency from purchase timestamps (a customer whose last order was late in the day scores one day fresher than the calendar-day difference), while the star schema only keeps the day (DimDate), so 50,143 customers sit one recency-day apart and a few fall on either side of a quintile edge. The dashboard panel uses the paper's exact figures.
