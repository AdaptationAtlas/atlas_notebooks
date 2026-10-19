#!/usr/bin/env python3
"""Targeted patch (2026-10-16): add Bungoma 2021 rice to afa_rice.parquet.

afa_production.parquet (raw AFA extract) carries a Bungoma 2021 rice *Area* row (114 ha) but no *Production*
row, so afa_rice.parquet summed to 197,940 t against AFA Yearbook 2025 Table 69's 2021 county total of
198,256 t. The missing 316 t is Bungoma (T69, pp.95-96; triangulation in
_sources/valuation_evidence/rice_triangulation.md). Gate: after the patch the 2021 sum equals 198,256 t."""
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
P = "data/KE-enso-explorer/afa_rice.parquet"
t = pq.read_table(P)
assert pc.sum(pc.and_(pc.equal(t["county"], "Bungoma"), pc.equal(t["year"], 2021))).as_py() in (0, None), "already present"
row = {c: [None] for c in t.column_names}
row.update(crop=["Rice"], county=["Bungoma"], gaul1_code=[1355.0], year=[2021], area_ha=[114.0], production_t=[316.0],
           source_file=["AFA Yearbook 2025 Table 69 (pp.95-96); area from AFA county returns"])
out = pa.concat_tables([t, pa.table(row).cast(t.schema)])
s21 = pc.sum(out.filter(pc.equal(out["year"], 2021))["production_t"]).as_py()
assert abs(s21 - 198256) < 0.5, s21
pq.write_table(out, P)
print(f"rows {t.num_rows} -> {out.num_rows}; 2021 sum {s21:,.0f} t")
