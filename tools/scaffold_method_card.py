#!/usr/bin/env python3
"""Scaffold modular method cards and controlled glossary from the inventory register.

Consumes:
  docs/methods/inventory/figures_inventory.json
  docs/methods/inventory/terms_inventory.json
  docs/methods/inventory/datasets_inventory.json

Outputs:
  docs/methods/cards/<id>.yml (25 modular figure/analysis method cards)
  docs/methods/glossary/terms.yml (65 controlled terms master database)

Usage:
  python3 tools/scaffold_method_card.py --all
  python3 tools/scaffold_method_card.py --figure-id fig_3_1
  python3 tools/scaffold_method_card.py --validate
"""

import argparse
import json
import os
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
    print("Error: PyYAML is required. Install via pip install pyyaml", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
METHODS_DIR = REPO_ROOT / "docs" / "methods"
INVENTORY_DIR = METHODS_DIR / "inventory"
CARDS_DIR = METHODS_DIR / "cards"
GLOSSARY_DIR = METHODS_DIR / "glossary"
SCHEMAS_DIR = METHODS_DIR / "schemas"

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

class CleanDumper(yaml.SafeDumper):
    pass

def str_presenter(dumper, data):
    if len(data.splitlines()) > 1:
        return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='|')
    return dumper.represent_scalar('tag:yaml.org,2002:str', data)

CleanDumper.add_representer(str, str_presenter)

def build_card_payload(fig, datasets_by_key):
    """Build a validated, rich YAML dictionary payload from a figure inventory item."""
    fid = fig["id"]
    
    # Resolve input dataset objects
    ds_inputs = []
    for dkey in fig.get("input_datasets", []):
        ds_info = datasets_by_key.get(dkey, {})
        ds_obj = {
            "key": dkey,
            "spatial_resolution": ds_info.get("spatial_resolution", "County (ADM1)"),
            "temporal_span": ds_info.get("temporal_coverage", "Historical multi-decadal")
        }
        ds_inputs.append(ds_obj)
        
    equations_list = []
    for eq in fig.get("latex_equations", []):
        equations_list.append({
            "label": "Formulation Equation",
            "latex": eq
        })
        
    payload = {
        "id": fid,
        "figure_number": fig.get("figure_number", "Unassigned"),
        "section": str(fig.get("section", "1.0")),
        "title": fig.get("title", "Untitled Figure"),
        "analytical_question": fig.get("analytical_question", "Analytical investigation."),
        "type": fig.get("type", "figure"),
        "download_filename": fig.get("download_filename", fid),
        "target_monograph_chapter": fig.get("target_monograph_chapter", "00_unassigned"),
        "scientific_purpose": f"Quantify and communicate {fig.get('title', 'climate risk patterns')} across Kenyan counties to inform anticipatory action and climate adaptation planning.",
        "lead_author": "African Agriculture Adaptation Atlas & KMD Science Team",
        "inputs": {
            "datasets": ds_inputs,
            "served_parquets": fig.get("served_parquets", [])
        },
        "mathematical_formulation": {
            "approach": fig.get("mathematical_formulation", "Empirical statistical analysis."),
            "baseline_period": "1991–2020 WMO standard normal",
            "rationale": "Applies non-parametric or standardized metrics aligned with the platform conventions of empirical quantile partitioning and independent seasonal standardization to avoid distributional distortion.",
            "equations": equations_list
        },
        "assumptions_and_limitations": [
            "County aggregations rely on official polygon boundaries from UN OCHA COD-AB standard.",
            "Sub-seasonal temporal variations within rolling seasons are smoothed over seasonal totals.",
            "Data latency reflects standard publication cadences of underlying satellite and administrative surveys."
        ],
        "controlled_terms": fig.get("controlled_terms", [])
    }
    return payload

def scaffold_all_cards(figures_inv, datasets_inv, force=False):
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    datasets_by_key = {d["key"]: d for d in datasets_inv}
    
    scaffolded_count = 0
    skipped = 0
    for fig in figures_inv:
        fid = fig["id"]
        out_path = CARDS_DIR / f"{fid}.yml"
        if out_path.exists() and not force:
            # Enriched cards are hand-authored; never clobber them from the skeleton register.
            skipped += 1
            continue
        card_data = build_card_payload(fig, datasets_by_key)
        
        with open(out_path, "w", encoding="utf-8") as f:
            yaml.dump(card_data, f, Dumper=CleanDumper, sort_keys=False, allow_unicode=True)
        scaffolded_count += 1
        
    print(f"[OK] Scaffolded {scaffolded_count} modular method cards in {CARDS_DIR}"
          + (f" ({skipped} existing cards left untouched; pass --force to overwrite)" if skipped else ""))

def scaffold_single_card(fid, figures_inv, datasets_inv, force=False):
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    datasets_by_key = {d["key"]: d for d in datasets_inv}
    
    target_fig = next((f for f in figures_inv if f["id"] == fid), None)
    if not target_fig:
        print(f"Error: Figure ID '{fid}' not found in figures_inventory.json", file=sys.stderr)
        sys.exit(1)
        
    out_path = CARDS_DIR / f"{fid}.yml"
    if out_path.exists() and not force:
        print(f"Error: '{out_path.name}' already exists and may be hand-enriched; pass --force to overwrite.", file=sys.stderr)
        sys.exit(1)
    card_data = build_card_payload(target_fig, datasets_by_key)
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.dump(card_data, f, Dumper=CleanDumper, sort_keys=False, allow_unicode=True)
    print(f"[OK] Scaffolded single card '{fid}.yml' in {CARDS_DIR}")

def scaffold_glossary(terms_inv):
    GLOSSARY_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GLOSSARY_DIR / "terms.yml"
    
    # Process terms for terms.yml
    terms_list = []
    for t in terms_inv:
        entry = {
            "term": t["term"],
            "abbreviation": t.get("abbreviation", ""),
            "category": t.get("category", "Uncategorized"),
            "definition": t.get("definition", ""),
            "tooltip": t.get("definition", "").split(". ")[0] + ".",
            "formula_or_metric": t.get("formula_or_metric", ""),
            "canonical_reference": t.get("canonical_reference", ""),
            "sections_used": t.get("sections_used", [])
        }
        terms_list.append(entry)
        
    wrapper = {
        "version": "1.0.0",
        "last_updated": "2026-10-26",
        "total_terms": len(terms_list),
        "terms": terms_list
    }
    
    with open(out_path, "w", encoding="utf-8") as f:
        yaml.dump(wrapper, f, Dumper=CleanDumper, sort_keys=False, allow_unicode=True)
    print(f"[OK] Scaffolded master glossary with {len(terms_list)} terms in {out_path}")

def validate_cards_and_glossary():
    """Lightweight validation verifying required schema keys across cards and glossary."""
    card_files = list(CARDS_DIR.glob("*.yml"))
    print(f"Validating {len(card_files)} method cards in {CARDS_DIR}...")
    
    required_card_keys = [
        "id", "figure_number", "section", "title", "analytical_question",
        "target_monograph_chapter", "inputs", "mathematical_formulation",
        "assumptions_and_limitations", "controlled_terms"
    ]
    
    card_errors = 0
    for cf in card_files:
        with open(cf, "r", encoding="utf-8") as f:
            try:
                data = yaml.safe_load(f)
            except Exception as e:
                print(f"  [FAIL] {cf.name}: YAML syntax error: {e}")
                card_errors += 1
                continue
                
            missing = [k for k in required_card_keys if k not in data]
            if missing:
                print(f"  [FAIL] {cf.name}: Missing required keys: {missing}")
                card_errors += 1
                
    glossary_path = GLOSSARY_DIR / "terms.yml"
    glossary_errors = 0
    if not glossary_path.exists():
        print(f"  [FAIL] Master glossary {glossary_path} does not exist.")
        glossary_errors += 1
    else:
        with open(glossary_path, "r", encoding="utf-8") as f:
            try:
                gdata = yaml.safe_load(f)
                terms = gdata.get("terms", [])
                print(f"Validating {len(terms)} terms in master glossary...")
                for idx, t in enumerate(terms):
                    for req in ["term", "category", "definition", "sections_used"]:
                        if req not in t:
                            print(f"  [FAIL] Term #{idx} ({t.get('term', 'unknown')}): Missing key '{req}'")
                            glossary_errors += 1
            except Exception as e:
                print(f"  [FAIL] {glossary_path}: YAML syntax error: {e}")
                glossary_errors += 1
                
    if card_errors == 0 and glossary_errors == 0:
        print("[PASS] All method cards and glossary entries validated successfully (0 errors).")
        return 0
    else:
        print(f"[FAIL] Validation failed with {card_errors} card errors and {glossary_errors} glossary errors.", file=sys.stderr)
        return 1

def main():
    parser = argparse.ArgumentParser(description="Scaffold modular method cards and glossary.")
    parser.add_argument("--all", action="store_true", help="Scaffold all 25 method cards and master terms.yml")
    parser.add_argument("--figure-id", type=str, help="Scaffold a single figure method card by ID")
    parser.add_argument("--glossary-only", action="store_true", help="Scaffold only master terms.yml")
    parser.add_argument("--validate", action="store_true", help="Validate existing cards and terms.yml against schemas")
    parser.add_argument("--force", action="store_true", help="Overwrite existing (possibly hand-enriched) cards when scaffolding")
    
    args = parser.parse_args()
    
    if args.validate:
        sys.exit(validate_cards_and_glossary())
        
    figures_inv = load_json(INVENTORY_DIR / "figures_inventory.json")
    datasets_inv = load_json(INVENTORY_DIR / "datasets_inventory.json")
    terms_inv = load_json(INVENTORY_DIR / "terms_inventory.json")
    
    if args.all:
        scaffold_all_cards(figures_inv, datasets_inv, force=args.force)
        scaffold_glossary(terms_inv)
        validate_cards_and_glossary()
    elif args.figure_id:
        scaffold_single_card(args.figure_id, figures_inv, datasets_inv, force=args.force)
    elif args.glossary_only:
        scaffold_glossary(terms_inv)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
