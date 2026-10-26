# AI Dispatch: Deep Scientific & Mathematical Enrichment of Core Method Cards

**Project:** Kenya ENSO Explorer (`AdaptationAtlas/atlas_notebooks`)  
**Context:** Citable Methods Monograph & Companion Documentation  
**Target Files:**
- `docs/methods/cards/fig_2_1.yml` (Figure 3.1: Empirical Quantiles & Skewness)
- `docs/methods/cards/fig_2_1b.yml` (Figure 3.1B: Consecutive Seasonal Sequences & Standardization)
- `docs/methods/cards/table_2_3.yml` (Table 2.3: Forecast Verification, RPSS & LOOCV Modal Hit Rate)
- `docs/methods/cards/fig_1_2.yml` (Figure 1.2: Economic Valuation Engine & Subcounty Spatial Apportionment)

**Target Schema:** `docs/methods/schemas/method-card.schema.json`  
**Downstream Compiler:** `python3 tools/compile_methods_monograph.py`  
**CI Gate:** `python3 tools/audit_notebook_consistency.py` (Check 11)

---

## 1. Mission Briefing

You are an expert scientific editor, quantitative climatologist, and econometrician. Your task is to perform a deep, peer-review-grade enrichment of four core modular method cards in the Kenya ENSO Explorer documentation system.

The skeleton YAML files already exist in `docs/methods/cards/`. They conform to `docs/methods/schemas/method-card.schema.json`. However, their `scientific_purpose`, `mathematical_formulation.approach`, `mathematical_formulation.rationale`, `mathematical_formulation.equations`, and `assumptions_and_limitations` sections currently contain scaffold text. 

You must replace these placeholder fields with exhaustive, mathematically exact formulations, rigorous literature citations, and clear institutional rationale aligned with project decisions (D40, D43, D53, D62/D63).

---

## 2. Mandatory Scientific & Institutional Constraints

1. **Non-Parametric Empirical Quantiles vs. Gaussian Approximations (Decision D43 & D53)**:
   - East African seasonal precipitation is strongly positively skewed ($\gamma_1 > 1.2$ in arid/semi-arid counties).
   - Under no circumstances may Gaussian assumptions ($\mu \pm 0.43\sigma$) or parametric z-scores be used in mm space for rainfall terciles.
   - Terciles MUST be formulated as empirical sample quantiles (Hyndman & Fan 1996, Type 7) over the **1991–2020 WMO standard normal period** ($P_{33.33}$ and $P_{66.67}$, with extreme deciles $P_{10}$ and $P_{90}$).
2. **Independent Seasonal Standardization for Consecutive Sequences (Decision D53)**:
   - In Figure 3.1B, OND and MAM have drastically different means ($\mu_{\text{OND}} \ne \mu_{\text{MAM}}$) and variances ($\sigma_{\text{OND}} \ne \sigma_{\text{MAM}}$).
   - Sequence classification (Dry/Dry, Dry/Wet, Wet/Wet, Wet/Dry) requires that OND and MAM be standardized independently against their own distinct 1991–2020 seasonal climatologies before applying categorical thresholds ($z \le -0.5$ for Dry, $z \ge +0.5$ for Wet).
3. **Official Verification Skill Protocols (RPSS & LOOCV)**:
   - Ranked Probability Skill Score (RPSS) must be derived step-by-step from Ranked Probability Score (RPS) against climatological reference probabilities ($p_{\text{clim}} = [1/3, 1/3, 1/3]$).
   - Leave-One-Out Cross-Validation (LOOCV) modal hit rate must be formalized mathematically with indicator functions $\mathbb{I}(\cdot)$.
   - Epistemic humility: explicitly document why MAM (Long Rains) exhibits near-zero or negative skill ($\text{RPSS} \le 0$) due to Pacific ENSO decoupling, whereas OND (Short Rains) exhibits high predictability.
4. **Subcounty Economic Valuation & NDMA Beta Governance (Decision D62 & D63)**:
   - Crop Gross Value of Production (VOP) uses constant standardized international gate prices ($\text{Int\$2015}$).
   - Subcounty spatial apportionment distributes county aggregates via high-resolution cropland masks (ESA WorldCover 10m) and rangeland livestock density grids (GLW4).
   - Must explicitly document the Beta Review Edition governance: assets reflect modeled screening estimates pending formal NDMA licensing and are not intended for uncalibrated direct fiscal transfers.
5. **Canonical Institutional Naming (Decision D40)**:
   - Always refer to Kenya's hydrometeorological service as **`Kenya Meteorological Department (KMD)`**. Never use `KMSA` in narrative or documentation text.
6. **Zero Decorative Emojis & Zero Ticket IDs**:
   - Strictly zero decorative emojis (no 🌧️, 📌, ⚠️) in the YAML cards or resulting text.
   - Do not leak internal tracking codes (e.g. `D43`, `KE-22`) in public-facing descriptive prose; refer instead to the scientific rationale and WMO standards.

---

## 3. Detailed Card-by-Card Enrichment Specifications

### Card 1: `docs/methods/cards/fig_2_1.yml` (Figure 3.1: Precipitation Climatology & Empirical Quantiles)
- **Title**: Multi-Decadal Precipitation Climatology & Empirical Tercile Bounds
- **Target Chapter**: `03_precipitation_climatology_and_regimes`
- **Enrichment Deliverables**:
  1. `scientific_purpose`: Multi-paragraph explanation of bimodal climatology in Kenya (MAM Long Rains driven by northward ITCZ crossing; OND Short Rains driven by southward crossing). Explain the vulnerability of pastoral and marginal rainfed agricultural systems to rainfall regime shifts.
  2. `mathematical_formulation.approach`: Full exposition of the Hyndman & Fan (1996) Type 7 empirical quantile algorithm used by DuckDB, Python (`numpy`), and R.
  3. `mathematical_formulation.rationale`: Rigorous proof of why positive skewness ($\gamma_1 > 0$) invalidates symmetric Gaussian bounds: explain that Gaussian $\mu - 0.43\sigma$ creates an artificially elevated dry threshold that overdiagnoses drought, while $\mu + 0.43\sigma$ truncates the true return period of episodic convective deluges.
  4. `mathematical_formulation.equations`:
     - Empirical quantile definition:
       $$\hat{Q}(p) = (1 - \gamma) X_{(j)} + \gamma X_{(j+1)}, \quad j = \lfloor (N - 1)p + 1 \rfloor, \quad \gamma = (N - 1)p + 1 - j$$
     - Tercile lower and upper bounds over 1991–2020:
       $$T_{33} = \hat{Q}_{1991\text{--}2020}(0.3333), \quad T_{67} = \hat{Q}_{1991\text{--}2020}(0.6667)$$
     - Extreme deciles:
       $$D_{10} = \hat{Q}_{1991\text{--}2020}(0.1000), \quad D_{90} = \hat{Q}_{1991\text{--}2020}(0.9000)$$
     - Sample skewness coefficient:
       $$\gamma_1 = \frac{\frac{1}{N}\sum_{i=1}^N (R_i - \bar{R})^3}{\left[\frac{1}{N}\sum_{i=1}^N (R_i - \bar{R})^2\right]^{3/2}}$$
  5. `assumptions_and_limitations`: Document CHIRPS v3 satellite station-blending uncertainties in sparsely gauged arid rangelands, 0.05° spatial grid aggregation, and the discrete treatment of calendar months.
  6. `citations`: Add Funk et al. (2015) for CHIRPS, Hyndman & Fan (1996), and WMO-No. 1203 (2017).

---

### Card 2: `docs/methods/cards/fig_2_1b.yml` (Figure 3.1B: Consecutive Seasonal Sequences)
- **Title**: Consecutive Seasonal Sequences & Multi-Season Drought Persistence
- **Target Chapter**: `03_precipitation_climatology_and_regimes`
- **Enrichment Deliverables**:
  1. `scientific_purpose`: Explain the compounding risk of multi-season failures. A single failed season stresses pasture; two consecutive failed seasons (Dry/Dry) collapse groundwater recharge, decimate maternal livestock herds, deplete household seed stores, and trigger acute food insecurity (IPC Phase 3+).
  2. `mathematical_formulation.approach`: Formalize independent seasonal standardization. OND and MAM distributions differ markedly in variance and seasonality across Kenya. Standardizing them jointly would severely bias classifications towards the season with greater absolute variance.
  3. `mathematical_formulation.rationale`: Derive why seasonal z-scores must be calculated relative to each season's own 1991–2020 parameters ($\mu_{\text{OND}}, \sigma_{\text{OND}}$ vs $\mu_{\text{MAM}}, \sigma_{\text{MAM}}$).
  4. `mathematical_formulation.equations`:
     - Independent seasonal z-scores:
       $$z_{\text{OND}, y} = \frac{R_{\text{OND}, y} - \mu_{\text{OND}(1991\text{--}2020)}}{\sigma_{\text{OND}(1991\text{--}2020)}}, \quad z_{\text{MAM}, y} = \frac{R_{\text{MAM}, y} - \mu_{\text{MAM}(1991\text{--}2020)}}{\sigma_{\text{MAM}(1991\text{--}2020)}}$$
     - Categorical regime assignment ($\tau = \pm 0.5\sigma$):
       $$\text{State}(s) = \begin{cases} \text{Dry} & \text{if } z_s \le -0.5 \\ \text{Wet} & \text{if } z_s \ge +0.5 \\ \text{Normal} & \text{if } -0.5 < z_s < +0.5 \end{cases}$$
     - Bivariate transition pair:
       $$\mathcal{P}_y = (\text{State}(\text{OND}_{y-1}), \text{State}(\text{MAM}_y)) \in \{\text{Dry/Dry}, \text{Dry/Wet}, \text{Wet/Dry}, \text{Wet/Wet}\}$$
     - Drought run length (consecutive seasons with $z_s < 0$ or $z_s \le -0.5$):
       $$L_{\text{drought}} = \max \{ k \mid z_{t-k+1} \le -0.5, \dots, z_t \le -0.5 \}$$
  5. `assumptions_and_limitations`: Document calendar season boundary definitions, lag between rainfall deficit and pastoral pasture response, and independence assumptions.

---

### Card 3: `docs/methods/cards/table_2_3.yml` (Table 2.3: Forecast Skill & Verification Metrics)
- **Title**: Multi-Model Forecast Verification & Categorical Skill Assessment
- **Target Chapter**: `02_climate_teleconnections_and_forecasts`
- **Enrichment Deliverables**:
  1. `scientific_purpose`: Establish rigorous verification standards for subnational probabilistic seasonal forecasts. Ground early warning credibility in empirical historical hindcast performance rather than raw model optimism.
  2. `mathematical_formulation.approach`: Formalize the Ranked Probability Score (RPS) for 3-category forecasts (Below-, Near-, and Above-normal terciles), the climatological reference penalty, and Ranked Probability Skill Score (RPSS). Formalize Leave-One-Out Cross-Validation (LOOCV) modal hit rate.
  3. `mathematical_formulation.rationale`: Explain why RPSS is strictly superior to Brier Score or ROC area for multi-category ordinal forecasts (penalizes forecasts further from the observed category more heavily). Explain seasonal skill disparity: OND Pacific ENSO + IOD forcing produces $\text{RPSS} > 0.35$ in eastern Kenya, whereas MAM exhibits $\text{RPSS} \le 0$ across most counties due to the boreal spring predictability barrier and internal atmospheric chaos.
  4. `mathematical_formulation.equations`:
     - Cumulative forecast and observation vectors for $K=3$ ordered categories:
       $$P_m = \sum_{k=1}^m p_k, \quad O_m = \sum_{k=1}^m o_k, \quad m \in \{1, 2, 3\}$$
     - Ranked Probability Score:
       $$\text{RPS} = \sum_{m=1}^{K-1} (P_m - O_m)^2$$
     - Ranked Probability Skill Score relative to climatology ($p_{\text{clim}} = [1/3, 1/3, 1/3]$):
       $$\text{RPSS} = 1 - \frac{\overline{\text{RPS}}_{\text{forecast}}}{\overline{\text{RPS}}_{\text{climatology}}}$$
     - Leave-One-Out Modal Hit Rate:
       $$\text{HR}_{\text{modal}} = \frac{1}{N}\sum_{y=1}^N \mathbb{I}\left(\arg\max_{k} p_{y,k}^{(-y)} == \arg\max_{k} o_{y,k}\right) \times 100\%$$
  5. `assumptions_and_limitations`: Small verification sample size ($N \approx 40$ years for satellite era hindcasts), equal weighting of climatological terciles, and lead-time degradation.
  6. `citations`: Epstein (1969), Murphy (1971), Wilks (2011), and Jolliffe & Stephenson (2012).

---

### Card 4: `docs/methods/cards/fig_1_2.yml` (Figure 1.2: Economic Valuation & Spatial Weighting)
- **Title**: Subnational Agricultural Capital Valuation & Subcounty Spatial Apportionment
- **Target Chapter**: `05_agricultural_and_livestock_valuation`
- **Enrichment Deliverables**:
  1. `scientific_purpose`: Quantify total agricultural assets and capital at risk from climate extremes at county and sub-county resolution. Differentiate between annual crop harvest value and permanent reproductive livestock herd capital.
  2. `mathematical_formulation.approach`: Multi-tier valuation integrating KNBS National Agriculture Production Report (NAPR 2024/2025) statistics, MapSPAM physical production volumes, FAOSTAT constant gate prices ($\text{Int\$2015}$), and Gridded Livestock of the World (GLW4) herd capital replacement estimates.
  3. `mathematical_formulation.rationale`: Detail why constant standardized prices ($\text{Int\$2015}$) are essential to isolate physical yield/biomass risk from inflationary price spikes. Formalize the subcounty spatial disaggregation weighting engine ($w_{sc}$) using 10m ESA WorldCover cropland masks and rangeland grazing densities.
  4. `mathematical_formulation.equations`:
     - County Crop Value of Production (VOP):
       $$\text{VOP}_{\text{crop}, c} = \sum_{i=1}^I Q_{c, i} \cdot P_i^{\text{Int\$2015}}$$
     - County Livestock Herd Replacement Capital:
       $$V_{\text{livestock}, c} = \sum_{j=1}^J H_{c, j} \cdot C_j^{\text{replacement}}$$
     - Subcounty Spatial Apportionment Weights:
       $$w_{sc} = \alpha \left(\frac{A_{\text{crop}, sc}}{\sum_{k \in c} A_{\text{crop}, k}}\right) + (1 - \alpha) \left(\frac{H_{\text{TLU}, sc}}{\sum_{k \in c} H_{\text{TLU}, k}}\right), \quad \sum_{sc \in c} w_{sc} = 1.0$$
     - Subcounty Apportioned Asset Value:
       $$V_{sc} = w_{sc} \cdot V_c$$
  5. `assumptions_and_limitations`: Document statutory limitations under National Drought Management Authority (NDMA) Beta review governance: asset figures represent macro-level exposure screening values; spatial auxiliary masks (cropland and TLU) carry classification errors in heterogeneous pastoral ecotones.
  6. `citations`: Wood-Sichra et al. (2016) MapSPAM, Gilbert et al. (2018) GLW4, and KNBS NAPR (2024).

---

## 4. Execution & Validation Workflow

Once you have drafted the enriched YAML content for the four cards:
1. Ensure all YAML fields match `docs/methods/schemas/method-card.schema.json`.
2. Run validation:
   ```bash
   python3 tools/scaffold_method_card.py --validate
   ```
3. Re-compile the monograph chapters:
   ```bash
   python3 tools/compile_methods_monograph.py
   ```
4. Verify the 11-point project consistency gate:
   ```bash
   python3 tools/audit_notebook_consistency.py
   ```
   *(Must exit with code 0 and display `AUDIT PASSED: 11/11 consistency gates verified`)*.
5. Re-render the Quarto book to verify LaTeX/PDF and HTML compilation:
   ```bash
   quarto render docs/methods/
   ```
6. Bump the build number using `python3 tools/bump_version_build.py --auto-build`.

---
*End of Dispatch.*
