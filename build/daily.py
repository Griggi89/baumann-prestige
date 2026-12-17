#!/usr/bin/env python3
"""Rebuild the live Market Watch page from the luxury monitor's listings.
usage: daily.py <listings source> [out dir]
  <listings source>  the sheet's listing rows, header row first: a CSV file, a CSV web address (the sheet's published feed),
                     or the JSON the Google Sheets API returns ({"values": [[...]]}).
  [out dir]          where market-watch.js is written (default: ../docs, the folder the website loads from).
Steps: rows -> listings.json (sheet2lux.py) -> mw_data.json (data.py) -> maps.json (geo3.py) -> MarketWatch.dc.html (build5.py) -> market-watch.js (standalone.py).
The build stops, leaving the published file untouched, if the rows look incomplete."""
import sys, os, json, csv, io, re, subprocess, datetime, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC = sys.argv[1]; OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, 'docs')
WORK = os.path.abspath(os.environ.get('MW_WORK') or os.path.join(HERE, 'work')); os.makedirs(WORK, exist_ok=True)
MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
COLS = ['Listing ID', 'Listing URL', 'Address', 'Suburb', 'State', 'Postcode', 'Region', 'Property type', 'Beds', 'Baths', 'Car', 'Land m²', 'Price text (current)', 'Midpoint (current)', 'Price band',
        'First seen', 'Last seen', 'First asking', 'Price history', 'Price cuts', 'Days on market', 'Status', 'Agency', 'Agent', 'Sale method', 'Notes']
NEED = ['Listing ID', 'Listing URL', 'Address', 'Region', 'Property type', 'Price text (current)', 'Midpoint (current)', 'First seen', 'Last seen', 'Price history', 'Price cuts', 'Status', 'Agency', 'Notes']
MARKETS = {'Byron Shire': 30, 'Northern Rivers – surroundings': 30, 'Gold Coast': 150, 'Sunshine Coast': 100, 'Brisbane': 100}   # market -> fewest homes for sale a complete feed can have
def stop(msg): print('STOPPED: ' + msg); sys.exit(1)

# ---------------------------------------------------------------- 1. the rows
if re.match(r'https?://', SRC):
    raw = urllib.request.urlopen(urllib.request.Request(SRC, headers={'User-Agent': 'baumann-prestige-build'}), timeout=90).read().decode('utf-8-sig')
else:
    raw = open(SRC, encoding='utf-8-sig').read()
rows = json.loads(raw)['values'] if raw.lstrip().startswith('{') else list(csv.reader(io.StringIO(raw)))
rows = [[str(c) for c in r] for r in rows if any(str(c).strip() for c in r)]
if len(rows) < 2: stop('the feed is empty')
head = [h.strip() for h in rows[0]]
missing = [c for c in NEED if c not in head]
if missing: stop('the feed has no column(s) %s' % missing)
ix = {c: head.index(c) for c in COLS if c in head}
full = [COLS]
for r in rows[1:]:
    rec = [(r[ix[c]].strip() if c in ix and ix[c] < len(r) else '') for c in COLS]
    if rec[0] and rec[COLS.index('Region')] in MARKETS: full.append(rec)
sys.path.insert(0, HERE); import dedupe        # one home, one count: merge adverts of the same home (see dedupe.py)
kept, merged, report, projects = dedupe.rows(COLS, full[1:]); full = [COLS] + kept
print('duplicates merged', merged, '| project pages left out', projects)
for reg, addr, url, others in report: print('  same home:', reg, '||', addr, '||', url, '+', ' '.join(others))
R, S, LS = COLS.index('Region'), COLS.index('Status'), COLS.index('Last seen')
live = {m: sum(1 for r in full[1:] if r[R] == m and r[S] == 'For sale') for m in MARKETS}
for m, least in MARKETS.items():
    if live[m] < least: stop('only %d homes for sale in %s (expected %d or more): the feed looks incomplete' % (live[m], m, least))
prev_path = os.path.join(OUT, 'build.json')
if os.path.exists(prev_path):
    prev = json.load(open(prev_path)).get('live', {})
    for m in MARKETS:
        if prev.get(m) and live[m] < 0.6 * prev[m]: stop('%s fell from %d to %d homes for sale since the last build: not published, check the sheet' % (m, prev[m], live[m]))
as_at = max(r[LS] for r in full[1:] if r[S] == 'For sale')
if not re.match(r'^\d{4}-\d{2}-\d{2}$', as_at): stop('unexpected date in Last seen: %r' % as_at)
d = datetime.date.fromisoformat(as_at); nf = d - datetime.timedelta(days=7)
AS_AT = '%d %s %d' % (d.day, MON[d.month - 1], d.year); NEW_FROM = '%d %s' % (nf.day, MON[nf.month - 1])
json.dump({'values': full}, open(os.path.join(WORK, 'db.json'), 'w'), ensure_ascii=False)
print('rows', len(full) - 1, '| for sale', live, '| as at', AS_AT, '| new since', NEW_FROM)

# ---------------------------------------------------------------- 2. the pipeline
env = dict(os.environ, MW_WORK=WORK, MW_AS_AT=AS_AT, MW_NEW_FROM=NEW_FROM, MW_BUILT='data of ' + as_at)
def run(args, cwd=HERE):
    p = subprocess.run([sys.executable] + args, cwd=cwd, env=env, capture_output=True, text=True)
    if p.returncode: print(p.stdout[-3000:]); print(p.stderr[-3000:]); stop('step failed: ' + ' '.join(args[:1]))
    return p.stdout
run([os.path.join(HERE, 'sheet2lux.py'), os.path.join(WORK, 'db.json'), os.path.join(WORK, 'listings.json'), nf.isoformat()])
print(''.join(l[:200] + '\n' for l in run([os.path.join(HERE, 'data.py'), os.path.join(WORK, 'listings.json')], cwd=WORK).split('\n')[:5]), end='')
print(''.join(l[:200] + '\n' for l in run([os.path.join(HERE, 'geo3.py')]).split('\n') if l[:6].strip() in ('byron', 'nr', 'gc')), end='')
run([os.path.join(HERE, 'build5.py'), os.path.join(WORK, 'out')])
print(run([os.path.join(HERE, 'standalone.py'), os.path.join(WORK, 'out', 'MarketWatch.dc.html'), OUT, AS_AT]).strip().split('\n')[-1])
import hashlib
rev = hashlib.sha1(open(os.path.join(OUT, 'market-watch.js'), 'rb').read()).hexdigest()[:10]   # changes whenever the page script changes; loader.js uses it to fetch the new build
json.dump({'asAt': as_at, 'asAtText': AS_AT, 'rev': rev, 'live': live}, open(prev_path, 'w'), ensure_ascii=False, indent=1)
print('written', os.path.join(OUT, 'market-watch.js'))
