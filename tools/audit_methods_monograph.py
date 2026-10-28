#!/usr/bin/env python3
"""Integrity gate for the citable methods monograph (called by Check 11 of
tools/audit_notebook_consistency.py, also runnable on its own).

Checks:
  M1  Every card in docs/methods/cards/ validates against method-card.schema.json (real jsonschema).
  M2  Every card's controlled_terms resolve to a term or abbreviation in glossary/terms.yml.
  M3  Card ids == figure_registry.json ids == figures_inventory.json ids; registry title and
      figure_number match the inventory.
  M4  data/KE-enso-explorer/glossary.json is identical in content to glossary/terms.yml
      (and _site's copy, when _site exists, is identical to the source).
  M5  Zero KMSA, internal decision/ticket codes and decorative emojis in cards, glossary,
      inventories, registry, index.qmd and the compiled chapters.
  M6  references.bib: unique keys, well-formed DOIs, no blocklisted dead DOIs.
  M7  Compiled chapters are up to date with the cards (recompiled into a temp dir and diffed).

Optional:
  --check-dois   Resolve every DOI in references.bib and in card citations over the network
                 (not part of the default gate: network flakiness must not fail a release).

Usage:
  python3 tools/audit_methods_monograph.py [--check-dois] [--quiet]
Exit code 0 = pass, 1 = failures.
"""

# --- interpreter guard -------------------------------------------------------------
# `python3` on this Mac is Homebrew's and has no PyYAML/jsonschema; the data stack lives in
# miniforge. Re-exec there instead of failing with ModuleNotFoundError. CI installs the deps.
def _ensure_data_stack(mods=("yaml", "jsonschema")):
    import importlib.util, os, sys
    if all(importlib.util.find_spec(m) for m in mods):
        return
    alt = "/Users/pstewarda/miniforge3/bin/python3"
    if os.path.exists(alt) and os.path.realpath(sys.executable) != os.path.realpath(alt):
        os.execv(alt, [alt, *sys.argv])
    sys.exit(f"missing {mods}; run with a python that has them (e.g. {alt}), "
             "or `pip install pyyaml jsonschema`")


_ensure_data_stack()
# ------------------------------------------------------------------------------------

import argparse
import filecmp
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
METHODS = ROOT / "docs" / "methods"
CARDS = METHODS / "cards"
GLOSSARY = METHODS / "glossary" / "terms.yml"
SCHEMA = METHODS / "schemas" / "method-card.schema.json"
INVENTORY = METHODS / "inventory" / "figures_inventory.json"
TERMS_INVENTORY = METHODS / "inventory" / "terms_inventory.json"
CHAPTERS = METHODS / "chapters"
BIB = METHODS / "references.bib"
DATA = ROOT / "data" / "KE-enso-explorer"
REGISTRY = DATA / "figure_registry.json"
GLOSSARY_JSON = DATA / "glossary.json"
SITE_GLOSSARY_JSON = ROOT / "_site" / "data" / "KE-enso-explorer" / "glossary.json"

# DOIs proven dead (404 on doi.org); keep them from creeping back in.
DEAD_DOIS = {"10.1007/s00382-021-05680-4"}

# KMSA is banned in prose; `kmsa_...` file identifiers (download filenames) are not prose.
RE_KMSA = re.compile(r"(?<![A-Za-z_])KMSA(?![A-Za-z_])")
RE_CODES = re.compile(
    r"Decision\s+D\d{2}|\bD(?:2[2-9]|[3-5]\d|6[0-4])\b|\bKE-\d{2}\b|ENSO-V3-\d|\bV2-\d{2}\b|\bWP-\d{2}\b")
RE_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕️]")
RE_DOI = re.compile(r"^10\.\d{4,9}/\S+$")


def load_cards():
    return {p: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(CARDS.glob("*.yml"))}


def m1_schema(cards, fails):
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    for p, c in cards.items():
        for e in validator.iter_errors(c):
            path = "/".join(str(x) for x in e.absolute_path) or "<root>"
            fails.append(f"M1 schema: {p.name} [{path}] {e.message[:140]}")


def m2_terms(cards, glossary, fails):
    names = {t["term"] for t in glossary} | {t["abbreviation"] for t in glossary if t.get("abbreviation")}
    for p, c in cards.items():
        for t in c.get("controlled_terms", []):
            if t not in names:
                fails.append(f"M2 controlled term: {p.name} lists '{t}', not in glossary/terms.yml")


def m3_registry(cards, fails):
    card_ids = {c["id"] for c in cards.values()}
    reg = {f["id"]: f for f in json.loads(REGISTRY.read_text(encoding="utf-8")).get("figures", [])}
    inv = {f["id"]: f for f in json.loads(INVENTORY.read_text(encoding="utf-8"))}
    for name, ids in (("figure_registry.json", set(reg)), ("figures_inventory.json", set(inv))):
        for missing in sorted(card_ids - ids):
            fails.append(f"M3 ids: card '{missing}' has no entry in {name}")
        for extra in sorted(ids - card_ids):
            fails.append(f"M3 ids: {name} entry '{extra}' has no method card")
    for fid in sorted(set(reg) & set(inv)):
        r, i = reg[fid], inv[fid]
        if r.get("title") != i.get("title"):
            fails.append(f"M3 registry: '{fid}' title differs from inventory")
        num = r.get("figure_number") or r.get("currentNumber")
        if num != i.get("figure_number"):
            fails.append(f"M3 registry: '{fid}' figure number '{num}' != inventory '{i.get('figure_number')}'")


def m4_glossary_parity(gdata, fails, notes):
    if not GLOSSARY_JSON.exists():
        fails.append("M4 glossary: data/KE-enso-explorer/glossary.json missing")
        return
    if json.loads(GLOSSARY_JSON.read_text(encoding="utf-8")) != gdata:
        fails.append("M4 glossary: glossary.json differs from glossary/terms.yml (regenerate it)")
    if gdata.get("total_terms") != len(gdata.get("terms", [])):
        fails.append(f"M4 glossary: total_terms={gdata.get('total_terms')} but {len(gdata.get('terms', []))} terms present")
    if TERMS_INVENTORY.exists():
        inv_terms = {t["term"] for t in json.loads(TERMS_INVENTORY.read_text(encoding="utf-8"))}
        missing = sorted({t["term"] for t in gdata["terms"]} - inv_terms)
        if missing:
            fails.append(f"M4 glossary: {len(missing)} terms missing from terms_inventory.json "
                         f"(a --glossary-only rescaffold would drop them): {missing[:4]}")
    if SITE_GLOSSARY_JSON.exists():
        if not filecmp.cmp(GLOSSARY_JSON, SITE_GLOSSARY_JSON, shallow=False):
            fails.append("M4 glossary: _site/data/KE-enso-explorer/glossary.json is stale "
                         "(quarto render does not copy it; cp the source file)")
    else:
        notes.append("M4 note: _site not rendered; skipped _site glossary.json parity")


def m5_leaks(fails):
    targets = sorted(CARDS.glob("*.yml")) + sorted(CHAPTERS.glob("*.qmd")) + [
        GLOSSARY, GLOSSARY_JSON, INVENTORY, TERMS_INVENTORY, REGISTRY, METHODS / "index.qmd"]
    for p in targets:
        if not p.exists():
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for label, rx in (("KMSA", RE_KMSA), ("internal code", RE_CODES), ("emoji", RE_EMOJI)):
                m = rx.search(line)
                if m:
                    fails.append(f"M5 {label}: {p.relative_to(ROOT)}:{n} '{m.group(0)}'")


def parse_bib():
    entries = []
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", BIB.read_text(encoding="utf-8"), re.S):
        doi = re.search(r"\bdoi\s*=\s*\{([^}]*)\}", m.group(3))
        entries.append((m.group(2).strip(), doi.group(1).strip() if doi else None))
    return entries


def m6_bib(fails):
    entries = parse_bib()
    seen = set()
    for key, doi in entries:
        if key in seen:
            fails.append(f"M6 bib: duplicate key '{key}'")
        seen.add(key)
        if doi and not RE_DOI.match(doi):
            fails.append(f"M6 bib: '{key}' malformed DOI '{doi}'")
        if doi in DEAD_DOIS:
            fails.append(f"M6 bib: '{key}' uses known-dead DOI {doi}")
    return entries


def m7_chapters_current(fails):
    spec = importlib.util.spec_from_file_location("compile_mm", ROOT / "tools" / "compile_methods_monograph.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with tempfile.TemporaryDirectory() as tmp:
        mod.CHAPTERS_DIR = Path(tmp)
        cards = mod.load_all_cards()
        prov = mod.load_provenance()
        prov_by_key = {p["key"]: p for p in prov}
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            mod.compile_analytical_chapters(cards, prov_by_key)
            mod.compile_dataset_catalogue_chapter(prov)
            mod.compile_glossary_chapter(mod.load_glossary())
        for fresh in sorted(Path(tmp).glob("*.qmd")):
            committed = CHAPTERS / fresh.name
            if not committed.exists() or committed.read_text(encoding="utf-8") != fresh.read_text(encoding="utf-8"):
                fails.append(f"M7 stale chapter: {committed.relative_to(ROOT)} out of date "
                             "(run python3 tools/compile_methods_monograph.py)")


def check_dois(entries, cards, fails):
    dois = {d for _, d in entries if d}
    for c in cards.values():
        dois |= {x["doi"] for x in c.get("citations", []) or [] if x.get("doi")}
    for d in sorted(dois):
        url = "https://doi.org/" + d.replace("<", "%3C").replace(">", "%3E")
        r = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "-I", "--max-time", "20", url],
                           capture_output=True, text=True)
        code = r.stdout.strip() or "ERR"
        if code not in {"301", "302", "303"}:
            fails.append(f"M8 DOI does not resolve ({code}): {d}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check-dois", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="print only failures and the summary line")
    args = ap.parse_args()

    fails: list[str] = []
    notes: list[str] = []
    cards = load_cards()
    gdata = yaml.safe_load(GLOSSARY.read_text(encoding="utf-8"))
    glossary = gdata.get("terms", [])

    m1_schema(cards, fails)
    m2_terms(cards, glossary, fails)
    m3_registry(cards, fails)
    m4_glossary_parity(gdata, fails, notes)
    m5_leaks(fails)
    entries = m6_bib(fails)
    m7_chapters_current(fails)
    if args.check_dois:
        check_dois(entries, cards, fails)

    if not args.quiet:
        for n in notes:
            print(n)
    for f in fails:
        print(f"  [FAIL] {f}")
    checks = "M1-M8" if args.check_dois else "M1-M7"
    if fails:
        print(f"METHODS MONOGRAPH AUDIT FAILED: {len(fails)} issue(s) across {checks} "
              f"({len(cards)} cards, {len(glossary)} terms, {len(entries)} bib entries)")
        return 1
    print(f"METHODS MONOGRAPH AUDIT PASSED: {checks} clean "
          f"({len(cards)} cards, {len(glossary)} terms, {len(entries)} bib entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
