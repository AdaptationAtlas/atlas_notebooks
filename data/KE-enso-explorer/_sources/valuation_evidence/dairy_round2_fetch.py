#!/usr/bin/env python3
"""Fetch and cache sources for dairy round 2 (in-milk cow, in-calf heifer, herd structure).

Each source -> cache/<source_id>.<ext>. Existing files are kept unless --refresh.
Tries the live URL first; on failure tries the Wayback Machine raw copy (id_), recording which in
cache/dairy_round2_fetch_log.tsv (source_id, http, bytes, via, url).

    /Users/pstewarda/miniforge3/bin/python dairy_round2_fetch.py [--refresh] [source_id ...]
"""
import os, subprocess, sys, json, datetime
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
LOG = os.path.join(C, "dairy_round2_fetch_log.tsv")

NEW = [
    # county heifer schemes / procurement
    # not_found (JS shell, 404): ("vihiga_heifer_project", "html", "https://dev.vihiga.go.ke/projects/departments/department-of-agriculture-livestock-fisheries/supply-and-delivery-of-breeding-stock-incalf-heifer"),
    ("kna_busia_malaba_heifers_2021", "html", "https://www.kenyanews.go.ke/busia-county-offers-heifers-to-malaba-farmers/"),
    ("kna_county_60_heifers", "html", "https://www.kenyanews.go.ke/major-boost-for-dairy-farmers-as-the-county-gives-60-heifers/"),
    ("kna_keiyo_heifers", "html", "https://www.kenyanews.go.ke/keiyo-residents-receive-heifers-from-the-county-government/"),
    ("kna_migori_highbreed_cattle", "html", "https://www.kenyanews.go.ke/migori-county-government-distributes-high-breed-cattle-to-farmers/"),
    ("kna_kwale_dairy_cows", "html", "https://www.kenyanews.go.ke/kwale-county-government-distributes-dairy-cows-to-small-scale-farmers/"),
    ("kisumu_tender_dairy_cows_2021", "html", "https://www.kisumu.go.ke/?p=9309"),
    ("kisumu_tender_9028", "html", "https://www.kisumu.go.ke/?p=9028"),
    ("kisumu_nyongo_more_dairy_cows", "html", "https://www.kisumu.go.ke/excitement-as-nyongo-gives-farmers-more-dairy-cows/"),
    ("citizen2019_kisumu_cow_purchase", "html", "https://www.citizen.digital/news/kisumu-county-defends-ksh-3-7m-cow-purchase-238200"),
    ("asdsp_nyeri_newsletter128", "pdf", "https://asdsp.kilimo.go.ke/wp-content/uploads/2023/10/Issue-128-Nyeri-County-Weekly-Newsletter-1-1.pdf"),
    # herd structure
    ("moalf2020_tier2_dairy_inventory", "pdf", "https://static1.squarespace.com/static/664a71e855e83816f594203d/t/6924fd7746dc49202312f951/1764031863441/Kenya+Tier+2+dairy+cattle+Inventory+Report+(Oct+2020).pdf"),
    # insurance / credit
    ("bd2025_ira_livestock_insurance", "html", "https://www.businessdailyafrica.com/bd/economy/kenyans-insure-food-crops-dogs-horses-for-sh36-7bn-5178340"),
    ("std_meru_tharaka_dairy_insurance", "html", "https://www.thestandard.ke/business/amp/smart-harvest/article/2001538975/dairy-farmers-in-meru-and-tharaka-nithi-counties-embrace-insurance"),
    ("hwmia_juhudi_kilimo", "html", "https://www.howwemadeitinafrica.com/p/juhudi-kilimo-couples-loans-with-training-for-smallholder-farmers-in-k"),
    ("fpf_deep_dive_livestock_insurance", "pdf", "https://www.financialprotectionforum.org/sites/default/files/Deep%20dive%20into%20livestock%20insurance.pdf"),
]
EXTRA_FILE = os.path.join(HERE, "dairy_round2_fetch_extra.json")  # later additions appended here


def curl(url, out, tmo=45):
    if "oagkenya" in url: tmo = 900
    r = subprocess.run(["curl", "-sSL", "--compressed", "-A", UA, "-m", str(tmo), "-o", out, "-w", "%{http_code}", url],
                       capture_output=True, text=True)
    return r.stdout.strip(), (os.path.getsize(out) if os.path.exists(out) else 0)


def one(item, refresh):
    sid, ext, url = item
    out = os.path.join(C, f"{sid}.{ext}")
    if os.path.exists(out) and os.path.getsize(out) > 1000 and not refresh:
        return (sid, "keep", os.path.getsize(out), "cache", url)
    code, n = curl(url, out)
    via = "live"
    if code != "200" or n < 1000:
        code, n = curl(f"http://web.archive.org/web/2026id_/{url}", out, 90)
        via = "wayback"
    if code != "200" or n < 1000:
        if os.path.exists(out):
            os.remove(out)
    return (sid, code, n, via, url)


def main():
    refresh = "--refresh" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    items = list(NEW)
    if os.path.exists(EXTRA_FILE):
        items += [tuple(x) for x in json.load(open(EXTRA_FILE))]
    if only:
        items = [i for i in items if i[0] in only]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda i: one(i, refresh), items))
    stamp = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
    with open(LOG, "a") as f:
        for r in res:
            print("\t".join(map(str, r)))
            f.write("\t".join(map(str, (stamp,) + r)) + "\n")


if __name__ == "__main__":
    main()
