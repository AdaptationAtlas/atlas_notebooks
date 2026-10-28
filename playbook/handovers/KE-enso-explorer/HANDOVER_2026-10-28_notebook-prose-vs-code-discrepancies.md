# Handover: Notebook Prose vs. Code Discrepancies (Figures 2.1, 3.2, 4.1)

**Date:** 2026-10-28
**From:** methods-monograph session (commits `22f877f`, `e9705dd`; build 303102802)
**To:** the session that owns the 3-part figure documentation contract (`SPEC_3part_figure_documentation_contract.md`, `tools/apply_figure_documentation_fixes.py`, `tools/audit_figure_documentation.py`)
**Branch:** `dev/KE-enso-explorer`

## Why you are getting this

While enriching the method cards in `docs/methods/cards/`, three figures were traced line by line through `notebooks/KE-enso-explorer/notebook_v3.qmd` and their build scripts. In each, the on-page text (header, caption, `opts.about`, or methodology fold) says something the code does not do. Two of these claims had already been copied into the methods monograph and had to be retracted.

These are your layer of the 3-part contract (header, caption, foldout), and your staged patcher already rewrites captions in the same files. This handover gives you the findings so you can fold them into your patcher instead of us both editing the same lines.

**The method cards are now the reference description of what the code computes.** Read these before rewriting any text:

- `docs/methods/cards/fig_4_1.yml` (Figure 2.1)
- `docs/methods/cards/fig_2_2.yml` (Figure 3.2)
- `docs/methods/cards/fig_3_1.yml` (Figure 4.1)
- `docs/methods/cards/table_2_3.yml` (hindcast verification)

Note that card ids do not match display numbers.

## Rules for the fix

- Change prose to match the code. Change code only where the text is the intended behaviour and Pete agrees. Each item below says which way it should go.
- Locate targets by the quoted text anchor. Line numbers are as of build 303102802 and will drift.
- No emojis, no decision or ticket codes, and only "Kenya Meteorological Department (KMD)" in any new text. Audit checks 4 to 6 enforce this.
- Do not edit `docs/methods/` to suit the notebook. If the notebook behaviour changes, the matching card must change too, and audit Check 11 will fail until `python3 tools/compile_methods_monograph.py` is rerun.
- Finish with the AGENTS.md section 7 verification sequence and a build bump. Pass `--build 303MMDDNN --date YYYY-MM-DD` explicitly, because `--auto-build` stamps from the stale `lastUpdated` date.

## Figure 2.1: analogue tercile outlook

| # | Anchor (line) | What the page says | What the code does | Suggested fix |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `Zero-Skill Guardrail` (6338) | MAM tercile outlooks "are muted when ... RPSS <= 0" | Nothing is muted. Probabilities always render. Skill only sets the badge colour and guidance text, and MAM always shows a fixed planning notice. | **Prose:** say the outlook is shown with a skill badge and that MAM carries a standing notice. **Or code:** implement the mute, if Pete wants it. Either way, update `fig_4_1.yml` and `table_2_3.yml` to match. |
| 2 | `'+0.40'` (27517) | HSS shows `+0.40` when the value is null | This is a placeholder presented as a measured skill score. | **Code:** show "n/a" instead. |
| 3 | `Severe surprise drought risk is low` (27517) | Printed whatever `faWetPct` is | This is a qualitative claim with no threshold behind it. | **Code:** make it conditional on the value, or state the number neutrally. |
| 4 | `Beats random guessing`, `Superior to climatology` (27659-27660); `Catches heavy rain` (27691) | Static subtitles | They are shown even when RPSS or BSS is negative. | **Code:** derive them from the sign of the value. |
| 5 | `+${gainPct}%` (27517, 27680, 27764) | Always prefixed "+" | The gain can be negative. | **Code:** format the sign from the value. |
| 6 | `'161 mm'` (27589) | Fixed normal-baseline fallback | This is a single county's number used for any county without data. | **Code:** show "n/a". |
| 7 | `Peak Warming (+3.1` (27394) | Static mode badge | It is not tied to any plume value. | **Code:** derive it from the plume, or remove it. |
| 8 | `64% means correct` (6419) | Example figure in the fold | Fine as an example, but it reads as this county's result. | **Prose:** mark it as an illustration. |
| 9 | `Standardized Metric Spa` (6393) and `Empirical Baseline Standardizatio` (9260), which give sigma for RONI 0.74 to 1.12 and DMI 0.37 | Standardization constants | Correct for OND only. MAM uses RONI 1.11 and 0.64, and DMI 0.19 and 0.22. | **Prose:** give both seasons, or say "season-specific 1991–2020 SDs". |
| 10 | `return match \|\| (hindcastSkill` (15579) | n/a | If the exact criterion and k record is missing, the code silently shows another criterion's skill. | **Code:** show "no record" instead of a mismatched badge. |
| 11 | `rawIriMedian - 0.38` (15423) | n/a | Uses a fixed Niño 3.4 to RONI offset. The plume figure uses a time-varying conversion instead. | **Decision for Pete.** Document whichever is kept. |
| 12 | `currentState` (about 15011-15045) | "Lead-in" means the JAS (OND) or DJF (MAM) window | The live lead-in is the latest published RONI season of any label plus a single CPC ERSSTv6 DMI month. Historical candidates use the JAS/DJF RONI and a 3-month HadISST DMI. | **Decision for Pete:** use `predRow` when it is available. At minimum, the fold should say so. |

## Figure 3.2: empirical contingency matrix

| # | Anchor (line) | What the page says | What the code does | Suggested fix |
| :--- | :--- | :--- | :--- | :--- |
| 13 | `NOAA ONI, HadISST/ERSST DMI` (20048, the `about`); `NOAA CPC ONI` (7378, 7454) | Cites ONI | Uses CPC RONI (`roni_conc`). | **Prose:** RONI. |
| 14 | `fewer than 4 historical seasons` (7363) | Asterisk when n < 4 | Amber "n=" label when n < 5, and no asterisk. | **Prose:** "fewer than 5 seasons are flagged in amber". |
| 15 | `Neutral/Weak` (7352) | Strong / Moderate / Neutral-Weak bands | Bands are standardized z thresholds: ±0.5 and ±1.5 SD of the 1991–2020 index. There is no separate Weak class, and thresholds are not in raw degrees C. | **Prose:** state the z-score bands. |
| 16 | `about` text (20048) | Uses `contYearsRange` | Shows the full data range, not the range chosen on the slider. The meta Period field is correct. | **Code:** use the selected range. |

## Figure 4.1: production vs. ocean drivers

| # | Anchor (line) | What the page says | What the code does | Suggested fix |
| :--- | :--- | :--- | :--- | :--- |
| 17 | `5-Year Rolling Climatological Baseline` (7897) | Anomalies relative to the preceding 5-year rolling median | Values are indexed to the median of all surveyed years: `val / median * 100`. There is no rolling window and no detrending. With 4 to 6 surveyed years a rolling baseline is not possible. | **Prose:** describe the median index. |
| 18 | `alongside an empirical trend line` (23855, caption) | Bars, a trend line, and rainfall terciles | Panel A draws lines and dots with no trend line. Rainfall is a percent anomaly against the 1991–2020 mean, not terciles. | **Prose:** rewrite the caption to the real encodings. |
| 19 | `cropStat = {` (15157-15168) | n/a | `cropAnom`, `cropJoin` and `cropStat` (FAOSTAT detrended correlation) are referenced nowhere. `cropList` (about 20255) is also unused. | **Code:** delete them, or wire them into a figure. Confirm with Pete. |
| 20 | Header title (7856) vs. registry | Header: "Dual-Season Ocean Drivers vs. Agricultural & Livestock Output" | The registry and card now use the header title, so this is already consistent. | No action. |

## Overlap with your staged patcher

- `SPEC_3part_figure_documentation_contract.md` item 6 retitles Figure 3.1. The method card `fig_2_1.yml` and the registry currently use **"Multi-Decadal Precipitation Climatology & Empirical Tercile Bounds"**. Your proposal is "Multi-Decadal Seasonal Rainfall Climatology & Empirical Quantile Thresholds". Pick one with Pete, then set the notebook header, `data/KE-enso-explorer/figure_registry.json`, `docs/methods/inventory/figures_inventory.json` and the card to the same string. Audit Check 11 (M3) enforces registry and inventory parity.
- Your item 5 (the Figure 2.2 caption) and items 13 to 18 above touch the same `plotFooter` calls. Apply them in one pass.

## What changed on our side (already committed)

- **New gate:** `tools/audit_methods_monograph.py`, called by audit Check 11. It covers schema, controlled terms, registry and inventory sync, glossary parity including the `_site` copy, the KMSA/code/emoji leak scan, the bibliography, and chapter freshness. If you edit figure titles, keep the registry, inventory and card in sync, or Check 11 fails.
- **Retracted claims:** the Table 2.3 card and the "Forecast Skill" glossary term no longer claim that zero-skill outlooks are muted (item 1).
- **Expanded glossary:** 84 terms. `data/KE-enso-explorer/glossary.json` must stay identical to `docs/methods/glossary/terms.yml`, and `quarto render` does not copy it into `_site`.
