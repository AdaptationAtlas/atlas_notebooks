#!/usr/bin/env python3
"""
kamis_build.py - MoALD KAMIS live-animal market prices -> KE-ENSO parquets.

WHAT IT BUILDS
  data/KE-enso-explorer/market_prices_kamis.parquet
      One row per KAMIS market-day quote for the four live animals (Cattle, Sheep, Goats,
      Camels): county, market, breed (classification), grade, sex, price type, price in
      KES per head, supply volume and a QC flag. Nothing is dropped from this file except
      rows that carry no price at all; dirty rows are FLAGGED (qc_flag) so a reader can
      see them and decide.
  data/KE-enso-explorer/market_prices.parquet   (REBUILT AS A UNION)
      The incumbent FEWS NET FDW rows are preserved byte-for-byte (gated on row count and
      a content fingerprint) and the clean KAMIS quotes are appended as COUNTY x MARKET x
      PRODUCT x MONTH medians so they slot into the notebook's monthly price grammar
      (Figure 4.4) without touching the FDW history or the terms-of-trade legs.

SOURCE (verified live from this machine, 2026-10-23, no auth, no key)
  Portal   https://kamis.kilimo.go.ke/site/market            MoALD, Kenya
  Search   https://kamis.kilimo.go.ke/site/market_search
           GET product[]=<id> start=YYYY-MM-DD end=YYYY-MM-DD per_page=<n> [export=excel]
  Table    Market | Commodity | Classification | Grade | Sex | Wholesale | Retail |
           Supply Volume | County | Date
  Ids      Cattle=140  Sheep=167  Goat=168  Camel=186   (re-verified by --list)

HOW THE PORTAL ACTUALLY PAGES (this corrects the 2026-10-05 scout note)
  * The HTML table pages by a CodeIgniter OFFSET in the URL PATH:
        /site/market_search/<offset>?product[]=140&...&per_page=500
    The `page=` query parameter is ignored. A single wide HTML request therefore returns
    only the first `per_page` rows, which is what looked like "truncation".
  * `per_page=1` makes the pagination block enumerate every row, so its last offset + 1
    is the exact total for a query. This script uses that as an INDEPENDENT row-count
    gate against what it downloaded.
  * `export=excel` honours `per_page` (default 10) and returns the WHOLE window in one
    OOXML file (served with .xls headers; read with openpyxl, never xlrd). One request per
    product-year (<= 14k rows, ~10 s) is comfortable, so this script does that.

DATA FACTS THAT DRIVE THE QC (observed on the 2021-01-01..2026-10-23 pull, 116,634 rows)
  * 99.7% of live-animal quotes sit in the WHOLESALE column (KES per head at the
    livestock market); the Retail column is essentially empty for animals.
  * 2021-05-24 is the portal's history floor AND an 11,079-row bulk backfill day; the
    date is the upload date, not a market day -> flagged `launch_day_bulk`, excluded
    from monthly medians.
  * 3,210 exact duplicate rows -> flagged `duplicate` (first kept).
  * A county literally named `test` (35 camel rows) -> `bad_county`.
  * County spellings are hyphenated (Tana-River, Homa-bay, Muranga) -> canonicalised to
    the notebook's 47-county key (county_key.parquet); the raw spelling is kept.
  * Grade / breed strings carry stray whitespace ("Grade 2 ", " Blackhead Persian").
  * Camel quotes stop at 2025-11-24; the other three species run to the pull date.
  * No coordinates -> plain parquet, not GeoParquet.

RUN (needs pyarrow, pandas, openpyxl: /Users/pstewarda/miniforge3/bin/python3)
  python3 data/KE-enso-explorer/_sources/kamis_build.py --check      # upstream watch probe, exit 2 if NEW
  python3 data/KE-enso-explorer/_sources/kamis_build.py --list
  python3 data/KE-enso-explorer/_sources/kamis_build.py --dry-run
  python3 data/KE-enso-explorer/_sources/kamis_build.py
  python3 data/KE-enso-explorer/_sources/kamis_build.py --from-cache   # re-run offline
Raw OOXML snapshots are cached in _sources/.kamis_cache/ (git-ignored).

OBFUSCATED DELIVERY (agreed 2026-10-23 as a courtesy to MoALD, not as access control)
  The market-day file is SERVED ONLY AS market_prices_kamis.parquet.enc: AES-256-GCM over the
  parquet bytes. The plain parquet stays on this machine (git-ignored) for meta_build.py,
  ci_release_assertions.py and --check. Container format, all big-endian, single blob:
      b"KEP1" | mode (1 byte: 0x00 raw key, 0x01 PBKDF2 password) | salt (16 bytes) |
      iv (12 bytes) | AES-GCM ciphertext + 16-byte tag
  Key: env KAMIS_PARQUET_KEY (64 hex chars) or _sources/.kamis_parquet_key (git-ignored;
  generated on first run). --password <pw> derives the key with PBKDF2-HMAC-SHA256
  (200,000 rounds, random salt) so the page needs no key constant, only the password.
  The browser side is helpers/encryptedParquet.js (WebCrypto; DuckDB-WASM cannot read
  DuckDB's own parquet encryption, verified 2026-10-23: it aborts in the decryptor).
  THIS IS OBFUSCATION: a static site must hold whatever decrypts, so anyone with devtools can
  recover the bytes. It stops casual download and crawlers; it is not a licence substitute.

UPSTREAM WATCH CONTRACT (scripts/check_upstream_sources.py)
  `--check` prints one record in that script's shape:
      {"kind": "date", "banked": <max period_date in market_prices_kamis.parquet>,
       "upstream": <newest quote date the portal serves for any of the 4 species>,
       "note": ..., "action": "skill update-kamis-market-prices"}
  and exits 2 when upstream > banked (NEW), 0 when current, 1 on a probe failure. The probe is
  four per_page=1 HTML requests (rows come back date-descending, so row 1 is the newest quote).
  `probe_latest()` / `banked_latest()` are importable for a src_kamis() entry in that script.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent
CACHE = HERE / ".kamis_cache"
LEDGER = HERE / "kamis_build_ledger.json"
KEYFILE = HERE / ".kamis_parquet_key"            # git-ignored, 64 hex chars
RAW_PARQUET = DATA / "market_prices_kamis.parquet"       # local only (git-ignored)
ENC_PARQUET = DATA / "market_prices_kamis.parquet.enc"   # the served artefact
ENC_MAGIC = b"KEP1"
PBKDF2_ROUNDS = 200_000

BASE = "https://kamis.kilimo.go.ke"
SEARCH = f"{BASE}/site/market_search"
UA = "Mozilla/5.0 (compatible; AAAA-atlas-notebooks/1.0; +https://github.com/AdaptationAtlas)"

# product id -> (KAMIS commodity label, product label served in market_prices.parquet)
SPECIES = {
    140: ("Cattle", "Cattle (Live, all grades)"),
    167: ("Sheep", "Sheep (Live, all grades)"),
    168: ("Goat", "Goats (Live, all grades)"),
    186: ("Camel", "Camels (Live, all grades)"),
}
HEADERS_EXPECTED = ["Market", "Commodity", "Classification", "Grade", "Sex",
                    "Wholesale", "Retail", "Supply Volume", "County", "Date"]
HISTORY_FLOOR = "2021-01-01"
LAUNCH_DAY = "2021-05-24"          # bulk backfill day (see docstring)
SOURCE_KAMIS = "MoALD KAMIS kamis.kilimo.go.ke"
SOURCE_FDW_PREFIX = "FEWS NET FDW"

# The FDW history this build must never alter. Row count + fingerprint of the FDW subset
# of market_prices.parquet as staged 2026-07-15 (27,406 rows, 2000-2026).
FDW_ROWS_EXPECTED = 27406
FDW_FINGERPRINT = "14041f31be602fba4f65ef2e767c5d4f5edd068779f2d9b396f63edcf856abe8"  # pinned 2026-10-23 via --pin-fdw

INCUMBENT_COLS = ["county", "admin_2", "market", "product", "price_type", "year", "month",
                  "period_date", "value_kes", "unit", "currency", "iso3", "source"]
UNION_COLS = INCUMBENT_COLS + ["n_quotes"]
RAW_COLS = ["county", "county_raw", "market", "species", "product", "classification", "grade",
            "sex", "price_type", "year", "month", "period_date", "value_kes", "unit",
            "supply_volume", "currency", "iso3", "source", "kamis_product_id", "qc_flag"]

PRICE_RE = re.compile(r"^\s*([0-9][0-9,]*\.?[0-9]*)\s*/\s*(\w+)\s*$")
_t0 = time.time()


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S} +{time.time() - _t0:6.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ http --
def get(url: str, tries: int = 4, timeout: int = 180) -> bytes:
    last: Exception | None = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            wait = 3 * 2 ** i
            log(f"  retry {i + 1}/{tries} in {wait}s after {type(e).__name__}: {e}")
            time.sleep(wait)
    raise RuntimeError(f"GET failed after {tries} tries: {url} ({last})")


def qs(pid: int, start: str, end: str, **extra) -> str:
    q = [("product[]", str(pid)), ("start", start), ("end", end)]
    q += [(k, str(v)) for k, v in extra.items()]
    return urllib.parse.urlencode(q)


def _text(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def pull_pickers() -> dict[str, list[tuple[str, str]]]:
    page = get(SEARCH).decode("utf-8", "replace")
    out: dict[str, list[tuple[str, str]]] = {}
    for name in ("product", "county"):
        m = re.search(r'<select[^>]*name="' + name + r'(?:\[\])?"[^>]*>(.*?)</select>', page, re.S | re.I)
        opts = re.findall(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', m.group(1), re.S) if m else []
        out[name] = [(v, _text(t)) for v, t in opts if v]
    return out


def portal_total(pid: int, start: str, end: str) -> int:
    """Exact row count for a query, read off the per_page=1 pagination block."""
    page = get(f"{SEARCH}?{qs(pid, start, end, per_page=1)}").decode("utf-8", "replace")
    m = re.search(r"<ul[^>]*pagination.*?</ul>", page, re.S)
    if not m:
        # no pagination block: zero or exactly one row
        return len([t for t in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S) if "<td" in t])
    offsets = [int(o) for o in re.findall(r"market_search/(\d+)\?", m.group(0))]
    return (max(offsets) + 1) if offsets else 1


def fetch_excel(pid: int, start: str, end: str, from_cache: bool) -> tuple[list[str], list[list]]:
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / f"p{pid}_{start}_{end}.xlsx"
    if from_cache and cached.is_file():
        raw = cached.read_bytes()
    else:
        raw = get(f"{SEARCH}?{qs(pid, start, end, per_page=500000, export='excel')}")
        if raw[:2] != b"PK":
            raise RuntimeError(f"KAMIS export is not OOXML (magic {raw[:4]!r}) for product {pid} {start}..{end}")
        cached.write_bytes(raw)
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    hdr = [str(c).strip() if c is not None else "" for c in (rows[0] if rows else [])]
    if hdr[:len(HEADERS_EXPECTED)] != HEADERS_EXPECTED:
        raise RuntimeError(f"KAMIS export schema drifted.\n  expected {HEADERS_EXPECTED}\n  got      {hdr}")
    return hdr, [list(r) for r in rows[1:] if any(c is not None for c in r)]


def probe_latest(pids=None, start: str = HISTORY_FLOOR) -> dict[str, str | None]:
    """Newest quote date per species on the portal. The results table is date-descending, so
    the first row of a per_page=1 request is the latest quote (None when the species has none)."""
    out: dict[str, str | None] = {}
    today = dt.date.today().isoformat()
    for pid in (pids or sorted(SPECIES)):
        page = get(f"{SEARCH}?{qs(pid, start, today, per_page=1)}").decode("utf-8", "replace")
        rows = [t for t in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S) if "<td" in t]
        m = re.search(r"<td[^>]*>\s*(\d{4}-\d{2}-\d{2})\s*</td>", rows[0]) if rows else None
        out[SPECIES[pid][0]] = m.group(1) if m else None
    return out


def banked_latest() -> dict[str, str | None]:
    """Newest period_date per species in the served market-day parquet (None if absent)."""
    import pyarrow.parquet as pq
    try:
        p = plain_parquet_path()
    except (FileNotFoundError, RuntimeError):
        return {name: None for name, _ in SPECIES.values()}
    t = pq.read_table(p, columns=["species", "period_date"]).to_pandas()
    mx = t.groupby("species")["period_date"].max().to_dict()
    return {name: (str(mx[name])[:10] if name in mx else None) for name, _ in SPECIES.values()}


def check_upstream() -> int:
    """Upstream-watch probe. Prints a scripts/check_upstream_sources.py-shaped record; exit 2 = NEW."""
    banked = banked_latest()
    try:
        up = probe_latest()
    except Exception as exc:  # noqa: BLE001 - report, do not guess freshness
        print(json.dumps(dict(kind="date", banked=max(filter(None, banked.values()), default=None),
                              upstream=None, note=f"probe failed: {exc}", status="unreachable",
                              action="")))
        return 1
    b_max = max(filter(None, banked.values()), default=None)
    u_max = max(filter(None, up.values()), default=None)
    newer = {k: v for k, v in up.items() if v and (banked.get(k) is None or v > banked[k])}
    status = "NEW" if newer else "current"
    rec = dict(kind="date", banked=b_max, upstream=u_max, status=status,
               per_species={k: {"banked": banked.get(k), "upstream": up.get(k)} for k in up},
               note=(f"newer quotes for {', '.join(sorted(newer))}" if newer else "portal has no quotes after banked dates"),
               action="skill update-kamis-market-prices (kamis_build.py, then meta_build.py + _site sync + bump)" if newer else "")
    print(json.dumps(rec, indent=1))
    return 2 if newer else 0


# ------------------------------------------------------------- encrypt --
def load_key(password: str | None = None, salt: bytes | None = None,
             generate: bool = False) -> tuple[bytes, int, bytes]:
    """Returns (key32, mode, salt16). Password mode derives the key; raw mode reads env/keyfile.
    Only the ENCRYPT path may generate a keyfile (generate=True); a decrypt without a key must
    fail loudly, never mint a key that cannot open the file."""
    import os
    import secrets
    if password:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        salt = salt or secrets.token_bytes(16)
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=PBKDF2_ROUNDS)
        return kdf.derive(password.encode()), 1, salt
    hexkey = os.environ.get("KAMIS_PARQUET_KEY") or (KEYFILE.read_text().strip() if KEYFILE.is_file() else "")
    if not hexkey:
        if not generate:
            raise FileNotFoundError(f"no KAMIS key: set KAMIS_PARQUET_KEY or provide {KEYFILE.name}")
        hexkey = secrets.token_hex(32)
        KEYFILE.write_text(hexkey + "\n")
        log(f"generated new key -> {KEYFILE.relative_to(DATA.parent.parent)} (git-ignored; back it up)")
    key = bytes.fromhex(hexkey)
    if len(key) != 32:
        raise RuntimeError("KAMIS_PARQUET_KEY / keyfile must be 64 hex characters (32 bytes)")
    return key, 0, bytes(16)


def encrypt_bytes(plain: bytes, password: str | None = None) -> bytes:
    import secrets
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key, mode, salt = load_key(password, generate=True)
    iv = secrets.token_bytes(12)
    return ENC_MAGIC + bytes([mode]) + salt + iv + AESGCM(key).encrypt(iv, plain, ENC_MAGIC)


def decrypt_bytes(blob: bytes, password: str | None = None) -> bytes:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if blob[:4] != ENC_MAGIC:
        raise RuntimeError("not a KEP1 container")
    mode, salt, iv, ct = blob[4], blob[5:21], blob[21:33], blob[33:]
    if mode == 1 and not password:
        raise RuntimeError("container is password-derived; pass --password")
    from cryptography.exceptions import InvalidTag
    key, _, _ = load_key(password if mode == 1 else None, salt)
    try:
        return AESGCM(key).decrypt(iv, ct, ENC_MAGIC)
    except InvalidTag as exc:
        raise RuntimeError("KAMIS container did not open: wrong key/password or corrupted file") from exc


def plain_parquet_path(password: str | None = None) -> Path:
    """Path to a readable plain market-day parquet: the local file if present, otherwise the
    served .enc decrypted into the cache. Used by meta_build.py, CI and --check."""
    if RAW_PARQUET.is_file():
        return RAW_PARQUET
    if ENC_PARQUET.is_file():
        CACHE.mkdir(exist_ok=True)
        out = CACHE / "market_prices_kamis.decrypted.parquet"
        out.write_bytes(decrypt_bytes(ENC_PARQUET.read_bytes(), password))
        return out
    raise FileNotFoundError(f"neither {RAW_PARQUET.name} nor {ENC_PARQUET.name} exists")


# ---------------------------------------------------------------- clean --
def norm_key(s: str) -> str:
    return re.sub(r"[^a-z]", "", str(s).lower())


def county_map() -> dict[str, str]:
    import pyarrow.parquet as pq
    names = pq.read_table(DATA / "county_key.parquet").column("county").to_pylist()
    return {norm_key(n): n for n in names}


def clean_str(v) -> str | None:
    if v is None:
        return None
    s = re.sub(r"\s+", " ", str(v)).strip()
    return None if s in {"", "-"} else s


def parse_price(cell) -> tuple[float | None, str | None]:
    s = clean_str(cell)
    if not s:
        return None, None
    m = PRICE_RE.match(s)
    if not m:
        return None, None
    try:
        return float(m.group(1).replace(",", "")), m.group(2)
    except ValueError:
        return None, None


def build_records(pid: int, rows: list[list], cmap: dict[str, str]) -> tuple[list[dict], int]:
    species, product = SPECIES[pid]
    out: list[dict] = []
    no_price = 0
    for r in rows:
        r = (list(r) + [None] * 10)[:10]
        market, commodity, classification, grade, sex, wholesale, retail, supply, county, date = r
        date = str(date)[:10]
        if not re.match(r"\d{4}-\d{2}-\d{2}$", date):
            continue
        county_raw = clean_str(county) or ""
        county_canon = cmap.get(norm_key(county_raw))
        try:
            vol = float(str(supply).replace(",", "")) if clean_str(supply) else None
        except ValueError:
            vol = None
        got = False
        for ptype, cell in (("Wholesale", wholesale), ("Retail", retail)):
            val, unit = parse_price(cell)
            if val is None:
                continue
            got = True
            out.append(dict(
                county=county_canon, county_raw=county_raw,
                market=clean_str(market) or "", species=species, product=product,
                classification=clean_str(classification), grade=clean_str(grade),
                sex=clean_str(sex), price_type=ptype,
                year=int(date[:4]), month=int(date[5:7]), period_date=date,
                value_kes=val, unit=(unit or "").lower() or None, supply_volume=vol,
                currency="KES", iso3="KEN", source=SOURCE_KAMIS,
                kamis_product_id=pid, qc_flag=""))
        if not got:
            no_price += 1
    return out, no_price


def apply_qc(recs: list[dict]) -> dict[str, int]:
    """Flag, never drop. Flags are comma-joined in qc_flag. Returns a tally."""
    seen: set[tuple] = set()
    peers: dict[tuple, list[float]] = {}
    for r in recs:
        f = []
        if r["county"] is None:
            f.append("bad_county")
        if r["value_kes"] <= 0:
            f.append("nonpositive")
        if r["unit"] != "head":
            f.append("unexpected_unit")
        if r["period_date"] == LAUNCH_DAY:
            f.append("launch_day_bulk")
        key = (r["market"], r["species"], r["classification"], r["grade"], r["sex"], r["price_type"],
               r["value_kes"], r["supply_volume"], r["county_raw"], r["period_date"])
        if key in seen:
            f.append("duplicate")
        seen.add(key)
        r["qc_flag"] = ",".join(f)
        if not f:
            peers.setdefault((r["market"], r["species"], r["price_type"], r["period_date"]), []).append(r["value_kes"])
    for r in recs:
        if r["qc_flag"]:
            continue
        p = sorted(peers.get((r["market"], r["species"], r["price_type"], r["period_date"]), []))
        if len(p) >= 3:
            med = p[len(p) // 2]
            if med > 0 and (r["value_kes"] / med > 5 or r["value_kes"] / med < 0.2):
                r["qc_flag"] = "outlier_vs_marketday_median"
    tally: dict[str, int] = {}
    for r in recs:
        for f in filter(None, r["qc_flag"].split(",")):
            tally[f] = tally.get(f, 0) + 1
    return tally


def month_end(y: int, m: int) -> str:
    nxt = dt.date(y + (m == 12), (m % 12) + 1, 1)
    return (nxt - dt.timedelta(days=1)).isoformat()


def monthly_union_rows(recs: list[dict]) -> list[dict]:
    """Clean wholesale quotes -> county x market x product x month median (the notebook's grammar)."""
    groups: dict[tuple, list[float]] = {}
    for r in recs:
        if r["qc_flag"] or r["price_type"] != "Wholesale":
            continue
        groups.setdefault((r["county"], r["market"], r["product"], r["year"], r["month"]), []).append(r["value_kes"])
    out = []
    for (county, market, product, y, m), vals in sorted(groups.items()):
        vals.sort()
        n = len(vals)
        med = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
        out.append(dict(county=county, admin_2=None, market=market, product=product,
                        price_type="Wholesale", year=y, month=m, period_date=month_end(y, m),
                        value_kes=round(med, 2), unit="head", currency="KES", iso3="KEN",
                        source=SOURCE_KAMIS, n_quotes=n))
    return out


# ------------------------------------------------------------------ io ---
def fdw_subset_and_fingerprint():
    import pyarrow.parquet as pq
    import pyarrow.compute as pc
    tbl = pq.read_table(DATA / "market_prices.parquet")
    keep = pc.starts_with(pc.fill_null(tbl["source"], ""), SOURCE_FDW_PREFIX)
    fdw = tbl.filter(keep).select(INCUMBENT_COLS)
    h = hashlib.sha256()
    for row in sorted(json.dumps(r, sort_keys=True, default=str) for r in fdw.to_pylist()):
        h.update(row.encode())
    return fdw, h.hexdigest()


def write_parquet(rows: list[dict], cols: list[str], path: Path) -> None:
    import pyarrow as pa
    import pyarrow.parquet as pq
    pq.write_table(pa.table({c: pa.array([r.get(c) for r in rows]) for c in cols}), path, compression="zstd")
    log(f"wrote {path.relative_to(DATA.parent.parent)} ({len(rows):,} rows)")


# ---------------------------------------------------------------- main ---
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default=HISTORY_FLOOR)
    ap.add_argument("--end", default=dt.date.today().isoformat())
    ap.add_argument("--products", default=",".join(str(p) for p in sorted(SPECIES)))
    ap.add_argument("--list", action="store_true", help="print live pickers, verify ids, exit")
    ap.add_argument("--dry-run", action="store_true", help="fetch + gates, write nothing")
    ap.add_argument("--from-cache", action="store_true", help="read cached OOXML instead of fetching")
    ap.add_argument("--skip-portal-total", action="store_true",
                    help="skip the independent per_page=1 row-count gate (offline)")
    ap.add_argument("--pin-fdw", action="store_true", help="print the FDW fingerprint and exit")
    ap.add_argument("--check", action="store_true",
                    help="upstream-watch probe: banked vs portal newest quote date; exit 2 when NEW")
    ap.add_argument("--no-encrypt", action="store_true", help="skip writing market_prices_kamis.parquet.enc")
    ap.add_argument("--password", default=None, help="derive the key from a password (PBKDF2) instead of the keyfile")
    ap.add_argument("--encrypt-only", action="store_true",
                    help="re-encrypt the existing plain parquet (e.g. after a key change) and exit")
    ap.add_argument("--decrypt", metavar="OUT", default=None,
                    help="decrypt market_prices_kamis.parquet.enc to OUT and exit (round-trip check)")
    a = ap.parse_args()

    if a.decrypt:
        Path(a.decrypt).write_bytes(decrypt_bytes(ENC_PARQUET.read_bytes(), a.password))
        log(f"decrypted {ENC_PARQUET.name} -> {a.decrypt}")
        return 0
    if a.encrypt_only:
        ENC_PARQUET.write_bytes(encrypt_bytes(RAW_PARQUET.read_bytes(), a.password))
        log(f"wrote {ENC_PARQUET.relative_to(DATA.parent.parent)} ({ENC_PARQUET.stat().st_size:,} bytes)")
        return 0

    if a.check:
        return check_upstream()

    if a.pin_fdw:
        fdw, fp = fdw_subset_and_fingerprint()
        print(f"FDW rows {fdw.num_rows}  fingerprint {fp}")
        return 0

    if a.list:
        pk = pull_pickers()
        log(f"products: {len(pk['product'])}   counties: {len(pk['county'])}")
        live = {int(v): t for v, t in pk["product"] if v.isdigit()}
        drift = {p: (SPECIES[p][0], live.get(p)) for p in SPECIES if live.get(p) != SPECIES[p][0]}
        for p in sorted(SPECIES):
            log(f"  {p:>4}  {live.get(p)}")
        if drift:
            log(f"!! product id drift vs pinned map: {drift}")
            return 1
        log("pinned live-animal ids match the live picker")
        return 0

    pids = [int(p) for p in a.products.split(",") if p.strip()]
    cmap = county_map()
    years = range(int(a.start[:4]), int(a.end[:4]) + 1)
    recs: list[dict] = []
    ledger: dict = {"run": dt.datetime.now().isoformat(timespec="seconds"), "window": [a.start, a.end],
                    "products": {}, "gates": []}
    ok = True

    def gate(name: str, cond: bool, detail: str) -> None:
        nonlocal ok
        print(f"[{'OK' if cond else 'FAIL'}] {name}: {detail}", flush=True)
        ledger["gates"].append({"name": name, "result": "PASS" if cond else "FAIL", "value": detail})
        ok = ok and cond

    for pid in pids:
        species, _ = SPECIES[pid]
        table_rows = 0
        no_price = 0
        for y in years:
            s = max(a.start, f"{y}-01-01")
            e = min(a.end, f"{y}-12-31")
            if s > e:
                continue
            _, rows = fetch_excel(pid, s, e, a.from_cache)
            r, np_ = build_records(pid, rows, cmap)
            recs += r
            table_rows += len(rows)
            no_price += np_
            log(f"  {species:7s} {s}..{e}  {len(rows):6,d} table rows")
        entry = {"table_rows": table_rows, "no_price_rows": no_price}
        if not a.skip_portal_total:
            total = portal_total(pid, a.start, a.end)
            entry["portal_total"] = total
            # The portal is a live data-entry system: rows can land between the export
            # and this count. Tolerate a SMALL upward drift (<= max(5, 0.1%)); anything
            # else means the export truncated or the parse dropped rows.
            drift = total - table_rows
            gate(f"portal-total-{species.lower()}", 0 <= drift <= max(5, int(0.001 * total)),
                 f"portal pagination says {total:,} rows, downloaded {table_rows:,}"
                 + (f" (source moved by +{drift} during the run)" if drift else ""))
        ledger["products"][species] = entry
        log(f"{species}: {table_rows:,} table rows, {no_price} without any price")

    tally = apply_qc(recs)
    ledger["qc_flags"] = tally
    n = len(recs)
    gate("non-empty", n > 0, f"{n:,} price records")
    if n:
        ds = sorted(r["period_date"] for r in recs)
        gate("window", ds[0] >= a.start and ds[-1] <= a.end, f"dates {ds[0]} .. {ds[-1]}")
        gate("history-floor", ds[0] >= HISTORY_FLOOR, f"earliest quote {ds[0]} (portal floor is 2021)")
        bad = sum(1 for r in recs if r["qc_flag"])
        gate("qc-share", bad / n < 0.25, f"{bad:,}/{n:,} flagged ({100 * bad / n:.1f}%) {tally}")
        gate("unit-head", tally.get("unexpected_unit", 0) == 0, "every live-animal quote is KES per head")
        unmapped = sorted({r["county_raw"] for r in recs if r["county"] is None})
        gate("county-map", unmapped == ["test"] or unmapped == [],
             f"unmapped county spellings: {unmapped or 'none'}")
        wsh = sum(1 for r in recs if r["price_type"] == "Wholesale") / n
        gate("wholesale-dominant", wsh > 0.9, f"wholesale share {100 * wsh:.1f}%")

    union_new = monthly_union_rows(recs)
    fdw, fp = fdw_subset_and_fingerprint()
    gate("fdw-rows", fdw.num_rows == FDW_ROWS_EXPECTED,
         f"FDW history rows {fdw.num_rows:,} (expected {FDW_ROWS_EXPECTED:,})")
    gate("fdw-fingerprint", fp == FDW_FINGERPRINT, f"FDW subset sha256 {fp[:16]}... "
         f"({'matches' if fp == FDW_FINGERPRINT else 'DOES NOT MATCH'} pinned)")
    gate("union-monthly", len(union_new) > 0 and all(r["year"] >= 2021 for r in union_new),
         f"{len(union_new):,} county x market x product x month medians, all 2021+")
    species_in_union = sorted({r["product"] for r in union_new})
    gate("union-species", len(species_in_union) == len(pids),
         f"products in union: {species_in_union}")
    ledger["union_rows_kamis"] = len(union_new)
    ledger["raw_rows"] = n

    if not ok:
        log("GATES FAILED - nothing written. Report, do not improvise.")
        LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
        return 1
    if a.dry_run:
        log("DRY RUN OK - nothing written")
        return 0

    write_parquet(recs, RAW_COLS, RAW_PARQUET)
    if not a.no_encrypt:
        ENC_PARQUET.write_bytes(encrypt_bytes(RAW_PARQUET.read_bytes(), a.password))
        log(f"wrote {ENC_PARQUET.relative_to(DATA.parent.parent)} ({ENC_PARQUET.stat().st_size:,} bytes, "
            f"{'password-derived' if a.password else 'keyfile'} key) - serve THIS, not the plain parquet")
    fdw_rows = [dict(r, n_quotes=None) for r in fdw.to_pylist()]
    write_parquet(fdw_rows + union_new, UNION_COLS, DATA / "market_prices.parquet")
    LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
    log(f"ledger -> {LEDGER.relative_to(DATA.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
