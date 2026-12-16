"""Verify the public beta from the package root using Python 3.10+."""
import argparse
import csv
import re
import urllib.request
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--runtime", action="store_true",
                    help="Verify the rendered attachment map and fetch its files in memory.")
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
if (release["version"], release["build"]) != ("3.15.0", "303120301"):
    raise SystemExit("Unexpected notebook version or build")
print(f"Verified {len(rows)} files and data exclusions for build 303120301.")

if args.runtime:
    audit = json.loads((root / "release/RELEASE_AUDIT.json").read_text())
    site = root / "_site"
    for rel in rules["include"]:
        if (root / rel).read_bytes() != (site / rel).read_bytes():
            raise SystemExit(f"Staged file differs: {rel}")
    for rel in set(rules["exclude"]) | set(rules["hold_verify"]):
        if (site / rel).exists():
            raise SystemExit(f"Unexpected staged file: {rel}")
    html = (site / "notebooks/KE-enso-explorer/notebook_v3.html").read_text()
    maps = re.findall(r"window\._ojs\.runtime\.setLocalResolver\((\{[^}]*\})\);", html)
    if len(maps) != 1:
        raise SystemExit("Expected one runtime attachment map. Run quarto render first.")
    revision = audit["deployment_commit"]
    base = f"https://raw.githubusercontent.com/peetmate/ke-enso-explorer/{revision}/"
    expected = {"/" + rel: base + rel for rel in audit["runtime_refs_not_shipped"]}
    if json.loads(maps[0]) != expected or set(audit["remote_sha256"]) != set(audit["runtime_refs_not_shipped"]):
        raise SystemExit("Runtime URLs or checksums disagree with the deployment inventory.")
    for rel, digest in audit["remote_sha256"].items():
        with urllib.request.urlopen(expected["/" + rel], timeout=30) as response:
            if hashlib.sha256(response.read()).hexdigest() != digest:
                raise SystemExit(f"Remote file differs: {rel}")
    print(f"Verified {len(rules['include'])} staged files and {len(expected)} remote checksums.")
