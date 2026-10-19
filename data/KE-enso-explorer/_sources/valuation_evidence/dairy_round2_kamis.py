#!/usr/bin/env python3
"""KAMIS re-analysis for dairy round 2: what the dairy-breed cattle price distribution can and cannot say.

Reads cache/kamis_livestock_2019_2025.csv (reused; sha256 in source_registry.csv). Same cleaning as
livestock_gaps_build.py: wholesale per-head rows, de-duplicated, Cattle, KES 3,000-300,000.
Prints tables; `summarise()` returns the numbers dairy_round2_build.py writes to the evidence CSV.

    /Users/pstewarda/miniforge3/bin/python dairy_round2_kamis.py
"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DAIRY = ["Friesian", "Ayrshire", "Guernsey", "Jersey", "Exotic"]
ZEBU = ["Zebu"]


def load():
    k = pd.read_csv(os.path.join(HERE, "cache", "kamis_livestock_2019_2025.csv"), dtype=str)
    k["p"] = pd.to_numeric(k.wholesale_kes, errors="coerce")
    k["vol"] = pd.to_numeric(k.supply_volume, errors="coerce")
    k["year"] = k.date.str[:4]
    k["month"] = k.date.str[:7]
    k = k[(k.county != "test") & (k.wholesale_unit == "Head") & k.p.notna()]
    k = k.drop_duplicates(subset=["market", "commodity", "classification", "grade", "sex", "wholesale", "supply_volume", "county", "date"])
    k = k[(k.commodity == "Cattle") & k.p.between(3000, 300000)].copy()
    z = pd.read_csv(os.path.join(HERE, "county_zone_map.csv"))
    z["key"] = z.county.str.lower().str.replace("'", "").str.replace(" ", "-")
    k["key"] = k.county.str.lower().str.replace("'", "")
    return k.merge(z[["key", "zone"]], on="key", how="left")


def q(s):
    return dict(n=int(len(s)), p10=s.quantile(.1), p25=s.quantile(.25), p50=s.median(), p75=s.quantile(.75),
                p90=s.quantile(.9), p95=s.quantile(.95), p99=s.quantile(.99), mean=s.mean())


def wmedian(p, w):
    d = pd.DataFrame(dict(p=p, w=w)).dropna()
    d = d[d.w > 0].sort_values("p")
    c = d.w.cumsum()
    return float(d.p[c >= d.w.sum() / 2].iloc[0]) if len(d) else float("nan")


def summarise(cpi_factor, verbose=True):
    """cpi_factor: year(int) -> factor to 2021 KES."""
    k = load()
    d = k[k.classification.isin(DAIRY) & k.year.isin(["2021", "2022", "2023"])].copy()
    d["f21"] = d.year.astype(int).map(cpi_factor)
    d["p21"] = d.p * d.f21
    out = {}
    P = print if verbose else (lambda *a, **kw: None)

    P("\n== KAMIS dairy-breed cattle (Friesian/Ayrshire/Guernsey/Jersey/Exotic), all counties, nominal KES ==")
    for (y, sx), s in d.groupby(["year", "sex"]).p:
        out[("all", y, sx)] = q(s)
        P(f"{y} {sx:8s} " + " ".join(f"{a}={b:,.0f}" for a, b in q(s).items()))
    hi = d[d.zone == "highland-high-potential"]
    P("\n== highland-high-potential counties only ==")
    for (y, sx), s in hi.groupby(["year", "sex"]).p:
        out[("highland", y, sx)] = q(s)
        P(f"{y} {sx:8s} " + " ".join(f"{a}={b:,.0f}" for a, b in q(s).items()))

    P("\n== upper-tail shares (share of records at or above threshold), all counties ==")
    for th in (60000, 80000, 100000):
        t = d.groupby(["year", "sex"]).p.apply(lambda s: (s >= th).mean()).unstack()
        out[("share_ge", th)] = t
        P(f">= {th:,}:\n{t.round(3)}")

    P("\n== 2021-23 pooled, real 2021 KES, by sex ==")
    for sx, s in d.groupby("sex").p21:
        out[("pooled21", sx)] = q(s)
        P(f"{sx:8s} " + " ".join(f"{a}={b:,.0f}" for a, b in q(s).items()))
    f = d[d.sex == "Female"]
    out["female_wmedian21"] = wmedian(f.p21, f.vol)
    P(f"female volume-weighted median (supply_volume weights), 2021 KES: {out['female_wmedian21']:,.0f}")

    P("\n== females by grade, 2021-23 pooled, 2021 KES ==")
    g = f.groupby("grade").p21.agg(["size", "median", lambda s: s.quantile(.9)]).rename(columns={"<lambda_0>": "p90"})
    out["female_by_grade"] = g
    P(g.round(0))

    P("\n== females by county (n >= 20), 2021-23 pooled, 2021 KES ==")
    c = f.groupby(["county", "zone"]).p21.agg(n="size", p25=lambda s: s.quantile(.25), p50="median",
                                               p75=lambda s: s.quantile(.75), p90=lambda s: s.quantile(.9))
    c = c[c.n >= 20].sort_values("p50", ascending=False)
    out["female_by_county"] = c
    P(c.round(0).to_string())

    P("\n== females by month, 2021 KES (median, n) ==")
    m = f.groupby("month").p21.agg(n="size", p50="median", p90=lambda s: s.quantile(.9))
    out["female_by_month"] = m
    P(m.round(0).T.to_string())

    P("\n== females by market (n >= 20), 2021 KES ==")
    mk = f.groupby(["county", "market"]).p21.agg(n="size", p50="median", p90=lambda s: s.quantile(.9))
    mk = mk[mk.n >= 20].sort_values("p50", ascending=False)
    out["female_by_market"] = mk
    P(mk.round(0).to_string())

    P("\n== breed premium: dairy-breed vs Zebu females, same county-year (median ratio) ==")
    zz = k[k.classification.isin(ZEBU) & (k.sex == "Female") & k.year.isin(["2021", "2022", "2023"])]
    a = f.groupby(["county", "year"]).p.median().rename("dairy")
    b = zz.groupby(["county", "year"]).p.median().rename("zebu")
    ab = pd.concat([a, b, f.groupby(["county", "year"]).size().rename("nd"), zz.groupby(["county", "year"]).size().rename("nz")], axis=1).dropna()
    ab = ab[(ab.nd >= 10) & (ab.nz >= 10)]
    ab["ratio"] = ab.dairy / ab.zebu
    out["dairy_zebu_ratio"] = ab
    P(ab.round(2).to_string())
    P(f"median ratio across {len(ab)} county-years: {ab.ratio.median():.2f}")

    P("\n== records at >= 100,000 (nominal) ==")
    top = d[d.p >= 100000][["date", "county", "market", "classification", "grade", "sex", "p", "supply_volume"]].sort_values("p")
    out["top"] = top
    P(top.to_string(index=False))
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    from dairy_round2_build import cpi_factors
    summarise(cpi_factors())
