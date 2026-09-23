---
title: Trend estimation (observational record)
---

Trends in the observational record (Recent Changes section) are estimated **non-parametrically**. The **Mann-Kendall** test ([Mann, 1945](https://doi.org/10.2307/1907187); Kendall, 1975, *Rank Correlation Methods*) is used to test the null hypothesis of no monotonic trend; the **Theil-Sen** estimator ([Theil, 1950](https://doi.org/10.1007/978-94-011-2546-8_20); [Sen, 1968](https://doi.org/10.1080/01621459.1968.10480934)) is used as the slope. A 95 % confidence interval on the slope follows the rank-based Hollander–Wolfe formulation. Where the lag-1 autocorrelation of the **detrended residuals** exceeds 0.1, **trend-free pre-whitening** ([Yue et al., 2002](https://doi.org/10.1002/hyp.1095)) is applied before the Mann-Kendall step to avoid inflated significance — the badge above the chart notes when this kicks in. Statistical significance is reported at the **5 % level**.

Confidence statements follow **[IPCC AR6 calibrated language](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_AnnexVII.pdf)**: *high confidence* corresponds to a statistically significant trend; trends that are not significant are reported explicitly as *insufficient evidence to detect a trend*, because on a ~45-year record, internal variability can mask modest forced changes — particularly for precipitation.

The difference between two adjacent 30-year normals is **not** a trend — the windows overlap by 20 years; we report the slope over the full record instead.

**SPEI.** Slope-per-decade is suppressed for SPEI because a z-score per decade has no physical meaning. The Mann-Kendall p-value alone is reported for SPEI as a trend-detection signal; a dry-month-frequency reframe is forthcoming (Phase 2). The 95 % CI on the slope reflects sampling uncertainty in the slope given the observed values; it does **not** include the observational uncertainty in those values (see next subsection).
