"""Verify the public beta from the package root using Python 3.10+."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--runtime", action="store_true",
                    help="Check rendered output and private data exclusions offline.")
args = parser.parse_args()

root = Path(__file__).resolve().parents[1]
with (root / "FILE_MANIFEST.tsv").open(encoding="utf-8") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
for row in rows:
    path = root / row["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise SystemExit(f"Hash mismatch: {path}")
rules = json.loads((root / "release/release_manifest.json").read_text())["data"]
for path in set(rules["exclude"]) | set(rules["hold_verify"]):
    if (root / path).exists():
        raise SystemExit(f"Unexpected data file: {path}")
release = json.loads((root / "data/KE-enso-explorer/release.json").read_text())
if (release["version"], release["build"]) != ("3.15.0", "303122403"):
    raise SystemExit("Unexpected notebook version or build")
print(f"Verified {len(rows)} files and data exclusions for build 303122403.")

if args.runtime:
    audit = json.loads((root / "release/RELEASE_AUDIT.json").read_text())
    site = root / "_site"
    for rel in rules["include"]:
        if (root / rel).read_bytes() != (site / rel).read_bytes():
            raise SystemExit(f"Staged file differs: {rel}")
    for rel in set(rules["exclude"]) | set(rules["hold_verify"]):
        if (site / rel).exists():
            raise SystemExit(f"Unexpected staged file: {rel}")
    notebook = json.loads((root / "release/release_manifest.json").read_text())["notebook"]
    page = (site / Path(notebook).with_suffix(".html")).read_text()
    if "atlas-local-inputs" in page or "openLocalEdition" in page or "303122403" not in page:
        raise SystemExit("Unexpected input gate or stale build")
    retired = audit["retired_sha256"]
    if set(retired) & set(audit["private_sha256"]):
        raise SystemExit("Retired input restored to runtime inventory")
    for rel in retired:
        if (root / rel).exists() or (site / rel).exists() or Path(rel).name in page:
            raise SystemExit(f"Retired input in package: {rel}")
    held = set(audit["private_sha256"].values()) | set(retired.values())
    for path in site.rglob("*"):
        if path.is_file():
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() in held:
                raise SystemExit(f"Unexpected public file: {path}")
    print(f"Verified {len(rules['include'])} staged files and {len(held)} private exclusions.")
