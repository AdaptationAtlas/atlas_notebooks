#!/usr/bin/env python3
"""Copy the cleared runtime data files into _site after `quarto render`.

Quarto does not copy files read through OJS FileAttachment into _site, so
deployment needs this step. It copies ONLY the paths listed under
data.include in release/release_manifest.json and refuses to run if any
excluded or hold_verify path is present in _site.

Usage (from the repository root):  python3 release/stage_site_data.py
"""
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
m = json.loads((root / "release" / "release_manifest.json").read_text())
site = root / "_site"
if not site.is_dir():
    sys.exit("error: _site not found; run `quarto render` first")

copied = 0
for rel in m["data"]["include"]:
    src, dst = root / rel, site / rel
    if not src.exists():
        sys.exit(f"error: listed data file missing from tree: {rel}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    copied += 1

blocked = set(m["data"]["exclude"]) | set(m["data"]["hold_verify"])
leaked = sorted(p for p in blocked if (site / p).exists())
if leaked:
    sys.exit("error: excluded files present in _site: " + ", ".join(leaked))
print(f"staged {copied} cleared data files into _site; no excluded files present")
