#!/usr/bin/env python3
"""Build the valuation-engine source registry.

Merges sources_core.csv with every per-topic sources_*.csv written by the evidence builders, resolves local
paths, computes SHA-256 + size for every cached file (directories: a manifest hash over their files), and
validates: unique source_id, every non-blocked source has a resolvable local copy, every hash recomputes.

Path prefixes:
  ONEDRIVE_KNBS/  -> the KNBS PDF library on Pete's OneDrive (off-repo, not redistributable copies)
  COMMON_DATA/    -> ../common_data/hazards_prototype/Data (off-repo)
  valuation_evidence/ , data/KE-enso-explorer/  -> repo-relative
Output: source_registry.csv (+ a summary on stdout). Exit 1 on any validation failure.
"""
import csv, hashlib, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent                       # .../_sources/valuation_evidence
REPO = HERE.parents[3]                                       # atlas_nb-KE-enso
ROOTS = {
    "ONEDRIVE_KNBS/": Path("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/"
                           "D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS"),
    "COMMON_DATA/": REPO.parent / "common_data" / "hazards_prototype" / "Data",
    "valuation_evidence/": HERE,
    "data/KE-enso-explorer/": REPO / "data" / "KE-enso-explorer",
}
FIELDS = ["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "sha256", "access_status",
          "pages_used", "used_for", "notes"]

def resolve(p):
    if not p:
        return None
    for pre, root in ROOTS.items():
        if p.startswith(pre):
            return root / p[len(pre):]
    q = Path(p)
    if q.is_absolute():
        return q
    for base in (HERE, REPO, REPO / "data" / "KE-enso-explorer"):
        if (base / q).exists():
            return base / q
    return HERE / q

def is_original(p):
    """an original document copy (cache dirs or the off-repo source libraries), not a derived repo file"""
    return p.startswith(("ONEDRIVE_KNBS/", "COMMON_DATA/")) or any(x in p for x in ("cache/", "cache_kphc/", "pdf_cache"))

def sha(path):
    if path.is_dir():
        h = hashlib.sha256()
        for f in sorted(x for x in path.rglob("*") if x.is_file() and not x.name.startswith(".")):
            h.update(f.relative_to(path).as_posix().encode()); h.update(hashlib.sha256(f.read_bytes()).digest())
        return h.hexdigest(), sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size

rows, errors = [], []
for f in sorted(HERE.glob("sources_*.csv")):
    with open(f, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            r = {k: (r.get(k) or "").strip() for k in FIELDS}
            r["registry_file"] = f.name
            rows.append(r)

# entries carrying a local copy are processed first, so a later 'reused' pointer never displaces the original
rows.sort(key=lambda r: (not r["local_path"], r["access_status"].lower() == "reused"))
seen = {}
out = []
for r in rows:
    sid = r["source_id"]
    if not sid:
        errors.append(f"{r['registry_file']}: row without source_id"); continue
    if sid in seen:
        prev = seen[sid]
        a, b = resolve(prev["local_path"]), resolve(r["local_path"])
        if r["local_path"] and prev["local_path"] != r["local_path"]:
            if a and b and a.exists() and b.exists() and sha(a)[0] == sha(b)[0]:
                prev.setdefault("alt_paths", set()).add(r["local_path"])      # same bytes, different spelling
            elif not (a and a.exists()) and b and b.exists():
                prev["alt_paths"] = prev.get("alt_paths", set()) | {prev["local_path"]}
                prev["local_path"] = r["local_path"]                         # first log had no usable copy
            elif b and b.exists() and not is_original(r["local_path"]):
                prev.setdefault("cited_via", set()).add(r["local_path"])      # a later log pointed at a derived file
            elif b and b.exists():
                errors.append(f"source_id {sid}: two different files ({prev['registry_file']}: {prev['local_path']} vs "
                              f"{r['registry_file']}: {r['local_path']})")
        prev.setdefault("also_logged_in", set()).add(r["registry_file"])
        continue
    seen[sid] = r
    status = r["access_status"].lower()
    p = resolve(r["local_path"])
    r["resolved_path"] = str(p) if p else ""
    r["exists"] = bool(p and p.exists())
    r["bytes"] = ""
    if r["citation"].lower().startswith("search target"):
        r["verified"] = "search_log (not a source)"                  # records where an evidence agent looked
    elif p and p.name.startswith("economic_valuation_"):
        # outputs of build_valuation_matrix.R logged by an evidence builder as a comparison input: they are
        # rebuilt on every run, so they are listed but not hash-pinned
        r["verified"] = "derived_output (not hashed)"
    elif status.startswith(("blocked", "paywalled", "not_found")):
        r["verified"] = "n/a (" + status + ")"
    elif not r["exists"]:
        errors.append(f"{sid}: local copy missing ({r['local_path']})"); r["verified"] = "MISSING"
    else:
        h, n = sha(p)
        if r["sha256"] and r["sha256"] != h:
            errors.append(f"{sid}: sha256 mismatch (logged {r['sha256'][:12]}, now {h[:12]})"); r["verified"] = "HASH_MISMATCH"
        else:
            r["verified"] = "ok"
        r["sha256"], r["bytes"] = h, n
    out.append(r)

by_hash = {}
for r in out:
    if r.get("verified") == "ok":
        by_hash.setdefault(r["sha256"], []).append(r["source_id"])
for r in out:
    r["aliases"] = ";".join(x for x in by_hash.get(r.get("sha256"), []) if x != r["source_id"])
    r["alt_paths"] = ";".join(sorted(r.get("alt_paths", set())))
    r["also_logged_in"] = ";".join(sorted(r.get("also_logged_in", set())))
    r["cited_via"] = ";".join(sorted(r.get("cited_via", set())))
cols = ["source_id", "citation", "url", "doi", "accessed_utc", "local_path", "resolved_path", "sha256", "bytes",
        "access_status", "verified", "pages_used", "used_for", "notes", "registry_file", "also_logged_in", "aliases", "alt_paths", "cited_via"]
with open(HERE / "source_registry.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(out)

by = {}
for r in out:
    by.setdefault(r["verified"], 0); by[r["verified"]] += 1
print(f"{len(out)} sources from {len(set(r['registry_file'] for r in out))} logs: {by}")
if errors:
    print("VALIDATION ERRORS:"); [print("  -", e) for e in errors]; sys.exit(1)
