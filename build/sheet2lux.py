"""Luxury monitor sheet ('Listings DB' rows saved as JSON) -> listings.json in the Luxury finds board's format, so data.py / build5.py read it unchanged.
usage: python3 -I sheet2lux.py <sheet json> <out json> <new_from YYYY-MM-DD>"""
import json, sys, re, collections
src, out, new_from = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(src)); V = d['values']; H = V[0]
want = ['Listing ID', 'Listing URL', 'Address', 'Suburb', 'State', 'Postcode', 'Region', 'Property type', 'Beds', 'Baths', 'Car', 'Land m²', 'Price text (current)', 'Midpoint (current)', 'Price band',
        'First seen', 'Last seen', 'First asking', 'Price history', 'Price cuts', 'Days on market', 'Status', 'Agency', 'Agent', 'Sale method', 'Notes']
assert H == want, H
def num(s):
    s = str(s).replace('$', '').replace(',', '').strip()
    try: return float(s)
    except ValueError: return None
L = []; seen_ids = set()
for r in V[1:]:
    r = dict(zip(H, [str(c) for c in r] + [''] * (len(H) - len(r))))
    if not r['Listing ID'].strip(): continue
    assert r['Listing ID'] not in seen_ids, r['Listing ID']; seen_ids.add(r['Listing ID'])
    assert re.match(r'^https://www\.realestate\.com\.au/[A-Za-z0-9+/_.\-]+$', r['Listing URL']), r['Listing URL']
    assert re.match(r'^\d{4}-\d{2}-\d{2}$', r['First seen']), r['First seen']
    st = r['Status']; live = st == 'For sale'; gone = st.startswith('Not in search since')
    assert live or gone, st
    notes = r['Notes']; base = 'added when the price floor was lowered' in notes; back = 'back in search' in notes
    mid = num(r['Midpoint (current)']); cuts = int(num(r['Price cuts']) or 0)
    v = ['all']
    if live: v.append('live')
    if live and r['First seen'] >= new_from and not base: v.append('new')
    if live and cuts >= 1: v.append('cuts')
    if live and mid: v.append('priced')
    if gone: v.append('gone')
    L.append({'id': r['Listing ID'], 'url': r['Listing URL'], 'price': r['Price text (current)'], 'addr': r['Address'],
              'extra': [['Price history', r['Price history']], ['Agency', r['Agency']], ['Agent', r['Agent']], ['Status', st], ['Notes', notes]],
              'f': {'region': r['Region'], 'band': r['Price band'], 'type': r['Property type'], 'method': r['Sale method'].capitalize()},
              'n': {'mid': mid, 'beds': num(r['Beds']), 'land': num(r['Land m²']), 'cuts': cuts, 'dom': num(r['Days on market']), 'seen': int(r['First seen'].replace('-', ''))},
              'v': v, 'scan': r['First seen'], 'base': base, 'back': back, 'last': r['Last seen']})
json.dump({'listings': L}, open(out, 'w'), ensure_ascii=False)
c = collections.Counter(t for x in L for t in x['v'])
print('rows', len(L), dict(c), '| baseline', sum(x['base'] for x in L), 'back', sum(x['back'] for x in L), '| regions', dict(collections.Counter(x['f']['region'] for x in L if 'live' in x['v'])))
print('last seen max', max(x['last'] for x in L), '| live with last seen older than max:', sum(1 for x in L if 'live' in x['v'] and x['last'] != max(y['last'] for y in L)))
