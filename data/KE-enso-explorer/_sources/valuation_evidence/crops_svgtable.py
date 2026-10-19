"""Shared helper: rows of cells from a Calameo SVG page (HCD Horticulture Validated Report 2022).

Calameo pages carry positioned <text> runs with per-glyph dx offsets; a dx above `gap` marks a
table column break. Rows are text runs grouped by baseline y (tolerance `tol`).
"""
import html, os, re, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = re.compile(r"<text([^>]*)>(.*?)</text>", re.S)
MAT = re.compile(r'transform="matrix\(([-\d\.e]+) [-\d\.e]+ [-\d\.e]+ ([-\d\.e]+) ([-\d\.e]+) ([-\d\.e]+)\)"')
DX = re.compile(r'dx="([^"]*)"')
Z = zipfile.ZipFile(os.path.join(HERE, "cache", "hcd_hvr_2022_svg.zip"))

def svg_rows(page, gap=8.0, tol=3.0):
    s = Z.read(f"p{page:03d}.svg").decode("utf-8", "replace")
    cells = []
    for attrs, body in TEXT.findall(s):
        m = MAT.search(attrs)
        if not m:
            continue
        sx, sy, x, y = map(float, m.groups())
        t = html.unescape(re.sub(r"<[^>]+>", "", body))
        d = DX.search(attrs)
        dx = [float(v) for v in d.group(1).split()] if d else []
        cur, cx, pos = "", x, 0.0
        for i, ch in enumerate(t):
            if i < len(dx) and dx[i] > gap and cur:
                cells.append((y, cx, cur)); cur = ""; cx = x + pos * sx + dx[i] * sx
            cur += ch
            pos += (dx[i] if i < len(dx) else 0) + 8
        if cur.strip():
            cells.append((y, cx, cur))
    cells.sort()
    R = []
    for y, x, t in cells:
        if R and abs(R[-1][0] - y) <= tol:
            R[-1][1].append((x, t))
        else:
            R.append([y, [(x, t)]])
    return [[t.strip() for x, t in sorted(r) if t.strip()] for y, r in R]

