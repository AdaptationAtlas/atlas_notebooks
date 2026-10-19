"""Sequential, polite download of NDMA county DEW bulletins (ref_year 2019-2021) to pdf_cache/.
PDFs are a local cache only (gitignored) -- do NOT redistribute (licence unresolved)."""
import duckdb, os, time, urllib.request, csv, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.join(HERE, '..', '..', '..', 'ndma_bulletin_index.parquet')
CACHE = os.path.join(HERE, 'pdf_cache')
rows = duckdb.sql(f"""select doc_uuid, county, ref_year, ref_month, pdf_url from '{IDX}'
  where scope='county' and ref_year between 2019 and 2021 order by county, ref_year, ref_month""").fetchall()
log = []
for i, (uuid, county, y, m, url) in enumerate(rows):
    dest = os.path.join(CACHE, f'{uuid}.pdf')
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        with open(dest, 'rb') as f:
            if f.read(5) == b'%PDF-':
                log.append((uuid, county, y, m, 'cached', os.path.getsize(dest), '')); continue
    status, err = 'failed', ''
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research; CGIAR Africa Agriculture Adaptation Atlas)'})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if not data.startswith(b'%PDF-'):
                raise ValueError(f'not a PDF (first bytes {data[:20]!r})')
            with open(dest + '.part', 'wb') as f: f.write(data)
            os.replace(dest + '.part', dest)
            status, err = 'ok', ''
            break
        except Exception as e:
            err = repr(e)[:200]
            time.sleep(3 * (attempt + 1))
    log.append((uuid, county, y, m, status, os.path.getsize(dest) if os.path.exists(dest) else 0, err))
    print(datetime.datetime.now().isoformat(timespec='seconds'), i + 1, len(rows), county, y, m, status, err, flush=True)
    time.sleep(0.8)
with open(os.path.join(HERE, 'ndma_download_log.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['doc_uuid', 'county', 'ref_year', 'ref_month', 'status', 'bytes', 'error']); w.writerows(log)
print('done', sum(1 for r in log if r[4] != 'failed'), 'of', len(log))
