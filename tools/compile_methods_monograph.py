#!/usr/bin/env python3
"""Compiler and Adaptor Engine for Citable Methods Monograph.

Synthesizes:
  - 25 modular YAML method cards in docs/methods/cards/*.yml
  - Master controlled vocabulary in docs/methods/glossary/terms.yml
  - Master dataset catalog in data/KE-enso-explorer/provenance.json

Generates:
  docs/methods/chapters/01_county_context_and_demography.qmd
  docs/methods/chapters/02_climate_teleconnections_and_forecasts.qmd
  docs/methods/chapters/03_precipitation_climatology_and_regimes.qmd
  docs/methods/chapters/04_satellite_earth_observation_and_hazards.qmd
  docs/methods/chapters/05_agricultural_and_livestock_valuation.qmd
  docs/methods/chapters/06_dataset_catalogue_and_provenance.qmd
  docs/methods/chapters/07_controlled_glossary.qmd

Usage:
  python3 tools/compile_methods_monograph.py
"""

import json
import sys
from pathlib import Path

# --- interpreter guard -------------------------------------------------------------
# `python3` on this Mac is Homebrew's and has no PyYAML; the data stack lives in miniforge.
# Re-exec there instead of failing with ModuleNotFoundError so `python3 <script>` in
# AGENTS.md / the skills keeps working. CI (GitHub) installs the deps, so the guard is inert.
def _ensure_data_stack(mods=("yaml",)):
    import importlib.util, os, sys
    if all(importlib.util.find_spec(m) for m in mods):
        return
    alt = "/Users/pstewarda/miniforge3/bin/python3"
    if os.path.exists(alt) and os.path.realpath(sys.executable) != os.path.realpath(alt):
        os.execv(alt, [alt, *sys.argv])
    sys.exit(f"missing {mods}; run with a python that has them (e.g. {alt})")


_ensure_data_stack()
# ------------------------------------------------------------------------------------

try:
    import yaml
except ImportError:
    print("Error: PyYAML required.", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
METHODS_DIR = REPO_ROOT / "docs" / "methods"
CARDS_DIR = METHODS_DIR / "cards"
GLOSSARY_DIR = METHODS_DIR / "glossary"
CHAPTERS_DIR = METHODS_DIR / "chapters"
DATA_DIR = REPO_ROOT / "data" / "KE-enso-explorer"

CHAPTER_DEFINITIONS = [
    {
        "file": "01_county_context_and_demography.qmd",
        "key": "01_county_context_and_demography",
        "title": "County Context, Demography & Social Inclusion",
        "intro": "This chapter details the demographic, administrative, and gender vulnerability baselines across Kenya's 47 counties and sub-counties. It documents spatial geometric intersections over UN OCHA COD-AB boundaries, population density models from the KNBS 2019 National Census, and the multidimensional Gender Equality and Social Inclusion (GESI) indicators."
    },
    {
        "file": "02_climate_teleconnections_and_forecasts.qmd",
        "key": "02_climate_teleconnections_and_forecasts",
        "title": "Equatorial Ocean Teleconnections & Seasonal Forecasting",
        "intro": "This chapter presents the physical oceanographic indices, dynamical model plumes, and statistical verification frameworks governing Kenyan seasonal climate predictability. It establishes the detrended Relative Oceanic Niño Index (RONI), Indian Ocean Dipole Mode Index (DMI), multi-model forecast plume ensembles (SINTEX-F, IRI), and Ranked Probability Skill Score (RPSS) cross-validation protocols."
    },
    {
        "file": "03_precipitation_climatology_and_regimes.qmd",
        "key": "03_precipitation_climatology_and_regimes",
        "title": "Precipitation Climatology, Empirical Quantiles & Regimes",
        "intro": "This chapter defines the non-parametric empirical quantile baselines ($P_{33}, P_{67}, P_{10}, P_{90}$) over the 1991–2020 WMO standard normal period. It provides mathematical rationale for treating extreme positive rainfall skewness without Gaussian distortion, and formalizes independent seasonal standardization for consecutive sequence classification."
    },
    {
        "file": "04_satellite_earth_observation_and_hazards.qmd",
        "key": "04_satellite_earth_observation_and_hazards",
        "title": "Satellite Earth Observation, Hazards & Exposure",
        "intro": "This chapter covers Earth observation satellite telemetry for rapid flood inundation and rangeland vegetative health. It formalizes Sentinel-1 Synthetic Aperture Radar (SAR) backscatter thresholding from the Copernicus Global Flood Monitoring (GFM) service, hydrodynamic return period modeling (JRC), and MODIS 250m dekadal NDVI vegetation greenness anomalies."
    },
    {
        "file": "05_agricultural_and_livestock_valuation.qmd",
        "key": "05_agricultural_and_livestock_valuation",
        "title": "Agricultural Production & Economic Valuation",
        "intro": "This chapter formalizes the agricultural production anomaly functions, historical crop yield detrending, and the county economic capital valuation engine. It documents KNBS National Agriculture Production Report (NAPR) extractions, HarvestStat historical yields, and the subcounty spatial weight apportionment model under Beta review governance."
    }
]

def load_all_cards():
    cards = []
    for cf in sorted(CARDS_DIR.glob("*.yml")):
        with open(cf, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            cards.append(data)
    return cards

def load_provenance():
    with open(DATA_DIR / "provenance.json", "r", encoding="utf-8") as f:
        return json.load(f).get("entries", [])

def load_glossary():
    with open(GLOSSARY_DIR / "terms.yml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("terms", [])

def format_card_to_markdown(card, prov_by_key):
    lines = []
    lines.append(f"## {card.get('figure_number', 'Analysis')}: {card.get('title')}")
    lines.append("")
    lines.append(f"**Section in Platform:** Section {card.get('section')} &nbsp;|&nbsp; **Target Identifier:** `{card.get('id')}` &nbsp;|&nbsp; **Output Type:** {card.get('type', 'figure').title()}")
    lines.append("")
    lines.append(f"> **Policy / Scientific Question:** *{card.get('analytical_question')}*")
    lines.append("")
    lines.append(f"### Scientific Purpose & Context")
    lines.append(card.get("scientific_purpose", ""))
    lines.append("")
    
    # Mathematical Formulation
    math = card.get("mathematical_formulation", {})
    lines.append("### Mathematical Formulation & Algorithmic Approach")
    lines.append(f"**Baseline Reference Period:** {math.get('baseline_period', '1991–2020 WMO standard normal')}")
    lines.append("")
    lines.append(math.get("approach", ""))
    lines.append("")
    if math.get("rationale"):
        lines.append("#### Methodological Rationale")
        lines.append("")
        lines.append(math.get("rationale").strip())
        lines.append("")
        
    eqs = math.get("equations", [])
    if eqs:
        lines.append("**Governing Mathematical Formulations:**")
        lines.append("")
        for eq in eqs:
            label = (eq.get("label") or "").strip()
            desc = (eq.get("description") or "").strip()
            if label and label != "Formulation Equation":
                lines.append(f"**{label}.**" + (f" {desc}" if desc else ""))
                lines.append("")
            elif desc:
                lines.append(desc)
                lines.append("")
            lines.append("$$\n" + eq.get("latex", "").strip() + "\n$$")
            lines.append("")

    # Inputs & Datasets Table
    inputs = card.get("inputs", {})
    ds_list = inputs.get("datasets", [])
    lines.append("### Underlying Data Assets & Inputs")
    lines.append("")
    if ds_list:
        lines.append("| Provenance Key | Dataset Title | Spatial Resolution | Temporal Span |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for ds in ds_list:
            dkey = ds.get("key")
            pinfo = prov_by_key.get(dkey, {})
            title = pinfo.get("title", dkey)
            lines.append(f"| `{dkey}` | {title[:40]} | {ds.get('spatial_resolution', 'County')} | {ds.get('temporal_span', 'Historical')} |")
        lines.append("")
        
    parqs = inputs.get("served_parquets", [])
    if parqs:
        lines.append(f"**Served Parquet Files in Platform:** " + ", ".join([f"`{p}`" for p in parqs]))
        lines.append("")

    # Assumptions & Limitations
    limits = card.get("assumptions_and_limitations", [])
    if limits:
        lines.append("### Methodological Assumptions & Analytical Limitations")
        for lim in limits:
            lines.append(f"- {lim}")
        lines.append("")

    # Controlled Vocabulary Tags
    cterms = card.get("controlled_terms", [])
    if cterms:
        lines.append("### Controlled Vocabulary Keywords")
        tags = " &bull; ".join([f"**`{t}`**" for t in cterms])
        lines.append(tags)
        lines.append("")

    # Literature & Data References
    cits = card.get("citations", [])
    if cits:
        lines.append("### References")
        lines.append("")
        for cit in cits:
            apa = (cit.get("apa") or "").strip()
            doi = (cit.get("doi") or "").strip()
            url = (cit.get("url") or "").strip()
            link = ""
            if doi:
                doi_safe = doi.replace("<", "%3C").replace(">", "%3E")
                link = f" [https://doi.org/{doi_safe}](https://doi.org/{doi_safe})"
            elif url:
                link = f" [{url}]({url})"
            lines.append(f"- {apa}{link}")
        lines.append("")

    lines.append("---")
    lines.append("")
    return "\n".join(lines)

def compile_analytical_chapters(cards, prov_by_key):
    for ch in CHAPTER_DEFINITIONS:
        out_file = CHAPTERS_DIR / ch["file"]
        matching_cards = [c for c in cards if c.get("target_monograph_chapter") == ch["key"]]
        
        doc = []
        doc.append("---")
        doc.append(f'title: "{ch["title"]}"')
        doc.append("---")
        doc.append("")
        doc.append(f"# {ch['title']}")
        doc.append("")
        doc.append(ch["intro"])
        doc.append("")
        doc.append("---")
        doc.append("")
        
        for c in matching_cards:
            doc.append(format_card_to_markdown(c, prov_by_key))
            
        with open(out_file, "w", encoding="utf-8") as f:
            f.write("\n".join(doc))
        print(f"[OK] Compiled {ch['file']} ({len(matching_cards)} method cards)")

def compile_dataset_catalogue_chapter(prov_entries):
    out_file = CHAPTERS_DIR / "06_dataset_catalogue_and_provenance.qmd"
    doc = []
    doc.append("---")
    doc.append('title: "Master Dataset Catalogue & Data Provenance"')
    doc.append("---")
    doc.append("")
    doc.append("# Master Dataset Catalogue & Data Provenance")
    doc.append("")
    doc.append("This chapter documents the 23 formal data assets serving the Kenya ENSO Explorer platform. Each entry conforms to the Comprehensive Data Hub (CDH) Schema v0.3.0, recording upstream producers, spatial-temporal coverages, scientific caveats, and open-access licensing terms.")
    doc.append("")
    doc.append("---")
    doc.append("")
    
    for p in prov_entries:
        doc.append(f"## `{p.get('key')}`: {p.get('title')}")
        doc.append("")
        doc.append(f"**Category:** {p.get('category', 'General').title()} &nbsp;|&nbsp; **Publishing State:** `{p.get('state', 'authored')}` &nbsp;|&nbsp; **License:** {p.get('licence', {}).get('name', 'Open Data')}")
        doc.append("")
        doc.append(f"### Summary")
        doc.append(p.get("summary", "No summary provided."))
        doc.append("")
        
        # Spatial / Temporal
        cov = p.get("coverage", {})
        doc.append(f"- **Temporal Coverage:** {cov.get('temporal', 'Varies')}")
        doc.append(f"- **Spatial Resolution:** {cov.get('spatial', 'Subnational')}")
        doc.append("")
        
        # Producers
        prods = p.get("producer", [])
        if prods:
            doc.append("### Data Producers & Custodians")
            for prod in prods:
                org = prod.get("organization") or "Institutional Custodian"
                name = f" ({prod.get('name')})" if prod.get('name') else ""
                url = f" - [{prod.get('url')}]({prod.get('url')})" if prod.get('url') else ""
                doc.append(f"- **{org}**{name}{url}")
            doc.append("")

        # Citation
        cit = p.get("citation", {})
        if cit.get("apa"):
            doc.append("### Formal Citation")
            doc.append(f"> {cit.get('apa')}")
            if cit.get("doi"):
                doc.append(f"> DOI: [{cit.get('doi')}](https://doi.org/{cit.get('doi')})")
            doc.append("")

        # Caveats
        caveats = p.get("caveats", [])
        if caveats:
            doc.append("### Scientific Caveats & Guidance")
            for cav in caveats:
                doc.append(f"> [!WARNING]\n> {cav}")
                doc.append("")

        doc.append("---")
        doc.append("")

    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(doc))
    print(f"[OK] Compiled 06_dataset_catalogue_and_provenance.qmd ({len(prov_entries)} datasets)")

def compile_glossary_chapter(terms):
    out_file = CHAPTERS_DIR / "07_controlled_glossary.qmd"
    doc = []
    doc.append("---")
    doc.append('title: "Controlled Vocabulary & Scientific Glossary"')
    doc.append("---")
    doc.append("")
    doc.append("# Controlled Vocabulary & Scientific Glossary")
    doc.append("")
    doc.append(f"This chapter provides standardized canonical definitions, abbreviations, mathematical notations, and institutional citations for all **{len(terms)} domain terms** across the Kenya ENSO Explorer platform. It establishes the controlled terminology required for interoperable subnational climate risk analytics.")
    doc.append("")
    doc.append("---")
    doc.append("")
    
    # Group by category
    by_category = {}
    for t in terms:
        cat = t.get("category", "General")
        by_category.setdefault(cat, []).append(t)
        
    for cat in sorted(by_category.keys()):
        doc.append(f"## {cat}")
        doc.append("")
        cat_terms = sorted(by_category[cat], key=lambda x: x["term"])
        for t in cat_terms:
            abbr_str = f" ({t.get('abbreviation')})" if t.get('abbreviation') else ""
            doc.append(f"### {t.get('term')}{abbr_str}")
            doc.append("")
            doc.append(t.get("definition", ""))
            doc.append("")
            if t.get("formula_or_metric"):
                doc.append(f"**Mathematical Formulation / Metric:**")
                doc.append("$$\n" + t.get("formula_or_metric") + "\n$$")
                doc.append("")
            if t.get("canonical_reference"):
                doc.append(f"**Canonical Institutional / Literature Reference:** *{t.get('canonical_reference')}*")
                doc.append("")
            secs = t.get("sections_used", [])
            if secs:
                doc.append(f"*Active in Platform Sections:* " + ", ".join([f"`{s}`" for s in secs]))
                doc.append("")
            doc.append("")
        doc.append("---")
        doc.append("")

    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(doc))
    print(f"[OK] Compiled 07_controlled_glossary.qmd ({len(terms)} terms)")

def main():
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)
    cards = load_all_cards()
    prov_entries = load_provenance()
    terms = load_glossary()
    
    prov_by_key = {p["key"]: p for p in prov_entries}
    
    print(f"Loaded {len(cards)} cards, {len(prov_entries)} provenance entries, {len(terms)} terms.")
    
    compile_analytical_chapters(cards, prov_by_key)
    compile_dataset_catalogue_chapter(prov_entries)
    compile_glossary_chapter(terms)
    print("\n[PASS] All 7 monograph chapters successfully generated!")

if __name__ == "__main__":
    main()
