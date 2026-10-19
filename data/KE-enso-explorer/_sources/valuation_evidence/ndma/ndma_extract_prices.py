"""Deterministic extraction of county livestock / milk / maize prices and milk & ToT indicators
from NDMA county Drought Early Warning (DEW) bulletins, ref_year 2019-2021.

Every value written comes from a regex match on PDF text (PyMuPDF); nothing is typed by hand or by
a model. Each row carries the page number and the sentence (<=200 chars) the number came from.

Two parsers, run per document:
  A. SUMMARY-TABLE parser (page 1-2 indicator tables): 'Milk Production ... <value> <normal>',
     'Terms of Trade ... <value> <normal>', 'Milk Consumption ... <value> <normal>' and, where a
     county prints them, '<animal> price ... <value> <normal>'. The 'normal' column is recorded as
     sta_value only when it is a single number (ranges like 80-120 / '>63' are not).
  B. NARRATIVE parser (market-performance / milk sections): text is split into sentences; each
     currency number is attributed to the nearest preceding item keyword (or the current section
     heading) and classified by the words between it and the previous number:
        zone  (highest/lowest/livelihood/sub-county/ward/range/named market)  -> ignored
        prev  (previous/preceding/last month/from .../same month last year/'in <other month>')
        sta   (short-/long-term average, LTA, STA, mean, normal, N-year average)
        cur   (otherwise, or '... to Ksh X')
     The first 'cur' number per item per document is the value; the first 'sta' number is sta_value.
Narrative wins for prices; the summary table wins for milk production/consumption and ToT
(falls back to narrative where the table is absent).

Run:  python ndma_extract_prices.py      (reads pdf_cache/, writes ndma_prices_2019_2021.csv etc.)
"""
import os, re, csv, json, calendar, duckdb, fitz

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'ndma_bulletin_index.parquet'))
CACHE = os.path.join(HERE, 'pdf_cache')

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS['sept'] = 9
MONTH_RE = r'(?:' + '|'.join(sorted(MONTHS, key=len, reverse=True)) + r')'

CUR = r'(?:K\.?\s?sh?s?|KES|Kes|KSH|Ksh|Kshs|Kenya Shillings)'
NUM = r'(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)'
# currency then number, optional range "60-80" / "30 – 60"
MONEY_RE = re.compile(CUR + r'\.?\s?[:-]?\s?' + NUM + r'(?:\s?(?:-|–)\s?(?:' + CUR + r'\.?\s?)?' + NUM + r')?(?:\s?/=)?', re.I)
# number then 'shillings' / 'Ksh' (e.g. '2,500 shillings')
MONEY_POST_RE = re.compile(r'(?<![\d.,])' + NUM + r'\s?(?:/=|shillings|Shillings|' + CUR + r'\b)', re.I)
# bare comma-formatted number in a price sentence ('from 26,250 in October to 28,800 in November')
BARE_RE = re.compile(r'(?<![\d.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?)(?=\s?(?:in\b|to\b|from\b|and\b|,|\.|;|$|during|for the month|which|this|when|as\b|compared|against|while|with|recorded|per head|last|the previous|respectively|accordingly))')

ITEM_KW = [
    ('camel', r"\bcamels?\b(?!'?s?'?\s*milk)"),
    ('sheep', r'\bsheep\b'),
    ('goat', r'\bgoats?\b|\bshoats?\b'),
    ('cattle', r"\bcattle\b|\bbulls?\b|\bsteers?\b|\bheifers?\b|\bcows?\b(?!'?s?'?\s*milk)|\bbovine"),
    ('milk', r'\bmilk\b'),
    ('maize', r'\bmaize\b(?!\s*(?:meal|flour))'),
]
ITEM_KW_RE = [(k, re.compile(p, re.I)) for k, p in ITEM_KW]
OTHER_COMMODITY_RE = re.compile(r'\b(posho|maize meal|maize flour|beans|sorghum|rice|sugar|meat|kerosene|water|jerrican|20 ?lit|wheat|cowpeas?|green ?grams?|bean)\b', re.I)

ROLE_KW = [
    ('zone', r'highest|lowest|\b(?:lower|higher|low|high) (?:average )?prices?|(?:noted|recorded|reported|observed) (?:in|at) (?-i:[A-Z])(?!sh)|as follows|livelihood|\bzones?\b|sub-?count|\bwards?\b|ranging|\branges?\b|between|\bmax(?:imum)?\b|\bmin(?:imum)?\b|least'),
    ('prev', r'previous|preceding|last month|prior month|\bfrom\b(?!\s+(?:the\s+)?fig)(?:\s+[^\s\d]+){0,4}\s*$|same (?:month|period|time) (?:last|in the previous|of the previous|the previous)|last year|in \d{4}\b'),
    ('sta', r'long[\s-]?term|\bLTA\b|\bLTM\b|short[\s-]?term|\bSTA\b|\bSTM\b|\bmean\b|\bnormal\b|(?:past|last|previous)\s(?:three|five|3|5|four|4)\s?years|(?:three|five|3|5|four|4)[\s-]?years?\s(?:average|mean)|average (?:price )?for the (?:past|last)|seasonal average|average of the past|\busual\b|\btypical(?:ly)?\b'),
    ('cur', r'\bto\s*$|\bcurrently\b|month under review|this month|current|\bthus\b|\bhence\b|\bnow\b|\bstands?\b|consequently|to stand'),
]
ROLE_KW_RE = [(r, re.compile(p, re.I)) for r, p in ROLE_KW]
NAMED_MARKET_RE = re.compile(r"\b[A-Z][a-z]+(?:\s(?:and|&)\s[A-Z][a-z]+)?\s(?:livestock\s)?markets?\b")

COUNTY_WORDS = {'Kenya', 'County', 'Baringo', 'Embu', 'Garissa', 'Isiolo', 'Kajiado', 'Kilifi', 'Kitui', 'Kwale', 'Laikipia', 'Lamu', 'Makueni', 'Mandera', 'Marsabit', 'Meru', 'Narok', 'Nyeri', 'Samburu', 'Taita', 'Tana', 'Tharaka', 'Turkana', 'Wajir', 'West', 'Mbeere', 'Figure', 'Fig', 'Kshs', 'Ksh', 'KES'}
HEAD_RE = re.compile(r'(?:\b\d(?:\.\d){1,3}\.?\s*)(?=[A-Z])')


def norm_text(t):
    t = t.replace('’', "'").replace(' ', ' ')
    t = re.sub(r'\s+', ' ', t)
    # join spaced thousands after a currency marker: 'Ksh. 25, 650' -> 'Ksh. 25,650'
    t = re.sub(r'(' + CUR + r'\.?\s?\d{1,3}),\s(\d{3})(?!\d)', r'\1,\2', t, flags=re.I)
    t = re.sub(r'(?<![\d,])(\d{1,3}),\s(\d{3})(\s?(?:Ksh|KES|Kshs|/=|shillings))', r'\1,\2\3', t)
    return t


def window(s, a, b, width=200):
    """<=width chars of sentence s containing span [a,b): whole sentence if short, else ~120 chars of lead-in."""
    if len(s) <= width:
        return s
    st = max(0, a - 120)
    return s[st:st + width]


def to_num(s):
    return float(s.replace(',', ''))


def sentences(page_text):
    # split on sentence end, bullets, or numbered headings
    parts = re.split(r'(?<=[a-z%)\d])\.\s+(?=[A-Z])|\s?[\ue000-\uf8ff\u2022\u25cf\u25aa\u25a0\u2013\u27a2\u2713\u2714]\s|\s-\s(?=[A-Z])|(?=\b\d\.\d(?:\.\d)?\.?\s+[A-Z])', page_text)
    return [p.strip() for p in parts if p and p.strip()]


def heading_item(sent):
    m = re.match(r'(\d(?:\.\d){1,3})\.?\s+(.{0,60})', sent)
    if not m:
        return None
    h = m.group(2).lower()
    if re.search(r'terms of trade', h): return 'tot'
    if re.search(r'milk', h):
        if re.search(r'consum', h): return 'milk_consumption'
        if re.search(r'pric', h): return 'milk_price'
        if re.search(r'produc|availab', h): return 'milk_production'
        return 'milk'
    for k, rx in ITEM_KW_RE:
        if rx.search(h):
            if k == 'maize' and re.search(r'posho|meal|flour', h):
                return 'other'
            return k
    if re.search(r'small ruminant|shoat', h): return 'goat'
    if re.search(r'bean|posho|sorghum|water|nutrition|health|consumption|coping|rain|vegetation|forage|crop|migration|body condition|disease|death|market', h):
        return 'other'
    return None


def classify(seg, post, ref_month):
    """role of a money number given text since previous number (seg) and text after (post)."""
    seg_tail = seg[-140:]
    # cut at a missed sentence boundary ('2.0 litres.Milk prices are ...')
    seg_tail = re.split(r'(?<=[a-z])\.(?=\s*[\ue000-\uf8ff\u2022\u25aa]?\s*[A-Z][a-z])', seg_tail)[-1]
    # change amounts ('increased by Ksh 5', 'a decrease of Kshs 1755')
    if re.search(r'(?:\bby(?:\s(?:about|approximately|around|nearly|over|almost|roughly))?|increase of|decrease of|drop of|rise of|change of|difference of|reduction of|decline of)\s*:?\s*$', seg_tail, re.I) \
            or re.match(r'\s?(?:increase|decrease|drop|rise|reduction|decline)\b', post, re.I):
        return 'delta'
    # number followed by a zone / named place
    if (re.match(r"[^.;]{0,30}?\b(?:in|at|for) (?:the )?(?:[A-Za-z][\w-]+ ){0,3}(?:livelihood|sub-?county|ward)", post)
            or re.match(r"[^.;]{0,30}?\b(?:in|at) (?:the )?(?:[A-Z][\w-]+ (?:and |& )?){1,3}markets?", post)) \
            and not re.match(r"[^.;]{0,30}?\b(?:across|all|county)\b", post, re.I):
        return 'zone'
    if re.search(r"\b(?:recorded|reported|observed|posted) (?:in|at) (?!K\.?\s?[Ss]h|KES|Kes|Laikipia|the)[A-Z][a-z]+\s*$", seg_tail):
        return 'zone'
    if re.match(r'\s*In (?:the )?(?:agro[\s-]?pastoral|pastoral|mixed|marginal|irrigated|fisheries|livestock|cash|formal|informal|lower|upper|northern|southern|eastern|western)\b', seg_tail, re.I):
        return 'zone'   # 'In agro-pastoral east, the market price of a bull was Ksh X'
    pi_ = re.match(r'\s*In ([A-Z][a-z]+)\b', seg_tail)
    if pi_ and pi_.group(1).lower() not in MONTHS and pi_.group(1) not in COUNTY_WORDS and pi_.group(1) not in ('The', 'This', 'Addition', 'General', 'Comparison', 'Overall'):
        return 'zone'   # 'In Ewuaso (Pastoral west) a goat was selling at'
    pl = re.search(r'\b([A-Z][a-z]{2,})\s*[:,-]?\s*$', seg_tail)
    if pl and pl.group(1) not in COUNTY_WORDS and pl.group(1).lower() not in MONTHS and pl.group(1) not in ('The', 'At', 'Of', 'Was', 'Is', 'Averaged', 'Average'):
        return 'zone'   # 'Faza Kshs 13,000, Witu Kshs 16,500'
    if NAMED_MARKET_RE.search(seg_tail) and not re.search(r'average|across', seg_tail[-60:], re.I):
        return 'zone'
    # 'in <Month>' right after the number
    pm = re.match(r'\s?(?:per\s\w+\s)?(?:(?:reported|recorded|posted|registered|observed|realized|realised)\s)?(?:in|for|during)\s(?:the month of\s)?(' + MONTH_RE + r')\b', post, re.I)
    if pm:
        return 'cur' if MONTHS[pm.group(1).lower()] == ref_month else 'prev'
    pz = re.match(r'\s?(?:per\s\w+\s)?(?:in|at)\s(?!the\b)([A-Z][a-z]+)', post)
    if pz and pz.group(1).lower() not in MONTHS and pz.group(1) not in COUNTY_WORDS:
        return 'zone'   # 'Ksh 53 in Kiritiri'
    if re.match(r'\s?(?:in the previous month|last month|the previous month|in the last month|the preceding month)', post, re.I):
        return 'prev'
    # a month named before the number (not followed by 'to') that is not the reference month
    if not re.search(r'\bto\s*$', seg_tail, re.I):
        ms = list(re.finditer(r'\b(' + MONTH_RE + r')\b', seg_tail, re.I))
        ms = [m for m in ms if m.group(1)[0].isupper() and m.group(1) not in ('May',) or m.group(1) == 'May' and re.search(r'(?:in|of|during) May', seg_tail, re.I)]
        sta_after = ms and any(m.start() > ms[-1].end() for m in ROLE_KW_RE[2][1].finditer(seg_tail))
        cur_after = ms and re.search(r'\bto\b|\bthus\b|\bhence\b|\bnow\b|\bstands?\b|month under review|currently', seg_tail[ms[-1].end():], re.I)
        if ms and MONTHS[ms[-1].group(1).lower()] != ref_month and not sta_after and not cur_after:
            return 'prev'
    best, pos = 'cur', -1
    for role, rx in ROLE_KW_RE:
        for m in rx.finditer(seg_tail):
            if m.end() > pos:
                best, pos = role, m.end()
    if best == 'cur' or pos < 0:
        return 'cur'
    # '..., in February, the market price of a mature bull was Ksh X' (reference month named after the role keyword)
    mref = [m for m in re.finditer(r'\b(' + MONTH_RE + r')\b', seg_tail, re.I) if m.group(1)[0].isupper() and MONTHS[m.group(1).lower()] == ref_month]
    if mref and mref[-1].start() > pos and best != 'zone' and re.search(r'percent|%|,\s|;', seg_tail[pos:mref[-1].start()]):
        return 'cur'
    if best == 'zone' and (re.search(r'across|\ball (?:the )?(?:livelihood|zones|markets)|\bcounty\b|two livelihood|three livelihood', seg_tail, re.I)
                           or re.match(r'[^.;]{0,30}\bacross (?:the |all )', post, re.I)) \
            and not re.search(r'highest|lowest|least|\bwhile\b', seg_tail, re.I):
        return 'cur'   # 'average price across the livelihood zones was Ksh X'
    if best == 'prev' and re.search(r'remain\w*|\bstable\b|unchanged|the same|constant|steady|stabili[sz]ed', seg_tail, re.I) \
            and not re.search(r'\bfrom\s*$', seg_tail, re.I):
        return 'cur'   # 'remained stable compared to previous month at Ksh X'
    return best


def money_hits(sent):
    hits = []
    if re.search(r'cost of water|jerr[iy]\s?can|per 20|20[\s-]?lit', sent, re.I):
        return hits
    if len(re.findall(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b', sent)) >= 6:
        return hits   # chart axis / legend text
    for m in MONEY_RE.finditer(sent):
        lo = to_num(m.group(1)); hi = to_num(m.group(2)) if m.group(2) else None
        if 1990 <= lo <= 2030 and ',' not in m.group(1) and re.match(r'\s?(?:[-/]\s?)?(?:19|20)\d\d\b', sent[m.end():m.end() + 8]):
            continue   # 'Kshs 2018 2019' legend
        hits.append((m.start(), m.end(), lo, hi))
    covered = [(a, b) for a, b, *_ in hits]
    for m in MONEY_POST_RE.finditer(sent):
        if any(a <= m.start() < b for a, b in covered):
            continue
        if re.fullmatch(r'(?:19|20)\d\d', m.group(1)):
            continue   # a year followed by 'Ksh' ('STA 2021 Ksh. 4,074')
        hits.append((m.start(), m.end(), to_num(m.group(1)), None))
    if re.search(r'pric', sent, re.I):
        covered = [(a, b) for a, b, *_ in hits]
        for m in re.finditer(r'(?<=\bto )(\d{4,6})(?=\s(?:in|during)\b)', sent):
            if not any(a <= m.start() < b for a, b in covered) and not re.fullmatch(r'(?:19|20)\d\d', m.group(1)):
                hits.append((m.start(), m.end(), float(m.group(1)), None))
        for m in BARE_RE.finditer(sent):
            if any(a <= m.start() < b for a, b in covered):
                continue
            hits.append((m.start(), m.end(), to_num(m.group(1)), None))
    hits = sorted(hits)
    # 'between Ksh 30 to Ksh 60' -> one range hit
    merged = []
    for h in hits:
        if merged and merged[-1][3] is None and h[3] is None and re.search(r'between\s*$', sent[:merged[-1][0]], re.I) \
                and re.fullmatch(r'\s*(?:to|and|-|–)\s*', sent[merged[-1][1]:h[0]]):
            p = merged.pop()
            merged.append((p[0], h[1], p[2], h[2]))
        else:
            merged.append(h)
    return merged


def item_before(sent, pos, section):
    """nearest item keyword before pos in this sentence; falls back to the section item."""
    best, bpos = None, -1
    for k, rx in ITEM_KW_RE:
        for m in rx.finditer(sent, 0, pos):
            if m.start() > bpos:
                best, bpos = k, m.start()
    # another commodity named closer than the item keyword -> not ours
    oc = [m.start() for m in OTHER_COMMODITY_RE.finditer(sent, 0, pos)]
    if oc and max(oc) > bpos:
        return None, ''
    if best is None:
        return section, ''
    return best, sent[bpos:pos]


DESC_RE = {
    'cattle': re.compile(r'((?:\d|one|two|three|four|five)[\s-]*(?:year|yr)s?[\s-]*old[\s\w-]{0,25}?(?:bull|steer|cattle|cow|heifer)|medium[\s-]*sized?\s(?:bull|cattle|steer|cow)|mature\s(?:bull|cattle)|average\s(?:bull|cattle|steer)|\bbull\b|\bsteer\b|\bheifer\b|\bcow\b|\bcattle\b)', re.I),
    'goat': re.compile(r'((?:\d|one|two|three|four)[\s-]*(?:year|yr)s?[\s-]*old[\s\w-]{0,20}?(?:goat|he-goat|buck)|medium[\s-]*sized?\s(?:goat|he-goat)|mature\sgoat|he-goat|\bgoats?\b|shoats?)', re.I),
    'sheep': re.compile(r'((?:\d|one|two|three|four)[\s-]*(?:year|yr)s?[\s-]*old[\s\w-]{0,20}?sheep|medium[\s-]*sized?\ssheep|mature\ssheep|\bsheep\b)', re.I),
    'camel': re.compile(r'((?:\d|one|two|three|four|five)[\s-]*(?:year|yr)s?[\s-]*old[\s\w-]{0,20}?camel|medium[\s-]*sized?\scamel|mature\scamel|\bcamels?\b)', re.I),
}


def page_texts(path):
    d = fitz.open(path)
    return [norm_text(p.get_text()) for p in d]


# ---------------- A. summary table -----------------
LBL_TAIL = r'(?:\s*\([^)]{0,40}\))*\s*(?:per\s\w+\s*)?'
VAL2 = r'(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*(?:lit\w*|ltrs?|L|kgs?)?\s+(?:[<>≥≤=]+\s?)?(\d{1,3}(?:\.\d+)?)?(?:\s?(?:-|–)\s?\d)?'
TABLE_PATTERNS = [
    ('milk_production_l_hh_day', re.compile(r'Milk (?:Production|production|Yield|yield)' + LBL_TAIL + VAL2)),
    ('milk_consumption_l_hh_day', re.compile(r'Milk (?:Consumption|consumption)' + LBL_TAIL + VAL2)),
    ('tot', re.compile(r'(?:Terms of Trade|Terms of trade|ToT|TOT)' + LBL_TAIL + VAL2)),
]
TABLE_PRICE = re.compile(r'\b(Cattle|Goat|Sheep|Camel|Milk|Maize)s?\s*(?:prices?|\(Ksh[^)]*\))\s*(?:\((?:Ksh|KES)[^)]*\))?\s+(?:Ksh\.?\s?)?(\d{1,3}(?:,\d{3})+|\d{2,6})(?:\.\d+)?\s+(?:Ksh\.?\s?)?(\d{1,3}(?:,\d{3})+|\d{2,6})?', re.I)


def parse_table(pages, ref_month):
    out = {}
    for pi, t in enumerate(pages[:2]):
        if not re.search(r'Indicators?\s+Value', t, re.I):
            continue
        for item, rx in TABLE_PATTERNS:
            if item in out: continue
            m = rx.search(t)
            if m:
                v = float(m.group(1))
                # normal column only kept when it is a single number not followed by a range dash
                sta = None
                if m.group(2) and not re.match(r'\s?(?:-|–)\s?\d', t[m.end(2):m.end(2) + 4]) and not re.search(r'[<>≥≤]', m.group(0)):
                    sta = float(m.group(2))
                out[item] = dict(value=v, sta=sta, page=pi + 1, snip=m.group(0), src='summary_table',
                                 unit_hint=m.group(0))
        for m in TABLE_PRICE.finditer(t):
            name = m.group(1).lower()
            item = {'milk': 'milk_price', 'maize': 'maize_kg'}.get(name, name)
            key = item + '__table'
            if key in out: continue
            v = to_num(m.group(2))
            sta = to_num(m.group(3)) if m.group(3) else None
            out[key] = dict(value=v, sta=sta, page=pi + 1, snip=m.group(0), src='summary_table')
    return out


# ---------------- B. narrative -----------------
PRICE_WORD = re.compile(r'pric|sold|sell|fetch|cost|traded|retail|went for|averag|valued|exchang', re.I)


def parse_narrative(pages, ref_month):
    found = {}   # item -> dict
    stas = {}
    section = None
    for pi, t in enumerate(pages):
        for s in sentences(t):
            h = heading_item(s)
            if h is not None:
                section = h
            hits = money_hits(s)
            prev_end = 0
            last_role = None
            # 'In January and February ..., Ksh 42,000 and 41,200 respectively' -> map hits to months in order
            resp_roles = None
            if re.search(r'respectively', s, re.I) and len(hits) >= 2:
                mnames = [MONTHS[m.group(1).lower()] for m in re.finditer(r'\b(' + MONTH_RE + r')\b', s[:hits[0][0]], re.I)
                          if m.group(1)[0].isupper() and len(m.group(1)) > 3 or m.group(1) == 'May']
                if len(mnames) == len(hits) and len(set(mnames)) == len(mnames):
                    resp_roles = ['cur' if mm == ref_month else 'prev' for mm in mnames]
            for (a, b, lo, hi) in hits:
                seg = s[prev_end:a]
                post = s[b:b + 60]
                prev_end = b
                sec_item = section if section in ('cattle', 'goat', 'sheep', 'camel', 'maize', 'milk', 'milk_price') else None
                it, ctx = item_before(s, a, sec_item)
                if it is None:
                    continue
                if it == 'milk_price':
                    it = 'milk'
                if it == 'milk' and not re.search(r'pric|sold|sell|retail|cost|bottle|litre|liter|ltr', s, re.I):
                    continue
                if not PRICE_WORD.search(s):
                    continue
                # per-kg near an animal number = meat price
                if it in ('cattle', 'goat', 'sheep', 'camel') and re.match(r'\s?(?:per|/|a)\s?(?:kg|kilo)', post, re.I):
                    continue
                role = classify(seg, post, ref_month)
                if last_role in ('zone', 'prev', 'sta') and not re.match(r'\s?(?:in|for|during)\s(?:the month of\s)?' + MONTH_RE + r'\b', post, re.I) and re.fullmatch(r'\s*(?:,|and|&|while|whereas|,\s*and)?\s*', seg):
                    role = last_role   # 'KSh. 14,100 and KSh. 14,080 accordingly'
                if hi is not None and re.search(r'rang\w*\s+from\s*$', seg, re.I):
                    role = 'cur'   # 'milk price ranged from Ksh 60-80'
                hi_idx = hits.index((a, b, lo, hi))
                if hi_idx + 1 < len(hits) and re.fullmatch(r'\s*(?:in \w+\s*)?to\s*', s[b:hits[hi_idx + 1][0]]) \
                        and not re.search(r'between\s*$', s[:a], re.I):
                    role = 'prev'  # 'decreased Ksh22,400 to Ksh19,000'
                if resp_roles is not None:
                    role = resp_roles[hits.index((a, b, lo, hi))]
                last_role = role
                if re.search(r'by (?:the )?livelihoods?\b|by livelihood zones?', s[:a], re.I) or \
                        (re.search(r'respectively|in that order', s, re.I) and re.search(r'market|livelihood|zone|ward|sub-?count', s, re.I)) or \
                        (re.search(r'highest|lowest|least', s, re.I) and re.search(r'livelihood|highest|lowest|least', s[:a], re.I)):
                    role = 'zone'
                pk = re.match(r"\s?(?:for|per) (?:an? |one |the )?(?:[\w-]+\s){0,3}?(cattle|bulls?|goats?|sheep|camels?|cows?)\b(?!'?s?'?\s*milk)", post, re.I)
                if pk:
                    w = pk.group(1).lower()
                    it = 'cattle' if w.startswith(('bull', 'cow', 'cattle')) else ('goat' if w.startswith('goat') else ('camel' if w.startswith('camel') else 'sheep'))
                item = {'milk': 'milk_price', 'maize': 'maize_kg'}.get(it, it)
                if item == 'maize_kg':
                    # require kg context or a maize-price section; skip 90kg bag prices (> 500)
                    if lo > 500:
                        continue
                if item == 'milk_price':
                    um = re.search(r'(\d{3,4})\s?ml|half[\s-]?(?:a\s)?lit|bottle|cup|(?:per|a|/)\s?(?:litre|liter|ltr|l\b)', s[a:b + 60] + ' ' + s[max(0, a - 80):a], re.I)
                    unit = 'KES/litre'
                    if um:
                        g = um.group(0).lower()
                        if um.group(1): unit = f'KES/{um.group(1)}ml'
                        elif 'half' in g: unit = 'KES/500ml'
                        elif 'bottle' in g:
                            unit = 'KES/bottle_unspecified'
                        elif 'cup' in g: unit = 'KES/cup'
                    # camel vs cow milk descriptor
                    near = s[max(0, a - 80):b + 40].lower()
                    desc = 'camel milk' if 'camel' in near else ('cow milk' if re.search(r'\bcows?\b', near) else ('goat milk' if 'goat' in near else ''))
                else:
                    unit = 'KES/head' if item in ('cattle', 'goat', 'sheep', 'camel') else 'KES/kg'
                    desc = ''
                    if item in DESC_RE:
                        dm = None
                        for dm in DESC_RE[item].finditer(s[:a]):
                            pass
                        desc = dm.group(1).strip().lower() if dm else ''
                if item == 'milk_price' and hi is None:
                    rm = re.match(r'\s?(?:-|to)\s?(\d{2,3})(?:\.\d+)?\s?(?:per|/|a\b)', s[b:b + 20])
                    if rm and lo < float(rm.group(1)) < 400:
                        hi = float(rm.group(1)); b = b + rm.end(1)
                rec = dict(value=(lo + hi) / 2 if hi else lo, lo=lo, hi=hi, page=pi + 1, snip=window(s, a, b), unit=unit,
                           desc=desc, src='narrative', role=role)
                if role == 'cur':
                    key = item if item != 'milk_price' or desc != 'camel milk' else 'milk_price__camel'
                    if key not in found:
                        found[key] = rec
                elif role == 'sta':
                    key = item if item != 'milk_price' or desc != 'camel milk' else 'milk_price__camel'
                    if key not in stas:
                        stas[key] = rec
    return found, stas


MILK_NARR = re.compile(r'(?:milk (?:produc\w+|yield)|milk produced|produced)[^.]{0,80}?(?:was|were|at|of|averag\w*|is|stood at|to)\s(?:an average of\s|about\s|approximately\s)?(\d{1,2}(?:\.\d+)?)\s?(?:litres?|liters?|ltrs?|L\b)', re.I)
MILKC_NARR = re.compile(r'milk consum\w+[^.]{0,80}?(?:was|were|at|of|averag\w*|is|stood at|to)\s(?:an average of\s|about\s)?(\d{1,2}(?:\.\d+)?)\s?(?:litres?|liters?|ltrs?|L\b)', re.I)
TOT_NARR = re.compile(r'terms of trade[^.]{0,80}?(?:was|were|at|of|is|stood at|to)\s(\d{1,3}(?:\.\d+)?)\s?(?:kgs?|kilograms?)', re.I)


def parse_narr_indicators(pages):
    out = {}
    for item, rx in (('milk_production_l_hh_day', MILK_NARR), ('milk_consumption_l_hh_day', MILKC_NARR), ('tot', TOT_NARR)):
        for pi, t in enumerate(pages):
            for s in sentences(t):
                m = rx.search(s)
                if not m:
                    continue
                pre = s[:m.start(1)]
                # skip if the value is a previous-month / LTA / zone figure
                if re.search(r'(?:previous|preceding|last month|long[\s-]?term|LTA|normal|from|highest|lowest|livelihood zone)\W{0,3}(?:\w+\W+){0,3}$', pre, re.I):
                    continue
                out[item] = dict(value=float(m.group(1)), sta=None, page=pi + 1, snip=window(s, m.start(1), m.end(1)), src='narrative')
                break
            if item in out:
                break
    return out


def main():
    idx = duckdb.sql(f"""select doc_uuid, county, gaul1_code, ref_year, ref_month from '{IDX}'
        where scope='county' and ref_year between 2019 and 2021 order by county, ref_year, ref_month""").fetchall()
    rows, docstat = [], []
    for uuid, county, gaul, y, mth in idx:
        p = os.path.join(CACHE, f'{uuid}.pdf')
        if not os.path.exists(p):
            docstat.append(dict(doc_uuid=uuid, county=county, ref_year=y, ref_month=mth, status='no_pdf', n_items=0, text_chars=0)); continue
        try:
            pages = page_texts(p)
        except Exception as e:
            docstat.append(dict(doc_uuid=uuid, county=county, ref_year=y, ref_month=mth, status='pdf_error', n_items=0, text_chars=0)); continue
        nchar = sum(len(t) for t in pages)
        if mth is None:
            docstat.append(dict(doc_uuid=uuid, county=county, ref_year=y, ref_month=mth, status='no_ref_month', n_items=0, text_chars=nchar)); continue
        tab = parse_table(pages, mth)
        narr, stas = parse_narrative(pages, mth)
        ind = parse_narr_indicators(pages)
        base = dict(county=county, gaul1_code=int(gaul) if gaul is not None else None, ref_year=y, ref_month=mth, doc_uuid=uuid)
        emitted = set()

        def emit(item, value, unit, sta, desc, page, snip, src, flags=''):
            rows.append(dict(base, item=item, value=value, unit=unit, sta_value=sta, animal_descriptor=desc,
                             pdf_page=page, raw_text_snippet=snip[:200], source_block=src, flags=flags))
            emitted.add(item)

        for item in ('cattle', 'goat', 'sheep', 'camel', 'maize_kg', 'milk_price', 'milk_price__camel'):
            r = narr.get(item)
            st = stas.get(item)
            tb = tab.get(item + '__table')
            out_item = 'milk_price' if item.startswith('milk_price') else item
            if r:
                flags = 'range_midpoint' if r['hi'] else ''
                emit(out_item, r['value'], r['unit'], st['value'] if st else (tb['sta'] if tb else None), r['desc'], r['page'], r['snip'], 'narrative', flags)
            elif tb:
                unit = 'KES/head' if item in ('cattle', 'goat', 'sheep', 'camel') else ('KES/kg' if item == 'maize_kg' else 'KES/litre')
                emit(out_item, tb['value'], unit, tb['sta'] if tb['sta'] else (st['value'] if st else None), '', tb['page'], tb['snip'], 'summary_table')
        for item in ('milk_production_l_hh_day', 'milk_consumption_l_hh_day', 'tot'):
            r = tab.get(item) or ind.get(item)
            if r:
                unit = 'kg maize per goat' if item == 'tot' else 'litres/household/day'
                flags = ''
                if item != 'tot' and re.search(r'month', r['snip'], re.I) and re.search(r'/\s?month|per month', r['snip'], re.I):
                    flags = 'label_says_per_month'
                emit(item, r['value'], unit, r['sta'], '', r['page'], r['snip'], r['src'], flags)
        docstat.append(dict(doc_uuid=uuid, county=county, ref_year=y, ref_month=mth, status='parsed', n_items=len(emitted), text_chars=nchar))

    # plausibility bands (flag, never drop)
    bands = {'cattle': (5000, 80000), 'goat': (1000, 12000), 'sheep': (1000, 10000), 'camel': (15000, 150000),
             'milk_price': (20, 250), 'maize_kg': (10, 150), 'milk_production_l_hh_day': (0, 15), 'milk_consumption_l_hh_day': (0, 10), 'tot': (5, 250)}
    for r in rows:
        lo, hi = bands[r['item']]
        v = r['value']
        if r['item'] == 'milk_price' and r['unit'] not in ('KES/litre',):
            r['flags'] = (r['flags'] + ';non_litre_unit').strip(';')
        if not (lo <= v <= hi):
            r['flags'] = (r['flags'] + ';out_of_band').strip(';')
        if r['sta_value'] is not None and not (lo <= r['sta_value'] <= hi):
            r['flags'] = (r['flags'] + ';sta_out_of_band').strip(';')
        if r['sta_value'] and v and not (0.5 <= r['sta_value'] / v <= 2.0):
            r['flags'] = (r['flags'] + ';sta_ratio_extreme').strip(';')
    # value per litre for milk where the container size is explicit
    for r in rows:
        r['value_std'] = r['value']
        if r['item'] == 'milk_price':
            m = re.match(r'KES/(\d+)ml', r['unit'])
            if m:
                r['value_std'] = round(r['value'] * 1000 / int(m.group(1)), 2)
            elif r['unit'] != 'KES/litre':
                r['value_std'] = None

    cols = ['county', 'gaul1_code', 'ref_year', 'ref_month', 'item', 'value', 'unit', 'sta_value', 'animal_descriptor',
            'doc_uuid', 'pdf_page', 'raw_text_snippet', 'value_std', 'source_block', 'flags']
    with open(os.path.join(HERE, 'ndma_prices_2019_2021.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows: w.writerow({c: r.get(c) for c in cols})
    with open(os.path.join(HERE, 'ndma_parse_docstatus.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['doc_uuid', 'county', 'ref_year', 'ref_month', 'status', 'n_items', 'text_chars']); w.writeheader()
        for r in docstat: w.writerow(r)
    print('rows', len(rows), 'docs', len(docstat))


if __name__ == '__main__':
    main()
