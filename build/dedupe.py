"""One home, one count.
The same home is often advertised twice on realestate.com.au: by two agencies (a conjunctional listing), relisted under a new
listing number, or entered once as a house and once as acreage or a villa. Each advert has its own listing number, so the
luxury monitor keeps one row per advert. This module merges adverts of the same home so every count on the page is homes.

Rule: two rows are the same home when they are in the same region and their street addresses match after tidying
(case, punctuation, "Dr" = "Drive", "Rd" = "Road" and so on). Exceptions, kept apart on purpose:
  - an apartment or unit whose address has no unit number (for example "94 Seaworld Drive"): that is a building with
    several apartments, so two adverts may be two different apartments;
  - an address withheld by the agent;
  - realestate.com.au development project pages (/project/ links) are not a single home and are left out of the counts.
Which row is kept: a row still for sale over one no longer listed; then a row with a price shown; then the one first seen
earliest (so "new this week" and the price history start with the home's first advert). The other rows' links are kept
in its Notes ("Also listed as ...")."""
import re

ABBR = {'st': 'street', 'rd': 'road', 'dr': 'drive', 'drv': 'drive', 'ave': 'avenue', 'av': 'avenue', 'pde': 'parade', 'ct': 'court',
        'crt': 'court', 'pl': 'place', 'cres': 'crescent', 'cr': 'crescent', 'tce': 'terrace', 'ln': 'lane', 'cl': 'close', 'bvd': 'boulevard',
        'blvd': 'boulevard', 'bvde': 'boulevard', 'hwy': 'highway', 'esp': 'esplanade', 'cct': 'circuit', 'gr': 'grove', 'gve': 'grove',
        'pkwy': 'parkway', 'sq': 'square', 'mt': 'mount', 'qld': 'qld', 'nsw': 'nsw'}
FLATS = re.compile(r'apartment|unit|flat|studio|penthouse|new apartments', re.I)


def key(address, region, ptype, url):
    a = str(address or '').strip()
    if not a or 'withheld' in a.lower() or '/project/' in str(url or ''):
        return None
    if FLATS.search(str(ptype or '')) and not re.search(r'\d+[a-z]?\s*/\s*\d', a.lower()) and not re.match(r'(unit|apartment|lot|villa)\s*\d', a.lower()):
        return None                                   # a building, not one apartment
    t = re.findall(r'[a-z0-9]+', a.lower().replace('&', ' and '))
    t = [ABBR.get(w, w) for w in t]
    if not any(re.search(r'\d', w) for w in t[:3]):
        return None                                   # no street number: cannot tell homes apart
    return str(region) + '|' + ' '.join(t)


def rows(header, data):
    """header: column names; data: list of row lists. Returns (kept rows, number merged, groups) with the same columns."""
    ix = {c: i for i, c in enumerate(header)}
    g = lambda r, c: (r[ix[c]] if c in ix and ix[c] < len(r) else '').strip()
    project = [r for r in data if '/project/' in g(r, 'Listing URL')]
    data = [r for r in data if '/project/' not in g(r, 'Listing URL')]
    groups, order = {}, []
    for r in data:
        k = key(g(r, 'Address'), g(r, 'Region'), g(r, 'Property type'), g(r, 'Listing URL'))
        if k is None:
            order.append([r]); continue
        if k not in groups:
            groups[k] = []; order.append(groups[k])
        groups[k].append(r)
    out, merged, report = [], 0, []
    for grp in order:
        if len(grp) == 1:
            out.append(grp[0]); continue
        rank = lambda r: (g(r, 'Status') != 'For sale', not g(r, 'Midpoint (current)'), g(r, 'First seen') or '9999', g(r, 'Listing ID'))
        grp = sorted(grp, key=rank)
        keep = list(grp[0]) + [''] * (len(header) - len(grp[0]))
        others = [g(r, 'Listing URL') for r in grp[1:]]
        if 'Notes' in ix:
            n = keep[ix['Notes']]
            keep[ix['Notes']] = (n + ('; ' if n else '') + 'Also listed as ' + ' || '.join(others))
        if 'First seen' in ix:                        # the home was on the market since its first advert
            keep[ix['First seen']] = min(g(r, 'First seen') for r in grp if g(r, 'First seen'))
        out.append(keep); merged += len(grp) - 1
        report.append((g(keep, 'Region'), g(keep, 'Address'), g(keep, 'Listing URL'), others))
    return out, merged, report, len(project)
