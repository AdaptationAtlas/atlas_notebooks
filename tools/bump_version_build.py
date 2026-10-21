#!/usr/bin/env python3
"""
Deterministic 6-Point Version & Build Bumper for Kenya ENSO Explorer
(AGENTS.md Rule 1 & .agents/rules/version_and_build_bumping.md).

Usage:
  python3 tools/bump_version_build.py --build 3031905 --note "Unified card methodology folds and consistency audit remediation (D64)"
  python3 tools/bump_version_build.py --auto-build --note "Minor fix description"
  python3 tools/bump_version_build.py --version 3.12.0 --build 3031901 --note "Major feature description"
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_JSON = ROOT / "data" / "KE-enso-explorer" / "release.json"
QMD_PATH = ROOT / "notebooks" / "KE-enso-explorer" / "notebook_v3.qmd"
CHANGELOG_PATH = ROOT / "CHANGELOG.md"


def compute_next_build(current_build: str, today: dt.date) -> str:
    dd = today.strftime("%d")
    mmdd = today.strftime("%m%d")
    prefix7 = f"303{dd}"
    prefix9 = f"303{mmdd}"
    if len(current_build) == 7 and current_build.startswith(prefix7):
        seq = int(current_build[-2:]) + 1
        return f"{prefix7}{seq:02d}"
    if len(current_build) == 9 and current_build.startswith(prefix9):
        seq = int(current_build[-2:]) + 1
        return f"{prefix9}{seq:02d}"
    return f"{prefix7}01" if len(current_build) == 7 else f"{prefix9}01"


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize version and build across all 6 mandatory points.")
    parser.add_argument("--version", help="New semver version (e.g. 3.11.0). Defaults to current version.")
    parser.add_argument("--build", help="Explicit 9-digit build number (e.g. 3031905).")
    parser.add_argument("--auto-build", action="store_true", help="Automatically increment current build number.")
    parser.add_argument("--date", help="Release/update date YYYY-MM-DD (defaults to current date in release.json or today).")
    parser.add_argument("--note", help="Optional changelog bullet note to insert into CHANGELOG.md.")
    args = parser.parse_args()

    release = json.loads(RELEASE_JSON.read_text(encoding="utf-8"))
    old_ver = release["version"]
    old_build = str(release["build"])
    today_str = args.date or release.get("lastUpdated") or dt.date.today().isoformat()
    today_date = dt.date.fromisoformat(today_str)

    new_ver = args.version.lstrip("v") if args.version else old_ver
    if args.build:
        new_build = args.build
    elif args.auto_build:
        new_build = compute_next_build(old_build, today_date)
    else:
        print("Error: Specify either --build <303MMDDNN> or --auto-build", file=sys.stderr)
        return 1

    # 1. Update release.json
    release["version"] = new_ver
    release["versionDisplay"] = f"v{new_ver}"
    release["build"] = new_build
    release["lastUpdated"] = today_str
    if new_ver != old_ver:
        release["releaseDate"] = today_str

    for entry in release.get("availableVersions", []):
        if entry.get("status") == "active":
            entry["version"] = f"v{new_ver}"
            entry["build"] = new_build
            entry["date"] = today_str
            break

    RELEASE_JSON.write_text(json.dumps(release, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2–5. Update notebook_v3.qmd
    qmd = QMD_PATH.read_text(encoding="utf-8")

    # Hero version badge
    qmd = re.sub(
        r'(id="heroVersionBadge"[^>]*>)v[0-9]+\.[0-9]+\.[0-9]+(</span>)',
        rf"\g<1>v{new_ver}\g<2>",
        qmd,
    )
    # Hero build badge
    qmd = re.sub(
        r'(id="heroBuildBadge"[^>]*>)build\s+[0-9]+(</span>)',
        rf"\g<1>build {new_build}\g<2>",
        qmd,
    )
    # Version switcher active option
    qmd = re.sub(
        r'(<option value="notebook_v3\.html" selected[^>]*>)v[0-9]+\.[0-9]+\.[0-9]+',
        rf"\g<1>v{new_ver}",
        qmd,
    )
    # Section 0 citation
    qmd = re.sub(
        r'<span>Version\s+[0-9]+\.[0-9]+\.[0-9]+\s+\(<span id="sec0BuildText">build\s+[0-9]+</span>\)</span>',
        f'<span>Version {new_ver} (<span id="sec0BuildText">build {new_build}</span>)</span>',
        qmd,
    )
    # Section 0 citation text string
    qmd = re.sub(
        r'(<span id="notebookCitationText">.*?Version\s+)[0-9]+\.[0-9]+\.[0-9]+\s+\(build\s+[0-9]+\)(\..*?</span>)',
        rf'\g<1>{new_ver} (build {new_build})\2',
        qmd,
    )
    # Section 6.1 citation text string
    qmd = re.sub(
        r'(<div id="section6CitationText"[^>]*>.*?Version\s+)[0-9]+\.[0-9]+\.[0-9]+\s+\(build\s+[0-9]+\)(\..*?</div>)',
        rf'\g<1>{new_ver} (build {new_build})\2',
        qmd,
    )
    # Section 6.1 methodology badge
    qmd = re.sub(
        r"Release v[0-9]+\.[0-9]+\.[0-9]+\s+&bull;\s+CDH Schema v0\.3\.0",
        f"Release v{new_ver} &bull; CDH Schema v0.3.0",
        qmd,
    )
    # Section 6 pipeline spec line
    qmd = re.sub(
        r"<code>data/KE-enso-explorer/release\.json</code>\s+\(v[0-9]+\.[0-9]+\.[0-9]+\s+release manifest\)",
        f"<code>data/KE-enso-explorer/release.json</code> (v{new_ver} release manifest)",
        qmd,
    )
    # Footer colophon
    qmd = re.sub(
        r'Release v[0-9]+\.[0-9]+\.[0-9]+\s+&bull;\s+<span id="footerBuildText">build\s+[0-9]+</span>',
        f'Release v{new_ver} &bull; <span id="footerBuildText">build {new_build}</span>',
        qmd,
    )
    # OJS fallback block
    qmd = re.sub(
        r'const releaseVersion = releaseMeta\?\.versionDisplay \|\| "v[0-9]+\.[0-9]+\.[0-9]+";',
        f'const releaseVersion = releaseMeta?.versionDisplay || "v{new_ver}";',
        qmd,
    )
    qmd = re.sub(
        r'const releaseBuild = releaseMeta\?\.build \? `build \$\{releaseMeta\.build\}` : "build [0-9]+";',
        f'const releaseBuild = releaseMeta?.build ? `build ${{releaseMeta.build}}` : "build {new_build}";',
        qmd,
    )

    QMD_PATH.write_text(qmd, encoding="utf-8")

    # 6. Update CHANGELOG.md if --note provided
    if args.note:
        cl = CHANGELOG_PATH.read_text(encoding="utf-8")
        bullet = f"- **Build {new_build}**: {args.note}"
        if new_build not in cl:
            # Insert right after first ### Added or ### Changed or ### Fixed under active version
            pattern = rf"(## \[{re.escape(new_ver)}\][^\n]*\n+(?:### [A-Za-z &]+\n))"
            if re.search(pattern, cl):
                cl = re.sub(pattern, rf"\1{bullet}\n", cl, count=1)
            else:
                cl = f"## [{new_ver}] - {today_str}\n\n### Changed\n{bullet}\n\n" + cl
            CHANGELOG_PATH.write_text(cl, encoding="utf-8")

    print(f"Synchronized all 6 points: v{old_ver} (build {old_build}) -> v{new_ver} (build {new_build})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
