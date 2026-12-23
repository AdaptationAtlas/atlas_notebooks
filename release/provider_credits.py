"""Apply beta source notices after regenerating the development projection."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rel = "data/KE-enso-explorer/provenance.json"
dest = root / rel
projection = json.loads((root / rel).read_text())
credits = {
    "kenya-population-knbs-census": "Kenya National Bureau of Statistics, 2019 Census Volume I. Atlas extracted and standardized county records. Noncommercial adaptation under CC BY-NC-SA 4.0.",
    "kenya-trade-partners": "Source: UN Comtrade, United Nations Statistics Division. Atlas aggregated annual partner flows and calculated shares.",
    "kenya-trade-macro": "Source: FAOSTAT and UN Comtrade (cut roses). Atlas calculated balances and harmonized units.",
    "kenya-fews-cross-border-trade": "FEWS NET East Africa Cross-Border Trade. Retain contributor credits and pass the FEWS NET attribution requirements to recipients.",
}
for entry in projection["entries"]:
    if entry["key"] == "kenya-county-gender-datasheets":
        entry["licence"].update(id="CC-BY-NC-4.0", url="https://creativecommons.org/licenses/by-nc/4.0/", attribution_required=True,
                                 attribution='Source: Kenya National Bureau of Statistics (KNBS), County Gender Data Sheets, October 2025, with the State Department for Gender Affairs and Affirmative Action, supported by UN Women. Acknowledgements to the respective county governments, Council of Governors and SDGs Kenya Forum. Atlas extracted numerical indicators, harmonised labels and filtered for consistent national reference values. Coverage varies by series. Licensed under CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/. No endorsement implied.', access_note="Noncommercial use of the numerical compilation only.")
    if entry["key"] == "kenya-population-knbs-census":
        entry["licence"].update(id="CC-BY-NC-SA-4.0", url="https://creativecommons.org/licenses/by-nc-sa/4.0/",access_note="Noncommercial use. Credit KNBS, indicate changes and share adaptations under the same licence.")
        entry["citation"]["url"]="https://repository.knbs.or.ke/entities/publication/2521aa6d-1c77-4929-b238-f2d4db65ceab/full"
    if entry["key"] in credits:
        entry["licence"].update(attribution_required=True, attribution=credits[entry["key"]])
dest.write_text(json.dumps(projection, ensure_ascii=False, indent=1)+"\n")
