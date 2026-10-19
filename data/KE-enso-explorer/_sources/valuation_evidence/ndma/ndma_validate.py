"""Validation of ndma_prices_2019_2021.csv.
(a) provenance check on EVERY row: the snippet is found in the normalised text of the cited page, and
    the extracted number (or both ends of a range) is printed in the snippet. A random sample of 20 rows
    (seed 20261015) is written with the surrounding page text for reading -> ndma_validation_sample.csv
(b) plausibility bands are applied in the extractor (flags column: out_of_band / sta_out_of_band);
    this script tabulates them.
(c) coverage table county x year x item -> ndma_coverage_county_year_item.csv
"""
import os, re, csv, random, collections
import ndma_extract_prices as E

HERE = E.HERE
rows = list(csv.DictReader(open(os.path.join(HERE, 'ndma_prices_2019_2021.csv'))))
cache = {}

def pages(u):
    if u not in cache:
        cache[u] = E.page_texts(os.path.join(E.CACHE, u + '.pdf'))
    return cache[u]

def fmt_variants(x):
    x = float(x); out = set()
    if x == int(x):
        i = int(x); out |= {str(i), f'{i:,}', f'{x:.1f}', f'{x:.2f}', f'{i:,}.00'}
    else:
        out |= {str(x), f'{x:.2f}', f'{x:,.2f}', f'{x:.1f}', f'{x:,.1f}', f'{x:,}'}
    return out

def num_in(snip, x):
    s = snip.replace(' ', '')
    return any(v.replace(' ', '') in s for v in fmt_variants(x))

res = []
for r in rows:
    t = pages(r['doc_uuid'])[int(r['pdf_page']) - 1]
    snip_ok = r['raw_text_snippet'][:120] in t
    if 'range_midpoint' in (r['flags'] or ''):
        nums = [float(n.replace(',', '')) for n in re.findall(r'\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?', r['raw_text_snippet'])]
        v = float(r['value']); val_ok = any(abs((a + b) / 2 - v) < 1e-6 for a in nums for b in nums)
    else:
        val_ok = num_in(r['raw_text_snippet'], r['value'])
    sta_ok = None
    if r['sta_value'] not in ('', None):
        # sta may come from another sentence on another page; search the whole document
        sta_ok = any(num_in(p, r['sta_value']) for p in pages(r['doc_uuid']))
    res.append(dict(r, snippet_on_page=snip_ok, value_in_snippet=val_ok, sta_in_doc=sta_ok))

n = len(res)
print('rows', n)
print('snippet found on cited page:', sum(x['snippet_on_page'] for x in res))
print('value printed in snippet   :', sum(x['value_in_snippet'] for x in res))
print('sta printed in document    :', sum(1 for x in res if x['sta_in_doc']), 'of', sum(1 for x in res if x['sta_in_doc'] is not None))
bad = [x for x in res if not (x['snippet_on_page'] and x['value_in_snippet'])]
for x in bad[:20]:
    print('  FAIL', x['county'], x['ref_year'], x['ref_month'], x['item'], x['value'], '|', x['raw_text_snippet'][:120])

random.seed(20261015)
price_items = {'cattle', 'goat', 'sheep', 'camel', 'milk_price', 'maize_kg'}
samp = random.sample([x for x in res if x['item'] in price_items], 14) + random.sample([x for x in res if x['item'] not in price_items], 6)
with open(os.path.join(HERE, 'ndma_validation_sample.csv'), 'w', newline='') as f:
    cols = ['county', 'ref_year', 'ref_month', 'item', 'value', 'unit', 'sta_value', 'doc_uuid', 'pdf_page',
            'snippet_on_page', 'value_in_snippet', 'sta_in_doc', 'raw_text_snippet', 'page_context']
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for x in samp:
        t = pages(x['doc_uuid'])[int(x['pdf_page']) - 1]
        i = t.find(x['raw_text_snippet'][:60])
        x['page_context'] = t[max(0, i - 150): i + 350]
        w.writerow({c: x.get(c) for c in cols})

flags = collections.Counter()
for x in res:
    for fl in (x['flags'] or '').split(';'):
        if fl: flags[(x['item'], fl)] += 1
print('flags:', dict(flags))

cov = collections.Counter((x['county'], x['ref_year'], x['item']) for x in res)
docs = collections.Counter((d['county'], d['ref_year']) for d in csv.DictReader(open(os.path.join(HERE, 'ndma_parse_docstatus.csv'))))
items = ['cattle', 'goat', 'sheep', 'camel', 'milk_price', 'maize_kg', 'milk_production_l_hh_day', 'milk_consumption_l_hh_day', 'tot']
with open(os.path.join(HERE, 'ndma_coverage_county_year_item.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['county', 'ref_year', 'n_bulletins'] + items)
    for (c, y) in sorted(docs):
        w.writerow([c, y, docs[(c, y)]] + [cov[(c, y, it)] for it in items])
with open(os.path.join(HERE, 'ndma_validation_provenance_fails.csv'), 'w', newline='') as f:
    cols = ['county', 'ref_year', 'ref_month', 'item', 'value', 'doc_uuid', 'pdf_page', 'snippet_on_page', 'value_in_snippet', 'raw_text_snippet']
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for x in bad: w.writerow({c: x.get(c) for c in cols})
