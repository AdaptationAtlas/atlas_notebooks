#!/usr/bin/env python3
"""Text helpers for dairy round 2: plain text of a cached html/pdf, and keyword-in-context search.

    /Users/pstewarda/miniforge3/bin/python dairy_round2_text.py <source_id> [regex] [width]
"""
import html as H, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "cache")


def path(sid):
    m = [p for p in glob.glob(os.path.join(C, sid + ".*")) if not p.endswith(".tsv")]
    if not m:
        raise FileNotFoundError(sid)
    return m[0]


def pages(sid):
    """list of (page_no, text). html -> single page 'html'."""
    p = path(sid)
    if p.endswith(".pdf"):
        import fitz
        d = fitz.open(p)
        return [(i + 1, re.sub(r"\s+", " ", pg.get_text())) for i, pg in enumerate(d)]
    t = open(p, errors="ignore").read()
    t = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", t)
    t = H.unescape(re.sub(r"<[^>]+>", " ", t))
    return [("html", re.sub(r"\s+", " ", t))]


def kwic(sid, rx, w=200):
    out = []
    for pg, t in pages(sid):
        for m in re.finditer(rx, t, flags=re.I):
            out.append((pg, t[max(0, m.start() - w): m.end() + w]))
    return out


def has(sid, quote, page=None):
    """verbatim (whitespace-normalised) check that `quote` is in the cached source (on `page` if given)."""
    q = re.sub(r"\s+", " ", quote).strip()
    for pg, t in pages(sid):
        if (page is None or str(pg) == str(page)) and q in t:
            return True
    return False


if __name__ == "__main__":
    sid = sys.argv[1]
    rx = sys.argv[2] if len(sys.argv) > 2 else r"(sh|ksh|kes)\.?\s?[0-9][0-9,\.]*"
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    for pg, s in kwic(sid, rx, w):
        print(f"[{pg}] ...{s}...\n")
