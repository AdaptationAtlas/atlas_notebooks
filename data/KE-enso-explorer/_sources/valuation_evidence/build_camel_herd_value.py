#!/usr/bin/env python3
"""Camel herd-structure evidence for the valuation engine (Pete decision 2026-10-15: herd-structure adjusted
camel value, explicit and traceable provenance).

Inputs (cached under cache/, re-downloadable):
  Kuria S.G. et al. (2016) Cost of production, marketing and revenue generation from Somali camel breed in Isiolo
    and Marsabit counties of northern Kenya. LRRD 28(12) #229. https://lrrd.org/lrrd28/12/kuri28229.html
    -> Table 1: 2014 sale price (KES, mean +- SE) by age class x sex x county.
  Thiakunu F.K., Njehia B.K., Nguhiu P.N., Arimi J.M. (2024) Camel herd structure and performance in Isiolo and
    Marsabit Counties, Kenya. J. Agric. Sci. 16(1):75-89. doi:10.5539/jas.v16n1p75
    (PDF via https://ir-library.ku.ac.ke/bitstreams/9e28ccf7-3b89-4a8b-a37a-2bb30ef051e8/download)
    -> Table 3 (PDF p6): mean head per household by age x sex class, Isiolo (n=140 hh), Marsabit (n=248), total.

Outputs:
  kuria2016_camel_class_prices.csv, thiakunu2024_camel_herd_structure.csv, camel_herd_value_ratio.csv
Every value is parsed from the source text; nothing is typed by hand. Class mapping (documented assumption):
  Thiakunu <2 y  -> Kuria 'Calves < 1 year'      (no 1-2 y price class; conservative)
  Thiakunu 2-4 y -> Kuria 'Weaners (2-3 years)'
  Thiakunu >=4 y -> Kuria 'Mature camels (>3 years)'
herd_avg_to_mature_male = sum_c share_c x price_c / price(mature male); used to lift an NDMA '4-year-old camel'
price (assumed to correspond to the traded mature-male class) to a herd-average value per head.
"""
import csv, html, re, sys
from pathlib import Path
import fitz

HERE = Path(__file__).parent
C = HERE / "cache"

# --- Kuria 2016 Table 1 -------------------------------------------------------------------------
raw = (C / "kuria2016_lrrd28229.html").read_text(encoding="latin-1")
txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))
t1 = txt[txt.index("Table 1. Market Prices of Camels"): txt.index("ns – Not significant")
         if "ns – Not significant" in txt else txt.index("ns - Not significant")]
rows = []
for cls, block in re.findall(r"(Calves < 1 year|Weaners \(2 – 3 years\)|Mature camels \(>3 years\))(.*?)(?=Calves < 1 year|Weaners \(2|Mature camels|$)", t1):
    for sex, sblock in re.findall(r"(Male|Female)(.*?)(?=Male|Female|$)", block):
        for site, mean, se in re.findall(r"(Marsabit|Isiolo) ([\d,]+)±([\d,]+)", sblock):
            rows.append(dict(age_class=cls, sex=sex.lower(), county=site, price_2014_kes=int(mean.replace(",", "")),
                             se=int(se.replace(",", "")), source="Kuria et al. 2016 LRRD 28(12)#229 Table 1",
                             url="https://lrrd.org/lrrd28/12/kuri28229.html"))
assert len(rows) == 12, f"Kuria Table 1: expected 12 cells, got {len(rows)}"
with open(HERE / "kuria2016_camel_class_prices.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

# --- Thiakunu 2024 Table 3 ----------------------------------------------------------------------
doc = fitz.open(C / "thiakunu2024_jas_camel_herd_structure.pdf")
PAGE = 6
lines = [l.strip() for l in doc[PAGE - 1].get_text().splitlines()]
start = next(i for i, l in enumerate(lines) if l.startswith("Table 3."))
labels = ["Male calves below 2 years", "Female calves below 2 years", "Male 2-4 years", "Female 2-4 years",
          "Male 4-6 years", "Female 4-6 years", "Male 6-8 years", "Female 6-8 years",
          "Males above 8 years breeding", "Female above 8 years and breeding",
          "Male above 8 years and not breeding", "Females above 8 years and not breeding"]
hs = []
for lab in labels:
    i = lines.index(lab, start)
    vals = [v for v in lines[i + 1:i + 8] if v][:6]   # mean, range x (Isiolo, Marsabit, Total)
    assert re.fullmatch(r"\d+", vals[0]) and re.fullmatch(r"\d+-\d+", vals[1]), (lab, vals)
    sex = "male" if lab.lower().startswith("male") else "female"
    age = "<2" if "calves" in lab else ("2-4" if "2-4" in lab else ">=4")
    for county, mean in zip(["Isiolo", "Marsabit", "Total"], [vals[0], vals[2], vals[4]]):
        hs.append(dict(class_label=lab, sex=sex, age_group=age, county=county, mean_head=int(mean),
                       source="Thiakunu et al. 2024 J Agric Sci 16(1) Table 3", pdf_page=PAGE,
                       doi="10.5539/jas.v16n1p75"))
assert len(hs) == 36
with open(HERE / "thiakunu2024_camel_herd_structure.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=hs[0].keys()); w.writeheader(); w.writerows(hs)

# --- Herd-average / mature-male price ratio --------------------------------------------------------
kmap = {"<2": "Calves < 1 year", "2-4": "Weaners (2 – 3 years)", ">=4": "Mature camels (>3 years)"}
def kprice(cls, sex, county):
    v = [r["price_2014_kes"] for r in rows if r["age_class"] == cls and r["sex"] == sex and
         (county == "Total" or r["county"] == county)]
    return sum(v) / len(v)                          # Total: mean of the two counties
out = []
for county in ["Isiolo", "Marsabit", "Total"]:
    h = [r for r in hs if r["county"] == county]
    n = sum(r["mean_head"] for r in h)
    avg = sum(r["mean_head"] * kprice(kmap[r["age_group"]], r["sex"], county) for r in h) / n
    mm = kprice("Mature camels (>3 years)", "male", county)
    shares = {f"{s}_{a}": sum(r["mean_head"] for r in h if r["sex"] == s and r["age_group"] == a) / n
              for s in ("male", "female") for a in ("<2", "2-4", ">=4")}
    out.append(dict(county=county, n_head_classes_sum=n, herd_avg_price_2014=round(avg, 1),
                    mature_male_price_2014=round(mm, 1), herd_avg_to_mature_male=round(avg / mm, 4),
                    **{k: round(v, 4) for k, v in shares.items()},
                    method="sum(class share x Kuria 2014 class price) / Kuria mature-male price; classes per docstring"))
with open(HERE / "camel_herd_value_ratio.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=out[0].keys()); w.writeheader(); w.writerows(out)
for r in out:
    print(r["county"], r["herd_avg_price_2014"], r["mature_male_price_2014"], r["herd_avg_to_mature_male"])
