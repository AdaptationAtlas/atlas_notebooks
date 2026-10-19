#!/usr/bin/env python3
"""Text-search every cached NDMA county bulletin (ndma/pdf_cache/*.pdf) for a chicken or poultry price.

A hit needs a chicken word (chicken, poultry, kienyeji, hens, cock(s), layers, broilers) within 100 characters of a
KSh/KES/Sh amount of at least three digits, or the reverse within 60 characters. Prints counts and every hit.
Offline; takes about 3-4 minutes. Result on 2026-10-16: 810 PDFs, 191 mention chicken/poultry, 0 price hits.

    /Users/pstewarda/miniforge3/bin/python livestock_gaps_ndma_chicken_scan.py
"""
import glob
import os
import re

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
WORD = re.compile(r"(?i)\b(chickens?|poultry|kienyeji)\b")
PRICE = re.compile(r"(?i)\b(chickens?|poultry|kienyeji|hens|cocks?|layers|broilers)\b.{0,100}?(ksh|kes|sh)\.?\s?[\d,]{3,}"
                   r"|(ksh|kes)\.?\s?[\d,]{3,}.{0,60}?\b(chickens?|kienyeji|hens?|cocks?)\b")

n_pdf = n_word = 0
hits = []
for f in sorted(glob.glob(os.path.join(HERE, "ndma", "pdf_cache", "*.pdf"))):
    try:
        d = fitz.open(f)
    except Exception:
        continue
    n_pdf += 1
    seen = False
    for i, p in enumerate(d):
        t = re.sub(r"\s+", " ", p.get_text())
        if WORD.search(t):
            seen = True
        for m in PRICE.finditer(t):
            hits.append((os.path.basename(f), i + 1, t[max(0, m.start() - 100):m.end() + 100]))
    n_word += seen
print(f"pdfs={n_pdf} pdfs_mentioning_chicken_or_poultry={n_word} price_hits={len(hits)}")
for h in hits:
    print(*h, sep=" | ")
