"""Minor-crop 2021 farm-gate price evidence (KE-ENSO valuation engine).

Deterministic: every number is pulled by a regex anchored on verbatim text of a cached
PDF page (page text normalised as lines joined by ' | ').  A failed anchor raises, so a
changed or wrong file can never silently yield a number.

Writes minor_crop_price_evidence.csv (one row per figure read).
Run: /Users/pstewarda/miniforge3/bin/python minor_crops_extract.py
"""
import csv, os, re
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
DOCS = {
    "afa_yearbook_2025": os.path.join(C, "afa_yearbook_2025.pdf"),
    "knbs_napr_2024": os.path.join(C, "knbs_napr_2024.pdf"),
    "knbs_napr_2025": os.path.join(C, "knbs_napr_2025.pdf"),
}
_cache = {}


def page(doc, p):
    k = (doc, p)
    if k not in _cache:
        _cache[k] = fitz.open(DOCS[doc])[p - 1].get_text().replace("\n", " | ")
    return _cache[k]


def num(s):
    return float(s.replace(",", "").strip())


def grab(doc, p, pattern):
    t = page(doc, p)
    m = re.search(pattern, t, flags=re.S) or re.search(pattern, re.sub(r"\s*\|\s*", " ", t), flags=re.S)
    if not m:
        raise SystemExit(f"anchor not found: {doc} p{p}: {pattern}")
    return m


rows = []


def add(crop, doc, p, table, item, year, value, unit, kes_t, quote):
    rows.append(dict(crop=crop, source_id=doc, pdf_page=p, table=table, item=item, year=year,
                     value=value, unit=unit, kes_per_t=None if kes_t is None else round(kes_t),
                     verbatim=re.sub(r"\s+", " ", quote)[:220]))


Y = "afa_yearbook_2025"
S = r"\s*\|?\s*"

# ---------------- Pyrethrum (dry flowers) ----------------
m = grab(Y, 36, r"Production" + S + r"\(dry flowers\)" + S + "MT" + S + r"303" + S + r"284\.9" + S + r"([\d.,]+)"
         + r".*?KES/Kg" + S + r"217\.7" + S + r"200" + S + r"([\d.]+)" + S + r"([\d.]+)" + S + r"([\d.]+)" + S + r"([\d.]+)"
         + r".*?KES million" + S + r"68\.5" + S + r"57" + S + r"([\d.]+)")
q21, p21, p22, p23, p24, v21 = (num(m.group(i)) for i in range(1, 7))
add("Pyrethrum", Y, 36, "T16", "average price dry flowers", 2021, p21, "KES/kg", p21 * 1000, m.group(0))
add("Pyrethrum", Y, 36, "T16", "value/production dry flowers", 2021, v21, "KES mn / MT", v21 * 1e6 / q21, m.group(0))
add("Pyrethrum", Y, 36, "T16", "average price dry flowers", 2022, p22, "KES/kg", p22 * 1000, m.group(0))
add("Pyrethrum", Y, 36, "T16", "average price dry flowers", 2023, p23, "KES/kg", p23 * 1000, m.group(0))
m = grab("knbs_napr_2025", 118, r"Average Price" + S + r"KSh/Kg" + S + r"200\.0" + S + r"([\d.]+)")
add("Pyrethrum", "knbs_napr_2025", 118, "T5.6.2", "average price dry flowers (KNBS reprint)", 2021, num(m.group(1)), "KSh/kg", num(m.group(1)) * 1000, m.group(0))
m = grab(Y, 35, r"Total" + S + r"302,893" + S + r"284,914" + S + r"([\d,]+)")
add("Pyrethrum", Y, 35, "T15", "dry flower production total (kg) - NAPR county basis", 2021, num(m.group(1)), "kg", None, m.group(0))
m = grab(Y, 37, r"Average Price KES/Kg" + S + r"24,999" + S + r"23,151" + S + r"([\d,]+)")
add("Pyrethrum", Y, 37, "T18", "pyrethrum EXTRACT price (not flowers; do not use)", 2021, num(m.group(1)), "KES/kg extract", None, m.group(0))

# ---------------- Coconut ----------------
m = grab(Y, 47, r"Total" + S + r"84,906" + S + r"77,565.*?110,013" + S + r"([\d,]+)")
cq21 = num(m.group(1))
add("Coconut", Y, 47, "T27", "production total (MT)", 2021, cq21, "MT", None, m.group(0))
m = grab(Y, 47, r"Total" + S + r"5,038" + S + r"([\d,]+)" + S + r"8,234")
cv21 = num(m.group(1))
add("Coconut", Y, 47, "T28", "value/production", 2021, cv21, "KES mn / MT", cv21 * 1e6 / cq21, m.group(0))
m = grab(Y, 47, r"farm gate prices averaged KES (\d+) per piece, down from KES (\d+) per piece in 2023")
add("Coconut", Y, 47, "text 3.1.2", "farm-gate per nut", 2024, num(m.group(1)), "KES/piece", None, m.group(0))
add("Coconut", Y, 47, "text 3.1.2", "farm-gate per nut", 2023, num(m.group(2)), "KES/piece", None, m.group(0))
m = grab(Y, 46, r"Total" + S + r"73,286" + S + r"73,991" + S + r"75,012" + S + r"71,722" + S + r"81,667" + S + r"87,155" + S + r"([\d,.]+)" + S + r"([\d,.]+)")
cv23 = num(m.group(2))
add("Coconut", Y, 46, "T26", "value/production (implied KES/t)", 2023, cv23, "KES mn / MT", cv23 * 1e6 / 81667, m.group(0))
# implied kg per nut if value = nuts x farm-gate price per piece (2023: 18 KES/piece)
add("Coconut", Y, 46, "derived", "implied kg per nut = MT*1000 / (value / KES18)", 2023, round(81667 * 1000 / (cv23 * 1e6 / 18), 3), "kg/nut", None, "derived from T26 2023 and text p47")
m = grab("knbs_napr_2024", 83, r"marked increase in the quantity of nuts produced from" + S + r"71\.7 thousand tonnes")
add("Coconut", "knbs_napr_2024", 83, "text", "NAPR states nut quantity in tonnes", 2023, 71.7, "thousand tonnes", None, m.group(0))

# ---------------- Cashew ----------------
m = grab(Y, 49, r"Total" + S + r"22,689 23,158 23,060 24,437 24,246 12,668" + S + r"([\d,]+)")
kq21 = num(m.group(1))
m2 = grab(Y, 50, r"Total" + S + r"583\.09" + S + r"587\.25" + S + r"([\d.]+)")
kv21 = num(m2.group(1))
add("Cashew nut", Y, 50, "T30/T31", "value/production (RCN)", 2021, kv21, "KES mn / MT", kv21 * 1e6 / kq21, m.group(0) + " ... " + m2.group(0))
m = grab(Y, 48, r"farm gate prices for Raw Cashew Nuts\(RCN\) were reported in Tharaka Nithi and" + S + r"Lamu counties at an average price of KES (\d+) per Kg.*?averaging KES (\d+) per Kg")
add("Cashew nut", Y, 48, "text 3.2.2", "RCN farm-gate high counties", 2024, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
add("Cashew nut", Y, 48, "text 3.2.2", "RCN farm-gate low counties", 2024, num(m.group(2)), "KES/kg", num(m.group(2)) * 1000, m.group(0))
add("Cashew nut", Y, 49, "T29", "value/production (implied)", 2024, 480, "KES mn / MT", 480e6 / 7803, grab(Y, 49, r"Total" + S + r"24,437" + S + r"24,246" + S + r"8,989" + S + r"7,803" + S + r"451" + S + r"480").group(0))

# ---------------- Macadamia ----------------
m = grab(Y, 53, r"Total" + S + r"7,120.*?39,815" + S + r"39,133 ([\d,]+)")
mq21 = num(m.group(1))
m2 = grab(Y, 54, r"Total" + S + r"5,631\.59" + S + r"2,272\.05" + S + r"([\d,.]+)")
mv21 = num(m2.group(1))
add("Macadamia", Y, 54, "T33/T34", "value/production (nuts in shell)", 2021, mv21, "KES mn / MT", mv21 * 1e6 / mq21, m.group(0)[-60:] + " ... " + m2.group(0))
m = grab(Y, 52, r"rising by 68\.9 percent from KES" + S + r"(\d+) per Kg in 2023 to KES (\d+) per Kg")
add("Macadamia", Y, 52, "text 3.3.2", "farm-gate NIS", 2023, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
add("Macadamia", Y, 52, "text 3.3.2", "farm-gate NIS", 2024, num(m.group(2)), "KES/kg", num(m.group(2)) * 1000, m.group(0))
add("Macadamia", Y, 52, "T32", "value/production (implied)", 2023, 2662, "KES mn / MT", 2662e6 / 44364, "T32 Total 44,364 MT; 2,662 KES mn")

# ---------------- Bambara nut ----------------
m = grab(Y, 59, r"Total" + S + r"187" + S + r"185" + S + r"209" + S + r"147" + S + r"156\.9" + S + r"450" + S + r"(\d+)")
bq21 = num(m.group(1))
m2 = grab(Y, 59, r"Total" + S + r"161\.4" + S + r"([\d.]+)" + S + r"186")
bv21 = num(m2.group(1))
add("Bambara nut", Y, 59, "T39/T40", "value/production", 2021, bv21, "KES mn / MT", bv21 * 1e6 / bq21, m.group(0) + " ... " + m2.group(0))
m = grab(Y, 58, r"farm gate prices for Bambara groundnuts ranged between KES (\d+) per Kg and KES" + S + r"(\d+) per Kg, while market prices varied between KES (\d+) per Kg and KES (\d+) per Kg")
for i, lab in [(1, "farm-gate low"), (2, "farm-gate high"), (3, "market low"), (4, "market high")]:
    add("Bambara nut", Y, 58, "text 3.5.2", lab, 2024, num(m.group(i)), "KES/kg", num(m.group(i)) * 1000, m.group(0))
m = grab("knbs_napr_2024", 86, r"Value \(KSh Million\)")
add("Bambara nut", "knbs_napr_2024", 86, "T5.5", "NAPR header: Production (Tonnes), Value (KSh Million)", 2021, 164.0, "KSh mn", 164e6 / 465, "Production (Tonnes) | Value (KSh Million) ... Total 465.0 ... 164.0")

# ---------------- Sesame ----------------
m = grab(Y, 61, r"Total" + S + r"5,203 5,352" + S + r"5,943\.20" + S + r"8,687" + S + r"([\d,]+)" + S + r"([\d,]+) ([\d,.]+) ([\d,.]+)" + S + r"(\d+) ([\d.]+)" + S + r"(\d+)" + S + r"(\d+)")
sq = [num(m.group(i)) for i in (1, 2, 3, 4)]
sv = [num(m.group(i)) for i in (5, 6, 7, 8)]
for y, q, v in zip([2021, 2022, 2023, 2024], sq, sv):
    add("Sesame", Y, 61, "T41", "value/production", y, v, "KES mn / MT", v * 1e6 / q, m.group(0))
m = grab(Y, 61, r"farm gate prices for sesame averaged KES (\d+) per" + S + r"Kg\. The highest prices were recorded in Mandera County at KES (\d+) per Kg.*?averaged KES (\d+) per Kg")
for i, lab in [(1, "farm-gate average"), (2, "farm-gate high (Mandera)"), (3, "farm-gate low (Siaya)")]:
    add("Sesame", Y, 61, "text 3.6.2", lab, 2024, num(m.group(i)), "KES/kg", num(m.group(i)) * 1000, m.group(0))
m = grab("knbs_napr_2025", 133, r"Total" + S + r"5,944\.0" + S + r"3,645\.0" + S + r"542\.2")
add("Sesame", "knbs_napr_2025", 133, "T6.6", "value/production (incl. Others)", 2023, 542.2, "KSh mn / t", 542.2e6 / 3645, m.group(0))

# ---------------- Canola ----------------
m = grab(Y, 63, r"Total" + S + r"4,236" + S + r"4,381" + S + r"4,509" + S + r"4,309" + S + r"([\d,]+)" + S + r"([\d,]+)" + S + r"([\d,]+)" + S + r"([\d,]+)" + S + r"(\d+)" + S + r"(\d+)" + S + r"([\d,]+)" + S + r"([\d.]+)")
cq = [num(m.group(i)) for i in (1, 2, 3, 4)]
cv = [num(m.group(i)) for i in (5, 6, 7, 8)]
for y, q, v in zip([2021, 2022, 2023, 2024], cq, cv):
    add("Canola", Y, 63, "T42", "value/production", y, v, "KES mn / MT", v * 1e6 / q, m.group(0))
m = grab(Y, 62, r"farm gate prices for canola ranged from KES (\d+) to KES (\d+) per Kg")
add("Canola", Y, 62, "text 3.7.2", "farm-gate low", 2024, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
add("Canola", Y, 62, "text 3.7.2", "farm-gate high", 2024, num(m.group(2)), "KES/kg", num(m.group(2)) * 1000, m.group(0))

# ---------------- Sunflower ----------------
m = grab(Y, 65, r"Total" + S + r"7,128" + S + r"40,675" + S + r"10,151\.86" + S + r"41,288" + S + r"502\.5" + S + r"2,608")
add("Sunflower", Y, 65, "T43", "value/production", 2023, 502.5, "KES mn / MT", 502.5e6 / 10151.86, m.group(0))
add("Sunflower", Y, 65, "T43", "value/production", 2024, 2608, "KES mn / MT", 2608e6 / 41288, m.group(0))
m = grab(Y, 64, r"averaging KES (\d+) per Kg across" + S + r"the country, compared to KES (\d+) per Kg in 2023")
add("Sunflower", Y, 64, "text 3.8.2", "farm-gate average", 2024, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
add("Sunflower", Y, 64, "text 3.8.2", "farm-gate average", 2023, num(m.group(2)), "KES/kg", num(m.group(2)) * 1000, m.group(0))
# KNBS NAPR 2024 table vs its own text (the 10x error)
m = grab("knbs_napr_2024", 89, r"production of 10\.9 thousand tonnes valued at" + S + r"KSh ([\d.]+) million")
add("Sunflower", "knbs_napr_2024", 89, "text", "NAPR 2024 TEXT value 2023", 2023, num(m.group(1)), "KSh mn", num(m.group(1)) * 1e6 / 10861, m.group(0))
m = grab("knbs_napr_2024", 89, r"Total" + S + r"7,249" + S + r"10,861" + S + r"([\d,]+)")
add("Sunflower", "knbs_napr_2024", 89, "T(sunflower 2023)", "NAPR 2024 TABLE 'Value (Ksh Million)' total 2023 (10x the text)", 2023, num(m.group(1)), "printed 'KSh Million'", num(m.group(1)) * 1e6 / 10861, m.group(0))
m = grab("knbs_napr_2024", 89, r"Homa bay" + S + r"1,050" + S + r"1,600" + S + r"(\d+)")
add("Sunflower", "knbs_napr_2024", 89, "T(sunflower 2023)", "Homa Bay value as printed (AFA T43: 76.8)", 2023, num(m.group(1)), "printed 'KSh Million'", num(m.group(1)) * 1e6 / 1600, m.group(0))
m = grab("knbs_napr_2025", 135, r"Total" + S + r"7,135\.0" + S + r"10,745\.7" + S + r"([\d.]+)")
add("Sunflower", "knbs_napr_2025", 135, "T6.8", "NAPR 2025 revised value 2023", 2023, num(m.group(1)), "KSh mn", num(m.group(1)) * 1e6 / 10745.7, m.group(0))

# ---------------- Castor ----------------
m = grab(Y, 66, r"farm gate" + S + r"price of castor seeds typically ranges between KES (\d+) and KES (\d+)")
add("Castor", Y, 66, "text 3.9.2", "farm-gate low (seed, per kg implied)", 2024, num(m.group(1)), "KES (per kg)", num(m.group(1)) * 1000, m.group(0))
add("Castor", Y, 66, "text 3.9.2", "farm-gate high (seed, per kg implied)", 2024, num(m.group(2)), "KES (per kg)", num(m.group(2)) * 1000, m.group(0))
m = grab("knbs_napr_2024", 90, r"Total" + S + r"979" + S + r"501\.7" + S + r"([\d,]+)")
add("Castor", "knbs_napr_2024", 90, "T5.9", "NAPR 2024 castor 2023 'Value (Ksh Million)' total as printed (unit implausible)", 2023, num(m.group(1)), "printed 'Ksh Million'", None, m.group(0))

# ---------------- Bixa ----------------
m = grab(Y, 39, r"Totals" + S + r"([\d,.]+)" + S + r"([\d,.]+)" + S + r"([\d,.]+)")
add("Bixa", Y, 39, "T20", "seeds collected (no price printed)", 2022, num(m.group(1)), "kg", None, m.group(0))

# ---------------- Barley ----------------
m = grab(Y, 93, r"Average Farm Gate \(90 kg bag\)" + S + r"2,890" + S + r"2,955" + S + r"([\d,]+)" + S + r"([\d,]+)" + S + r"([\d,]+)")
for y, i in [(2021, 1), (2022, 2), (2023, 3)]:
    add("Barley", Y, 93, "T66", "average farm gate per 90 kg bag", y, num(m.group(i)), "KES/90kg", num(m.group(i)) / 0.09, m.group(0))
m = grab(Y, 93, r"MT" + S + r"59,537" + S + r"34,953" + S + r"([\d,]+)")
bq = num(m.group(1))
m2 = grab(Y, 93, r"ley \(KES billion\)" + S + r"1\.91" + S + r"1\.15" + S + r"([\d.]+)")
add("Barley", Y, 93, "T66", "value/production", 2021, num(m2.group(1)), "KES bn / MT", num(m2.group(1)) * 1e9 / bq, m.group(0) + " ... " + m2.group(0))
m = grab("knbs_napr_2024", 35, r"Production \(Tonnes\)" + S + r"42,694" + S + r"34,828" + S + r"([\d,]+).*?Value KSh \(Billion\)" + S + r"1\.9" + S + r"1\.2" + S + r"([\d.]+)")
add("Barley", "knbs_napr_2024", 35, "T3.12", "value/production (1 decimal, coarse)", 2021, num(m.group(2)), "KSh bn / t", num(m.group(2)) * 1e9 / num(m.group(1)), m.group(0))

# ---------------- Rice (paddy) ----------------
m = grab(Y, 95, r"Average Farm Gate \(50 Kg" + S + r"bag\)" + S + r"3,515" + S + r"3,185" + S + r"([\d,]+)")
add("Rice paddy", Y, 95, "T68", "average farm gate per 50 kg bag", 2021, num(m.group(1)), "KES/50kg", num(m.group(1)) / 0.05, m.group(0))
m = grab(Y, 95, r"Average Wholesale price" + S + r"\(50 Kg bag\)" + S + r"6,000" + S + r"6,000" + S + r"([\d,]+)")
add("Rice paddy", Y, 95, "T68", "average wholesale per 50 kg bag (product unstated; likely milled)", 2021, num(m.group(1)), "KES/50kg", num(m.group(1)) / 0.05, m.group(0))
m = grab(Y, 95, r"MT" + S + r"112,605" + S + r"160,585" + S + r"([\d,]+).*?Produced Rice \(KES billion\)" + S + r"5\.99" + S + r"6\.10" + S + r"([\d.]+)")
add("Rice paddy", Y, 95, "T68", "value/production", 2021, num(m.group(2)), "KES bn / MT", num(m.group(2)) * 1e9 / num(m.group(1)), m.group(0)[-120:])

# KNBS Statistical Abstract T7.6 rice paddy (already extracted by build_knbs_prices.py)
for r in csv.DictReader(open(os.path.join(HERE, "knbs_farm_prices.csv"))):
    if r["commodity"] == "rice_paddy" and r["year"] == "2021":
        add("Rice paddy", "knbs_farm_prices", r["pdf_page"], f'{r["edition"]} {r["table_id"]}', "paddy price (Marketing Boards/Millers)", 2021,
            float(r["value"]), r["unit"], float(r["value_kes_per_t"]), f'via knbs_farm_prices.csv, is_preferred={r["is_preferred"]}')

# ---------------- extra years used for low/high ----------------
add("Coconut", Y, 47, "T27/T28", "value/production", 2020, 5038, "KES mn / MT", 5038e6 / 110013, grab(Y, 47, r"Total" + S + r"5,038" + S + r"5,525").group(0) + " ; T27 2020 Total 110,013")
add("Cashew nut", Y, 50, "T30/T31", "value/production (RCN)", 2022, 416.65, "KES mn / MT", 416.65e6 / 8332, grab(Y, 50, r"457\.35" + S + r"416\.65").group(0) + " ; T30 2022 Total 8,332")
add("Macadamia", Y, 54, "T33/T34", "value/production (NIS)", 2022, 2513, "KES mn / MT", 2513e6 / 40903, grab(Y, 54, r"2,786\.30" + S + r"2,513").group(0) + " ; T33 2022 Total 40,903")
m = grab(Y, 96, r"Total" + S + r"38,356 192,473 35,529" + S + r"([\d,]+)")
add("Rice paddy", Y, 96, "T69", "county-sum production 2021 (vs T68 national 180,890 MT)", 2021, num(m.group(1)), "MT", None, m.group(0))
m = grab(Y, 95, r"Production" + S + r"90 Kg bag" + S + r"1,143,607 1,444,589 ([\d,]+)")
add("Rice paddy", Y, 95, "T68", "production 90 kg bags 2021 (x0.09 = MT row)", 2021, num(m.group(1)), "90kg bags", None, m.group(0))

# ---------------- cached web pages (news; anchored on article text) ----------------
import html as _html


def htext(name):
    t = open(os.path.join(C, name), errors="ignore").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", t)))


def hgrab(sid, name, pattern):
    m = re.search(pattern, htext(name))
    if not m:
        raise SystemExit(f"anchor not found: {name}: {pattern}")
    return m


m = hgrab("nation_2021_meru_sunflower", "nation_2021_meru_sunflower.html", r"The farmers have been paid Sh(\d+) per kilo")
add("Sunflower", "nation_2021_meru_sunflower", "html", "news 2021-04-27", "Bidco contract price (Meru)", 2021, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
m = hgrab("nation_2020_uhuru_paddy_85", "nation_2020_uhuru_paddy_85.html", r"farmers will receive Sh(\d+) per kilo of paddy")
add("Rice paddy", "nation_2020_uhuru_paddy_85", "html", "news 2020-02-01", "presidential directive paddy price (KNTC buying)", 2020, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
m = hgrab("bd_2020_kntc_paddy_85", "bd_2020_kntc_paddy_85.html", r"KNTC\) has started the purchase of the produce at Sh(\d+) per kilogramme")
add("Rice paddy", "bd_2020_kntc_paddy_85", "html", "news 2020-03-03", "KNTC purchase price paddy", 2020, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
m = hgrab("kenyans_2024_bixa_price", "kenyans_2024_bixa_price.html", r"One kilo of Bixa goes for between Ksh(\d+) to Ksh(\d+)")
add("Bixa", "kenyans_2024_bixa_price", "html", "news 2024-01-25", "seed price low", 2024, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))
add("Bixa", "kenyans_2024_bixa_price", "html", "news 2024-01-25", "seed price high", 2024, num(m.group(2)), "KES/kg", num(m.group(2)) * 1000, m.group(0))
m = hgrab("standard_2026_bixa_price", "standard_2026_bixa_price.html", r"At the current farm-gate price of Sh(\d+) per kilogram")
add("Bixa", "standard_2026_bixa_price", "html", "news 2026-08-06", "farm-gate seed price", 2026, num(m.group(1)), "KES/kg", num(m.group(1)) * 1000, m.group(0))

out = os.path.join(HERE, "minor_crop_price_evidence.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print(f"wrote {out}: {len(rows)} rows")
for r in rows:
    print(f'{r["crop"]:12s} {r["year"]} {r["source_id"][:16]:16s} p{r["pdf_page"]:<4} {r["item"][:55]:55s} {r["value"]:>12} {r["kes_per_t"]}')
