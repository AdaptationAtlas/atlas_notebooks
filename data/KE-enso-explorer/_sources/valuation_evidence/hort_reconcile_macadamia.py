"""Macadamia 2021 by county: AFA Yearbook 2025 (T33 area/production, T34 value) vs KNBS NAPR 2024 (T5.1).

Reads only cached PDFs (text layer, PyMuPDF):
  cache/afa_yearbook_2025.pdf  PDF p53 (T33, T34 head), p54 (T34 tail); p52 (T32 2023/2024, for the 2024 alignment check)
  cache/knbs_napr_2024.pdf     PDF p82 (T5.1, 2019-2023)
Writes macadamia_reconcile.csv (one row per county + Others + Total) with both editions side by side,
implied farm-gate prices, the per-county discrepancy, a plausibility flag per edition and the recommended value.

Rule (see hort_reconcile.md section 2):
  quantity: identical in both editions (AFA-NOCD nuts in shell) -> use it.
  value:    use the Yearbook 2025 T34 value (later, AFA's own publication, county rows + Others = Total exactly),
            unless its implied price lies outside [0.5, 1.5] x the Yearbook national implied price, in which case
            use quantity x the NAPR 2024 implied price if that is inside the band, else quantity x the Yearbook
            national implied price.
Run: /Users/pstewarda/miniforge3/bin/python hort_reconcile_macadamia.py
"""
import csv, os, re
import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
NUM = re.compile(r"^\d[\d,]*(?:\.\d+)?$")


def norm(s):
    s = s.replace("’", "'").replace("-", "")
    return re.sub(r"[^a-z]", "", s.lower())


def parse(seg, n):
    """Split a table text segment into {label: [numbers]} taking exactly n numbers per label."""
    toks = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", seg).replace("|", " ").split()
    out, lab, nums, order = {}, [], [], []
    for t in toks:
        if NUM.match(t):
            if lab:
                nums.append(float(t.replace(",", "")))
                if len(nums) == n:
                    k = norm(" ".join(lab)); out[k] = nums; order.append((k, " ".join(lab)))
                    lab, nums = [], []
        else:
            if nums:  # label interrupted -> malformed row
                raise ValueError((lab, nums, t))
            lab.append(t)
    return out, order


yb = fitz.open(os.path.join(CACHE, "afa_yearbook_2025.pdf"))
p53, p54 = yb[52].get_text(), yb[53].get_text()
assert "Table 33: Area under Macadamia" in p53 and "Table 34: Value of Macadamia" in p53
t33_seg = p53[p53.index("Murang", p53.index("Table 33")):p53.index("Source", p53.index("Table 33"))]
t34_seg = p53[p53.index("Murang", p53.index("Table 34")):] + p54[:p54.index("Source")]
t34_seg = re.sub(r"^\s*54\s*\n\s*AFA YEARBOOK OF STATISTICS 2025", "", t34_seg, flags=re.M)
t34_seg = t34_seg.replace("AFA YEARBOOK OF STATISTICS 2025", " ")
t34_seg = re.sub(r"\n\s*54\s*\n", "\n", t34_seg)
T33, order = parse(t33_seg, 12)   # area 2019-24, production 2019-24
T34, _ = parse(t34_seg, 6)        # value KES mn 2019-24
assert set(T33) == set(T34), (set(T33) ^ set(T34))

npr = fitz.open(os.path.join(CACHE, "knbs_napr_2024.pdf"))
p82 = npr[81].get_text()
assert "Table 5.1: Area under Macadamia" in p82
n_seg = p82[p82.index("Murang"):p82.index("Source")]
N51, _ = parse(n_seg, 15)          # area 2019-23, qty 2019-23, value 2019-23
alias = {"total": "total"}
assert set(N51) == set(T33), (set(N51) ^ set(T33))

ytot_q, ytot_v = T33["total"][8], T34["total"][2]
ntot_q, ntot_v = N51["total"][7], N51["total"][12]
p_nat_y = ytot_v * 1e6 / (ytot_q * 1e3)
p_nat_n = ntot_v * 1e6 / (ntot_q * 1e3)
LO, HI = 0.5, 1.5

rows = []
for k, lab in order:
    a_y, q_y, v_y = T33[k][2], T33[k][8], T34[k][2]
    a_n, q_n, v_n = N51[k][2], N51[k][7], N51[k][12]
    pr_y = v_y * 1e6 / (q_y * 1e3) if q_y else None
    pr_n = v_n * 1e6 / (q_n * 1e3) if q_n else None
    ok_y = pr_y is not None and LO * p_nat_y <= pr_y <= HI * p_nat_y
    ok_n = pr_n is not None and LO * p_nat_y <= pr_n <= HI * p_nat_y
    if k == "total":
        rec, how = v_y, "Yearbook T34 Total row"
    elif ok_y:
        rec, how = v_y, "Yearbook T34 value (implied price within band)"
    elif ok_n:
        rec, how = q_y * 1e3 * pr_n / 1e6, "Yearbook quantity x NAPR 2024 implied price (Yearbook price outside band)"
    else:
        rec, how = q_y * 1e3 * p_nat_y / 1e6, "Yearbook quantity x Yearbook national implied price (both editions outside band)"
    notes = []
    if abs(q_y - q_n) > 0.5:
        notes.append(f"quantity differs between editions ({q_y:,.0f} vs {q_n:,.0f})")
    if abs(a_y - a_n) > 0.5:
        notes.append(f"2021 area differs ({a_y:,.0f} vs {a_n:,.0f} ha)")
    if N51[k][0] and T33[k][0] and N51[k][0] / T33[k][0] > 2:
        notes.append(f"NAPR 2019 area {N51[k][0]:,.0f} = {N51[k][0]/T33[k][0]:.2f} x Yearbook {T33[k][0]:,.0f} (ratio ~2.471 = acres per ha: consistent with acres under a ha header; 2019 only, 2021 not affected)")
    rows.append(dict(
        county_as_printed=lab, year=2021,
        yb_area_ha=a_y, yb_qty_t_nis=q_y, yb_value_kes_mn=v_y, yb_price_kes_kg=None if pr_y is None else round(pr_y, 2),
        napr24_area_ha=a_n, napr24_qty_t_nis=q_n, napr24_value_kes_mn=v_n, napr24_price_kes_kg=None if pr_n is None else round(pr_n, 2),
        value_diff_pct_napr_vs_yb=round((v_n - v_y) / v_y * 100, 1) if v_y else None,
        yb_price_in_band=ok_y, napr24_price_in_band=ok_n,
        recommended_value_kes_mn=round(rec, 3), recommended_rule=how,
        yb_pages="AFA Yearbook 2025 PDF p53 (T33 area/production), p53-54 (T34 value)",
        napr24_pages="KNBS NAPR 2024 PDF p82 (printed p65), Table 5.1",
        note="; ".join(notes)))

out = os.path.join(HERE, "macadamia_reconcile.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

print(f"national implied price 2021: Yearbook {p_nat_y:.2f} KES/kg ({ytot_v} mn / {ytot_q:,.0f} t); NAPR 2024 {p_nat_n:.2f} ({ntot_v} mn / {ntot_q:,.0f} t); band [{LO*p_nat_y:.1f}, {HI*p_nat_y:.1f}]")
sy = sum(r["yb_value_kes_mn"] for r in rows if r["county_as_printed"] != "Total")
sn = sum(r["napr24_value_kes_mn"] for r in rows if r["county_as_printed"] != "Total")
sr = sum(r["recommended_value_kes_mn"] for r in rows if r["county_as_printed"] != "Total")
print(f"county rows + Others: Yearbook {sy:,.1f} vs Total {ytot_v}; NAPR {sn:,.1f} vs TOTAL {ntot_v}; recommended {sr:,.1f}")
for r in rows:
    print("|".join(str(r[c]) for c in ("county_as_printed", "yb_qty_t_nis", "yb_value_kes_mn", "yb_price_kes_kg", "napr24_qty_t_nis",
                                          "napr24_value_kes_mn", "napr24_price_kes_kg", "value_diff_pct_napr_vs_yb", "recommended_value_kes_mn", "recommended_rule", "note")))
# 2024 alignment check (T32 vs T33), reported only
p52 = yb[51].get_text()
t32_seg = p52[p52.index("Murang", p52.index("Table 32")):p52.index("Source", p52.index("Table 32"))]
T32, _ = parse(t32_seg, 6)
mis = [k for k in T32 if k in T33 and abs(T32[k][3] - T33[k][11]) > 0.5]
print("Yearbook T33 2024 production differs from T32 2024 for:", mis)
print("->", out)
