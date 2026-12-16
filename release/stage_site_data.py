"""Stage public files and route unbundled attachments to the pinned beta.

Quarto runs this after rendering. Running it again refreshes the same mapping.
"""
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
if not page.is_file():
    raise SystemExit("Render the Kenya ENSO notebook before staging its data.")

data = manifest["data"]
blocked = set(data["exclude"]) | set(data["hold_verify"])
leaks = sorted(p for p in blocked if (root / p).exists() or (site / p).exists())
if leaks:
    raise SystemExit(f"Unpackaged data present in release tree: {leaks}")

refs = set(re.findall(r'FileAttachment\("/(data/[^"]+)"\)', (root / notebook).read_text()))
local = set(data["include"])
remote = set(audit["runtime_refs_not_shipped"])
if remote != refs - local or not remote <= blocked or local & blocked:
    raise SystemExit("Runtime references and distribution manifest disagree.")
revision = audit["deployment_commit"]
if not re.fullmatch(r"[0-9a-f]{40}", revision):
    raise SystemExit("Expected a pinned deployment commit.")
base = f"https://raw.githubusercontent.com/peetmate/ke-enso-explorer/{revision}/"
# Keep FileAttachment names and lazy evaluation intact. Only these exact paths
# use the remote data. All code, local attachments and helpers stay on Atlas.
mapping = {"/" + p: base + p for p in sorted(remote)}
html = page.read_text()
start = "window._ojs.runtime.interpretFromScriptTags()"
if html.count(start) != 1:
    raise SystemExit("Unexpected Quarto runtime bootstrap. Check the rendered notebook.")
marker = "/* atlas-enso-runtime */"
if marker in html:
    before, rest = html.split(marker, 1)
    html = before + rest[rest.index(start):]
if "window._ojs.runtime.setLocalResolver(" in html:
    raise SystemExit("Another attachment map is already installed.")
setup = marker + "window._ojs.runtime.setLocalResolver(" + json.dumps(mapping) + ");"
for rel in sorted(local):
    dest = site / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / rel, dest)
page.write_text(html.replace(start, setup + start))
print(f"Staged {len(local)} public files and mapped {len(remote)} runtime attachments.")
