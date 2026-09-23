---
title: Observational uncertainty (heuristic bands)
---

Rainfall ([CHIRPS v3](https://www.chc.ucsb.edu/data/chirps)) and temperature ([CHIRTS-ERA5](https://www.chc.ucsb.edu/data/chirtsdaily)) estimates are **deterministic** satellite–gauge blended products — no formal per-pixel uncertainty layer ships with either. To remind readers that the plotted values carry real measurement uncertainty, the Recent Changes chart can display indicative bands (toggleable in the plot controls):

- **PTOT ± 10 %** — [Dinku et al. (2018), *QJRMS* 144:292–312](https://doi.org/10.1002/qj.3244); [Cattani et al. (2022), *J. Hydrometeorology*](https://doi.org/10.1175/JHM-D-21-0095.1). African country-scale annual percent-bias is typically below 10 %.
- **TMAX / TAVG ± 0.5 °C** — [Sheridan et al. (2022), *Climate* 10(7):98](https://doi.org/10.3390/cli10070098). Daily-bias range at 7 of 8 diverse African sites.
- **TMIN ± 1.0 °C** — [Sheridan et al. (2022)](https://doi.org/10.3390/cli10070098). Systematic warm bias 0.6–2.3 °C at moderate-gauge sites; larger near large water bodies and in lowland tropical zones, where biases of 3 °C or more have been documented.

For SPEI the band is suppressed (z-score-propagated uncertainty has no defensible single-number representation). These bands are **not** statistical confidence intervals. CHIRTS-ERA5 corrects ERA5's documented cool bias over Africa via the CHIRTS monthly climatology ([Verdin et al., 2020](https://doi.org/10.1175/JCLI-D-19-0541.1)); the underlying daily-anomaly skill is inherited from [ERA5 reanalysis](https://www.ecmwf.int/en/forecasts/dataset/ecmwf-reanalysis-v5).

The statistical CI on the trend slope (see previous subsection) reflects sampling uncertainty in the slope given the observed values; it does **not** include the observational uncertainty in those values. The two uncertainties are independent and complementary.
