"""Apply beta source notices after regenerating the development projection."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rel = "data/KE-enso-explorer/provenance.json"
dest = root / rel
projection = json.loads((root / rel).read_text())
credits = {
    "kenya-trade-partners": "Source: UN Comtrade, United Nations Statistics Division. Atlas aggregated annual partner flows and calculated shares.",
    "kenya-trade-macro": "Source: FAOSTAT and UN Comtrade (cut roses). Atlas calculated balances and harmonized units.",
    "kenya-fews-cross-border-trade": "FEWS NET East Africa Cross-Border Trade. Retain contributor credits and pass the FEWS NET attribution requirements to recipients.",
}
for entry in projection["entries"]:
    if entry["key"] in credits:
        entry["licence"].update(attribution_required=True, attribution=credits[entry["key"]])
dest.write_text(json.dumps(projection, ensure_ascii=False, indent=1)+"\n")
