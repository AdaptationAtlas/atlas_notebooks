#!/usr/bin/env python3
"""
Automated 12-Point Design, Scientific, Data & Execution Consistency Audit
for the Kenya ENSO Explorer (notebooks/KE-enso-explorer/notebook_v3.qmd).

Enforces consolidated rules from AGENTS.md and Decision D64:
  1. 6-Point Version & Build Synchronization
  2. D58 Strict Prohibition on Gates Foundation Visual Logos
  3. D59 Year Range Dual-Handle Bar Slider Lock
  4. Zero Decorative Emojis
  5. Canonical Institutional Naming (KMD, zero KMSA)
  6. Zero Leaked Internal Ticket / Decision Codes in User-Facing HTML
  7. D64 Unified Single Methodology Fold per Card & Zero Header Provenance Clutter
  8. Provenance Drawer Key Resolution Completeness
  9. D60 Dynamic Semantic Span Coverage
 10. D61 Lazy Tab Query Gating & D63 Valuation Engine Beta Governance
 11. Methods Monograph Integrity (delegates to tools/audit_methods_monograph.py)
 12. County / Kenya Scope Declaration Audit (tab-panes, main tabs, sub-nav, figure cards)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_QMD_PATH = ROOT / "notebooks" / "KE-enso-explorer" / "notebook_v3.qmd"
RELEASE_JSON_PATH = ROOT / "data" / "KE-enso-explorer" / "release.json"
PROVENANCE_JSON_PATH = ROOT / "data" / "KE-enso-explorer" / "provenance.json"
PROVENANCE_JS_PATH = ROOT / "helpers" / "provenanceDrawer.js"
CHANGELOG_PATH = ROOT / "CHANGELOG.md"


def strip_ojs_and_comments(qmd_text: str) -> list[tuple[int, str]]:
    """Return (line_number, line) for lines outside {ojs} fences, <script>, <style>, and HTML comments."""
    lines = qmd_text.splitlines()
    out: list[tuple[int, str]] = []
    in_ojs = False
    in_script = False
    in_style = False
    in_comment = False
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```{ojs}") or stripped.startswith("```{python"):
            in_ojs = True
            continue
        if in_ojs and stripped == "```":
            in_ojs = False
            continue
        if "<script" in stripped:
            in_script = True
        if "</script>" in stripped:
            in_script = False
            continue
        if "<style" in stripped:
            in_style = True
        if "</style>" in stripped:
            in_style = False
            continue
        if in_comment:
            if "-->" in stripped:
                in_comment = False
            continue
        if "<!--" in stripped:
            if "-->" not in stripped:
                in_comment = True
                continue
            line = re.sub(r"<!--.*?-->", "", line)
        if not in_ojs and not in_script and not in_style:
            out.append((idx, line))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="12-point consistency audit for Kenya ENSO Explorer.")
    parser.add_argument(
        "--qmd",
        type=Path,
        default=DEFAULT_QMD_PATH,
        help="Path to notebook_v3.qmd (or a temporary copy for negative testing).",
    )
    args = parser.parse_args(argv)
    qmd_path = args.qmd.resolve()

    failures: list[str] = []
    passed_checks: list[str] = []

    if not qmd_path.exists():
        print(f"CRITICAL: Missing {qmd_path}", file=sys.stderr)
        return 1

    qmd = qmd_path.read_text(encoding="utf-8")
    release = json.loads(RELEASE_JSON_PATH.read_text(encoding="utf-8"))
    prov = json.loads(PROVENANCE_JSON_PATH.read_text(encoding="utf-8"))
    prov_js = PROVENANCE_JS_PATH.read_text(encoding="utf-8")
    changelog = CHANGELOG_PATH.read_text(encoding="utf-8")

    # -------------------------------------------------------------------------
    # Check 1: 6-Point Version & Build Synchronization
    # -------------------------------------------------------------------------
    ver = release.get("version", "")
    ver_disp = release.get("versionDisplay", "")
    build = str(release.get("build", ""))
    active_entries = [
        v for v in release.get("availableVersions", []) if v.get("status") == "active"
    ]
    c1_errors = []
    if ver_disp != f"v{ver}":
        c1_errors.append(f"release.json versionDisplay ({ver_disp}) != v{ver}")
    if len(active_entries) != 1:
        c1_errors.append(f"release.json must have exactly 1 active entry, found {len(active_entries)}")
    else:
        ae = active_entries[0]
        if ae.get("version") not in (ver, f"v{ver}") or str(ae.get("build")) != build:
            c1_errors.append(
                f"release.json active entry ({ae.get('version')}, {ae.get('build')}) != (v{ver}, {build})"
            )
        ver_parts = ver.split(".")
        expected_id = f"v{ver_parts[0]}.{ver_parts[1]}" if len(ver_parts) >= 2 else f"v{ver}"
        if ae.get("id") != expected_id:
            c1_errors.append(
                f"release.json active entry id ({ae.get('id')}) != {expected_id}"
            )
        if not str(ae.get("label", "")).startswith(f"v{ver}"):
            c1_errors.append(
                f"release.json active entry label ({ae.get('label')}) does not start with v{ver}"
            )

    expected_snippets = [
        (f'title="Click to view Version History &amp; What\'s New">v{ver}</span>', "Hero #heroVersionBadge"),
        (f'title="Build Identifier">build {build}</span>', "Hero #heroBuildBadge"),
        (f'<option value="notebook_v3.html" selected style="background: #0f172a; color: #ffffff;">v{ver}', "#versionSwitcher selected option"),
        (f'<span>Version {ver} (<span id="sec0BuildText">build {build}</span>)</span>', "Section 0 citation version & build"),
        (f"Release v{ver} &bull; CDH Schema v0.3.0", "Section 6.1 methodology badge"),
        (f"<code>data/KE-enso-explorer/release.json</code> (v{ver} release manifest)", "Section 6 pipeline specification line"),
        (f'Release v{ver} &bull; <span id="footerBuildText">build {build}</span>', "Global footer colophon"),
        (f'const releaseVersion = releaseMeta?.versionDisplay || "v{ver}";', "OJS fallback version"),
        (f'const releaseBuild = releaseMeta?.build ? `build ${{releaseMeta.build}}` : "build {build}";', "OJS fallback build"),
    ]
    for snippet, label in expected_snippets:
        if snippet not in qmd:
            c1_errors.append(f"Missing synchronized {label}: expected `{snippet}`")

    if f"[{ver}]" not in changelog and build not in changelog:
        c1_errors.append(f"CHANGELOG.md missing version [{ver}] or build {build}")

    if c1_errors:
        failures.extend([f"[Check 1: Version/Build Sync] {e}" for e in c1_errors])
    else:
        passed_checks.append(f"Check 1: 6-Point Version/Build Sync verified (v{ver}, build {build})")

    # -------------------------------------------------------------------------
    # Check 2: D58 Gates Foundation Visual Logo Prohibition
    # -------------------------------------------------------------------------
    if re.search(r"gates[-_]?foundation[-_]?logo|gates[-_]?logo\.(svg|png|jpg)", qmd, re.IGNORECASE):
        failures.append("[Check 2: D58 Gates Logo] Prohibited Gates Foundation logo reference found in notebook_v3.qmd")
    else:
        passed_checks.append("Check 2: D58 Gates Foundation visual logo prohibition verified (0 occurrences)")

    # -------------------------------------------------------------------------
    # Check 3: D59 Year Range Dual-Handle Bar Slider Lock
    # -------------------------------------------------------------------------
    dual_slider_count = len(re.findall(r"dualRangeSlider\s*\(", qmd))
    if dual_slider_count < 4:
        failures.append(f"[Check 3: D59 Year Slider] Expected >= 4 dualRangeSlider() instances, found {dual_slider_count}")
    else:
        passed_checks.append(f"Check 3: D59 dualRangeSlider rule lock verified ({dual_slider_count} instances)")

    # -------------------------------------------------------------------------
    # Check 4: Zero Decorative Emojis (notebook_v3.qmd + release.json + provenance.json)
    # -------------------------------------------------------------------------
    rel_raw = RELEASE_JSON_PATH.read_text(encoding="utf-8")
    prov_raw = PROVENANCE_JSON_PATH.read_text(encoding="utf-8")
    decorative_emojis = re.findall(r"[\U0001F300-\U0001FAFF\u2728]", qmd + rel_raw + prov_raw)
    if decorative_emojis:
        failures.append(f"[Check 4: Zero Emojis] Found decorative emojis in notebook_v3.qmd/release.json/provenance.json: {set(decorative_emojis)}")
    else:
        passed_checks.append("Check 4: Zero decorative emojis verified across notebook_v3.qmd, release.json & provenance.json")

    # -------------------------------------------------------------------------
    # Check 5: Canonical Institutional Naming (KMD vs KMSA) & CHIRPS v3
    # -------------------------------------------------------------------------
    kmsa_matches = re.findall(r"\bKMSA\b", qmd + rel_raw + prov_raw)
    chirps_v2_matches = re.findall(r"CHIRPS\s+v2(?:\.0)?", qmd + rel_raw + prov_raw)
    if kmsa_matches:
        failures.append(f"[Check 5: Canonical KMD] Found {len(kmsa_matches)} occurrences of non-canonical 'KMSA'")
    if chirps_v2_matches:
        failures.append(f"[Check 5: Canonical CHIRPS v3] Found {len(chirps_v2_matches)} occurrences of legacy 'CHIRPS v2.0'")
    if "Array.isArray(countyRainClim)" in qmd:
        failures.append("[Check 5: Climatology Contract] Found broken `Array.isArray(countyRainClim)` lookup (countyRainClim is an object)")
    if not kmsa_matches and not chirps_v2_matches and "Array.isArray(countyRainClim)" not in qmd:
        passed_checks.append("Check 5: Canonical KMD naming, CHIRPS v3 citations, and countyRainClim contract verified")

    # -------------------------------------------------------------------------
    # Check 6: Zero Leaked Internal Ticket / Decision Codes in User-Facing HTML
    # -------------------------------------------------------------------------
    leaked_codes = []
    leak_regex = re.compile(r"(\bDecision\s+D\d+\b|\(D\d{2}\)|\bKE-\d{2}\b|\bV2-\d{2}\b|\bENSO-V3-\d+\b)")
    for line_no, line in strip_ojs_and_comments(qmd):
        if "<!--" in line and "-->" in line:
            line = re.sub(r"<!--.*?-->", "", line)
        m = leak_regex.search(line)
        if m:
            leaked_codes.append(f"L{line_no}: {m.group(0)} -> {line.strip()[:90]}")
    # Also check OJS HTML strings for leaked ticket codes like V2-75 or (Decision D63)
    for idx, line in enumerate(qmd.splitlines(), start=1):
        if "<!--" in line or line.strip().startswith("//") or line.strip().startswith("*"):
            continue
        if re.search(r"(Tracked as <b>V2-\d+|See <b>V2-\d+|\(Decision D\d+\)|Project Rule D1 Notice)", line):
            leaked_codes.append(f"L{idx} (OJS template): {line.strip()[:90]}")

    if leaked_codes:
        for lc in leaked_codes:
            failures.append(f"[Check 6: Leaked Ticket/Decision Code] {lc}")
    else:
        passed_checks.append("Check 6: Zero leaked internal ticket/decision codes in user-facing HTML")

    # -------------------------------------------------------------------------
    # Check 7: D64 Unified Single Methodology Fold per Card & Zero Header Clutter
    # -------------------------------------------------------------------------
    c7_errors = []
    if '<summary>About this plot (data & methodology)</summary>' in qmd:
        c7_errors.append("Found legacy duplicate `<summary>About this plot (data & methodology)</summary>` in plotFooter")
    if "plot-about-summary-banner" not in qmd:
        c7_errors.append("Missing unified `.plot-about-summary-banner` injection in plotFooter")

    # Check Section 1-4 figure cards for `<details class="enso-more-details"` and zero header `.provenance-link-btn`
    lines = qmd.splitlines()
    for i, line in enumerate(lines):
        if '<div class="enso-figure-header">' in line:
            header_block = "\n".join(lines[i : min(i + 28, len(lines))])
            # Find closing of header
            if "provenance-link-btn" in header_block:
                c7_errors.append(f"L{i+1}: Found redundant `.provenance-link-btn` inside `.enso-figure-header`")

    # Verify key static cards have enso-more-details
    for card_id in ["section-mam-teleconnection", "section-table-2-2", "section-kmd-advisories", "section-table-2-3", "section-hazard-summary", "section-phase-response-card"]:
        pos = qmd.find(f'id="{card_id}"')
        if pos == -1:
            c7_errors.append(f"Card #{card_id} not found")
        else:
            snippet = qmd[pos : pos + 25000]
            if 'class="enso-more-details' not in snippet:
                c7_errors.append(f"Card #{card_id} is missing `<details class=\"enso-more-details\">`")

    if c7_errors:
        failures.extend([f"[Check 7: D64 Unified Card Fold] {e}" for e in c7_errors])
    else:
        passed_checks.append("Check 7: D64 Unified single methodology fold per card & clean card headers verified")

    # -------------------------------------------------------------------------
    # Check 8: Provenance Drawer Key Resolution Completeness
    # -------------------------------------------------------------------------
    known_keys = (
        set(prov.get("datasets", {}).keys())
        | set(prov.get("aliases", {}).keys())
        | {e["key"] for e in prov.get("entries", []) if isinstance(e, dict) and "key" in e}
    )
    # Also include synthetic keys handled in provenanceDrawer.js (e.g., release_meta, reliefweb)
    for syn_match in re.finditer(r"key\s*===\s*['\"]([a-zA-Z0-9_-]+)['\"]", prov_js):
        known_keys.add(syn_match.group(1))
    called_keys = set(re.findall(r"openMethodDrawer\(\s*['\"]([a-zA-Z0-9_-]+)['\"]\s*\)", qmd))
    missing_keys = sorted(called_keys - known_keys)
    invalid_prov = [e.get("key") for e in prov.get("entries", []) if isinstance(e, dict) and e.get("state") == "invalid"]
    if missing_keys or invalid_prov:
        if missing_keys:
            failures.append(f"[Check 8: Provenance Keys] Unresolved openMethodDrawer keys: {missing_keys}")
        if invalid_prov:
            failures.append(f"[Check 8: Provenance State] Invalid state entries in provenance.json: {invalid_prov}")
    else:
        passed_checks.append(f"Check 8: All {len(called_keys)} openMethodDrawer() keys and provenance states resolve cleanly")

    # -------------------------------------------------------------------------
    # Check 9: D60 Dynamic Semantic Span Coverage
    # -------------------------------------------------------------------------
    required_spans = [
        "sec3-chirps-span",
        "fig31b-seq-span",
        "fig35-gfm-span",
        "fig41-hs-span",
        "hs-county-era-span",
        "fig43-coverage-txt",
        "prices-year-span",
        "tot-pairs-txt",
        "tot-years-txt",
        "xbt-year-span",
        "fig46-rw-span",
        "napr-year-span",
        "trade-macro-span",
        "trade-partner-span",
        "trade-basket-span",
        "fx-year-span",
    ]
    missing_spans = [s for s in required_spans if s not in qmd]
    if missing_spans:
        failures.append(f"[Check 9: D60 Dynamic Spans] Missing semantic span classes: {missing_spans}")
    else:
        passed_checks.append(f"Check 9: All {len(required_spans)} D60 dynamic semantic span families present")

    # -------------------------------------------------------------------------
    # Check 10: D61 Lazy Tab Gating & D63 Valuation Beta Governance
    # -------------------------------------------------------------------------
    c10_errors = []
    if 'id="valBetaBanner"' not in qmd:
        c10_errors.append("Missing #valBetaBanner in Section 1.2")
    if 'isTabVisited("tab-profile")' not in qmd:
        c10_errors.append('Missing isTabVisited("tab-profile") lazy gate')
    # Check rainPanel marginRight >= 140
    rain_mr = re.findall(r"marginRight:\s*isAbsMode\s*\?\s*(\d+)\s*:\s*\d+", qmd)
    for mr in rain_mr:
        if int(mr) < 140:
            c10_errors.append(f"rainPanel marginRight in AbsMode ({mr}px) is < 140px and will clip quantile labels")

    if c10_errors:
        failures.extend([f"[Check 10: D61/D63/Layout] {e}" for e in c10_errors])
    else:
        passed_checks.append("Check 10: D61 lazy tab gating, D63 beta governance & rainPanel label clearance verified")

    # -------------------------------------------------------------------------
    # Check 11: Living Methods Monograph & Controlled Glossary Parity
    # -------------------------------------------------------------------------
    c11_errors = []
    methods_cards_dir = ROOT / "docs" / "methods" / "cards"
    glossary_path = ROOT / "docs" / "methods" / "glossary" / "terms.yml"
    data_dir = ROOT / "data" / "KE-enso-explorer"

    if not methods_cards_dir.exists():
        c11_errors.append("docs/methods/cards/ directory does not exist")
    else:
        fig_reg_path = data_dir / "figure_registry.json"
        if fig_reg_path.exists():
            with open(fig_reg_path, "r", encoding="utf-8") as f:
                reg_figs = json.load(f).get("figures", [])
            for rf in reg_figs:
                fid = rf.get("id")
                card_file = methods_cards_dir / f"{fid}.yml"
                if not card_file.exists():
                    c11_errors.append(f"Missing method card for registered figure '{fid}' ({card_file.name})")

    if not glossary_path.exists():
        c11_errors.append("docs/methods/glossary/terms.yml does not exist")
    else:
        # Deep monograph integrity (schema, controlled terms, registry/inventory sync, glossary
        # parity, KMSA/code/emoji leaks, bibliography, stale chapters). Runs as a subprocess
        # because it needs PyYAML + jsonschema; the tool re-execs under miniforge when needed.
        import subprocess
        mm = subprocess.run([sys.executable, str(ROOT / "tools" / "audit_methods_monograph.py"), "--quiet"],
                            capture_output=True, text=True)
        if mm.returncode != 0:
            detail = [ln.strip().removeprefix("[FAIL] ") for ln in mm.stdout.splitlines() if "[FAIL]" in ln]
            c11_errors.extend(detail or [f"audit_methods_monograph.py failed: {(mm.stderr or mm.stdout).strip()[:300]}"])

    if c11_errors:
        failures.extend([f"[Check 11: Methods & Glossary Parity] {e}" for e in c11_errors])
    else:
        passed_checks.append("Check 11: Methods monograph integrity verified (card parity, schema, terms, registry sync, glossary parity, leaks, bibliography, chapter freshness)")

    # -------------------------------------------------------------------------
    # Check 12: County / Kenya Scope Declaration Audit
    # -------------------------------------------------------------------------
    c12_errors = []
    valid_scopes = {"county", "kenya", "both"}
    scoped_card_count = 0
    scoped_tab_count = 0
    scoped_nav_btn_count = 0
    scoped_subnav_count = 0

    for tag_m in re.finditer(r"<(?:div|section)\b[^>]*>", qmd):
        tag = tag_m.group(0)
        cls_m = re.search(r'\bclass="([^"]*)"', tag)
        if not cls_m:
            continue
        classes = set(cls_m.group(1).split())
        is_card = "enso-figure-card" in classes
        is_tab = "tab-pane" in classes
        if not (is_card or is_tab):
            continue
        id_m = re.search(r'\bid="([^"]*)"', tag)
        el_id = id_m.group(1) if id_m else "(no id)"
        scope_m = re.search(r'\bdata-scope="([^"]*)"', tag)
        if not scope_m:
            kind = "card" if is_card else "tab-pane"
            c12_errors.append(f"{kind} #{el_id} is missing data-scope attribute")
        elif scope_m.group(1) not in valid_scopes:
            kind = "card" if is_card else "tab-pane"
            c12_errors.append(f"{kind} #{el_id} has invalid data-scope='{scope_m.group(1)}'")
        else:
            if is_card:
                scoped_card_count += 1
            if is_tab:
                scoped_tab_count += 1

    # Check #mainTabNav .ke-tab-btn buttons for data-scope
    nav_m = re.search(r'id="mainTabNav"[^>]*>(.*?)</(?:div|nav)>', qmd, re.DOTALL)
    if not nav_m:
        c12_errors.append("Could not locate #mainTabNav block for scope audit")
    else:
        for btn_m in re.finditer(r"<button\b[^>]*>", nav_m.group(1)):
            btn_tag = btn_m.group(0)
            cls_m = re.search(r'\bclass="([^"]*)"', btn_tag)
            if not cls_m or "ke-tab-btn" not in cls_m.group(1).split():
                continue
            tab_m = re.search(r'\bdata-tab="([^"]*)"', btn_tag)
            tab_id = tab_m.group(1) if tab_m else "(no data-tab)"
            scope_m = re.search(r'\bdata-scope="([^"]*)"', btn_tag)
            if not scope_m:
                c12_errors.append(f"#mainTabNav button[data-tab='{tab_id}'] is missing data-scope attribute")
            elif scope_m.group(1) not in valid_scopes:
                c12_errors.append(f"#mainTabNav button[data-tab='{tab_id}'] has invalid data-scope='{scope_m.group(1)}'")
            else:
                scoped_nav_btn_count += 1

    # Check sectionSubNavConfig entries for scope property
    subnav_m = re.search(r"const sectionSubNavConfig\s*=\s*\{(.*?)\n\s*\};", qmd, re.DOTALL)
    if not subnav_m:
        c12_errors.append("Could not locate sectionSubNavConfig object for scope audit")
    else:
        for entry_m in re.finditer(r"\{\s*id:\s*'([^']+)'[^}]*\}", subnav_m.group(1)):
            entry_str = entry_m.group(0)
            sub_id = entry_m.group(1)
            sc_m = re.search(r"\bscope:\s*'([^']*)'", entry_str)
            if not sc_m:
                c12_errors.append(f"sectionSubNavConfig entry '{sub_id}' is missing scope property")
            elif sc_m.group(1) not in valid_scopes:
                c12_errors.append(f"sectionSubNavConfig entry '{sub_id}' has invalid scope='{sc_m.group(1)}'")
            else:
                scoped_subnav_count += 1

    if scoped_tab_count == 0:
        c12_errors.append("Expected > 0 tab-pane elements with data-scope, found 0")
    if scoped_nav_btn_count == 0:
        c12_errors.append("Expected > 0 #mainTabNav .ke-tab-btn elements with data-scope, found 0")
    if scoped_subnav_count == 0:
        c12_errors.append("Expected > 0 sectionSubNavConfig entries with scope, found 0")

    if c12_errors:
        failures.extend([f"[Check 12: Scope Declarations] {e}" for e in c12_errors])
    else:
        passed_checks.append(
            f"Check 12: All {scoped_card_count} figure cards, {scoped_tab_count} tab-panes, "
            f"{scoped_nav_btn_count} main tab buttons, and {scoped_subnav_count} sub-nav entries scope declarations verified"
        )

    # -------------------------------------------------------------------------
    # Report Summary
    # -------------------------------------------------------------------------
    print("=" * 76)
    print("KENYA ENSO EXPLORER — 12-POINT CONSISTENCY AUDIT (D64)")
    print("=" * 76)
    for msg in passed_checks:
        print(f"  [PASS] {msg}")
    if failures:
        print("-" * 76)
        for msg in failures:
            print(f"  [FAIL] {msg}")
        print("=" * 76)
        print(f"AUDIT FAILED: {len(failures)} issue(s) detected.")
        return 1

    print("=" * 76)
    print("AUDIT PASSED: 12/12 consistency gates verified with 0 issues.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
