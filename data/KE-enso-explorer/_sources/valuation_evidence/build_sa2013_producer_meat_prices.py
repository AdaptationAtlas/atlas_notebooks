#!/usr/bin/env python3
"""Extract KNBS Statistical Abstract 2013 Table 64 (price to producers for meat and whole milk, 2003-2012).
Used to index Behnke & Muthami (2011) 2009 live-animal prices to 2021 via the beef 3rd-grade producer price."""
import fitz, re, csv, sys
SA = ("/Users/pstewarda/Library/CloudStorage/OneDrive-CGIAR/ClimateActionNetZero/1_Projects/"
      "D409_Adaptation _Atlas/2_Technical & Data/RCMRD/ENSO explorer/KNBS/Statistical Abstract/2013-Statistical-Abstract.pdf")
PAGE = 134
t = fitz.open(SA)[PAGE - 1].get_text()
s = t[t.index("Table 64"):]
rows = re.findall(r"\n(20\d\d)\*?\s*\n\s*([\d.]+)\s*\n\s*([\d.]+)\s*\n\s*([\d.]+)", s)
assert len(rows) == 10, f"expected 10 years, got {len(rows)}"
w = csv.writer(open("knbs_sa2013_producer_meat_milk_prices.csv", "w", newline=""))
w.writerow(["year", "beef_3rd_grade_ksh_kg", "pig_meat_ksh_kg", "whole_milk_ksh_l", "source_pdf", "table_id", "pdf_page"])
for y, b, p, m in rows:
    w.writerow([y, b, p, m, "2013-Statistical-Abstract.pdf", "Table 64", PAGE])
print(rows)
