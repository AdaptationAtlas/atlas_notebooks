"""Build minor_crop_price_recommended.csv and sources_minor_crops.csv.

Every default/low/high is looked up from minor_crop_price_evidence.csv (written by
minor_crops_extract.py) or from economic_valuation_prices.json crosschecks (FAOSTAT PP /
hazards method), by key -- no price is typed here.  Run after minor_crops_extract.py.
"""
import csv, hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
EV = list(csv.DictReader(open(os.path.join(HERE, "minor_crop_price_evidence.csv"))))
PJ = json.load(open(os.path.join(HERE, "..", "..", "economic_valuation_prices.json")))["crops"]


def ev(crop, year, item_startswith, source=None):
    hits = [r for r in EV if r["crop"] == crop and int(r["year"]) == year and r["item"].startswith(item_startswith)
            and (source is None or r["source_id"] == source)]
    if len(hits) != 1:
        raise SystemExit(f"lookup not unique: {crop} {year} {item_startswith} {source}: {len(hits)}")
    return float(hits[0]["kes_per_t"])


def pj(crop, key):
    return round(PJ[crop]["crosscheck"][key])


A = "afa_yearbook_2025"
R = []


def rec(crop, d, lo, hi, year, basis, unit_check, sids, why):
    assert lo <= d <= hi, (crop, lo, d, hi)
    R.append(dict(crop=crop, default_kes_t=round(d), low_kes_t=round(lo), high_kes_t=round(hi), year=year, basis=basis,
                  unit_check=unit_check, source_ids=sids, rationale=why))


rec("Barley", ev("Barley", 2021, "average farm gate", A), ev("Barley", 2021, "average farm gate", A), pj("Barley", "method_kes_t"), 2021,
    "farm-gate grain, national average (KES 3,016 / 90 kg bag)",
    "MATCH: NAPR 2024 T3.12 tonnes (33,038) = AFA T67 county basis; AFA T66 value/MT 33,518 reproduces the bag price",
    "afa_yearbook_2025;knbs_napr_2024;hp_nominal_price_method",
    "AFA T66 (SDCDAR) farm-gate, same table family as the staples. High = hazards method 39,843 (FAO-GPV-implied, 2019-23 median). NAPR 2024 value 1.2 bn/33,038 t = 36,322 is coarse (1 decimal). No EABL/KBL 2021 contract price found in a datable cached source.")
rec("Pyrethrum", ev("Pyrethrum", 2021, "average price dry flowers", A), ev("Pyrethrum", 2020 + 1, "value/production", A), ev("Pyrethrum", 2022, "average price dry flowers", A), 2021,
    "dry flowers delivered for processing, national average KES 213/kg",
    "MATCH: NAPR 2025 county tonnage (500.564 t, 2021) = AFA T15 kg of dry flowers / 1000; price is per kg dry flowers (AFA T16, NAPR 2025 T5.6.2)",
    "afa_yearbook_2025;knbs_napr_2025",
    "AFA T16 = NAPR 2025 T5.6.2 (KNBS reprint), 213 KES/kg. Low = T16 value/production 106.7 mn/505.5 t; high = 2022 price 250. Do NOT use the KNBS SA T7.6 'pyrethrum extract' 2,500,000/100 kg: that is refined extract (AFA T18 KES 25,000/kg), not flowers.")
rec("Bambara nut", ev("Bambara nut", 2021, "value/production", A), ev("Bambara nut", 2021, "value/production", A), ev("Bambara nut", 2024, "farm-gate high", A), 2021,
    "farm-gate, nuts (AFA value/production)",
    "MATCH, NOT a units error: NAPR 2024 T5.5 header 'Production (Tonnes) | Value (KSh Million)', 164.0 mn / 465 t; identical in AFA T39/T40; 2020-24 implied 339k-405k/t; AFA 2024 farm-gate KES 395-410/kg",
    "afa_yearbook_2025;knbs_napr_2024",
    "KNBS-implied 352,688 is reproduced exactly by AFA and corroborated by AFA's 2024 farm-gate narrative (395-410/kg; market 450-500). High is 3.2x groundnut, but no source contradicts it; no KAMIS/FEWS series. Low = default (no lower independent figure).")
rec("Sesame", ev("Sesame", 2021, "value/production", A), pj("Sesame", "fao_producer_price_kes_t"), ev("Sesame", 2024, "farm-gate low", A), 2021,
    "farm-gate seed, value/production",
    "MATCH: NAPR 2025 T6.6 tonnes = AFA T41 tonnes (2023: 3,645 t)",
    "afa_yearbook_2025;knbs_napr_2025;faostat_pp_2026_05",
    "AFA T41 2021: 216 mn / 2,845 t. 2022 is the same (75,849). KNBS-implied 148,676 is the 2023 price (AFA 2023 = 148,716): the price doubled in 2023 and is not a 2021 value. Low = FAOSTAT PP 73,005 (agrees). High = lowest 2024 county farm-gate (Siaya KES 100/kg), nominal 2024.")
rec("Canola", ev("Canola", 2021, "value/production", A), pj("Canola", "method_kes_t"), ev("Canola", 2022, "value/production", A), 2021,
    "farm-gate seed, value/production",
    "MATCH: NAPR 2025 T6.7 tonnes = AFA T42 tonnes (2023: 14,603 t)",
    "afa_yearbook_2025;knbs_napr_2025;hp_nominal_price_method",
    "AFA T42 2021: 690 mn / 14,431 t. KNBS-implied 82,935 is 2023 (AFA 2023 = 82,928). Low = hazards method 43,199 (neighbour median); high = AFA 2022 55,571.")
rec("Sunflower", ev("Sunflower", 2021, "Bidco contract price"), pj("Sunflower", "fao_producer_price_kes_t"), ev("Sunflower", 2023, "value/production", A), 2021,
    "contract farm-gate seed price (Bidco, Meru, Apr 2021)",
    "MATCH on tonnes; KNBS 429,369 is a 10x VALUE error in NAPR 2024's 2023 table: column 'Value (Ksh Million)' totals 4,658 while the same page's text says 'valued at KSh 466.0 million' (Homa Bay 768 vs AFA 76.8). NAPR 2025 T6.8 revises 2023 to 490.7 mn / 10,745.7 t = 45,665",
    "nation_2021_meru_sunflower;afa_yearbook_2025;knbs_napr_2024;knbs_napr_2025;faostat_pp_2026_05",
    "Keep the 40,000 pin. Corroborated by 2023 figures: AFA farm-gate KES 35/kg, NAPR 2024 text 42,906, NAPR 2025 45,665, AFA T43 49,499 (high). Low = FAOSTAT PP 36,892. No AFA/NAPR 2021 sunflower table exists.")
rec("Cashew nut", ev("Cashew nut", 2021, "value/production", A), ev("Cashew nut", 2022, "value/production", A), ev("Cashew nut", 2024, "RCN farm-gate high", A), 2021,
    "farm-gate raw cashew nuts (RCN), value/production",
    "MATCH: NAPR 2025 T6.2 tonnes = AFA T29/T30 (RCN); AFA 2024 value/MT 61,515 sits inside its 2024 RCN farm-gate 60-65/kg narrative, so AFA value = RCN x farm-gate",
    "afa_yearbook_2025;knbs_napr_2025",
    "AFA T30/T31 2021: 457.35 mn / 9,121 t (KNBS-implied 50,140 was 2023 and is coincidentally equal). Low = 2022 50,006; high = 2024 top-county farm-gate (KES 65/kg, nominal 2024).")
rec("Macadamia", ev("Macadamia", 2021, "value/production", A), ev("Macadamia", 2023, "farm-gate NIS", A), ev("Macadamia", 2024, "farm-gate NIS", A), 2021,
    "farm-gate nuts in shell (NIS), value/production",
    "MATCH: NAPR 2025 T6.3 tonnes = AFA T32 (NIS); AFA 2023 value/MT 60,004 = its 2023 farm-gate KES 58/kg narrative",
    "afa_yearbook_2025;knbs_napr_2025;knbs_napr_2024",
    "AFA T33/T34 2021: 2,786.3 mn / 42,562 t. Volatile series (2019 141k, 2020 58k, 2022 61k, 2023 60k, 2024 101k). Low = 2023 farm-gate 58/kg; high = 2024 farm-gate 98/kg (nominal 2024). County values for 2021 exist in AFA T34 (the builder already uses them); NAPR 2024 T5.1 county values disagree (see crops_research.md).")
rec("Bixa", ev("Bixa", 2024, "seed price low"), ev("Bixa", 2024, "seed price low"), ev("Bixa", 2024, "seed price high"), 2024,
    "dried seed price paid by processor (news, not official)",
    "NO TONNAGE: NAPR 2025 T5.7.1 has county AREA only; seed quantity is national, from 2022 (AFA T20 / NAPR T5.7.2 '000 kg). Price cannot be applied to county tonnage",
    "kenyans_2024_bixa_price;standard_2026_bixa_price;afa_yearbook_2025",
    "No 2021 official price (AFA/NAPR print none). Kenyans.co.ke (Jan 2024): KES 45-70/kg; The Standard (Aug 2026): KES 95/kg farm-gate. Low confidence; use only if a county quantity is built.")
rec("Castor", (ev("Castor", 2024, "farm-gate low", A) + ev("Castor", 2024, "farm-gate high", A)) / 2, ev("Castor", 2024, "farm-gate low", A), ev("Castor", 2024, "farm-gate high", A), 2024,
    "farm-gate seed, 'typically KES 30-40' (AFA narrative; per kg implied)",
    "UNRESOLVED: NAPR 2024 T5.9 castor 2023 = 501.7 t with 'Value (Ksh Million)' 84,006 (impossible as printed; if KSh '000 it is 167 KES/kg, 4-5x AFA); AFA 2024 T44 gives 12,573 t (Makueni 9,000 t) - editions disagree 25x on tonnage",
    "afa_yearbook_2025;knbs_napr_2024",
    "Only source is AFA 2024 text; default = midpoint 35,000. NAPR castor value column is not usable. Not a 2021 figure.")
rec("Coconut", ev("Coconut", 2021, "value/production", A), ev("Coconut", 2020, "value/production", A), pj("Coconut", "fao_producer_price_kes_t"), 2021,
    "farm-gate value / production in MT as printed by AFA (T27/T28)",
    "MATCH by construction: NAPR 2024 T5.2 prints AFA's 'Quantity(MT)' and 'Value (Kshs.) Millions' unchanged, so 5,525.1 mn / 86,554 t is exact. BUT per-nut check fails: AFA 2023 farm-gate KES 18/piece with 2023 value/MT implies 0.157 kg per nut (a whole coconut weighs several times that) - the MT column is probably not a true weight of whole nuts",
    "afa_yearbook_2025;knbs_napr_2024;faostat_pp_2026_05",
    "Use 63,833 ONLY with the AFA/NAPR tonnage (product = AFA value, consistent). Do not mix with FAO tonnage or a per-nut price x a nut weight. Low = 2020 45,795; high = FAOSTAT PP 84,935. 2022-23 implied ~114,800 (price jump).")
rec("Rice paddy", ev("Rice paddy", 2021, "average farm gate per 50 kg bag", A),
    ev("Rice paddy", 2021, "average farm gate per 50 kg bag", A),
    max(float(r["kes_per_t"]) for r in EV if r["crop"] == "Rice paddy" and r["year"] == "2021" and r["source_id"] == "knbs_farm_prices"), 2021,
    "farm-gate paddy, national average (KES 2,481 / 50 kg bag)",
    "MATCH: AFA T68 MT = 90-kg bags x 0.09 (2,009,889 bags -> 180,890 MT) and value/MT 49,643 reproduces the bag price. Note T68 national 180,890 MT vs T69 county sum 198,256 MT (2021)",
    "afa_yearbook_2025;knbs_sa2025;knbs_farm_prices;nation_2020_uhuru_paddy_85;bd_2020_kntc_paddy_85",
    "Builder's 57,104 (SA2025 T7.6 'Rice paddy', source 'Marketing Boards, Millers and Ginneries') is CONFIRMED as printed, but it is a formal-channel buying price, the same role ES T7.4 plays for maize. For consistency with the staples (AFA/SDCDAR farm-gate default) use 49,620; keep 57,104 (and the SA2022-24 print 59,839) as the high. KNTC paid KES 85/kg under the Feb 2020 directive: a support price, not a market average.")

out = os.path.join(HERE, "minor_crop_price_recommended.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(R[0].keys())); w.writeheader(); w.writerows(R)
print("wrote", out)
for r in R:
    print(f'{r["crop"]:12s} {r["default_kes_t"]:>8} {r["low_kes_t"]:>8} {r["high_kes_t"]:>8} {r["year"]}')

# ---------------- source ledger ----------------
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

ONEDRIVE = "/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/"
S = [
    ("afa_yearbook_2025", "Agriculture and Food Authority (2025). AFA Yearbook of Statistics 2025. Nairobi: AFA.", "", "cache/afa_yearbook_2025.pdf", "cached",
     "p35-37 (T15,T16,T18 pyrethrum), p38-39 (T19,T20 bixa), p46-47 (T26-T28 + text coconut), p48-50 (T29-T31 + text cashew), p52-54 (T32-T34 + text macadamia), p58-59 (T38-T40 + text bambara), p60-61 (T41 + text sesame), p62-63 (T42 + text canola), p64-65 (T43 + text sunflower), p66 (T44 + text castor), p93 (T66 barley), p95-96 (T68, T69 rice)",
     "2021 value/production and farm-gate prices for all minor crops", "Existing source_id (source_registry.csv). Copied from project OneDrive; public URL not located."),
    ("knbs_napr_2024", "Kenya National Bureau of Statistics (2024). National Agriculture Production Report 2024. Nairobi: KNBS.", "https://www.knbs.or.ke/wp-content/uploads/2025/01/National-Agriculture-Production-Report-2024.pdf", "cache/knbs_napr_2024.pdf", "cached",
     "p35 (T3.12 barley), p83 (T5.2 coconut + text), p86 (T5.5 bambara), p89 (sunflower 2023 table + text), p90 (T5.9 castor)",
     "unit/header checks; sunflower 10x value error; castor value unit; bambara/coconut basis", "Existing source_id."),
    ("knbs_napr_2025", "Kenya National Bureau of Statistics (2025). National Agriculture Production Report 2025. Nairobi: KNBS.", "https://www.knbs.or.ke/wp-content/uploads/2025/10/National-Agriculture-Production-Report-2025.pdf", "cache/knbs_napr_2025.pdf", "cached",
     "p118 (T5.6.2 pyrethrum), p122 (T5.7.1/5.7.2 bixa), p128 (T6.2 cashew), p129 (T6.3 macadamia), p132 (T6.5 bambara), p133 (T6.6 sesame, T6.7 canola), p135 (T6.8 sunflower)",
     "tonnage basis checks; revised 2023 sunflower value", "Existing source_id."),
    ("knbs_sa2025", "Kenya National Bureau of Statistics (2025). Statistical Abstract 2025.", "https://www.knbs.or.ke/", ONEDRIVE + "Statistical Abstract/2025-Statistical-Abstract.pdf", "cached",
     "p221 (Table 7.6 'Rice paddy' 5,710.4 KSh/100 kg 2021; source line 'Marketing Boards, Millers and Ginneries'; footnote 4 not printed on this page)",
     "rice paddy KNBS price (builder value) confirmation", "Existing source_id; local OneDrive copy (not in cache/)."),
    ("knbs_farm_prices", "KNBS ES Table 7.4 / SA Table 7.6 producer prices (extracted by build_knbs_prices.py).", "", "knbs_farm_prices.csv", "cached",
     "rice_paddy 2021 rows (SA2022-SA2025)", "rice paddy edition comparison (59,839 vs 57,104)", "Existing derived source_id."),
    ("faostat_pp_2026_05", "FAO (2026). FAOSTAT Producer Prices, bulk download Africa, 2026-05-14 (via economic_valuation_prices.json crosscheck).", "https://www.fao.org/faostat/en/#data/PP", "../../economic_valuation_prices.json", "cached",
     "crops.{Sesame,Sunflower,Coconut}.crosscheck.fao_producer_price_kes_t", "low/high bounds", "Existing source_id; value read from the in-repo JSON crosscheck; number read via the economic_valuation_prices.json crosscheck field."),
    ("hp_nominal_price_method", "Adaptation Atlas hazards_prototype nominal price method (via economic_valuation_prices.json crosscheck).", "", "../../economic_valuation_prices.json", "cached",
     "crops.{Barley,Canola}.crosscheck.method_kes_t", "low/high bounds", "Existing source_id; value read from economic_valuation_prices.json; number read via the economic_valuation_prices.json crosscheck field."),
    ("nation_2021_meru_sunflower", "Nation Africa (2021-04-27). Meru farmers get first cheque after diversifying from Miraa.", "https://mwananchi.co.tz/kenya/counties/meru/meru-farmers-get-first-cheque-after-diversifying-from-miraa-3378608", "cache/nation_2021_meru_sunflower.html", "cached",
     "article text: 'The farmers have been paid Sh40 per kilo'", "sunflower 2021 default", "Existing source_id."),
    ("nation_2020_uhuru_paddy_85", "Nation (2020-02-01). Uhuru orders increase in unprocessed rice prices.", "https://nation.africa/kenya/news/uhuru-orders-increase-in-unprocessed-rice-prices--246878", "cache/nation_2020_uhuru_paddy_85.html", "cached",
     "article text: 'farmers will receive Sh85 per kilo of paddy'", "rice context (support price)", "News; paywall banner but text present."),
    ("bd_2020_kntc_paddy_85", "Business Daily (2020-03-03). Farmers deliver 100,000 bags of rice after Uhuru price directive.", "https://www.businessdailyafrica.com/bd/news/farmers-deliver-100-000-bags-of-rice-after-uhuru-price-directive-2282478", "cache/bd_2020_kntc_paddy_85.html", "cached",
     "article text: 'KNTC) has started the purchase of the produce at Sh85 per kilogramme'", "rice context (support price)", "News."),
    ("kenyans_2024_bixa_price", "Kenyans.co.ke (2024-01-25). Inside the Lucrative Hustle of Bixa 'Lipstick Plant' Farming in Kenya.", "https://www.kenyans.co.ke/news/96854-inside-lucrative-hustle-bixa-lipstick-plant-farming-kenya", "cache/kenyans_2024_bixa_price.html", "cached",
     "article text: 'One kilo of Bixa goes for between Ksh45 to Ksh70'", "bixa default/range", "News. Same article also quotes farmers 'only get Ksh500 for a kilo of dried Bixa seeds' - contradictory, not used."),
    ("standard_2026_bixa_price", "The Standard (2026-08-06). Government launches drive to boost bixa production at the Coast.", "https://www.standardmedia.co.ke/business/smart-harvest/article/2001554712/government-launches-drive-to-boost-bixa-production-at-the-coast", "cache/standard_2026_bixa_price.html", "cached",
     "article text: 'At the current farm-gate price of Sh95 per kilogram'", "bixa context (2026)", "News."),
]
BLOCKED = [
    ("apcc_coconut_conversion", "Asia Pacific Coconut Community statistics (nuts-per-tonne conversion).", "https://apccsec.org/statistics/downloadfile/42.pdf", "blocked", "DNS failure (ENOTFOUND) from this host; a search snippet's '1 t husked nuts = 1,250 nuts' is NOT used."),
    ("usda_ah697_conversion", "USDA ERS AH-697 Weights, Measures and Conversion Factors for Agricultural Commodities.", "https://ers.usda.gov/webdocs/publications/41880/33132_ah697_002.pdf", "blocked", "Returned an HTML challenge page, not the PDF."),
    ("nation_bixa_seeds_of_gold", "Nation, Seeds of Gold. Wonder crop that colours my pockets (bixa, Kenya Bixa Ltd Sh45/kg per search snippet).", "https://nation.africa/kenya/business/seeds-of-gold/wonder-crop-that-colours-my-pockets-1001274", "blocked", "HTTP 403; undated; snippet not used."),
    ("eabl_barley_contract_2021", "EABL/KBL barley contract price 2021.", "", "not_found", "Only an undated pre-2021 Business Daily item (Sh3,300-3,600/90 kg) was found; not used."),
    ("coconut_nut_weight_kenya", "Kenya-specific coconut nut weight / nuts per tonne.", "", "not_found", "Needed to reconcile AFA KES/piece with KES/t; not found in a fetchable source."),
]
rows = []
# Registry convention: a reused source_id points at its ORIGINAL document (or nothing), status "reused".
REG = {r["source_id"] for r in csv.DictReader(open(os.path.join(HERE, "source_registry.csv"))) if r["registry_file"] != "sources_minor_crops.csv"}
ORIGINAL_DOC = ("cache/", ONEDRIVE)   # derived repo files (JSON, extracted CSVs) are not original documents
for sid, cit, url, lp, st, pages, used, notes in S:
    if sid in REG:
        st = "reused"
        if not lp.startswith(ORIGINAL_DOC):
            lp = ""
    p = lp if os.path.isabs(lp) else os.path.join(HERE, lp)
    rows.append(dict(source_id=sid, citation=cit, url=url, doi="", accessed_utc="2026-10-16", local_path=lp,
                     sha256=sha(p) if lp else "", access_status=st, pages_used=pages, used_for=used, notes=notes))
for sid, cit, url, st, notes in BLOCKED:
    rows.append(dict(source_id=sid, citation=cit, url=url, doi="", accessed_utc="2026-10-16", local_path="", sha256="",
                     access_status=st, pages_used="", used_for="not used", notes=notes))
out = os.path.join(HERE, "sources_minor_crops.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("wrote", out, len(rows))
