#!/usr/bin/env python3
# SUPERSEDED 2026-10-16: a full napr_build.py rebuild now produces these rows natively and
# reproduces the live parquet (napr_fix_2026-10-15.md, section 2026-10-16). Kept for the record;
# do not re-run.
"""Targeted patch (2026-10-15): add Tharaka-Nithi green-leaf tea rows to knbs_napr_county_production.parquet.

Cause: napr_extract.norm() collapsed whitespace before turning '-' into ' ', so the printed label
'Tharaka - Nithi' (NAPR 2025 p89 production, p92 area; NAPR 2024 p73-75) normalised to 'tharaka   nithi'
and matched no county; the rows were silently dropped. norm() is fixed. A full napr_build.py rebuild is
NOT used because it also drifts on unrelated rows (Kilifi, Coconut, Sesame; see napr_fix_2026-10-15.md),
so only the Tharaka-Nithi tea rows are taken from a full rebuild with the fixed norm() and appended.
Gate: the 2021 value must equal the PDF-printed 17,451,813 kg (NAPR 2025 p89) x 0.001 t/kg."""
import shutil, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
HERE = "/Users/pstewarda/Documents/rprojects/atlas_nb-KE-enso/data/KE-enso-explorer"
LIVE = f"{HERE}/knbs_napr_county_production.parquet"
REB = f"{HERE}/_sources/_backup_2026-10-15/napr_rebuild_test_for_tharaka_patch.parquet"
shutil.copy(LIVE, f"{HERE}/_sources/_backup_2026-10-15/knbs_napr_county_production.pre_tharaka_tea.parquet")
live, reb = pq.read_table(LIVE), pq.read_table(REB)
add = reb.filter(pc.and_(pc.equal(reb["crop"], "Tea (green leaf)"), pc.equal(reb["gaul1_code"], 1393.0)))
assert add.num_rows == 6, add.num_rows
assert pc.sum(pc.and_(pc.equal(live["crop"], "Tea (green leaf)"), pc.equal(live["gaul1_code"], 1393.0))).as_py() in (0, None)
v21 = add.filter(pc.equal(add["year"], 2021))["production_t"][0].as_py()
assert abs(v21 - 17451.813) < 0.01, v21
out = pa.concat_tables([live, add.select(live.column_names).cast(live.schema)])
pq.write_table(out, LIVE)
print(f"appended {add.num_rows} rows; 2021 = {v21} t; total rows {live.num_rows} -> {out.num_rows}")
