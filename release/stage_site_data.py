"""Keep the review notebook outside the public site. Stage only cleared data."""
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
start = "window._ojs.runtime.interpretFromScriptTags()"
if page.is_file() and "/* atlas-local-inputs */" not in page.read_text():
    if page.read_text().count(start) != 1:
        raise SystemExit("Review the Quarto bootstrap before publishing.")
    review.parent.mkdir(exist_ok=True)
    shutil.copyfile(page, review)
if not review.is_file() or "window._ojs.runtime.setLocalResolver(" in review.read_text():
    raise SystemExit("Full project render required. Review page missing or has a resolver override.")
# The static version starts only after a user selects authorized local data.
# Loopback review uses the unchanged bootstrap and verified in-memory files.
loader = (root / "release/local_inputs.js").read_text()
guard = ("/* atlas-local-inputs */(" + loader + ")("
         + json.dumps(audit["private_sha256"]) + ", () => " + start + ")")
page.parent.mkdir(exist_ok=True, parents=True)
page.write_text(review.read_text().replace(start, guard))
for rel in public:
    dest = site / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / rel, dest)
print(f"Staged {len(public)} files. {len(assets)} remote inputs and {len(private)-len(assets)} local inputs excluded from public output.")
