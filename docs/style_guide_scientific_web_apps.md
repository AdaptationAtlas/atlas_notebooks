# Scientific & Policy Web Tool Design System
**Derived from the CGIAR Cattle GHG Uncertainty Calculator (`cattle-ghg-uncertainty`)**

---

## 1. Executive Philosophy: "Scientific Dignity over AI Gimmicks"

Modern scientific, policy, and decision-support web applications frequently suffer from two pervasive visual failure modes:
1. **"AI Box" Syndrome:** Fluorescent purple/cyan neon gradients, frosted-glass borders, pulsating glow animations, and generic "AI Insight" cards that feel like marketing pitch decks rather than peer-reviewed instruments.
2. **Emoji Saturation:** Cluttered interfaces littered with 🤖, 🚀, 💡, 🔥, 📊, 📈, and ✨ across navigation tabs, headers, and buttons, destroying institutional authority and making tools look toy-like.

The **CGIAR Cattle GHG Uncertainty Calculator** (`cattle-ghg-uncertainty`) provides a gold standard for institutional tools:
* **Organic, tactile, stationery-inspired palette:** Warm parchment surfaces, deep forest greens, subtle warm-grey borders, and crisp white cards.
* **Typographic hierarchy with purposeful duality:** A humanist sans-serif (`DM Sans`) for clear prose and guidance, paired with an engineering monospace (`JetBrains Mono`) for code, numbers, formulas, and data.
* **Authoritative, action-oriented callouts:** Functional, flat callout banners with strong left-accent borders (`border-left: 4px solid ...`) instead of floating glowing containers.
* **Semantic SVG/FontAwesome iconography:** Functional, single-color icons used sparingly for navigation and status, with zero emojis.
* **Transparent, unhyped utility:** Even when AI is present (e.g., the in-app AI Translator), it is framed as a draft assistant requiring user validation, not a novelty robot.

---

## 2. Design Tokens & Color Palette

### 2.1 CSS Custom Properties
```css
:root {
  /* Brand & Primary Actions */
  --primary:         #2D6A4F; /* Deep forest green: primary brand, buttons, active states */
  --primary-dark:    #1B4332; /* Deep pine: navbar header, active hover, dark accents */
  --primary-light:   #40916C; /* Moss green: button hover, secondary accents */

  /* Neutral Backgrounds & Surfaces */
  --bg-app:          #F7F5F0; /* Warm parchment: base canvas, page background */
  --bg-card:         #FFFFFF; /* Pure white: card tiles, modal surfaces, form inputs */
  --bg-subtle:       #EDEAE3; /* Darker parchment: table striping, disabled inputs */
  --border-color:    #E0DDD5; /* Warm stone grey: card outlines, table dividers */
  --border-light:    #ECEAE3; /* Hairline dividers */

  /* Semantic Tints (Left-border Accents & Notification Backgrounds) */
  --accent-mint-bg:  #D8F3DC; /* Information / Instruction callout background */
  --accent-mint-sub: #B7E4C7; /* Active tab border / pill background */
  --accent-amber-bg: #FFF8E1; /* Warning / QA flag background */
  --accent-amber-brd:#FFE082; /* Warning border */
  --accent-amber-bar:#FF6F00; /* Warning left-border accent */
  --accent-red-bg:   #FDF0F0; /* Error background */
  --accent-red-bar:  #C1121F; /* Error left-border accent & destructive text */

  /* Typography Colors */
  --text-main:       #1A1A1A; /* Charcoal: primary headings, body copy, active text */
  --text-muted:      #6B6B6B; /* Slate grey: subtitles, captions, secondary labels */
  --text-inverse:    #FFFFFF; /* White: text over dark brand banners */

  /* Geometry & Elevation */
  --radius-card:     12px;
  --radius-btn:      8px;
  --radius-pill:     24px;
  --shadow-card:     0 2px 8px rgba(0, 0, 0, 0.04);
  --shadow-hover:    0 4px 12px rgba(45, 106, 79, 0.15);
  --shadow-sticky:   0 2px 8px rgba(0, 0, 0, 0.10);
}
```

### 2.2 Palette Rationale
* **Base Canvas (`#F7F5F0`):** Replaces harsh stark-white screens and cold bluish `#f8fafc` grays with a natural, warm off-white parchment. It evokes physical publications and reduces eye fatigue during long analytical sessions.
* **Primary Forest (`#2D6A4F` & `#1B4332`):** Conveys ecological grounding, empirical stability, and intergovernmental credibility (IPCC / CGIAR / UN standards).
* **Warm Amber (`#FFF8E1` / `#FF6F00`):** Soft, non-alarmist warning tint for caveats, methodological limitations, and required inputs.

---

## 3. Typography Architecture

The design relies on two distinct font families from Google Fonts:
1. **Primary UI & Text:** `DM Sans` (Weights: 400, 500, 700)
2. **Numbers, Codes, Formulas & Logs:** `JetBrains Mono` (Weights: 400, 600)

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;1,9..40,400..700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
```

### 3.1 Typographic Scale & Usage

| Level | Size | Weight | Line Height | Family | Application |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **App Title** | `1.65rem` (`26px`) | 700 | 1.2 | `DM Sans` | Main banner header |
| **Section Title** | `1.25rem` (`20px`) | 700 | 1.3 | `DM Sans` | Major workflow section / tab header |
| **Card Header** | `1.05rem` (`17px`) | 600 | 1.35 | `DM Sans` | Container and panel titles |
| **Body Text** | `0.92rem` (`14.7px`)| 400 | 1.5 | `DM Sans` | Explanatory text, guidance notes, descriptions |
| **Control Labels**| `0.85rem` (`13.6px`)| 600 | 1.2 | `DM Sans` | Input labels, radio choices, dropdown titles |
| **Table Data** | `0.85rem` (`13.6px`)| 400 / 500 | 1.4 | `DM Sans` / `JetBrains Mono` | Cell values and row labels |
| **Captions / Footnotes** | `0.78rem` (`12.5px`)| 400 | 1.45 | `DM Sans` | Methodological footnotes, data sources, disclaimer |
| **Code / Math / Logs** | `0.82rem` (`13px`) | 500 | 1.4 | `JetBrains Mono` | Variable names (`pct_pregnant`, `CH4`), formulas, terminal logs |

---

## 4. Header & Navigation Architecture

The navigation pattern is one of the most distinctive and functional elements of the tool: a **two-tiered stacked header** that sticks to the top of the viewport and collapses gracefully on scroll.

### 4.1 Structure
* **Top Banner:** High-contrast gradient background (`linear-gradient(135deg, #1B4332 0%, #2D6A4F 100%)`). Centered title, institutional subtitle, and right-aligned language or status controls.
* **Bottom Tab Bar:** Full-width container with dark translucent background (`rgba(0,0,0,0.18)`), horizontally centering all tab steps. Active tabs feature a crisp bottom bar (`border-bottom: 3px solid #95D5B2`).

### 4.2 Compacting on Scroll (Hysteresis)
To prevent taking up excessive vertical screen real estate when users read long tables or charts, the header automatically collapses past 160px of scroll, and expands when returning above 40px:

```css
/* Sticky Header */
.navbar {
  position: sticky;
  top: 0;
  z-index: 1030;
  box-shadow: var(--shadow-sticky);
  flex-direction: column !important;
  padding: 0 !important;
  background: linear-gradient(135deg, #1B4332 0%, #2D6A4F 100%) !important;
}

.app-title-block {
  width: 100%;
  padding: 20px 16px 10px;
  text-align: center;
  transition: padding 0.15s ease;
}

.app-title {
  color: #FFFFFF;
  font-size: 1.65rem;
  font-weight: 700;
  letter-spacing: 0.3px;
  line-height: 1.2;
}

.app-subtitle {
  color: rgba(255, 255, 255, 0.82);
  font-size: 0.82rem;
  font-weight: 400;
  margin-top: 4px;
}

/* Compact State */
.navbar-compact .app-title-block {
  padding: 6px 16px 4px;
}
.navbar-compact .app-title {
  font-size: 1.05rem;
}
.navbar-compact .app-subtitle {
  display: none;
}

/* Navigation Tabs */
.navbar-nav {
  width: 100% !important;
  justify-content: center !important;
  background: rgba(0, 0, 0, 0.18);
  flex-wrap: wrap;
  padding: 0 !important;
}

.navbar-nav .nav-link {
  color: rgba(255, 255, 255, 0.85) !important;
  font-size: 0.90rem;
  font-weight: 500;
  padding: 10px 18px !important;
  border-bottom: 3px solid transparent;
  transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.navbar-nav .nav-link:hover {
  color: #FFFFFF !important;
  background: rgba(255, 255, 255, 0.06);
}

.navbar-nav .nav-link.active {
  color: #FFFFFF !important;
  background: rgba(255, 255, 255, 0.08);
  border-bottom-color: #95D5B2;
}
```

```javascript
// Robust scroll compaction with hysteresis (prevents jitter)
var _navCompact = false;
window.addEventListener('scroll', function() {
  var nb = document.querySelector('.navbar');
  if (!nb) return;
  var y = window.scrollY;
  if (!_navCompact && y > 160) {
    _navCompact = true;
    nb.classList.add('navbar-compact');
  } else if (_navCompact && y < 40) {
    _navCompact = false;
    nb.classList.remove('navbar-compact');
  }
}, { passive: true });
```

---

## 5. Component Blueprints

### 5.1 Content Cards (`.card`)
Cards are the standard canvas containers. They have zero neon borders and zero excessive drop shadows.
```css
.card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 1.25rem;
  margin-bottom: 1.25rem;
}

.card-title {
  color: var(--primary);
  font-size: 1.05rem;
  font-weight: 700;
  margin-bottom: 0.75rem;
}
```

### 5.2 Methodological & Workflow Banners (Replacement for "AI Boxes")
Instead of AI summary cards with robot icons, use structured semantic panels with a solid left accent border:

#### A. Instructional Callout (Mint)
Used for step-by-step guidance, instructions, and standard workflows.
```html
<div class="info-panel info-panel-mint">
  <strong>What to do:</strong> Select an example country dataset from the dropdown, or upload your own data using the Excel template. Check the validation panel below before proceeding to uncertainty simulation.
</div>
```
```css
.info-panel {
  border-radius: 8px;
  padding: 14px 18px;
  margin-bottom: 1rem;
  font-size: 0.90rem;
  line-height: 1.5;
  color: #1B4332;
}

.info-panel-mint {
  background: var(--accent-mint-bg);
  border-left: 4px solid var(--primary);
}
```

#### B. Advisory / Prerequisite Warning (Amber)
Used for mandatory inputs, data warnings, and IPCC default notices.
```html
<div class="info-panel info-panel-amber">
  <strong>▲ Selection required:</strong> Pick Single year or Trend before moving on. The Run Simulation button will remain blocked until a mode is chosen.
</div>
```
```css
.info-panel-amber {
  background: var(--accent-amber-bg);
  border: 1px solid var(--accent-amber-brd);
  border-left: 4px solid var(--accent-amber-bar);
  color: #5D4037;
}
```

#### C. Validation Error (Crimson)
Used for missing required fields, unit conversion errors, or constraint violations.
```html
<div class="info-panel info-panel-danger">
  <strong>✕ Validation issue:</strong> 2 cattle sub-categories have negative headcount values on rows 14 and 18.
</div>
```
```css
.info-panel-danger {
  background: var(--accent-red-bg);
  border-left: 4px solid var(--danger);
  color: var(--danger);
}
```

### 5.3 Video & Tutorial Pills
Clean, minimalist pills used to link directly to brief walkthroughs:
```html
<a href="#walkthrough" class="walkthrough-pill">
  <span class="walkthrough-icon">▶</span> Watch this tab explained (4 min)
</a>
```
```css
.walkthrough-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #FFFFFF;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-pill);
  padding: 6px 14px;
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--text-main);
  text-decoration: none;
  transition: all 0.15s ease;
  margin-bottom: 1rem;
}

.walkthrough-pill:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: #F0FDF4;
}

.walkthrough-icon {
  color: var(--primary);
  font-size: 0.72rem;
}
```

### 5.4 Primary Action & Simulation Buttons
High-contrast, bold buttons designed to indicate significant computational execution without flashy animation:
```html
<button class="run-btn">
  Run Monte Carlo Simulation (10,000 runs)
</button>
```
```css
.run-btn {
  font-family: 'DM Sans', sans-serif;
  font-size: 1.05rem;
  font-weight: 600;
  padding: 12px 28px;
  background: var(--primary);
  border: none;
  color: #FFFFFF;
  border-radius: var(--radius-btn);
  box-shadow: 0 4px 12px rgba(45, 106, 79, 0.25);
  cursor: pointer;
  transition: all 0.2s ease;
}

.run-btn:hover {
  background: var(--primary-light);
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(45, 106, 79, 0.35);
}

.run-btn:active {
  transform: translateY(0);
}
```

### 5.5 Scientific Tables
Data tables should emphasize clarity, high contrast, and dense legibility:
```css
table.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  margin-top: 0.5rem;
}

table.data-table th {
  background: #F0EDE5;
  color: var(--text-main);
  font-weight: 600;
  text-align: left;
  padding: 8px 12px;
  border-bottom: 2px solid var(--border-color);
}

table.data-table td {
  padding: 8px 12px;
  border-bottom: 1px solid var(--border-color);
  color: var(--text-main);
}

table.data-table tr:hover td {
  background: #F4F2EC;
}

/* Monospace alignment for quantitative columns */
table.data-table td.num,
table.data-table th.num {
  font-family: 'JetBrains Mono', monospace;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
```

### 5.6 Technical Logs (Terminal Container)
When presenting simulation runs, DuckDB queries, or solver outputs:
```html
<div class="simulation-log">
  Country X (hypothetical dairy smallholder) example data loaded: 12 parameters, 4 MMS types.
  Seed: 42 | Iterations: 10,000 | Engine: Monte Carlo Tier 2
</div>
```
```css
.simulation-log {
  background: #EDEAE3;
  border: 1px solid var(--border-color);
  border-radius: 6px;
  padding: 12px 14px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.82rem;
  line-height: 1.5;
  color: #2D3748;
  white-space: pre-wrap;
}
```

---

## 6. The "No AI Boxes & No Emojis" Ruleset

| Prohibited Anti-Pattern | Reason for Prohibition | Institutional Replacement |
| :--- | :--- | :--- |
| **Pulsating neon / glowing borders** (`box-shadow: 0 0 15px #a855f7`) | Looks like a consumer tech demo; distracts from empirical data. | Solid, flat 1px borders (`#E0DDD5`) with a 4px left-color accent bar. |
| **Emoji prefixes in headers** (`📊 Results`, `🚀 Simulate`, `🔥 Trending`) | Degrades peer-reviewed and intergovernmental credibility. | Professional, single-color SVG/FontAwesome icons (`fa-chart-line`, `fa-play`, `fa-database`) or plain clean text. |
| **"AI Copilot / Genie" Persona** ("*Hello! I am your AI assistant! Let's explore climate data!*") | Condescending and obscures deterministic calculation methodologies. | Objective, functional task description: *"AI Translator: Convert raw tabular inventory files into IPCC Tier 2 reporting schemas."* |
| **Sparkle icons (`✨`, `🪄`)** | Implies inscrutable magic rather than transparent scientific equations. | Document or utility icons: `fa-file-excel`, `fa-sliders`, `fa-calculator`. |
| **Pure `#000000` text on `#FFFFFF`** | Creates harsh contrast vibration and digital glare. | Deep charcoal (`#1A1A1A`) over warm natural canvas (`#F7F5F0`). |
| **Vague marketing metrics** ("*99% Smart AI Accuracy*") | Scientifically meaningless and unverifiable. | Exact statistical definitions: *"Monte Carlo (Approach 2, 10,000 draws), 95% Confidence Interval, half-width MoE ±4.2%."* |

---

## 7. How to Gracefully Integrate AI When Needed

The `cattle-ghg-uncertainty` application includes a real, sophisticated AI capability (the AI Workbook Translator running Claude Opus under the hood to map non-standard national datasets into IPCC tables). Notice how it maintains dignity:

1. **Clear Epistemic Boundary:**
   > *"The AI is a draft assistant, not a verified source. Spot-check populations, body weights, milk yields, and unit conversions against your original records before submitting."*
2. **Deterministic Follow-up:**
   The output of the AI is not a subjective chat response—it is a verifiable, downloadable `.xlsx` workbook that is immediately loaded into strict validation checks.
3. **Transparent Progress Metrics:**
   During processing, the UI reports exact technical elapsed time and character counters:
   `14s elapsed · 8,420 chars received`
   rather than whimsical messages like *"Brewing your insights..."* or *"Summoning the AI wizards..."*.

---

## 8. Summary Checklist for Codebases & Notebooks

- [ ] Canvas background is warm parchment (`#F7F5F0`), not clinical pure white.
- [ ] Primary accents are earthy forest greens (`#2D6A4F`, `#1B4332`), not neon tech-purple or cyan.
- [ ] Font pairing is `DM Sans` (UI/copy) + `JetBrains Mono` (numbers, codes, logs).
- [ ] Navigation header is stacked (title banner on top, tab list below), collapsing smoothly on scroll.
- [ ] All informational alerts use flat color cards with a 4px left bar (`.info-panel`), never glowing gradients.
- [ ] Exactly zero emojis are used in headers, badges, or buttons.
- [ ] Quantitative data uses `font-variant-numeric: tabular-nums` and monospace styling.
- [ ] AI features are described objectively as analytical tools with explicit instructions to verify outputs.
