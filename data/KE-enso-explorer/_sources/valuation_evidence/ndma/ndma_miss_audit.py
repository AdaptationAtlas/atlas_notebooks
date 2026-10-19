"""Miss audit: for each bulletin x price item with NO extracted value, is there any sentence that names the
item AND prints a currency amount? If not, the value is absent from the text layer (chart-only or not
reported) -- a structural gap, not a parser miss. If yes, the parser declined it (zone / previous-month /
LTA / change figure) or missed it. Writes ndma_miss_audit.csv (one row per doc x item with candidates)."""
import os, re, csv, collections
import ndma_extract_prices as E
HERE = E.HERE
got = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(HERE, 'ndma_prices_2019_2021.csv'))):
    got[r['doc_uuid']].add(r['item'])
KW = {'cattle': r'cattle|bull', 'goat': r'goat', 'sheep': r'sheep', 'camel': r'camel', 'milk_price': r'milk', 'maize_kg': r'maize'}
tot = collections.Counter(); cand = collections.Counter(); rows = []
for d in csv.DictReader(open(os.path.join(HERE, 'ndma_parse_docstatus.csv'))):
    pages = E.page_texts(os.path.join(E.CACHE, d['doc_uuid'] + '.pdf'))
    for it, kw in KW.items():
        if it in got[d['doc_uuid']]:
            continue
        tot[it] += 1
        hits = []
        for pi, t in enumerate(pages):
            for s in E.sentences(t):
                if re.search(kw, s, re.I) and re.search(r'pric|sold|sell|retail|trad', s, re.I) and E.money_hits(s):
                    hits.append((pi + 1, s[:200]))
        if hits:
            cand[it] += 1
            rows.append(dict(county=d['county'], ref_year=d['ref_year'], ref_month=d['ref_month'], item=it, doc_uuid=d['doc_uuid'],
                             n_candidate_sentences=len(hits), first_page=hits[0][0], first_candidate=hits[0][1]))
with open(os.path.join(HERE, 'ndma_miss_audit.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['county', 'ref_year', 'ref_month', 'item', 'doc_uuid', 'n_candidate_sentences', 'first_page', 'first_candidate'])
    w.writeheader(); w.writerows(rows)
for it in KW:
    print(it, 'doc-items without value', tot[it], '| with a candidate sentence', cand[it])
