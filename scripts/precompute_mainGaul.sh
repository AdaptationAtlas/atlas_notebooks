#!/usr/bin/env bash
# Writes data/climateRationale/mainGaul.json: iso3 -> gaul0_code of each country's main
# polygon (most admin1 regions), so the notebook can drop disputed territories without a
# page-load query. Rerun from the repo root when GAUL boundaries change. Needs duckdb and jq.

set -euo pipefail

ADM1_OBS_URL="https://digital-atlas.s3.amazonaws.com/domain=climate/type=observational/source=chirps-chirts-era5/region=africa/processing=admin-monthly/variable=adm1_obs.parquet"
OUT_PATH="data/climateRationale/mainGaul.json"

# Check first: a missing tool would otherwise leave an empty JSON behind.
for t in duckdb jq; do command -v "$t" >/dev/null || { echo "ERROR: needs duckdb and jq on PATH" >&2; exit 1; }; done
mkdir -p "$(dirname "$OUT_PATH")"

# CAST so the JSON holds ints; DuckDB reads hive-derived numbers as FLOAT.
duckdb -json -c "
WITH per_polygon AS (
  SELECT iso3,
         gaul0_code,
         COUNT(DISTINCT admin1_name) AS n_admin1
  FROM read_parquet('${ADM1_OBS_URL}')
  GROUP BY iso3, gaul0_code
),
ranked AS (
  SELECT iso3,
         CAST(gaul0_code AS INTEGER) AS gaul0_code,
         ROW_NUMBER() OVER (
           PARTITION BY iso3 ORDER BY n_admin1 DESC
         ) AS rn
  FROM per_polygon
)
SELECT iso3, gaul0_code
FROM ranked
WHERE rn = 1
ORDER BY iso3
" | jq 'reduce .[] as $r ({}; .[$r.iso3] = $r.gaul0_code)' > "$OUT_PATH"

count=$(jq 'length' "$OUT_PATH")
echo "Wrote ${count} iso3 → gaul0_code mappings to ${OUT_PATH}"
