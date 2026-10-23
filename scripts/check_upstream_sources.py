#!/usr/bin/env python3
"""Upstream watch: is there new data for any KE-ENSO source we stage by hand?

Read-only. Downloads nothing but small index/API responses. For every third-party source
that is NOT covered by the Section 2 driver gate (scripts/check_data_freshness.py) it
compares what we have banked against what the publisher currently advertises:

  NEW          upstream is newer / a different version than what is banked -> re-run the
               extraction (the `action` column names the script or skill)
  current      upstream matches what is banked
  changed      no banked marker exists for this source; the upstream value differs from
               the previous run of this script (first run prints `baseline`)
  unreachable  probe failed (403/timeout/shape change) - NOT evidence of freshness
  manual       no machine-readable probe known; banked marker printed for a human check

Banked markers come from the parquet itself (max date / source_file / version in the
build script). Where the parquet has no date dimension the git commit date of the parquet
is the banked marker and the upstream Last-Modified header is the probe.

Writes data/KE-enso-explorer/_sources/upstream_watch.json only when the result set
changed (checked_at excluded from the comparison) so git diff shows what moved.

Exit codes: 0 nothing new, 2 at least one NEW/changed source, 1 script error.

Usage:
  python3 scripts/check_upstream_sources.py              # table + json write
  python3 scripts/check_upstream_sources.py --no-write   # table only
  python3 scripts/check_upstream_sources.py --only ndvi,napr
  python3 scripts/check_upstream_sources.py --json       # machine-readable to stdout

Python: /Users/pstewarda/miniforge3/bin/python3 (needs pyarrow). Driver indices (RONI/DMI/
Nino 3.4, IRI + SINTEX plumes, CPC probabilities) are deliberately absent - that gate lives
in check_data_freshness.py with proper SLAs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# --- interpreter guard -------------------------------------------------------------
# `python3` on this Mac is Homebrew's and has no pandas/pyarrow; the data stack lives in
# miniforge. Re-exec there instead of failing with ModuleNotFoundError so `python3 <script>`
# in AGENTS.md / the skills keeps working. CI (GitHub) installs the deps, so the guard is inert.
def _ensure_data_stack(mods=("pandas", "pyarrow")):
    import importlib.util, os, sys
    if all(importlib.util.find_spec(m) for m in mods):
        return
    alt = "/Users/pstewarda/miniforge3/bin/python3"
    if os.path.exists(alt) and os.path.realpath(sys.executable) != os.path.realpath(alt):
        os.execv(alt, [alt, *sys.argv])
    sys.exit(f"missing {mods}; run with a python that has them (e.g. {alt})")


_ensure_data_stack()
# ------------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "KE-enso-explorer"
SOURCES = DATA / "_sources"
WATCH_JSON = SOURCES / "upstream_watch.json"
UA = {"User-Agent": "Mozilla/5.0 (KE-ENSO upstream watch; p.steward@cgiar.org)"}
TIMEOUT = 30

# ----------------------------------------------------------------------------- helpers


def _http_curl(url: str, method: str, timeout: int) -> tuple[int, dict, bytes]:
    """Fallback for hosts whose TLS chain the conda CA bundle cannot verify (knbs.or.ke serves an
    incomplete chain). macOS curl verifies against the system keychain, so this is still a verified
    request - never pass -k here."""
    cmd = ["curl", "-sS", "-m", str(timeout), "-A", UA["User-Agent"], "-D", "-", "-o", "-", url]
    if method == "HEAD":
        cmd.insert(1, "-I")
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(f"curl exit {res.returncode}: {res.stderr.decode(errors='replace')[:100]}")
    raw = res.stdout
    # split last header block from body (curl -D - prefixes every response's headers, incl. redirects)
    head, _, body = raw.rpartition(b"\r\n\r\n")
    hdr_block = head.split(b"\r\n\r\n")[-1].decode(errors="replace")
    lines = hdr_block.split("\r\n")
    status = int(lines[0].split()[1])
    headers = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in lines[1:] if ":" in ln)}
    return status, headers, b"" if method == "HEAD" else body


def http(url: str, *, method: str = "GET", timeout: int = TIMEOUT) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, headers=UA, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = b"" if method == "HEAD" else r.read()
            return r.status, {k.lower(): v for k, v in r.headers.items()}, body
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, b""
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            return _http_curl(url, method, timeout)
        raise


def http_retry_202(url: str, *, attempts: int = 8, wait: int = 15, timeout: int = 90):
    """FDW answers 202 Accepted while it materialises a query, then 200 on a later identical GET."""
    for i in range(attempts):
        status, _, body = http(url, timeout=timeout)
        if status == 200:
            return json.loads(body)
        if status != 202:
            raise RuntimeError(f"HTTP {status}")
        time.sleep(wait)
    raise RuntimeError(f"still HTTP 202 after {attempts} attempts")


def http_json(url: str, timeout: int = TIMEOUT):
    status, _, body = http(url, timeout=timeout)
    if status != 200:
        raise RuntimeError(f"HTTP {status}")
    return json.loads(body)


def parse_http_date(s: str) -> dt.date:
    """RFC 2822 / HTTP-date, tolerant of '+0000' and 'GMT' zone spellings."""
    return email.utils.parsedate_to_datetime(s.strip()).date()


def git_staged_date(path: Path) -> dt.date:
    """Commit date of the last change to a staged file (what 'banked' means for snapshot files)."""
    out = subprocess.run(
        ["git", "log", "-1", "--format=%cI", "--", str(path.relative_to(ROOT))],
        cwd=ROOT, capture_output=True, text=True,
    ).stdout.strip()
    if out:
        return dt.datetime.fromisoformat(out).date()
    return dt.datetime.fromtimestamp(path.stat().st_mtime).date()


def pq_column(name: str, col: str):
    import pyarrow.parquet as pq
    return pq.read_table(DATA / name, columns=[col])[col].to_pylist()


def pq_max(name: str, col: str):
    vals = [v for v in pq_column(name, col) if v is not None]
    return max(vals) if vals else None


def knbs_media(search: str, n: int = 5) -> list[dict]:
    q = urllib.parse.urlencode({
        "search": search, "per_page": n, "orderby": "date", "order": "desc",
        "_fields": "date,title,source_url",
    })
    return http_json(f"https://www.knbs.or.ke/wp-json/wp/v2/media?{q}")


def years_in(s: str) -> list[int]:
    return [int(y) for y in re.findall(r"(?<!\d)(20\d\d)(?!\d)", s)]


# ----------------------------------------------------------------------------- sources
# Each probe returns a dict: banked, upstream, kind, note, action.
#   kind: "date"    -> NEW when upstream > banked   (both ISO dates)
#         "version" -> NEW when upstream != banked
#         "watch"   -> changed when upstream != previous run (no banked marker)
#         "manual"  -> printed only
# Raise to mark unreachable.


def src_chirps_hub():
    """CHIRPS/CHIRTS/SPEI county zonal parquets from the Atlas climate hub (S3)."""
    base = ("https://digital-atlas.s3.amazonaws.com/domain=climate/type=observational/"
            "source=chirps-chirts-era5/region=africa/processing=%s/variable=adm1_obs.parquet")
    newest = None
    etags = []
    for proc in ("admin-monthly", "admin-periods"):
        status, h, _ = http(base % proc, method="HEAD")
        if status != 200:
            raise RuntimeError(f"HEAD {proc}: HTTP {status}")
        d = parse_http_date(h["last-modified"])
        newest = d if newest is None or d > newest else newest
        etags.append(h.get("etag", "").strip('"')[:12])
    staged = git_staged_date(DATA / "chirps_county_monthly.parquet")
    ym = max(zip(pq_column("chirps_county_monthly.parquet", "year"),
                 pq_column("chirps_county_monthly.parquet", "month")))
    return dict(kind="date", banked=staged.isoformat(), upstream=newest.isoformat(),
                note=f"banked through {ym[0]}-{ym[1]:02d}; hub etags {','.join(etags)}",
                action="NOT a direct edit: open a dispatch for the hazards_prototype pipeline session "
                       "to re-stage chirps_county*.parquet")


def src_ndvi():
    """WFP VAM Kenya NDVI at subnational level (HDX CKAN)."""
    pkg = http_json("https://data.humdata.org/api/3/action/package_show?id=ken-ndvi-subnational")["result"]
    res = next(r for r in pkg["resources"] if r["name"].endswith("full.csv"))
    upstream = res["last_modified"][:10]
    staged = git_staged_date(DATA / "ndvi_county.parquet")
    last_dekad = pq_max("ndvi_county.parquet", "date")
    return dict(kind="date", banked=staged.isoformat(), upstream=upstream,
                note=f"banked dekads through {last_dekad}; HDX resource {res['name']}",
                action=f"download {res['url']} -> python3 _sources/parse_ndvi.py")


def src_harveststat():
    """HarvestStat Africa release tag (GitHub)."""
    src = (SOURCES / "harveststat_build.py").read_text()
    banked = re.search(r"HarvestStat-Africa/\"\s*\"?(v[\d.]+)/", src)
    banked = banked.group(1) if banked else re.search(r"/(v\d+\.\d+)/", src).group(1)
    rel = http_json("https://api.github.com/repos/HarvestStat/HarvestStat-Africa/releases/latest")
    return dict(kind="version", banked=banked, upstream=rel["tag_name"],
                note=f"latest release published {rel.get('published_at', '')[:10]}; "
                     f"banked harvest years through {pq_max('harveststat_county_production.parquet', 'harvest_year')}",
                action="bump SRC_URL tag in _sources/harveststat_build.py and re-run it")


def src_asap_calendar():
    """JRC ASAP sub-national crop calendar (gaul1 zip, Last-Modified header)."""
    status, h, _ = http("https://agricultural-production-hotspots.ec.europa.eu/files/crop_calendar_gaul1.zip",
                        method="HEAD")
    if status != 200:
        raise RuntimeError(f"HTTP {status}")
    upstream = parse_http_date(h["last-modified"])
    staged = git_staged_date(DATA / "seasonal_calendar.parquet")
    return dict(kind="date", banked=staged.isoformat(), upstream=upstream.isoformat(),
                note="ASAP republishes the calendar file on site rebuilds; a newer date is not always new content - "
                     "diff the CSV before re-running",
                action="unzip -> python3 _sources/parse_seasonal_calendar.py crop_calendar_gaul1.csv")


def src_fews_prices():
    """FEWS NET Data Warehouse retail/wholesale prices for Kenya (marketpricefacts API).

    `ordering` is ignored by the API, so walk month-ends forward from the banked maximum with
    `period_date=<month-end>` (count>0 means that month exists). Capped at 12 months per run."""
    # market_prices.parquet also carries MoALD KAMIS rows (build 3031925+) - compare FEWS rows only
    import pyarrow.parquet as pq
    t = pq.read_table(DATA / "market_prices.parquet", columns=["source", "period_date"]).to_pandas()
    banked = t.loc[t.source.str.startswith("FEWS"), "period_date"].max()
    banked = banked if isinstance(banked, dt.date) else dt.date.fromisoformat(str(banked)[:10])
    base = "https://fdw.fews.net/api/marketpricefacts/?format=json&country_code=KE&page_size=1&fields=period_date"
    q = urllib.parse.urlencode({"start_date": (banked + dt.timedelta(days=1)).isoformat()})
    after = http_retry_202(f"{base}&{q}").get("count", 0)
    if not after:
        return dict(kind="date", banked=banked.isoformat(), upstream=banked.isoformat(),
                    note="no FDW rows after banked month", action="")
    newest, cur = banked, banked
    for _ in range(12):
        first_next = (cur.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        nxt = (first_next + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)  # next month-end
        if nxt > dt.date.today():
            break
        n = http_retry_202(f"{base}&period_date={nxt.isoformat()}").get("count", 0)
        if n:
            newest = nxt
        cur = nxt
    return dict(kind="date", banked=banked.isoformat(), upstream=newest.isoformat(),
                note=f"{after} FDW rows dated after banked month",
                action="re-pull FDW marketpricefacts for KE -> market_prices.parquet (D409 stage)")


def src_fews_ipc():
    return dict(kind="manual", banked=str(pq_max("ipc_county.parquet", "reporting_date"))[:10], upstream="",
                note="FEWS NET IPC county phases; no stable API endpoint banked",
                action="check https://fews.net/east-africa/kenya for a newer outlook than banked")


def src_fews_xbt():
    return dict(kind="manual", banked=str(pq_max("xbt_trade.parquet", "period_date"))[:10], upstream="",
                note="FEWS NET cross-border trade; banked CSV only",
                action="check fews.net XBT download; python3 _sources/parse_xbt.py <csv>")


def src_knbs_napr():
    """KNBS National Agriculture Production Report (WordPress media API)."""
    items = knbs_media("National Agriculture Production Report", 10)
    years = [y for it in items if it["source_url"].lower().endswith(".pdf")
             for y in years_in(it["title"]["rendered"] + it["source_url"])]
    if not years:
        raise RuntimeError("no NAPR PDFs in media search")
    banked_files = set(pq_column("knbs_napr_county_production.parquet", "source_file"))
    banked = max(y for f in banked_files for y in years_in(f))
    return dict(kind="version", banked=str(banked), upstream=str(max(years)),
                note=f"banked editions: {', '.join(sorted(banked_files))}",
                action="skill extract-knbs-napr (audit -> registry -> build -> validate gate)")


def src_knbs_gender():
    """KNBS County Gender Data Sheets. Media search is flaky on these; try two queries."""
    items = []
    for q in ("County Gender Data Sheet", "county-no-"):
        try:
            items = knbs_media(q, 5)
        except Exception:
            items = []
        if items:
            break
    staged = git_staged_date(DATA / "gesi.parquet")
    if not items:
        return dict(kind="manual", banked=staged.isoformat(), upstream="",
                    note="WP media search returned nothing for the gender sheets (Oct-2025 edition banked)",
                    action="check https://www.knbs.or.ke/ publications; skill extract-knbs-gender-sheets")
    upstream = max(it["date"][:10] for it in items)
    return dict(kind="date", banked=staged.isoformat(), upstream=upstream,
                note=f"newest media hit: {items[0]['title']['rendered'][:60]}",
                action="skill extract-knbs-gender-sheets")


def src_knbs_economic_survey():
    """KNBS Economic Survey (CPI deflator + producer prices feeding the Section 1.2 valuation)."""
    items = knbs_media("Economic Survey", 10)
    years = [y for it in items if it["source_url"].lower().endswith(".pdf")
             for y in years_in(it["title"]["rendered"] + it["source_url"])]
    if not years:
        raise RuntimeError("no Economic Survey PDFs in media search")
    src = (SOURCES / "valuation_evidence" / "build_knbs_prices.py").read_text()
    banked = max(int(y) for y in re.findall(r"^\s*(20\d\d):\s*\"https://www\.knbs", src, re.M))
    return dict(kind="version", banked=str(banked), upstream=str(max(years)),
                note="drives CPI deflator in valuation_evidence/build_knbs_prices.py",
                action="add the new ES URL to build_knbs_prices.py, re-run valuation builds (Beta-gated, D62/D63)")


def src_ndma_index():
    """NDMA KnowledgeWeb bulletin index - age of our own harvest, not a remote probe (DevExpress grid)."""
    up = pq_max("ndma_bulletin_index.parquet", "uploaded_date")
    ref = pq_max("ndma_bulletin_index.parquet", "ref_period")
    age = (dt.date.today() - up).days
    status_note = f"index harvested through upload {up} (ref period {ref}); {age} days old"
    return dict(kind="manual", banked=up.isoformat(), upstream="",
                note=status_note + ("; STALE >45d" if age > 45 else ""),
                action="python3 _sources/ndma_index_build.py (skill harvest-ndma-bulletins); "
                       "then valuation_evidence/ndma/ for prices")


def src_kmd_cap():
    """KMD ClimWeb CAP feed - newest alert vs the staged active-alert parquet."""
    status, _, body = http("https://meteo.go.ke/api/cap/rss.xml")
    if status != 200:
        raise RuntimeError(f"HTTP {status}")
    dates = re.findall(r"<pubDate>([^<]+)</pubDate>", body.decode("utf-8", "replace"))
    if not dates:
        raise RuntimeError("no pubDate in RSS")
    newest = max(parse_http_date(d.strip()) for d in dates)
    staged = git_staged_date(DATA / "kmd_cap_county_active.parquet")
    sent = pq_max("kmd_cap_county_active.parquet", "sent")
    return dict(kind="date", banked=staged.isoformat(), upstream=newest.isoformat(),
                note=f"{len(dates)} alerts in feed; newest banked sent {str(sent)[:10]}",
                action="python3 _sources/kmd_cap_extract.py")


def src_kmd_seasonal_outlook():
    """KMD seasonal (MAM/OND) outlook - county forecast pages in the ClimWeb sitemap. No banked copy."""
    status, _, body = http("https://meteo.go.ke/sitemap.xml")
    if status != 200:
        raise RuntimeError(f"HTTP {status}")
    locs = re.findall(r"<loc>([^<]*county-forecasts/[^<]*season[^<]*)</loc>", body.decode("utf-8", "replace"))
    found = set()
    for loc in locs:
        m = re.search(r"-(mam|ond)-(20\d\d)-", loc)
        if m:
            found.add((int(m.group(2)), m.group(1).upper()))
    if not found:
        raise RuntimeError("no county seasonal forecast pages in sitemap")
    order = {"MAM": 1, "OND": 2}
    y, s = max(found, key=lambda t: (t[0], order[t[1]]))
    return dict(kind="watch", banked="", upstream=f"{s} {y}",
                note=f"{len(locs)} county outlook pages; forecasts = Kenya Met only (no third-party gap-fill)",
                action="read the new county outlook PDFs; update Section 5 analogue framing by hand")


def src_kamis():
    """MoALD KAMIS live-animal quotes. Delegates to `_sources/kamis_build.py --check`, which owns the
    portal probe and the (possibly encrypted) banked parquet, and prints one record in this script's
    shape: {kind, banked, upstream, note, action}. Exit 2 = NEW, 0 = current, 1 = probe failure."""
    res = subprocess.run([sys.executable, str(SOURCES / "kamis_build.py"), "--check"],
                         cwd=ROOT, capture_output=True, text=True, timeout=180)
    if res.returncode not in (0, 2):
        raise RuntimeError(f"--check exit {res.returncode}: {(res.stderr or res.stdout).strip()[:120]}")
    start = res.stdout.find("{")
    if start < 0:
        raise RuntimeError("no JSON record in --check output")
    rec = json.loads(res.stdout[start:])  # pretty-printed, multi-line record
    rec.setdefault("kind", "date")
    rec.setdefault("action", "skill update-kamis-market-prices")
    return {k: rec.get(k, "") for k in ("kind", "banked", "upstream", "note", "action")}


def src_exposure_hub():
    return dict(kind="manual", banked=git_staged_date(DATA / "exposure_vop.parquet").isoformat(), upstream="",
                note="MapSPAM 2020 / GLW4 VoP snapshot via Atlas hub; no hub URL banked in parse_exposure.py",
                action="re-stage from hub when MapSPAM/GLW release; python3 _sources/parse_exposure.py")


PROBES = [
    # key,            label,                                    tier, fn
    ("chirps",        "CHIRPS/CHIRTS/SPEI county (Atlas hub)",    3, src_chirps_hub),
    ("ndvi",          "WFP VAM NDVI county (HDX)",                3, src_ndvi),
    ("harveststat",   "HarvestStat Africa (GitHub)",              3, src_harveststat),
    ("asap",          "JRC ASAP crop calendar",                   3, src_asap_calendar),
    ("fews_prices",   "FEWS NET FDW market prices",               3, src_fews_prices),
    ("fews_ipc",      "FEWS NET IPC county phases",               3, src_fews_ipc),
    ("fews_xbt",      "FEWS NET cross-border trade",              3, src_fews_xbt),
    ("napr",          "KNBS NAPR edition",                        3, src_knbs_napr),
    ("gender",        "KNBS County Gender Data Sheets",           3, src_knbs_gender),
    ("econ_survey",   "KNBS Economic Survey (valuation CPI)",     3, src_knbs_economic_survey),
    ("ndma",          "NDMA bulletin index age",                  2, src_ndma_index),
    ("kmd_cap",       "KMD CAP warnings (ClimWeb RSS)",           2, src_kmd_cap),
    ("kmd_outlook",   "KMD seasonal outlook pages",               3, src_kmd_seasonal_outlook),
    ("kamis",         "KAMIS livestock prices",                   3, src_kamis),
    ("exposure",      "Atlas hub exposure VoP",                   3, src_exposure_hub),
]


# ----------------------------------------------------------------------------- driver


def classify(rec: dict, previous: dict | None) -> str:
    k = rec["kind"]
    if k == "manual":
        return "manual"
    if k == "date":
        return "NEW" if rec["upstream"] > rec["banked"] else "current"
    if k == "version":
        return "NEW" if rec["upstream"] != rec["banked"] else "current"
    if k == "watch":
        if not previous or not previous.get("upstream"):
            return "baseline"
        return "changed" if rec["upstream"] != previous["upstream"] else "current"
    return "unknown"


def load_previous() -> dict:
    try:
        return {r["key"]: r for r in json.loads(WATCH_JSON.read_text())["sources"]}
    except Exception:
        return {}


def run(only: set[str] | None) -> list[dict]:
    prev = load_previous()
    out = []
    for key, label, tier, fn in PROBES:
        if only and key not in only:
            continue
        rec = {"key": key, "label": label, "tier": tier}
        try:
            r = fn()
            rec.update(r)
            rec["status"] = classify(r, prev.get(key))
        except Exception as e:  # noqa: BLE001 - every probe failure is a status, never a crash
            rec.update(kind="probe", banked=prev.get(key, {}).get("banked", ""), upstream="",
                       note=f"{type(e).__name__}: {str(e)[:120]}", action="", status="unreachable")
        # a watch source that is 'current' keeps the previous upstream for the next diff
        out.append(rec)
    return out


def print_table(rows: list[dict]) -> None:
    w = {"label": 40, "banked": 12, "upstream": 12, "status": 11}
    print(f"{'source':<{w['label']}} {'banked':<{w['banked']}} {'upstream':<{w['upstream']}} {'status':<{w['status']}} note")
    print("-" * 120)
    for r in rows:
        print(f"{r['label'][:w['label']]:<{w['label']}} {r['banked'][:12]:<{w['banked']}} "
              f"{r['upstream'][:12]:<{w['upstream']}} {r['status']:<{w['status']}} {r['note']}")
    flagged = [r for r in rows if r["status"] in ("NEW", "changed")]
    print()
    if flagged:
        print(f"{len(flagged)} source(s) need attention:")
        for r in flagged:
            print(f"  [{r['status']}] {r['label']}: {r['action']}")
    else:
        print("Nothing new upstream.")
    unreachable = [r["label"] for r in rows if r["status"] == "unreachable"]
    if unreachable:
        print(f"Unreachable (not evidence of freshness): {', '.join(unreachable)}")


def write_json(rows: list[dict]) -> bool:
    payload = {"checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "sources": rows}
    if WATCH_JSON.exists():
        try:
            old = json.loads(WATCH_JSON.read_text())
            if old.get("sources") == rows:
                return False
        except Exception:
            pass
    WATCH_JSON.write_text(json.dumps(payload, indent=2, default=str) + "\n")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", help="comma-separated probe keys")
    ap.add_argument("--no-write", action="store_true", help="do not touch upstream_watch.json")
    ap.add_argument("--json", action="store_true", help="print JSON instead of the table")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    rows = run(only)
    if a.json:
        print(json.dumps(rows, indent=2, default=str))
    else:
        print_table(rows)
    if not a.no_write and not only:
        if write_json(rows):
            print(f"\nwrote {WATCH_JSON.relative_to(ROOT)}")
    return 2 if any(r["status"] in ("NEW", "changed") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
