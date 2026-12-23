"""Validate the browser attachment inventory. Stage only cleared data."""
import json
import re
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent.parent
site = root / "_site"
manifest = json.loads((root / "release/release_manifest.json").read_text())
audit = json.loads((root / "release/RELEASE_AUDIT.json").read_text())
notebook = Path(manifest["notebook"])
page = site / notebook.with_suffix(".html")
review = root / ".quarto/atlas-review.html"
data = manifest["data"]
blocked = set(data["exclude"]) | set(data["hold_verify"])
public = set(data["include"])
for rel in blocked:
    if (root / rel).exists() or (site / rel).exists():
        raise SystemExit(f"Unapproved input in release tree: {rel}")

def references(source):
    return set(re.findall(r'FileAttachment\("/?(data/[^"]+)"\)', source.read_text()))

private = set(audit["private_sha256"])
assets = json.loads((root/"helpers/atlasCloud.js").read_text().split("export const assets = ")[1].split(";")[0])
for name, asset in assets.items():
    if audit["private_sha256"].get(name) != asset["sha256"] or not asset["url"].startswith("https://digital-atlas.s3.amazonaws.com/"):
        raise SystemExit("Unverified cloud attachment")
if (private != references(root / notebook) - public or private != set(audit["runtime_refs_not_shipped"])
        or not private <= blocked or public & blocked or references(root / "index.qmd") - public - set(assets)):
    raise SystemExit("Attachment inventory differs from release manifest.")
availability = json.loads((root / "data/KE-enso-explorer/release_availability.json").read_text())["files"]
if set(availability) != references(root / notebook) or any(
        v["available"] != (k in public or k in assets) for k,v in availability.items()):
    raise SystemExit("Unexpected availability or undeclared input.")
if not page.is_file() or "atlas-local-inputs" in page.read_text():
    raise SystemExit("Render the current notebook before staging.")
for rel in public:
    dest = site / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / rel, dest)
print(f"Staged {len(public)} files. {len(assets)} remote inputs and {len(private)-len(assets)} withheld inputs excluded from public output.")
