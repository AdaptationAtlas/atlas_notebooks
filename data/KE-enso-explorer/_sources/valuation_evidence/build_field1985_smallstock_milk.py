#!/usr/bin/env python3
"""Field C.R. (1985) The importance to Rendille subsistence pastoralists of sheep and goats in northern Kenya.
ILCA small-ruminant conference proceedings; FAO-hosted text https://www.fao.org/4/x5464b/x5464b12.htm (cached).
Table 3: milk yield (ml/day, year-round average per adult female, milk for people), Western Marsabit.
Text: '40 per cent of sheep and goats are adult females'.
This is the primary source behind Behnke & Muthami (2011) p.17 / Annex IV, which transcribed 35.1 ml/day as
0.351 L/day (10x). Corrected per-head-of-flock coefficient = ml/d x 365 / 1000 x adult-female share."""
import csv, html, re
from pathlib import Path
H = Path(__file__).parent
t = (H / "cache" / "field1985_fao_x5464b12.htm").read_text(encoding="latin-1")
t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
tab = t[t.index("Table 3. Milk, energy and protein yields"): t.index("Table 4. Daily production")]
af = float(re.search(r"(\d+) per cent of sheep and goats are adult females", t).group(1)) / 100
rows = []
for sp in ("Sheep", "Goats"):
    v = [float(x) for x in re.search(sp + r" ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)", tab).groups()]
    ml, kcal = v[0], v[1]
    assert 0.5 < kcal / ml < 1.3, "energy check: goat ~0.7, sheep ~1.1 kcal per ml"
    rows.append(dict(species=sp.lower(), milk_ml_per_adult_female_day=ml, energy_kcal=kcal, adult_female_share=af,
                     l_per_head_of_flock_yr=round(ml * 365 / 1000 * af, 3),
                     source="Field 1985, Table 3 (traditional management) + text p. (flock composition)",
                     url="https://www.fao.org/4/x5464b/x5464b12.htm"))
with open(H / "field1985_smallstock_milk.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(rows)
