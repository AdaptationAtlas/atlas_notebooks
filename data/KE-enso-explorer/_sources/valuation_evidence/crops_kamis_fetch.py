"""Fetch KAMIS crop price records (2021) and cache raw pages + a combined CSV.

Adapted from kamis_livestock_fetch.py (same endpoint, parser and paging rule) for crops_research.md.

KAMIS = Kenya Agricultural Market Information System, Ministry of Agriculture and Livestock
Development, https://kamis.kilimo.go.ke/

Endpoint (public, no login):
  GET https://kamis.kilimo.go.ke/site/market_search[/<offset>]
      ?product[]=<id>&start=YYYY-MM-DD&end=YYYY-MM-DD&per_page=3000
  Pagination is the CodeIgniter row offset in the path (0, 3000, 6000, ...).
  The `&export=excel` variant returns an xlsx but is capped at per_page rows, so HTML pages are used.

Live-animal product ids (from the <select id="selProduct"> on /site/market):
  140 Cattle, 167 Sheep, 168 Goat, 169 Donkey, 186 Camel, 187 Rabbit, 211 Pigs.
  There is no live-chicken product (only 75 'Meat Indiginous Chicken', 76 'Meat Broiler', 72 Eggs).

Raw pages -> cache/kamis_raw/kamis_<pid>_<year>_o<offset>.html (gitignored if large).
Combined  -> cache/kamis_livestock_2019_2025.csv
Rerun: /Users/pstewarda/miniforge3/bin/python kamis_livestock_fetch.py [--refresh]
"""
import csv, hashlib, html, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "cache", "kamis_crops_raw")
OUT = os.path.join(HERE, "cache", "kamis_crops_2021.csv")
BASE = "https://kamis.kilimo.go.ke/site/market_search"
PRODUCTS = {1: "Dry maize", 2: "Red sorghum", 56: "White sorghum", 10: "Green grams", 29: "Beans red haricot (wairimu)", 30: "Beans (yellow-green)", 64: "Beans rosecoco", 65: "Beans (mwitemania)", 66: "Beans (mwezi moja)", 67: "Beans (canadian wonder)", 183: "Beans rosecoco (nyayo)", 246: "Mixed beans", 269: "Beans (yellow)", 57: "Red irish potato", 163: "White irish potatoes", 59: "Sweet potatoes", 162: "Cassava fresh", 164: "Cassava chips (dry)", 188: "Pigeon peas", 189: "Cowpeas", 54: "Finger millet", 51: "Pearl rush millet", 12: "Ground nuts", 218: "Tea", 219: "Coffee"}
YEARS = [2021]
PER = 3000
REFRESH = "--refresh" in sys.argv
os.makedirs(RAW, exist_ok=True)

ROW = re.compile(r"<tr>\s*((?:<td>.*?</td>\s*){10})</tr>", re.S)
TD = re.compile(r"<td>(.*?)</td>", re.S)
COLS = ["market", "commodity", "classification", "grade", "sex", "wholesale", "retail", "supply_volume", "county", "date"]


def get(url, path):
    if os.path.exists(path) and not REFRESH:
        return open(path, encoding="utf-8").read()
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research; atlas KE-ENSO valuation)"})
            s = urllib.request.urlopen(req, timeout=300).read().decode("utf-8", "replace")
            open(path, "w", encoding="utf-8").write(s)
            time.sleep(1.0)
            return s
        except Exception as e:  # noqa
            print("retry", attempt, url, e)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(url)


def parse(s):
    i = s.find("<tbody>")
    j = s.find("</tbody>", i)
    out = []
    for m in ROW.finditer(s[i:j]):
        cells = [html.unescape(re.sub(r"\s+", " ", c)).strip() for c in TD.findall(m.group(1))]
        out.append(dict(zip(COLS, cells)))
    return out


def price(v):
    m = re.match(r"([\d.,]+)\s*/\s*(\S+)", v or "")
    return (float(m.group(1).replace(",", "")), m.group(2)) if m else (None, None)


# County list (values are names) from the search form; cached.
form = get(BASE, os.path.join(RAW, "kamis_market_search_form.html"))  # county list
k = form.find('id="selCounty"'); form = form[k:form.find("</select>", k)]
COUNTIES = [c for c in re.findall(r'<option value="([^"]+)"', form) if c]

rows = []


def run(pid, y, county=None):
    """Fetch every page for product x year (x county); return records."""
    out, off = [], 0
    while True:
        q = f"?product%5B%5D={pid}&start={y}-01-01&end={y}-12-31&per_page={PER}"
        if county:
            q += "&county%5B%5D=" + urllib.parse.quote(county)
        url = BASE + (f"/{off}" if off else "") + q
        tag = f"_{re.sub(r'[^A-Za-z]', '', county)}" if county else ""
        s = get(url, os.path.join(RAW, f"kamis_{pid}_{y}{tag}_o{off}.html"))
        recs = parse(s)
        for r in recs:
            w, wu = price(r["wholesale"])
            rt, ru = price(r["retail"])
            r.update(product_id=pid, query_year=y, query_county=county or "", wholesale_kes=w, wholesale_unit=wu,
                     retail_kes=rt, retail_unit=ru, page_offset=off, source_url=url)
            out.append(r)
        if len(recs) < PER:
            return out, off
        off += PER


# A national query that needs more than one page is NOT used: CodeIgniter offset paging over rows that
# share a date is unstable (rows repeat across pages and others are skipped; seen for 2021, where 4,542
# cattle rows carry 2021-05-24). Such product-years are re-fetched county by county, each one page.
for pid, name in PRODUCTS.items():
    for y in YEARS:
        recs, last_off = run(pid, y)
        if last_off == 0:
            rows += recs
            print(name, y, "national", len(recs), flush=True)
            continue
        n = 0
        for c in COUNTIES:
            cr, coff = run(pid, y, c)
            if coff:
                print("WARNING multi-page county", name, y, c, flush=True)
            rows += cr
            n += len(cr)
        print(name, y, "by-county", n, "(national paged:", len(recs), ")", flush=True)

fields = ["product_id", "query_year", "query_county"] + COLS + ["wholesale_kes", "wholesale_unit", "retail_kes", "retail_unit", "page_offset", "source_url"]
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print("wrote", OUT, len(rows), hashlib.sha256(open(OUT, "rb").read()).hexdigest())
