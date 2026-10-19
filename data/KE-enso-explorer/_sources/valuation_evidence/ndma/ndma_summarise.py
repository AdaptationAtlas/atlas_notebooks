"""County x item summary of ndma_prices_2019_2021.csv -> ndma_county_price_summary.csv

Rules
- rows flagged out_of_band are EXCLUDED from medians (they stay in the row-level CSV);
- milk price uses value_std (KES per litre; 750 ml-bottle prices converted x 1000/750) and is split
  into milk_price (cow / unspecified) and milk_price_camel (descriptor 'camel milk');
- one value per county-month: where a county-month has two bulletins (Kwale 2021-06 is listed twice
  with different uuids) the mean of the two is used;
- 'ASAL (pooled)' = median over all county-month values; 'ASAL (median of county medians)' = median of
  the per-county 2019-2021 medians. Both are over the counties that report the item -- NOT a national
  price and NOT population- or herd-weighted.
- flag_lt6_months = TRUE when fewer than 6 county-months back the 2019-2021 median.
"""
import os, csv, statistics, collections

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, 'ndma_prices_2019_2021.csv'))))

def f(x):
    return None if x in ('', None) else float(x)

cm = collections.defaultdict(list)       # (county, item, y, m) -> values
sta = collections.defaultdict(list)
desc = collections.defaultdict(collections.Counter)
units = collections.defaultdict(collections.Counter)
gaul = {}
for r in rows:
    if 'out_of_band' in (r['flags'] or '').split(';'):
        continue
    item = r['item']
    if item == 'milk_price':
        if r['animal_descriptor'] == 'camel milk':
            item = 'milk_price_camel'
        v = f(r['value_std'])
        if v is None:
            continue
    else:
        v = f(r['value'])
    k = (r['county'], item, int(r['ref_year']), int(r['ref_month']))
    cm[k].append(v)
    if f(r['sta_value']) is not None and 'sta_out_of_band' not in (r['flags'] or ''):
        sv = f(r['sta_value'])
        if r['item'] == 'milk_price' and r['unit'] == 'KES/750ml':
            sv = round(sv * 1000 / 750, 2)
        sta[(r['county'], item)].append(sv)
    if r['animal_descriptor']:
        desc[(r['county'], item)][r['animal_descriptor']] += 1
    units[item]['KES/litre' if item.startswith('milk_price') else r['unit']] += 1
    gaul[r['county']] = r['gaul1_code']

monthly = collections.defaultdict(list)  # (county, item) -> [(y, m, v)]
for (c, it, y, m), vs in cm.items():
    monthly[(c, it)].append((y, m, sum(vs) / len(vs)))

def med(xs):
    return round(statistics.median(xs), 2) if xs else None

ITEMS = ['cattle', 'goat', 'sheep', 'camel', 'milk_price', 'milk_price_camel', 'maize_kg',
         'milk_production_l_hh_day', 'milk_consumption_l_hh_day', 'tot']
out = []
for (c, it), vals in sorted(monthly.items(), key=lambda kv: (kv[0][0], ITEMS.index(kv[0][1]))):
    all_ = [v for y, m, v in vals]
    y21 = [v for y, m, v in vals if y == 2021]
    jj21 = [v for y, m, v in vals if y == 2021 and m <= 7]
    out.append(dict(county=c, gaul1_code=gaul.get(c), item=it, unit=units[it].most_common(1)[0][0],
                    median_2021=med(y21), n_months_2021=len(y21),
                    median_jan_jul_2021=med(jj21), n_months_jan_jul_2021=len(jj21),
                    median_2019_2021=med(all_), n_months_2019_2021=len(all_),
                    min_2019_2021=min(all_), max_2019_2021=max(all_),
                    sta_median=med(sta[(c, it)]), n_sta=len(sta[(c, it)]),
                    main_descriptor=desc[(c, it)].most_common(1)[0][0] if desc[(c, it)] else '',
                    flag_lt6_months=len(all_) < 6))
for it in ITEMS:
    pooled = [v for (c, i), vals in monthly.items() if i == it for y, m, v in vals]
    if not pooled:
        continue
    for label, sel in (('ASAL (pooled county-months)', lambda y, m: True),):
        p_all = [v for (c, i), vals in monthly.items() if i == it for y, m, v in vals]
        p21 = [v for (c, i), vals in monthly.items() if i == it for y, m, v in vals if y == 2021]
        pjj = [v for (c, i), vals in monthly.items() if i == it for y, m, v in vals if y == 2021 and m <= 7]
        ps = [s for (c, i), ss in sta.items() if i == it for s in ss]
        ncty = len({c for (c, i) in monthly if i == it})
        out.append(dict(county=f'ASAL (pooled county-months, {ncty} counties)', gaul1_code='', item=it, unit=units[it].most_common(1)[0][0],
                        median_2021=med(p21), n_months_2021=len(p21), median_jan_jul_2021=med(pjj), n_months_jan_jul_2021=len(pjj),
                        median_2019_2021=med(p_all), n_months_2019_2021=len(p_all), min_2019_2021=min(p_all), max_2019_2021=max(p_all),
                        sta_median=med(ps), n_sta=len(ps), main_descriptor='', flag_lt6_months=False))
    cmeds = [r['median_2019_2021'] for r in out if r['item'] == it and not r['county'].startswith('ASAL') and not r['flag_lt6_months']]
    c21 = [r['median_2021'] for r in out if r['item'] == it and not r['county'].startswith('ASAL') and not r['flag_lt6_months'] and r['median_2021'] is not None]
    out.append(dict(county=f'ASAL (median of county medians, {len(cmeds)} counties with >=6 months)', gaul1_code='', item=it,
                    unit=units[it].most_common(1)[0][0], median_2021=med(c21), n_months_2021=len(c21),
                    median_jan_jul_2021=None, n_months_jan_jul_2021=None,
                    median_2019_2021=med(cmeds), n_months_2019_2021=len(cmeds), min_2019_2021=min(cmeds) if cmeds else None,
                    max_2019_2021=max(cmeds) if cmeds else None, sta_median=None, n_sta=None, main_descriptor='', flag_lt6_months=len(cmeds) < 3))

cols = list(out[0].keys())
with open(os.path.join(HERE, 'ndma_county_price_summary.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
    for r in out: w.writerow(r)
print('summary rows', len(out))
