"""Verify the public beta from the package root using Python 3.10+."""
import csv
import hashlib
import json
from pathlib import Path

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
