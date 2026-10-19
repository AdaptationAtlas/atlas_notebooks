"""Write sources_crops.csv (provenance ledger for crops_research.md). sha256 is computed from the cached file.

Run last: /Users/pstewarda/miniforge3/bin/python crops_sources.py
"""
import csv, hashlib, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ACC = "2026-10-15"

S = [
 dict(source_id="hcd_hvr_2022", citation="Agriculture and Food Authority - Horticultural Crops Directorate / Ministry of Agriculture (2022). Horticulture Validated Report 2022 (covers 2021 and 2022). 120 pp. Posted on Calameo 2025-09-25 by account 'maingi dede'.",
      url="https://www.calameo.com/books/0025225449770dcd1d03d", doi="", local_path="cache/hcd_hvr_2022.pdf",
      pages_used="PDF p11 (T1, T2), p18 (T16), p19 (T15), p50 (T70), p51 (T71), p52 (T72), p66 (T92); printed page = PDF page - 2",
      used_for="county x vegetables / fruits 2021 area, quantity, farm-gate value; national flowers export value; horticulture farm-gate prices",
      notes="No PDF download on Calameo. Pages fetched through the public viewer API (d.calameo.com/pinwheel/viewer/book/get -> signed ps.calameoassets.com p<N>.svgz/.jpg). hcd_hvr_2022.pdf = the 120 page JPGs; the positioned-text SVGs used for extraction are in cache/hcd_hvr_2022_svg.zip. Uploader is not AFA; content carries AFA-HCD source lines and matches AFA/KNBS totals (see crops_research.md gates)."),
 dict(source_id="hcd_hvr_2022_svg", citation="As hcd_hvr_2022 (Calameo SVG page layer, text with glyph positions).", url="https://www.calameo.com/books/0025225449770dcd1d03d", doi="",
      local_path="cache/hcd_hvr_2022_svg.zip", pages_used="p011,p018,p019,p050,p051,p052,p066", used_for="deterministic table extraction (crops_svgtable.py)", notes=""),
 dict(source_id="afa_yearbook_2025", citation="Agriculture and Food Authority (2025). AFA Yearbook of Statistics 2025. Nairobi: AFA.", url="", doi="",
      local_path="cache/afa_yearbook_2025.pdf",
      pages_used="p24 (T6 coffee auction/direct), p53-54 (T34 macadamia value by county), p56-57 (T36/T37 groundnuts), p86 T62, p98 T70, p101 T72, p104 T74, p107 T76, p110 T78, p113 T80, p115 T82, p118 T84, p121 T86; p128 (flowers counties), p42 (miraa)",
      used_for="2021 farm-gate and wholesale prices for maize, sorghum, millet, beans, cowpeas, green grams, pigeon peas, sweet potato, cassava, Irish potato; groundnut unit value; macadamia county value 2021; coffee sale prices 2020/21-2021/22",
      notes="Copied from project OneDrive AFA_DATA/New_Yearbook_25.pdf; public download URL not located."),
 dict(source_id="knbs_napr_2025", citation="Kenya National Bureau of Statistics (2025). National Agriculture Production Report 2025. Nairobi: KNBS.",
      url="https://www.knbs.or.ke/wp-content/uploads/2025/10/National-Agriculture-Production-Report-2025.pdf", doi="", local_path="cache/knbs_napr_2025.pdf",
      pages_used="p55-56 (T4.1, T4.2 horticulture), p87 (T5.2.1a/b tea), p89 (T5.2.1c green leaf by county), p117/p125 (miraa)",
      used_for="national horticulture 2021 by category; tea made:green ratio; Tharaka-Nithi green leaf 2021 (missing from current flow)", notes="Copy of project OneDrive file (same as sources_core knbs_napr_2025)."),
 dict(source_id="knbs_napr_2024", citation="Kenya National Bureau of Statistics (2024). National Agriculture Production Report 2024. Nairobi: KNBS.",
      url="https://www.knbs.or.ke/wp-content/uploads/2025/01/National-Agriculture-Production-Report-2024.pdf", doi="", local_path="cache/knbs_napr_2024.pdf",
      pages_used="p82 (T5.1 macadamia by county 2019-2023)", used_for="cross-check of macadamia 2021 county values (disagrees with AFA Yearbook 2025 T34)", notes="Copy of project OneDrive file."),
 dict(source_id="knbs_sa_2022", citation="Kenya National Bureau of Statistics (2022). Statistical Abstract 2022. Nairobi: KNBS.",
      url="https://www.knbs.or.ke/wp-content/uploads/2023/09/2022-Statistical-Abstract.pdf", doi="", local_path="cache/knbs_sa_2022.pdf",
      pages_used="p281-283 (T8.4 Quantity and Value of Fish Landed 2015-2021; 2021 provisional)", used_for="2021 fish landed value by water body and by coastal county", notes="Copy of project OneDrive file."),
 dict(source_id="es2025", citation="Kenya National Bureau of Statistics (2025). Economic Survey 2025. Nairobi: KNBS.",
      url="https://www.knbs.or.ke/wp-content/uploads/2025/05/2025-Economic-Survey.pdf", doi="", local_path="cache/ES2025.pdf",
      pages_used="p75 (T2.1 GDP by activity), p232 (T7.4 gross prices to farmers), p226 (T6.19 FX)", used_for="maize/coffee/tea gross prices; national GVA composition; FX 2021",
      notes="Already cached by build_knbs_prices.py; values read via knbs_farm_prices.csv, knbs_national_agri_gva.csv, knbs_fx_kes_usd.csv"),
 dict(source_id="moald_coffee_strategy_2024", citation="Ministry of Agriculture and Livestock Development (2024). Coffee Development and Marketing Strategy (Final Draft, 27 Jan 2024). Nairobi: MoALD.",
      url="https://kilimo.go.ke/wp-content/uploads/2024/10/Final-Draft-Coffee-Developemnt-and-Marketing-Strategy-27-Jan-2024-1.pdf", doi="", local_path="cache/moald_coffee_strategy_2024.pdf",
      pages_used="p6, p19 (farmer earning national average KES 86/kg cherry 2020/2021); p30-31 (processing cost KES 14.29/kg cherry)", used_for="coffee net farmer price", notes="Text says 'KES 86/kg of clean cherry'; read as per kg cherry (per kg clean coffee would be ~14% of the auction price)."),
 dict(source_id="standard_2026_nce_auction_6to1", citation="The Standard (2026-08-27). Coffee weekly auction fetches Sh896 million.",
      url="https://www.standardmedia.co.ke/business/business/article/2001556310/coffee-weekly-auction-fetches-sh896-million", doi="", local_path="cache/standard_2026_nce_auction_6to1.html",
      pages_used="article text", used_for="cherry:clean coffee benchmark 6:1 ('industry benchmark' per NCE report)", notes="News source; single statement of an industry rule of thumb. Outturn 4.8-7:1 varies by factory."),
 dict(source_id="ktda_2022_bonus", citation="Kenya Tea Development Agency (2022). Tea growers payment June 2022 financial year (bonus advertisement).",
      url="https://ktdateas.com/docs/Bonus_ad_2022_Final_Version.pdf", doi="", local_path="cache/ktda_2022_bonus_ad.pdf",
      pages_used="p1 AVERAGE/GRAND TOTAL row", used_for="tea green-leaf total payment FY2020/21 (34.71) and FY2021/22 (50.18) KES/kg", notes="Cached earlier by the core evidence build (sources_core.csv); both values re-read here by crops_build_prices.py"),
 dict(source_id="kamis_2021", citation="Ministry of Agriculture and Livestock Development. Kenya Agricultural Market Information System (KAMIS), market_search, 2021 records.",
      url="https://kamis.kilimo.go.ke/site/market_search", doi="", local_path="cache/kamis_crops_2021.csv",
      pages_used="product ids 1,2,56,10,29,30,64-67,183,246,269,57,163,59,162,164,188,189,54,51,12,218,219; raw pages cache/kamis_crops_raw/", used_for="2021 wholesale/retail market prices (cross-check; not farm-gate)", notes="Fetched by crops_kamis_fetch.py"),
 dict(source_id="fewsnet_fdw_market_prices", citation="FEWS NET Data Warehouse (FDW), marketpricefacts, Kenya.", url="https://fdw.fews.net/", doi="", local_path="../../market_prices.parquet",
      pages_used="2021 wholesale rows", used_for="wholesale cross-check (maize, beans, cowpeas, green grams, cassava)", notes="In-repo dataset (market_prices.meta.json); redistribution caveat in meta."),
 dict(source_id="economic_valuation_prices.json", citation="KE-ENSO explorer valuation prices (in repo, version 2026-10-15).", url="", doi="", local_path="../../economic_valuation_prices.json",
      pages_used="crops.*", used_for="current defaults and FAOSTAT producer-price cross-checks", notes="In-repo"),
 # searched, not obtained
 dict(source_id="hcd_hvr_2021", citation="AFA-HCD Horticulture Validated Report 2021 (2020-2021 edition)", url="", doi="", local_path="", pages_used="", used_for="",
      notes="not located online; superseded for 2021 by hcd_hvr_2022 which prints 2021 and 2022 columns", status="not_found"),
 dict(source_id="flowers_county_values", citation="County-level cut-flower area/value (AFA-HCD, KFC)", url="", doi="", local_path="", pages_used="", used_for="",
      notes="No county values in HVR 2022, AFA Yearbook 2025 or NAPR 2025 (only lists of producing counties). Flowers (KES 110.8 bn export value 2021) left national-only.", status="not_found"),
 dict(source_id="county_fish_forestry", citation="KNBS county fisheries (Lake Victoria split) and county forestry value", url="", doi="", local_path="", pages_used="", used_for="",
      notes="SA2022 T8.4 gives Lake Victoria and aquaculture as single rows; no county forestry value in SA/GCP. National shares used instead.", status="not_found"),
 dict(source_id="ratin_eagc", citation="EAGC RATIN regional market prices", url="https://ratin.net/", doi="", local_path="", pages_used="", used_for="",
      notes="Home page reachable; price data behind registration/dashboard, not fetched (KAMIS + FEWS used instead).", status="blocked"),
 dict(source_id="miraa_county_2021", citation="AFA-MPOICD miraa production/value by county 2021", url="", doi="", local_path="", pages_used="", used_for="",
      notes="Only national 2024 (32.0 kt, KES 13.1 bn; NAPR 2025 p117) and 2024 acreage shares (Meru+Embu 88.4 %; Yearbook p42). Not added.", status="not_found"),
]
cols = ["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status", "pages_used", "used_for", "notes"]
with open(os.path.join(HERE, "sources_crops.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for s in S:
        lp = s["local_path"]
        full = os.path.normpath(os.path.join(HERE, lp)) if lp else ""
        sha = hashlib.sha256(open(full, "rb").read()).hexdigest() if full and os.path.isfile(full) else ""
        st = s.get("status") or ("cached" if sha else "not_found")
        w.writerow(dict(source_id=s["source_id"], citation=s["citation"], url=s["url"], doi=s["doi"], accessed_utc=ACC if st != "not_found" or s["url"] else "",
                        local_path=lp, sha256=sha, access_status=st, pages_used=s["pages_used"], used_for=s["used_for"], notes=s["notes"]))
        print(s["source_id"], st, sha[:12])
