#!/usr/bin/env python3
"""Fetch and cache the new sources for the livestock price-gap round (dairy in-milk cow, rural indigenous chicken).

Each source is saved as cache/<source_id>.<ext>. Files already present are kept unless --refresh is passed,
so a rebuild never silently swaps a cached document for a changed web page.

    /Users/pstewarda/miniforge3/bin/python livestock_gaps_fetch.py [--refresh]

Sources reused from earlier rounds (KAMIS, Menjo 2024, Ngigi 2005, FAO 2022, Omondi 2022, KNBS ES) are not
re-fetched here; livestock_gaps_build.py reads them from cache/ and checks their sha256 against source_registry.csv
or sources_live_prices.csv.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"

NEW = [
    ("standard2022_heifers_kangethe", "html",
     "https://standardmedia.co.ke/farmkenya/article/2001442064/the-art-of-raising-healthy-heifers-for-sale"),
    ("star2022_kalro_indigenous_chicken", "html",
     "https://the-star.co.ke/news/star-farmer/2022-05-23-demand-for-indigenous-chicken-up-due-to-increased-production"),
    ("kna2019_nakuru_poultry_crossroads", "html", "https://www.kenyanews.go.ke/poultry-farmers-at-a-crossroads/"),
    ("kna2023_indigenous_poultry_farmer", "html", "https://www.kenyanews.go.ke/farmer-advocates-for-indigenous-poultry-farming/"),
    ("agcenture2020_kienyeji_costs", "html", "https://www.agcenture.com/2020/10/09/improved-kienyeji-chicken-farming/"),
    ("ogali2022_jvmah_machakos_busia", "html", "https://academicjournals.org/journal/JVMAH/article-full-text/2BFE4EC70120"),
    ("mujyambere2022_psj_local_chickens_ea", "xml", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8633685/fullTextXML"),
    ("bett2011_lrrd_ic_hedonic", "html", "https://www.lrrd.org/lrrd23/6/bett23142.htm"),
]


def main():
    refresh = "--refresh" in sys.argv
    for sid, ext, url in NEW:
        out = os.path.join(C, f"{sid}.{ext}")
        if os.path.exists(out) and os.path.getsize(out) > 1000 and not refresh:
            print(f"keep  {sid}")
            continue
        r = subprocess.run(["curl", "-sSL", "--compressed", "-A", UA, "-m", "90", "-o", out, "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        print(f"fetch {sid}: HTTP {r.stdout} {os.path.getsize(out) if os.path.exists(out) else 0} bytes")
        if r.stdout != "200":
            print(f"  WARNING: {sid} not HTTP 200; check before use", file=sys.stderr)


if __name__ == "__main__":
    main()
