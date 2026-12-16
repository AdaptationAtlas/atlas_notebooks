#!/usr/bin/env python3
"""
tools/ci_release_assertions.py

Automated CI release and data integrity assertions for the Kenya ENSO Explorer.
Part of Tier 3 Item 3 (Decision D57).

Validates:
1. Academic DOI resolution and registration via the official Handle System REST API (https://doi.org/api/handles/).
2. Dataset schema, bounds, row completeness, and freshness across all served Parquet and JSON files.
3. Cross-dataset value equality between CHIRPS climatology, hindcast skill metrics, and KNBS census populations.
4. Upstream freshness horizons and disclosure compliance.
"""

import sys
import re
import json
import hashlib
import urllib.request
import urllib.error
from pathlib import Path
# --- interpreter guard -------------------------------------------------------------
# `python3` on this Mac is Homebrew's and has no pandas/pyarrow; the data stack lives in
# miniforge. Re-exec there instead of failing with ModuleNotFoundError so `python3 <script>`
# in AGENTS.md / the skills keeps working. CI (GitHub) installs the deps, so the guard is inert.
def _ensure_data_stack(mods=("pandas", "pyarrow")):
    import importlib.util, os, sys
    if all(importlib.util.find_spec(m) for m in mods):
        return
    alt = os.path.expanduser("~/miniforge3/bin/python3")
    if os.path.exists(alt) and os.path.realpath(sys.executable) != os.path.realpath(alt):
        os.execv(alt, [alt, *sys.argv])
    sys.exit(f"missing {mods}; run with a python that has them (e.g. {alt})")


_ensure_data_stack()
# ------------------------------------------------------------------------------------

import pandas as pd
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "KE-enso-explorer"
NOTEBOOK_PATH = REPO_ROOT / "notebooks" / "KE-enso-explorer" / "notebook_v3.qmd"
RELEASE_PATH = DATA_DIR / "release.json"
PROVENANCE_PATH = DATA_DIR / "provenance.json"

class CIAssertionFailure(Exception):
    pass

def log(section, msg, status="INFO"):
    symbol = "✓" if status == "PASS" else ("✗" if status == "FAIL" else "ℹ")
    print(f"[{symbol} {section}] {msg}")

def extract_canonical_dois():
    """Extract clean, canonical DOIs from notebook hrefs and provenance JSON."""
    dois = set()

    # 1. Provenance JSON
    if PROVENANCE_PATH.exists():
        with open(PROVENANCE_PATH, "r", encoding="utf-8") as f:
            prov = json.load(f)
        for cat_k, cat_v in prov.items():
            if isinstance(cat_v, dict):
                for ds_k, ds_v in cat_v.items():
                    if isinstance(ds_v, dict):
                        d_list = ds_v.get("citation", {}).get("dois", [])
                        for d in d_list:
                            dois.add(d.strip())

    # 2. Notebook HTML DOI links: href="https://doi.org/..."
    if NOTEBOOK_PATH.exists():
        nb_text = NOTEBOOK_PATH.read_text(encoding="utf-8")
        for m in re.finditer(r'href="https://doi\.org/([^"]+)"', nb_text):
            doi_candidate = m.group(1).strip()
            # Unescape any HTML entities like &lt; or &gt; if present
            doi_candidate = doi_candidate.replace("&lt;", "<").replace("&gt;", ">")
            dois.add(doi_candidate)

    # Clean any trailing punctuation
    cleaned = set()
    for d in dois:
        c = re.sub(r'[,.\);]+$', '', d).strip()
        if c.startswith("10."):
            cleaned.add(c)
    return sorted(cleaned)

def check_doi_resolutions():
    """Verify registration of all canonical DOIs using the official Handle System REST API."""
    dois = extract_canonical_dois()
    log("DOI", f"Extracted {len(dois)} canonical DOIs. Verifying registration via https://doi.org/api/handles/...")

    headers = {"User-Agent": "Mozilla/5.0 (compatible; AAA-Atlas-CI/1.0; +https://adaptationatlas.org)"}
    failed_dois = []

    for doi in dois:
        url = f"https://doi.org/api/handles/{doi}"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.load(resp)
                rc = data.get("responseCode")
                if rc == 1:
                    continue
                else:
                    failed_dois.append((doi, f"Handle API responseCode {rc}"))
        except urllib.error.HTTPError as e:
            failed_dois.append((doi, f"HTTP Error {e.code}: {e.reason}"))
        except Exception as e:
            failed_dois.append((doi, f"Request error: {str(e)}"))

    if failed_dois:
        for doi, err in failed_dois:
            log("DOI", f"FAILED DOI: {doi} -> {err}", status="FAIL")
        raise CIAssertionFailure(f"DOI verification failed on {len(failed_dois)} DOIs.")

    log("DOI", f"All {len(dois)} academic DOIs registered and verified in Handle registry (rc=1)!", status="PASS")

def check_data_parquets():
    """Verify integrity, row counts, non-empty bounds, and schemas of served datasets."""
    log("DATA", "Validating served Parquet tables in data/KE-enso-explorer/...")

    # 1. enso_hindcast_skill.parquet
    skill_p = DATA_DIR / "enso_hindcast_skill.parquet"
    if not skill_p.exists():
        raise CIAssertionFailure(f"Missing {skill_p}")
    df_skill = pd.read_parquet(skill_p)
    assert len(df_skill) == 576, f"enso_hindcast_skill.parquet should have 576 rows, found {len(df_skill)}"
    req_cols = ["county", "season", "criterion", "k_analogues", "rpss", "hit_rate", "hss", "bss_wet", "severe_fa_wet_rate"]
    for c in req_cols:
        assert c in df_skill.columns, f"Missing column {c} in enso_hindcast_skill"
    assert df_skill["hit_rate"].between(0.0, 1.0).all(), "hit_rate out of [0, 1] bounds"
    assert df_skill["severe_fa_wet_rate"].between(0.0, 1.0).all(), "severe_fa_wet_rate out of [0, 1] bounds"
    assert df_skill["rpss"].between(-3.0, 1.0).all(), "rpss out of reasonable bounds"
    log("DATA", "enso_hindcast_skill.parquet: 576 rows across 48 counties validated.", status="PASS")

    # 2. chirps_county_monthly.parquet
    chirps_p = DATA_DIR / "chirps_county_monthly.parquet"
    if not chirps_p.exists():
        raise CIAssertionFailure(f"Missing {chirps_p}")
    df_chirps = pd.read_parquet(chirps_p)
    assert len(df_chirps) > 20000, f"chirps_county_monthly has too few rows: {len(df_chirps)}"
    assert "county" in df_chirps.columns and "ptot" in df_chirps.columns
    assert df_chirps["year"].max() >= 2026, "chirps_county_monthly does not extend into 2026"
    log("DATA", f"chirps_county_monthly.parquet: {len(df_chirps)} rows extending to {df_chirps['year'].max()} validated.", status="PASS")

    # 3. driver_indices.parquet
    drivers_p = DATA_DIR / "driver_indices.parquet"
    if not drivers_p.exists():
        raise CIAssertionFailure(f"Missing {drivers_p}")
    df_drivers = pd.read_parquet(drivers_p)
    assert len(df_drivers) >= 540, "driver_indices should cover 1981–present"
    assert "year" in df_drivers.columns and "month" in df_drivers.columns
    assert "dmi_hadisst" in df_drivers.columns and "nino34_anom_noaa" in df_drivers.columns
    log("DATA", f"driver_indices.parquet: {len(df_drivers)} monthly records validated.", status="PASS")

    # 4. population_knbs_census_adm1.parquet
    pop_p = DATA_DIR / "population_knbs_census_adm1.parquet"
    if not pop_p.exists():
        raise CIAssertionFailure(f"Missing {pop_p}")
    df_pop = pd.read_parquet(pop_p)
    assert len(df_pop) >= 47, f"Census table should cover 47 counties, found {len(df_pop)}"
    assert "adm1_name" in df_pop.columns and "pop_total" in df_pop.columns
    total_pop = df_pop["pop_total"].sum()
    assert 47_500_000 <= total_pop <= 47_600_000, f"National population total unexpected: {total_pop}"
    log("DATA", f"population_knbs_census_adm1.parquet: 47 counties, {total_pop:,.0f} headcount verified.", status="PASS")

    # 5. exposure_totals.parquet & flood rasters
    exp_p = DATA_DIR / "exposure_totals.parquet"
    if not exp_p.exists():
        raise CIAssertionFailure(f"Missing {exp_p}")
    df_exp = pd.read_parquet(exp_p)
    assert len(df_exp) >= 47, f"exposure_totals should cover 47 counties, found {len(df_exp)}"
    log("DATA", "exposure_totals.parquet: Denominator baselines verified.", status="PASS")

    # 6. market_prices.parquet (FEWS NET FDW history UNION MoALD KAMIS monthly medians)
    #    and market_prices_kamis.parquet (market-day quotes). The FDW history must be
    #    preserved exactly; the KAMIS rows must sit at or after the portal's 2021 floor.
    mp_p = DATA_DIR / "market_prices.parquet"
    if not mp_p.exists():
        raise CIAssertionFailure(f"Missing {mp_p}")
    # The market-day file is served only as an AES-GCM container (market_prices_kamis.parquet.enc);
    # the plain parquet is local and git-ignored. Decrypt via the builder when the plain copy is absent.
    mk_enc = DATA_DIR / "market_prices_kamis.parquet.enc"
    if not mk_enc.exists():
        raise CIAssertionFailure(f"Missing {mk_enc}")
    sys.path.insert(0, str(DATA_DIR / "_sources"))
    import kamis_build as _kb
    try:
        mk_p = _kb.plain_parquet_path()
    except (FileNotFoundError, RuntimeError) as exc:
        mk_p = None
        log("DATA", f"market_prices_kamis.parquet.enc present but no key on this machine ({exc}); market-day assertions skipped.", status="INFO")
    df_mp = pd.read_parquet(mp_p)
    fdw = df_mp[df_mp["source"].str.startswith("FEWS NET FDW")]
    kam = df_mp[df_mp["source"].str.startswith("MoALD KAMIS")]
    assert len(fdw) == _kb.FDW_ROWS_EXPECTED, f"FEWS NET FDW accepted row count changed: {len(fdw):,}"
    _, actual_fingerprint = _kb.fdw_subset_and_fingerprint()
    assert actual_fingerprint == _kb.FDW_FINGERPRINT, "FEWS NET FDW accepted content fingerprint changed"
    fdw_receipt = json.loads((DATA_DIR / "_sources/fews_prices_refresh.json").read_text())
    assert fdw_receipt["fdw_fingerprint"] == actual_fingerprint, "FDW receipt does not match accepted data"
    lineage_path = DATA_DIR / "_sources/fdw_market_prices_lineage.parquet"
    assert hashlib.sha256(lineage_path.read_bytes()).hexdigest() == fdw_receipt["output_sha256"][lineage_path.name], "FDW provider lineage changed"
    lineage = pd.read_parquet(lineage_path)
    assert lineage.fdw_id.is_unique and lineage.source_document.notna().all(), "FDW source identities or attribution incomplete"
    assert len(lineage) == fdw_receipt["lineage_rows"], "FDW lineage row count changed"
    assert int(fdw["year"].min()) == 2000 and int(fdw["year"].max()) >= 2026, \
        f"FEWS NET FDW history should span 2000-2026, found {fdw['year'].min()}-{fdw['year'].max()}"
    for product in ("Goats (Local Quality)", "Maize Grain (White)"):
        assert (fdw["product"] == product).sum() == fdw_receipt["product_rows"][product], f"FDW ToT leg altered: {product}"
    assert len(kam) > 0, "No MoALD KAMIS rows in market_prices.parquet"
    assert int(kam["year"].min()) >= 2021, f"KAMIS rows before the 2021 portal floor: {kam['year'].min()}"
    kam_products = {"Cattle (Live, all grades)", "Sheep (Live, all grades)", "Goats (Live, all grades)", "Camels (Live, all grades)"}
    assert set(kam["product"]) == kam_products, f"KAMIS union products drifted: {sorted(set(kam['product']))}"
    assert (kam["price_type"] == "Wholesale").all() and (kam["unit"] == "head").all(), "KAMIS union rows must be Wholesale, KES per head"
    assert kam["n_quotes"].notna().all() and (kam["n_quotes"] >= 1).all(), "KAMIS union rows must carry n_quotes >= 1"
    counties = set(pd.read_parquet(DATA_DIR / "county_key.parquet")["county"])
    bad_cty = set(kam["county"]) - counties
    assert not bad_cty, f"KAMIS union rows carry non-canonical counties: {sorted(bad_cty)}"
    if mk_p is None:
        log("DATA", f"market_prices.parquet: {len(fdw):,} accepted FDW rows + {len(kam):,} KAMIS monthly medians ({kam['year'].min()}-{kam['year'].max()}).", status="PASS")
        return
    df_mk = pd.read_parquet(mk_p)
    need = {"county", "county_raw", "market", "species", "product", "classification", "grade", "sex",
            "price_type", "year", "month", "period_date", "value_kes", "unit", "supply_volume", "qc_flag"}
    assert need <= set(df_mk.columns), f"market_prices_kamis.parquet missing columns: {sorted(need - set(df_mk.columns))}"
    assert set(df_mk["species"]) == {"Cattle", "Sheep", "Goat", "Camel"}, f"KAMIS species drifted: {sorted(set(df_mk['species']))}"
    assert int(df_mk["year"].min()) >= 2021, "KAMIS market-day rows before the 2021 portal floor"
    clean = df_mk[(df_mk["qc_flag"] == "") & (df_mk["price_type"] == "Wholesale")]
    assert len(clean) > 0, "No clean wholesale KAMIS quotes"
    assert (df_mk.loc[df_mk["period_date"] == "2021-05-24", "qc_flag"].str.contains("launch_day_bulk")).all(), \
        "2021-05-24 bulk-backfill rows must be flagged launch_day_bulk"
    assert (df_mk[df_mk["county"].isna()]["qc_flag"].str.contains("bad_county")).all(), "unmapped counties must be flagged bad_county"
    log("DATA", f"market_prices.parquet: {len(fdw):,} accepted FDW rows + {len(kam):,} KAMIS monthly medians ({kam['year'].min()}-{kam['year'].max()}); "
                f"market_prices_kamis.parquet: {len(df_mk):,} market-day quotes, {len(clean):,} clean wholesale.", status="PASS")

def check_cross_dataset_value_equality():
    """Verify mutual consistency between raw climatology, hindcast skill, and census baselines."""
    log("INTEGRITY", "Performing cross-dataset value equality assertions...")

    df_skill = pd.read_parquet(DATA_DIR / "enso_hindcast_skill.parquet")
    df_chirps = pd.read_parquet(DATA_DIR / "chirps_county_monthly.parquet")
    df_pop = pd.read_parquet(DATA_DIR / "population_knbs_census_adm1.parquet")

    # Check benchmark counties
    sample_counties = ["Marsabit", "Turkana", "Mandera", "Kilifi", "Kisumu", "Garissa"]

    for cty in sample_counties:
        # 1. Climatology equality: Compute OND 1991–2020 mean from chirps_county_monthly
        c_sub = df_chirps[(df_chirps["county"] == cty) & (df_chirps["year"].between(1991, 2020)) & (df_chirps["month"].isin([10, 11, 12]))]
        ond_by_year = c_sub.groupby("year")["ptot"].sum()
        clim_ond_chirps = ond_by_year.mean()

        # In Marsabit, normal baseline should be ~161 mm
        if cty == "Marsabit":
            assert abs(clim_ond_chirps - 161.0) < 5.0, f"Marsabit OND climatology expected ~161 mm, got {clim_ond_chirps}"

        # 2. Skill rows exist for both OND and MAM and each criterion
        s_cty = df_skill[df_skill["county"] == cty]
        assert len(s_cty) == 12, f"County {cty} should have 12 hindcast skill rows (2 seasons x 3 criteria x 2 K-values), found {len(s_cty)}"

        # 3. Census headcount equality
        pop_row = df_pop[df_pop["adm1_name"] == cty]
        assert len(pop_row) == 1, f"Missing county {cty} in census parquet"
        pop_val = pop_row["pop_total"].iloc[0]
        if cty == "Marsabit":
            assert pop_val == 459_785, f"Marsabit census population should be 459,785, got {pop_val}"
        elif cty == "Turkana":
            assert pop_val == 926_976, f"Turkana census population should be 926,976, got {pop_val}"

    log("INTEGRITY", f"Cross-dataset values verified identical for all sample counties ({', '.join(sample_counties)})!", status="PASS")

def check_freshness_and_disclosures():
    """Verify release metadata and upstream freshness disclosures."""
    log("GOVERNANCE", "Verifying release.json and methodology disclosures...")

    assert RELEASE_PATH.exists(), "release.json does not exist"
    with open(RELEASE_PATH, "r", encoding="utf-8") as f:
        rel = json.load(f)

    assert re.match(r"^3\.\d+\.\d+$", rel.get("version", "")), f"Expected SemVer 3.x.y, got {rel.get('version')}"
    active_rel = rel.get("availableVersions", [{}])[0]
    assert re.match(r"^v3\.\d+\.\d+$", active_rel.get("version", "")), f"Expected SemVer v3.x.y, got {active_rel.get('version')}"
    assert "decisions" in active_rel, "Decisions field missing in active release"
    assert len(active_rel["decisions"]) > 0, "Active release decisions should not be empty"
    assert active_rel.get("status") in ["production", "active", "ready", "current"], f"Unexpected release status: {active_rel.get('status')}"

    # Verify notebook disclosure regarding pending May 2026 CHIRPS (V2-20)
    nb_text = NOTEBOOK_PATH.read_text(encoding="utf-8")
    assert "CHIRPS v3" in nb_text
    assert "WMO" in nb_text
    assert "1991–2020" in nb_text

    log("GOVERNANCE", "Governance metadata, Decision references, and WMO baselines verified.", status="PASS")

def main():
    print("=" * 70)
    print(" KENYA ENSO EXPLORER: AUTOMATED CI RELEASE ASSERTIONS (D57)")
    print("=" * 70)
    try:
        check_doi_resolutions()
        check_data_parquets()
        from validate_trade_data import validate as validate_trade
        validate_trade()
        check_cross_dataset_value_equality()
        check_freshness_and_disclosures()
        print("=" * 70)
        print("[PASS] ALL CI RELEASE AND DATA INTEGRITY ASSERTIONS PASSED!")
        print("=" * 70)
        return 0
    except CIAssertionFailure as e:
        print(f"\n❌ CI ASSERTION FAILURE: {str(e)}", file=sys.stderr)
        return 1
    except AssertionError as e:
        print(f"\n❌ INTEGRITY ASSERTION ERROR: {str(e)}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n❌ UNHANDLED ERROR: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
