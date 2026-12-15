#!/usr/bin/env python3
"""Rebuild Market Watch on the luxury monitor data ($3 million and above since 12 December 2026, five regions) with a real, interactive map.
Usage: build3.py <output_dir> [source_file]
Always reads the pristine published file (version 1797068672-3ea9) so it can be re-run.
"""
import json, re, sys, os, math
OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[2] if len(sys.argv) > 2 else HERE + '/assets/MarketWatch.published-3ea9.dc.html'
G = os.environ.get('MW_WORK', HERE + '/work') + '/'
maps = json.load(open(G + 'maps.json')); data = json.load(open(G + 'mw_data.json'))
W = 460
HF = "'Helvetica Now Display', 'Inter Tight', 'Helvetica Neue', Arial, sans-serif"
LABEL = 'font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
ICON = ('<span aria-hidden="true" style="display: inline-flex; align-items: center; justify-content: center; width: 20px; height: 20px; border-radius: 3px; background: #081F2F">'
        '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M2 6h8M7 3l3 3-3 3"></path></svg></span>')
SELECT = 'font: inherit; font-size: 16px; font-weight: 500; color: #FFFFFF; background: #081F2F; border: 1px solid rgba(255,255,255,0.4); border-radius: 4px; min-height: 44px; padding: 8px 12px; cursor: pointer'
REG = [('byron', 'Byron Shire'), ('nr', 'Northern Rivers'), ('gc', 'Gold Coast')]   # Chris, 12 Dec 2026: these three only for now (the ones he can inspect in person)
LATER = ['Sunshine Coast and Noosa', 'Brisbane', 'Sydney', 'Melbourne']   # shown as 'In preparation'
INPLACE = {'byron': 'in Byron Shire', 'nr': 'in the Northern Rivers', 'gc': 'on the Gold Coast', 'sc': 'on the Sunshine Coast', 'bne': 'in Brisbane'}   # market name as it reads after 'buy' / 'your buyer\'s agent'
HEAD = {'byron': 'Byron', 'nr': 'Northern Rivers', 'gc': 'Gold Coast', 'sc': 'Sunshine Coast and Noosa', 'bne': 'Brisbane'}   # market name as it reads in the headline
assert all(k in data and data[k]['name'] == n for k, n in REG)
AS_AT, START, NEW_FROM, BAND_FROM, CAP = os.environ['MW_AS_AT'], '2 December 2026', os.environ['MW_NEW_FROM'], '12 December 2026', 10   # AS_AT like '15 December 2026', NEW_FROM like '8 December' (seven days earlier); both set by daily.py from the data
log = []

def rep(t, old, new, expect, name):
    n = t.count(old)
    log.append('%3d  %s' % (n, name) + ('' if n == expect else '   <-- EXPECTED %d' % expect))
    assert n == expect, (name, n, expect)
    return t.replace(old, new)

def block(t, start, end, new, name, end_inclusive=False):
    a = t.index(start); b = t.index(end, a + len(start))
    if end_inclusive: b += len(end)
    log.append('  1  block %s (%d chars -> %d)' % (name, b - a, len(new)))
    return t[:a] + new + t[b:]

# ---------------------------------------------------------------- data for the page script
def count_word(n, one='home', many='homes'):
    return 'none recorded' if n == 0 else ('1 ' + one if n == 1 else '%d %s' % (n, many))

import collections
LUX = json.load(open(G + 'listings.json'))['listings']
LUXNAME = {'byron': 'Byron Shire', 'nr': 'Northern Rivers – surroundings', 'gc': 'Gold Coast', 'sc': 'Sunshine Coast', 'bne': 'Brisbane'}
def price_mid(s):
    vals = []
    for num, unit in re.findall(r'\$\s*([\d][\d,]*\.?\d*)\s*([mM](?:il(?:lion)?)?\b)?', s):
        v = float(num.replace(',', '')) * (1e6 if unit else 1)
        if v >= 1e6: vals.append(v)
    return sum(vals[:2]) / len(vals[:2]) if vals else None
FRAC = [(1/4, 'One in four', 's'), (1/3, 'One in three', 's'), (2/5, 'Two in five', ''), (1/2, 'Half', ''), (3/5, 'Three in five', ''), (2/3, 'Two in three', ''), (3/4, 'Three in four', ''), (4/5, 'Four in five', '')]
D = {}
for k, name in REG:
    o = dict(data[k]); o.pop('allAreas'); o['head'] = HEAD[k]; o['inPlace'] = INPLACE[k]; o['hasCuts'] = o['cuts'] > 0
    o['areas'] = [{kk: a[kk] for kk in ('name', 'live', 'priced', 'noprice', 'five', 'share', 'bar')} for a in o['areas']]
    for rows in (o['newRows'], o['cutRows'], o['goneRows']):
        for r in rows:
            for f in ('price', 'was', 'now'):
                if f in r and r[f]: r[f] = r[f][0].upper() + r[f][1:]
    o['newCount'] = count_word(o['new']) + (', the %d most recent shown' % CAP if len(o['newRows']) > CAP else ''); o['cutCount'] = count_word(o['cuts']) + (', the %d most recent shown' % CAP if len(o['cutRows']) > CAP else ''); o['goneCount'] = count_word(o['gone'])
    o['newRows'] = o['newRows'][:CAP]; o['cutRows'] = o['cutRows'][:CAP]
    full = data[k]['allAreas']; top, second = full[0], full[1]
    share = top[1] / o['live']
    o['read1t'] = ('Half of it is in %s.' % top[0]) if share >= 0.45 else ('%s holds the most.' % top[0])
    o['read1b'] = '%d of the %d homes asking $3 million and above are in %s. %s follows with %d, and the other %d are spread across %d suburbs.' % (
        top[1], o['live'], top[0], second[0], second[1], o['live'] - top[1] - second[1], o['nsub'] - 2)
    f = min(FRAC, key=lambda x: abs(x[0] - o['noprice'] / o['live']))
    o['read2t'] = '%s show%s no price.' % (f[1], f[2])
    o['read2b'] = '%d of the %d are advertised without a price or guide. Of the %d that show one, the median is %s and %d ask $10 million or more.' % (
        o['noprice'], o['live'], o['priced'], o['medianFull'], o['ten'])
    # ---- trends, from the raw Luxury finds rows
    rows_all = [x for x in LUX if x['f']['region'] == LUXNAME[k]]
    live_rows = [x for x in rows_all if 'live' in x['v']]
    o['apt'] = sum(1 for x in live_rows if x['f'].get('type') in ('Apartment', 'Unit', 'New Apartments'))   # buying guide, Gold Coast chapter 4
    # (13 Dec: the first tile shows only the homes for sale now, so the old 'tracked since 2 December' cohort sums are gone; baseline listings can leave the market like any other)
    o['t1big'] = str(o['live'])
    o['t1t'] = 'Homes currently listed for sale at $3 million and above.'   # 13 Dec 00:31 Chris: "are currently listed for sale with $3m and above (no need to point out other things)"
    o['t1b'] = ''
    pcts = []
    for x in rows_all:
        if 'cuts' not in x['v']: continue
        h = [e.split(': ', 1)[1] for e in (dict(x['extra']).get('Price history') or '').split('; ') if ': ' in e]
        a0, a1 = price_mid(h[0]), price_mid(h[-1])
        pcts.append(round((a0 - a1) * 100 / a0) if a0 and a1 and a1 < a0 else None)
    o['t2big'] = str(o['cuts'])
    if o['cuts'] == 0:
        o['t2t'] = 'No price cuts yet.'; o['t2b'] = 'No home at this level has cut its asking price since daily tracking began on 2 December.'
    else:
        o['t2t'] = 'Price cuts have started.'
        size = ''
        if all(p is not None for p in pcts):
            ps = sorted(pcts); size = (', by %d%%' % ps[0]) if len(ps) == 1 else (', by %d%% and %d%%' % (ps[0], ps[1])) if len(ps) == 2 else (', by between %d%% and %d%%' % (ps[0], ps[-1]))
        o['t2b'] = ('1 home has' if o['cuts'] == 1 else '%d homes have' % o['cuts']) + ' cut the asking price since 2 December' + size + '.'
    o['t3big'] = o['nopct']; o['t3t'] = o['read2t']; o['t3b'] = '%d of the %d are advertised without a price or guide.' % (o['noprice'], o['live'])
    o['t4big'] = '%d%%' % round(share * 100); o['t4t'] = o['read1t']; o['t4b'] = o['read1b']
    ag = collections.Counter((dict(x['extra']).get('Agency') or 'Agency not shown') for x in live_rows).most_common(2)
    af = min([(1/10, 'a tenth'), (1/8, 'one in eight'), (1/6, 'one in six'), (1/5, 'a fifth'), (1/4, 'a quarter'), (1/3, 'a third'), (2/5, 'two in five'), (1/2, 'half')], key=lambda z: abs(z[0] - ag[0][1] / o['live']))
    o['t5big'] = '%d%%' % round(ag[0][1] * 100 / o['live'])
    o['t5t'] = 'No agency dominates.' if ag[0][1] / o['live'] < 0.09 else 'One agency lists %s of the homes.' % af[1]
    o['t5b'] = '%s lists the most, with %d of the %d homes. ' % (ag[0][0], ag[0][1], o['live']) + ('%s lists the same number.' % ag[1][0] if ag[1][1] == ag[0][1] else '%s follows with %d.' % (ag[1][0], ag[1][1]))
    assert o['five'] + o['under5'] == o['priced']
    u = o['under5'] / o['priced']
    o['t6big'] = '%d%%' % round(u * 100)
    o['t6t'] = 'Most priced homes sit under $5 million.' if u >= 0.6 else 'Most priced homes ask $5 million or more.' if u < 0.4 else 'About half of the priced homes sit under $5 million.'
    o['t6b'] = 'Of the %d homes with a price or guide, %d ask between $3 million and $5 million and %d ask $5 million or more, %s. The median is %s.' % (
        o['priced'], o['under5'], o['five'], 'none of them at $10 million or more' if o['ten'] == 0 else '1 of them at $10 million or more' if o['ten'] == 1 else '%d of them at $10 million or more' % o['ten'], o['medianFull'])
    for kk in ('read1t', 'read1b', 'read2t', 'read2b', 'goneRows', 'goneCount'): o.pop(kk)
    for kk in ('areasFull',):
        o.pop(kk, None)
    D[k] = o
ADDR = re.compile(r'^(.*),\s*([^,]+),\s*(NSW|Qld|QLD)\s*(\d{4})\s*$'); REA = 'https://www.realestate.com.au/'
def tidy_price(p):
    p = re.sub(r'\s+', ' ', p or '').strip()
    if not p: return 'No price shown'
    if p.isupper(): p = p.capitalize()
    return p[0].upper() + p[1:]
homes_by = {}
for x in LUX:
    if 'live' not in x['v']: continue
    mm = ADDR.match(x['addr']); street, sub = mm.group(1).strip(), mm.group(2).strip().replace(' Of ', ' of ')
    assert x['url'].startswith(REA), x['url']
    homes_by.setdefault((x['f']['region'], sub), []).append((-(x['n']['mid'] or 0), street, [street, tidy_price(x['price']), x['url'][len(REA):]]))
GEOJS = {}
for k, _ in REG:
    m = maps[k]
    assert m['W'] == W and m['onMap'] == data[k]['live'] and not m['missing'], (k, m['onMap'], data[k]['live'], m['missing'])
    names = {a['name'] for a in data[k]['areasFull']}
    assert sorted(n for a in m['areas'] for n in a['rows']) == sorted(names), k
    GEOJS[k] = {'W': W, 'H': m['H'], 'pxkm': m['pxkm'], 'sea': m['sea'], 'src': m['src'], 'est': any(a['incl'] for a in m['areas']),
                'areas': [dict({f: a[f] for f in ('key', 'name', 'incl', 'rows', 'x', 'y', 'px', 'py', 'dia', 'side', 'off', 'z', 'live', 'priced', 'noprice', 'l3')},
                               homes=[h[2] for h in sorted(sum((homes_by.get((LUXNAME[k], n), []) for n in a['rows']), []), key=lambda h: (h[0], h[1]))]) for a in m['areas']]}
    assert all(len(a['homes']) == a['live'] for a in GEOJS[k]['areas']), k
js = lambda o: json.dumps(o, ensure_ascii=True, separators=(',', ':'))
assert '</' not in js(D) and '</' not in js(GEOJS)

# ---------------------------------------------------------------- markets strip and hero
def region_button(k, name):
    return ('<button type="button" aria-pressed="{{ rb.%s.on }}" onClick="{{ rb.%s.pick }}" style="font: inherit; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; min-height: 44px; '
            'border-radius: 64px; padding: 8px 16px; cursor: pointer; border: 1px solid {{ rb.%s.bd }}; color: {{ rb.%s.fg }}; background: {{ rb.%s.bg }}">%s</button>') % (k, k, k, k, k, name)
PREP = '<span style="border: 1px solid rgba(255,255,255,0.1); color: #9CA5AC; border-radius: 64px; padding: 8px 16px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase">%s</span>'
def glance(href, hole, text):
    return ('<a href="%s" style="display: flex; align-items: baseline; gap: 20px; padding: 14px 0; border-top: 1px solid rgba(255,255,255,0.1); text-decoration: none">'
            '<span style="flex: 0 0 64px; font-family: %s; font-weight: 500; font-size: 36px; line-height: 1; color: #FFFFFF">{{ r.%s }}</span>'
            '<span style="font-size: 16px; line-height: 1.4">%s</span></a>') % (href, HF, hole, text)

src = open(SRC, encoding='utf-8').read()
HERO_BUTTONS = ('<div style="display: flex; flex-wrap: wrap; gap: 12px 16px; align-items: center">\n'
                '<a href="#off-market-form" style="text-decoration: none; display: inline-flex; align-items: center; gap: 10px; background: #FFFFFF; color: #081F2F; border: 1px solid #FFFFFF; border-radius: 4px; padding: 12px 18px; font-size: 16px; font-weight: 500; line-height: 1.4">Submit your brief ' + ICON + '</a>\n'
                '</div>\n')   # 13 Dec 00:36 Chris: "delete the pick my brain before you inspect"
# Chris, 12 Dec 2026: no weekly alert. 23:31: "Tell us the property you're after and submit your brief" -> the brief is the first action (opens the form "What are you after?"); "Pick my brain before you inspect" stays as the second
m = re.search(r'<div style="display: flex; flex-direction: column; gap: 2px"><p style="[^"]*">Christian Baumann</p><p style="[^"]*">Director, Baumann Prestige</p></div>', src)
assert m; SIGNATURE = m.group(0)

# the Google reviews badge, exactly as on the Prestige home page (same link, same wording)
REVIEWS = '<a href="https://maps.app.goo.gl/5AdaTo69kgTuXpPd8" style="align-self: flex-start; text-decoration: none; display: inline-flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; min-height: 44px; box-sizing: border-box; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 10px 18px; font-size: 13px; line-height: 1.4"><span>Excellent || 5.0</span><svg role="img" aria-label="Five stars" width="82" height="14" viewBox="0 0 82 14" fill="#FBBC04"><path d="M7 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L7 11l-4.3 2.3.8-4.8L0 5.1l4.8-.7z"></path><path d="M24 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L24 11l-4.3 2.3.8-4.8L17 5.1l4.8-.7z"></path><path d="M41 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L41 11l-4.3 2.3.8-4.8L34 5.1l4.8-.7z"></path><path d="M58 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L58 11l-4.3 2.3.8-4.8L51 5.1l4.8-.7z"></path><path d="M75 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L75 11l-4.3 2.3.8-4.8L68 5.1l4.8-.7z"></path></svg><span>120+ reviews on Google</span></a>'
# 13 Dec 2026 00:27-00:29 Chris: "chuck a landmark out the back" + a lighthouse (Byron), a headland beach (Northern Rivers), surf and the skyline (Gold Coast).
# His three pictures are small web copies with no known owner, so each market gets a free-licence stand-in of the same subject, credited on the picture.
HERO_IMG = [  # market, picture, where the subject sits, photographer, the photo's own page, licence, licence deed
    ('byron', '/_blob/dbc4b852474cf6b78180cef0bbcb74f5', '80% 15%', 'BobTanGo', 'https://commons.wikimedia.org/wiki/File:Wategos_Bay_and_the_Byron_Bay_Lighthouse.jpg', 'CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'),
    ('nr', '/_blob/408d0e124cc09df8e1ef5bb4c6828545', '75% 25%', 'Tony 1212', 'https://commons.wikimedia.org/wiki/File:Pat_Morton_Lookout_Dec_2024-3.jpg', 'CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'),
    ('gc', '/_blob/16fe3ce8e32e0a3bfdf1df592a326fa4', '100% 0%', 'Kgbo', 'https://commons.wikimedia.org/wiki/File:Skylines_of_Surfers_Paradise_seen_from_Home_of_the_Arts,_Queensland,_2023_(panorama)_03.jpg', 'CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'),
]
def hero_if(k): return '<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}">' % (k, 'true' if k == 'byron' else 'false')
HERO_PHOTOS = '\n'.join(hero_if(k) + '<img src="' + u + '" alt="" aria-hidden="true" style="position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: ' + pos + '"></sc-if>' for k, u, pos, who, page, lic, deed in HERO_IMG)
HERO_E = 'max(50% + 105px, 820px)'   # where the words end: the picture stays almost dark up to here, at any width
HERO_SCRIM = ('linear-gradient(180deg, rgba(8,31,47,0.15) 0%, rgba(8,31,47,0) 30%, rgba(8,31,47,0) 55%, rgba(8,31,47,0.9) 90%, #081F2F 100%), '
              'linear-gradient(90deg, rgba(8,31,47,0.97) 0%, rgba(8,31,47,0.96) {e}, rgba(8,31,47,0.62) calc({e} + 110px), rgba(8,31,47,0.28) calc({e} + 300px), rgba(8,31,47,0.14) calc({e} + 520px))').format(e=HERO_E)
HERO_CREDITS = '\n'.join(hero_if(k) + '<p style="position: absolute; right: 40px; bottom: 10px; margin: 0; font-size: 11px; line-height: 1.4; color: #9CA5AC">Photo: <a href="' + page + '" style="color: inherit">' + who + '</a> || <a href="' + deed + '" style="color: inherit">' + lic + '</a> || cropped</p></sc-if>' for k, u, pos, who, page, lic, deed in HERO_IMG)
STRIP_HERO = '\n'.join([
    '<div style="border-bottom: 1px solid rgba(255,255,255,0.1)">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 24px 40px 28px; display: flex; flex-direction: column; gap: 14px">',
    '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px">',
    '<span style="margin-right: 8px; %s">Markets</span>' % LABEL,
    '\n'.join(region_button(k, n) for k, n in REG),
    '<span style="margin: 0 8px 0 20px; %s">In preparation</span>' % LABEL,
    ' '.join(PREP % n for n in LATER),
    '</div>',
    '<p style="margin: 0; font-size: 14px; line-height: 1.6; color: #9CA5AC">Number of publicly listed residential properties above $3 million {{ r.inPlace }}. Asking prices only, not sale prices or valuations.</p>',   # 16 Dec 07:41 Chris: "Number of publicly listed residential properties above $3m in (e.g. Byron Shire / Gold Coast etc, needs to update accordingly)"; the market follows the selected tab
    '</div>',
    '</div>',
    '<div style="position: relative; overflow: hidden">',   # the hero, with a landmark of the chosen market out the back
    HERO_PHOTOS,
    '<div aria-hidden="true" style="position: absolute; inset: 0; background: ' + HERO_SCRIM + '"></div>',
    '<div style="position: relative; max-width: 1320px; margin: 0 auto; padding: 64px 40px 56px; display: flex; flex-wrap: wrap; gap: 48px 80px; align-items: flex-end">',
    '<div style="flex: 5 1 620px; display: flex; flex-direction: column; gap: 28px">',
    '<p style="margin: 0; align-self: flex-start; padding: 8px 16px; border-radius: 64px; background: rgba(255,255,255,0.05); font-size: 12px; line-height: 1.4; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">Your buyer\'s agent {{ r.inPlace }} || Market Watch</p>',   # Chris 23:30: bring it back to the buyer\'s agency service
    '<h1 style="margin: 0; font-family: %s; font-weight: 500; font-size: clamp(36px, 3.9vw, 56px); line-height: 1.04; max-width: 780px">The {{ r.head }} Luxury Market, tracked move by move.</h1>' % HF,
    # Chris 23:58: his line, reshaped the way he asked ("like xyz so you don't abc"): each strength followed by what it spares the buyer
    '<div style="display: flex; flex-direction: column; gap: 14px; max-width: 700px">',
    # 13 Dec 00:01 Chris brainstormed "Pay for the view, not the risk." and "Get someone savvy on your side to help you with finding and negotiating your dream home." then "idk" -> my pick: his first as the tagline, his second (tightened) as the line that says what we are
    '<p style="margin: 0; font-size: 20px; line-height: 1.4; color: #FFFFFF">Let us find and negotiate your dream home.</p>',   # 13 Dec 00:04 Chris: his name instead of 'someone savvy'; 15 Dec 12:50 Chris: 'Let us find and negotiate your dream home.'
    '<ul style="list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; color: #B5BCC1">',
    '\n'.join('<li style="display: flex; align-items: baseline; gap: 12px"><span aria-hidden="true" style="flex: 0 0 14px; display: inline-flex; transform: translateY(2px)">'
              '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 7.5l3 3 6-7"></path></svg></span>'
              '<span><span style="font-weight: 500; color: #FFFFFF">%s</span>, %s</span></li>' % pair for pair in [
                  ('Local connections', 'so you don\'t miss the homes that are never advertised.'),
                  ('Data and due diligence', 'so you pay for the view, not the risk.'),
                  ('An expert negotiator', 'so you don\'t overpay.')]),   # 13 Dec 00:04 Chris: "data and due diligence so you pay for the view, not the risk" / "an expert negotiator - so you don't overpay"
    '</ul>',
    '</div>',
    HERO_BUTTONS.rstrip('\n'),
    '<div style="display: flex; flex-wrap: wrap; gap: 12px; align-items: stretch">',   # 13 Dec 08:27 Chris "continue": video thumbnail in the hero, beside the reviews
    REVIEWS.replace('align-self: flex-start; ', ''),
    '<a href="#service" style="text-decoration: none; display: inline-flex; align-items: center; gap: 10px; min-height: 44px; box-sizing: border-box; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 6px 18px 6px 6px; font-size: 13px; line-height: 1.4; color: #FFFFFF">'
    '<span aria-hidden="true" style="display: inline-flex; align-items: center; justify-content: center; width: 52px; height: 32px; border-radius: 4px; background: #081F2F; border: 1px solid rgba(255,255,255,0.2)"><svg aria-hidden="true" width="12" height="12" viewBox="0 0 24 24" fill="#FFFFFF"><path d="M8 5v14l11-7z"></path></svg></span>'
    '<span>Watch || 90 seconds</span></a>',
    '</div>',
    '</div>',
    '<div style="flex: 3 1 340px; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 8px; display: flex; flex-direction: column">',
    '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin: 0 0 14px">',
    '<label for="mw-region" style="position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap">Market</label>',
    '<select id="mw-region" value="{{ region }}" onChange="{{ onRegion }}" style="%s">%s</select>' % (SELECT, ''.join('<option value="%s">%s</option>' % kn for kn in REG)),
    '<span style="%s">above $3 million at a glance || %s</span>' % (LABEL, AS_AT),
    '</div>',
    glance('#numbers', 'live', 'homes for sale above $3 million'),   # Chris, 12 Dec 2026: "above $3m" on the count itself
    glance('#numbers', 'new', 'new to market this week'),
    glance('#changes', 'cuts', 'price cuts since 2 December'),
    glance('#trends', 'gone', 'no longer listed since 2 December'),
    '</div>',
    '</div>',
    HERO_CREDITS,
    '</div>',
    ''])

# ---------------------------------------------------------------- the market in numbers
def tile(big, line, small):
    return ('<div style="background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 24px; display: flex; flex-direction: column; gap: 10px">'
            '<span style="align-self: flex-start; padding: 2px 8px; border: 1px solid rgba(255,255,255,0.2); border-radius: 64px; font-size: 11px; line-height: 1.4; letter-spacing: 0.04em; text-transform: uppercase; color: #B5BCC1">{{ r.name }}</span>'
            '<p style="margin: 0; font-family: %s; font-weight: 500; font-size: 48px; line-height: 1">%s</p>'
            '<p style="margin: 0; font-size: 16px; line-height: 1.5">%s</p>'
            '<p style="margin: 0; font-size: 13px; line-height: 1.5; color: #9CA5AC">%s</p></div>') % (HF, big, line, small)
NUMBERS = '\n'.join([
    '<section id="numbers" style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 40px">',
    '<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 24px 64px">',
    '<div style="display: flex; flex-direction: column; gap: 16px">',
    '<p style="margin: 0; %s">The market in numbers</p>' % LABEL,
    '<h2 style="margin: 0; font-family: %s; font-weight: 500; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1">Every home at $3 million and above, counted.</h2>' % HF,
    '</div>',
    '<p style="margin: 0; max-width: 400px; font-size: 15px; line-height: 1.6; color: #9CA5AC">Counted from the agents\' own listings on %s. Asking prices only, not sale prices or valuations.</p>' % AS_AT,
    '</div>',
    '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px">',
    tile('{{ r.live }}', 'homes for sale at $3 million and above', 'across {{ r.nsub }} suburbs'),
    tile('{{ r.nopct }}', 'advertised with no price', '{{ r.noprice }} of the {{ r.live }} homes'),
    tile('{{ r.median }}', 'median asking price', '{{ r.medianFull }} across the {{ r.priced }} homes with a price or guide'),
    tile('{{ r.five }}', 'asking $5 million and above', '{{ r.ten }} of them at $10 million and above'),
    tile('{{ r.max }}', 'highest asking price', '<a href="{{ r.maxUrl }}" style="display: inline-block; padding: 12px 0; text-decoration: underline; text-decoration-color: rgba(255,255,255,0.4); text-underline-offset: 4px">{{ r.maxAddr }}</a>'),
    tile('{{ r.new }}', 'new to market this week', 'first advertised since %s' % NEW_FROM),
    tile('{{ r.cuts }}', 'price cuts', 'since daily tracking began on 2 December'),
    tile('{{ r.gone }}', 'no longer listed', 'sold, under offer or withdrawn since 2 December'),
    '</div>',
    '<p style="margin: 0; max-width: 980px; font-size: 15px; line-height: 1.6; color: #B5BCC1">Where a guide is a range, its midpoint is used. New listings, price cuts and homes that left the market are counted from the day a home came into the check.</p>',   # 15 Dec 19:46 Chris: same sentence deleted here too
    '</section>',
    '', ''])

# ---------------------------------------------------------------- latest moves
TH = 'padding: 0 16px 12px 0; border-bottom: 1px solid rgba(255,255,255,0.4); text-align: left; vertical-align: bottom; font-size: 12px; font-weight: 500; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
TD = 'padding: 15px 16px 15px 0; border-bottom: 1px solid rgba(255,255,255,0.1); text-align: left; vertical-align: top; font-weight: 400'
RH = 'padding: 4px 16px 4px 0; border-bottom: 1px solid rgba(255,255,255,0.1); text-align: left; vertical-align: top; font-weight: 500'
LINK = 'display: inline-block; padding: 11px 0; text-decoration: underline; text-decoration-color: rgba(255,255,255,0.4); text-underline-offset: 4px'
def moves_table(anchor, title, caption, aria, minw, cols, rows_hole, cells, count, only_if=None):
    assert sum(w for _, w in cols) == 100
    head = '\n'.join('<th scope="col" style="width: %d%%; %s">%s</th>' % (w, TH, n) for n, w in cols)
    body = '\n'.join('<td style="%s">{{ m.%s }}</td>' % (TD, c) for c in cells)
    return '\n'.join([
        '<div id="%s" style="display: flex; flex-direction: column; gap: 20px">' % anchor,
        '<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 24px">',
        '<h3 style="margin: 0; font-family: %s; font-weight: 500; font-size: 24px; line-height: 1.2">%s</h3>' % (HF, title),
        '<p style="margin: 0; font-size: 13px; letter-spacing: 0; color: #9CA5AC">%s || {{ r.%s }}</p>' % (caption, count),
        '</div>',
        '<sc-if value="{{ r.%s }}" hint-placeholder-val="{{ true }}">' % only_if if only_if else '',   # no empty table when there is nothing to list (his rule: "if no stock -> then don't bring it up")
        '<div style="overflow-x: auto">',
        '<table class="mw-t" aria-label="%s" style="width: 100%%; min-width: %dpx; font-size: 15px; line-height: 1.45">' % (aria, minw),
        '<thead>', '<tr>', head, '</tr>', '</thead>',
        '<tbody>',
        '<sc-for list="{{ r.%s }}" as="m" hint-placeholder-count="3">' % rows_hole,
        '<tr>',
        '<th scope="row" style="%s"><a href="{{ m.url }}" style="%s">{{ m.addr }}</a></th>' % (RH, LINK),
        body,
        '</tr>',
        '</sc-for>',
        '</tbody>',
        '</table>',
        '</div>',
        '</sc-if>' if only_if else '',
        '</div>'])
CHIP = 'text-decoration: none; background: #152A3A; border: 1px solid rgba(255,255,255,0.2); border-radius: 4px; padding: 12px 16px; font-size: 14px; line-height: 1.4'
MOVES = '\n'.join([
    '<section id="moves" style="border-top: 1px solid rgba(255,255,255,0.1)">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 48px">',
    '<div style="display: flex; flex-direction: column; gap: 16px; max-width: 980px">',
    '<p style="margin: 0; %s">Latest moves || {{ r.name }}</p>' % LABEL,
    '<h2 style="margin: 0; font-family: %s; font-weight: 500; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1">What changed since the agents advertised it.</h2>' % HF,
    '<p style="margin: 0; color: #B5BCC1">Each address opens the selling agent\'s own listing. No photographs, no ratings and no opinions on any one home.</p>',
    '</div>',
    '<div style="display: flex; flex-wrap: wrap; gap: 12px">',
    '<a href="#changes" style="%s">Price cuts: {{ r.cuts }}</a>' % CHIP,   # 13 Dec 07:45 Chris: "Price cuts: 2"
    '<a href="#trends" style="%s">Trends</a>' % CHIP,
    '</div>',
    '',
    # no 'New to market' table (Chris, 12 Dec 2026 23:48); the count stays in the glance card and the numbers
    moves_table('changes', 'Price cuts', 'Since daily tracking began on %s' % START, 'Price cuts on current listings', 980,
                [('Property', 26), ('Type', 10), ('Changed', 14), ('Was', 16), ('Now', 16), ('Listed by', 18)], 'cutRows', ['type', 'when', 'was', 'now', 'agency'], 'cutCount', only_if='hasCuts'),
    '',
    '<div id="trends" style="display: flex; flex-direction: column; gap: 20px">',
    '<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 24px">',
    '<h3 style="margin: 0; font-family: %s; font-weight: 500; font-size: 24px; line-height: 1.2">Trends in the {{ r.head }} Luxury Market</h3>' % HF,
    '<p style="margin: 0; font-size: 13px; letter-spacing: 0; color: #9CA5AC">From daily tracking, %s to %s</p>' % (START.replace(' December 2026', '') if AS_AT.endswith(' December 2026') else START, AS_AT),
    '</div>',
    '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px">',
    '\n'.join(('<div style="background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 24px; display: flex; flex-direction: column; gap: 10px">'
               '<p style="margin: 0; font-family: %s; font-weight: 500; font-size: 40px; line-height: 1">{{ r.t%dbig }}</p>'
               '<p style="margin: 0; font-family: %s; font-weight: 500; font-size: 20px; line-height: 1.25">{{ r.t%dt }}</p>'
               '<p style="margin: 0; font-size: 15px; line-height: 1.6; color: #B5BCC1">{{ r.t%db }}</p></div>') % (HF, n, HF, n, n) for n in range(1, 7)),
    '</div>',
    SIGNATURE,
    '</div>',
    '',
    '<p style="margin: 0; max-width: 980px; font-size: 13px; line-height: 1.6; color: #9CA5AC">A home that leaves the search results has sold, gone under offer or been withdrawn, and the listing does not always say which. '
    'Source: the agents\' own listings on realestate.com.au, checked daily from %s and shown as at %s.</p>' % (START, AS_AT),
    '</div>',
    '</section>',
    '', ''])

# ---------------------------------------------------------------- by area: table and map
NTH = 'padding: 0 12px 12px 0; border-bottom: 1px solid rgba(255,255,255,0.4); text-align: %s; vertical-align: bottom; font-size: 12px; font-weight: 500; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
NTD = 'padding: 12px 12px 12px 0; border-bottom: 1px solid rgba(255,255,255,0.1); text-align: right; vertical-align: top; font-weight: 400; font-variant-numeric: tabular-nums'
FTD = 'padding: 14px 12px 0 0; border-top: 1px solid rgba(255,255,255,0.4); text-align: right; vertical-align: top; font-weight: 500; font-variant-numeric: tabular-nums'
acols = [('Area', 28, 'left'), ('For sale', 11, 'right'), ('Share of listings', 19, 'right'), ('Price shown', 14, 'right'), ('No price', 13, 'right'), ('$5m and above', 15, 'right')]
assert sum(c[1] for c in acols) == 100
DOT = '<span aria-hidden="true" style="flex: 0 0 8px; width: 8px; height: 8px; border-radius: 50%; background: {{ a.dot }}"></span>'
AREA_TABLE = '\n'.join([
    '<div style="overflow-x: auto">',
    '<table class="mw-t" aria-label="Homes for sale by area" style="width: 100%; min-width: 640px; font-size: 15px; line-height: 1.45">',
    '<thead>', '<tr>',
    '\n'.join('<th scope="col" style="width: %d%%; %s">%s</th>' % (w, NTH % al, n) for n, w, al in acols),
    '</tr>', '</thead>',
    '<tbody>',
    '<sc-for list="{{ areas }}" as="a" hint-placeholder-count="8">',
    '<tr onMouseEnter="{{ a.enter }}" onMouseLeave="{{ a.leave }}">',
    '<th scope="row" style="padding: 0 12px 0 0; border-bottom: 1px solid rgba(255,255,255,0.1); text-align: left; vertical-align: top; font-weight: 500">'
    '<sc-if value="{{ a.isMap }}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{ a.pick }}" onFocus="{{ a.enter }}" onBlur="{{ a.leave }}" style="font: inherit; font-weight: 500; color: #FFFFFF; background: none; border: 0; margin: 0; padding: 12px 0; min-height: 44px; cursor: pointer; text-align: left; display: inline-flex; align-items: center; gap: 10px">' + DOT + '{{ a.name }}</button></sc-if>'
    '<sc-if value="{{ a.noMap }}" hint-placeholder-val="{{ false }}"><span style="display: inline-flex; align-items: center; gap: 10px; padding: 12px 0; min-height: 44px; box-sizing: border-box">' + DOT + '{{ a.name }}</span></sc-if></th>',
    '<td style="%s">{{ a.live }}</td>' % NTD,
    '<td style="%s"><div style="display: flex; align-items: center; justify-content: flex-end; gap: 8px"><div aria-hidden="true" style="flex: 0 0 48px; height: 6px; border-radius: 3px; background: rgba(255,255,255,0.1)"><div style="width: {{ a.barW }}; height: 6px; border-radius: 3px; background: #FFFFFF"></div></div><span style="flex: 0 0 34px">{{ a.share }}</span></div></td>' % NTD,
    '<td style="%s">{{ a.priced }}</td>' % NTD,
    '<td style="%s">{{ a.noprice }}</td>' % NTD,
    '<td style="%s">{{ a.five }}</td>' % NTD,
    '</tr>',
    '</sc-for>',
    '</tbody>',
    '<tfoot>', '<tr>',
    '<th scope="row" style="padding: 14px 12px 0 0; border-top: 1px solid rgba(255,255,255,0.4); text-align: left; vertical-align: top; font-weight: 500">All areas</th>',
    '<td style="%s">{{ r.live }}</td>' % FTD, '<td style="%s">100%%</td>' % FTD, '<td style="%s">{{ r.priced }}</td>' % FTD, '<td style="%s">{{ r.noprice }}</td>' % FTD, '<td style="%s">{{ r.five }}</td>' % FTD,
    '</tr>', '</tfoot>',
    '</table>',
    '</div>'])
AREA_TABLE = AREA_TABLE.replace(NTD.replace('12px 12px 12px 0', 'X'), 'X')  # no-op guard

def region_svg(k):
    m = maps[k]
    out = ['<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}">' % (k, 'true' if k == 'byron' else 'false'),
           '<svg aria-hidden="true" viewBox="0 0 %d %d" preserveAspectRatio="none" style="position: absolute; left: 0; top: 0; width: 100%%; height: 100%%; display: block">' % (W, m['H']),
           '<path d="%s" vector-effect="non-scaling-stroke" fill="#10273A" stroke="rgba(255,255,255,0.5)" stroke-width="1"></path>' % m['land']]
    if m['shire']:
        out.append('<path d="%s" vector-effect="non-scaling-stroke" fill="#1A364B" stroke="rgba(255,255,255,0.5)" stroke-width="1"></path>' % m['shire'])
    for a in m['areas']:
        i = '%s_%s' % (k, a['key'])
        out.append('<path d="%s" vector-effect="non-scaling-stroke" style="fill: {{ m.%s.fill }}; stroke: {{ m.%s.stroke }}; stroke-width: {{ m.%s.sw }}; cursor: pointer" '
                   'onMouseEnter="{{ m.%s.enter }}" onMouseLeave="{{ leave }}" onClick="{{ m.%s.pick }}"></path>' % (a['d'], i, i, i, i, i))
    out += ['</svg>', '</sc-if>']
    return '\n'.join(out)
ZBTN = 'width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; background: rgba(8,31,47,0.92); color: #FFFFFF; border: 1px solid rgba(255,255,255,0.4); border-radius: 4px; padding: 0; cursor: pointer'
CARDLINE = 'font-size: 13px; line-height: 1.5; color: #B5BCC1'
MAP = '\n'.join([
    '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px">',
    '<label for="mw-area" style="%s">Suburb</label>' % LABEL,
    '<select id="mw-area" value="{{ pick }}" onChange="{{ onArea }}" style="%s; flex: 1 1 200px"><sc-for list="{{ opts }}" as="o" hint-placeholder-count="6"><option value="{{ o.key }}">{{ o.label }}</option></sc-for></select>' % SELECT,
    '</div>',
    '<div style="overflow-x: auto">',
    '<div onPointerDown="{{ panStart }}" onPointerMove="{{ panMove }}" onPointerUp="{{ panEnd }}" onPointerLeave="{{ panEnd }}" style="position: relative; width: %dpx; height: {{ v.H }}px; background: #061622; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; overflow: hidden; user-select: none; cursor: {{ v.cursor }}">' % W,
    '<div style="position: absolute; left: {{ v.tx }}px; top: {{ v.ty }}px; width: {{ v.w }}px; height: {{ v.h }}px; transition: {{ v.tr }}">',
    '\n'.join(region_svg(k) for k, _ in REG),
    '<div style="position: absolute; left: {{ v.seaX }}; top: {{ v.seaY }}; %s; font-size: 11px; line-height: 16px; white-space: nowrap; visibility: {{ v.seaV }}; pointer-events: none">Pacific Ocean</div>' % LABEL,
    '<sc-for list="{{ marks }}" as="a" hint-placeholder-count="6">',
    '<div style="position: absolute; left: {{ a.px }}%; top: {{ a.py }}%; width: 0; height: 0; z-index: {{ a.zx }}">'
    '<button type="button" aria-label="{{ a.aria }}" aria-pressed="{{ a.pressed }}" onClick="{{ a.pick }}" onMouseEnter="{{ a.enter }}" onMouseLeave="{{ leave }}" onFocus="{{ a.enter }}" onBlur="{{ leave }}" '
    'style="position: absolute; left: {{ a.bo }}px; top: {{ a.bo }}px; width: {{ a.dia }}px; height: {{ a.dia }}px; box-sizing: border-box; border-radius: 50%; border: 1.5px solid #FFFFFF; background: {{ a.bg }}; color: {{ a.fg }}; '
    'font: inherit; font-size: {{ a.fs }}px; font-weight: 500; line-height: 1; padding: 0; cursor: pointer">{{ a.live }}</button>'
    '<span style="position: absolute; left: {{ a.ll }}; right: {{ a.lr }}; top: {{ a.lt }}; bottom: {{ a.lb }}; transform: {{ a.ltf }}; white-space: nowrap; font-size: 12px; line-height: 16px; font-weight: 500; color: #FFFFFF; '
    'text-shadow: 0 0 4px #071B29, 0 0 4px #071B29, 0 0 2px #071B29; visibility: {{ a.lv }}; pointer-events: none">{{ a.name }}</span>'
    '</div>',
    '</sc-for>',
    '</div>',
    '<div style="position: absolute; right: 8px; bottom: 8px; display: flex; flex-direction: column; gap: 6px">'
    '<button type="button" aria-label="Zoom in" onClick="{{ zoomIn }}" disabled="{{ v.inOff }}" style="%s; opacity: {{ v.inOp }}"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M8 3v10M3 8h10"></path></svg></button>'
    '<button type="button" aria-label="Zoom out" onClick="{{ zoomOut }}" disabled="{{ v.outOff }}" style="%s; opacity: {{ v.outOp }}"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M3 8h10"></path></svg></button></div>' % (ZBTN, ZBTN),
    '<div style="position: absolute; left: 12px; bottom: 10px; display: flex; flex-direction: column; gap: 4px; pointer-events: none">'
    '<div style="width: {{ v.barW }}px; height: 5px; box-sizing: border-box; border: 1px solid #FFFFFF; border-top: 0"></div>'
    '<span style="font-size: 11px; line-height: 14px; color: #B5BCC1; text-shadow: 0 0 4px #071B29, 0 0 4px #071B29">{{ v.barLabel }}</span></div>',
    '</div>',
    '</div>',
    '<div style="box-sizing: border-box; width: %dpx; max-width: 100%%; background: #071B29; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 16px 20px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 12px 24px">' % (W + 2)
    + '<div style="flex: 1 1 180px; min-width: 0; display: flex; flex-direction: column; gap: 4px">'
    '<span style="font-size: 11px; line-height: 16px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">Selected suburb</span>'
    '<span style="font-family: %s; font-weight: 500; font-size: 20px; line-height: 1.25">{{ card.name }}</span>'
    '<span style="%s">{{ card.incl }}</span></div>' % (HF, CARDLINE)
    + '<div style="flex: 0 1 190px; display: flex; flex-direction: column; gap: 2px">'
    '<div style="display: flex; align-items: baseline; gap: 8px"><span style="font-family: %s; font-weight: 500; font-size: 36px; line-height: 1">{{ card.live }}</span><span style="font-size: 13px; line-height: 1.4">{{ card.liveLabel }}</span></div>'
    '<span style="margin-top: 6px; %s">{{ card.l1 }}</span><span style="%s">{{ card.l2 }}</span><span style="%s">{{ card.l3 }}</span></div>' % (HF, CARDLINE, CARDLINE, CARDLINE)
    + '<div style="flex: 1 1 100%; min-width: 0; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 12px; display: flex; flex-direction: column; gap: 6px">'
    '<span style="font-size: 11px; line-height: 16px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">Homes for sale in {{ card.name }} || each opens its listing on realestate.com.au</span>'
    '<div style="max-height: 266px; overflow-y: auto; display: flex; flex-direction: column">'
    '<sc-for list="{{ card.homes }}" as="h" hint-placeholder-count="4">'
    '<a href="{{ h.url }}" style="display: flex; align-items: center; gap: 10px; min-height: 44px; box-sizing: border-box; padding: 4px 8px 4px 0; border-bottom: 1px solid rgba(255,255,255,0.08); text-decoration: none; color: #FFFFFF; font-size: 14px; line-height: 1.35">'
    '<span aria-hidden="true" style="flex: 0 0 8px; width: 8px; height: 8px; border-radius: 50%; background: #FFFFFF"></span>'
    '<span style="flex: 1 1 auto; min-width: 0; text-decoration: underline; text-decoration-color: rgba(255,255,255,0.4); text-underline-offset: 4px">{{ h.addr }}</span>'
    '<span style="flex: 0 1 44%; min-width: 0; text-align: right; color: #B5BCC1; font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{{ h.price }}</span>'
    '</a>'
    '</sc-for>'
    '</div></div>'
    + '</div>',
    '<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #9CA5AC">{{ v.note }} Each circle carries the number of homes for sale at $3 million and above on %s, and a bigger circle means more homes. '
    'Choose a suburb from the list or on the map for its numbers and its homes, and use the buttons to zoom. {{ v.credit }}</p>' % AS_AT])

READ = lambda n: ('<div style="display: flex; flex-direction: column; gap: 8px"><p style="margin: 0; font-family: %s; font-weight: 500; font-size: 22px; line-height: 1.25">{{ r.read%dt }}</p>'
                  '<p style="margin: 0; font-size: 16px; line-height: 1.65; color: #B5BCC1">{{ r.read%db }}</p></div>') % (HF, n, n)
AREAS = '\n'.join([
    '<section id="areas">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-wrap: wrap; gap: 64px 72px">',
    '<div style="flex: 3 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 28px">',
    '<div style="display: flex; flex-direction: column; gap: 16px">',
    '<p style="margin: 0; %s">By area || {{ r.name }}</p>' % LABEL,
    '<h2 style="margin: 0; font-family: %s; font-weight: 500; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1">Where the stock sits.</h2>' % HF,
    '</div>',
    AREA_TABLE,
    '<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #B5BCC1">Homes advertised for sale at $3 million and above on %s. Share of listings is each area\'s part of the market\'s total, rounded to the nearest whole number. '
    'The $5 million column counts homes with a price or guide at that level, using the midpoint where a guide is a range. Areas with nothing for sale are left out.</p>' % AS_AT,
    '</div>',
    '<div style="flex: 2 1 400px; min-width: 0; display: flex; flex-direction: column; gap: 16px">',
    '<p style="margin: 0; %s">On the map</p>' % LABEL,
    '<h3 style="margin: 0; font-family: %s; font-weight: 500; font-size: 20px; line-height: 1.2">Where the {{ r.live }} homes sit</h3>' % HF,
    MAP,
    '</div>',
    '</div>',
    '</section>'])

# ---------------------------------------------------------------- page script
SCRIPT = '''<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":1440,"height":8400}}'>
class Component extends DCLogic {
mwData() { return this._mwD || (this._mwD = @DATA@); }
mwGeo() { return this._mwG || (this._mwG = @GEO@); }
mwMap(rk) { const G = this.mwGeo(); return G[rk] || G.byron; }
mwIndex(rk) {
this._mwI = this._mwI || {};
if (!this._mwI[rk]) {
const ix = { by: {}, row: {} };
this.mwMap(rk).areas.forEach(function (a) { ix.by[a.key] = a; a.rows.forEach(function (n) { ix.row[n] = a.key; }); });
this._mwI[rk] = ix;
}
return this._mwI[rk];
}
mwState() {
const s = Object.assign({ region: 'byron', pick: null, hover: null, zi: 0, cx: 230, cy: 260, drag: false }, this.state || {});
if (!this.mwGeo()[s.region]) s.region = 'byron';
if (!s.pick || !this.mwIndex(s.region).by[s.pick]) s.pick = this.mwMap(s.region).areas[0].key;
return s;
}
mwRegion(k) {
if (!this.mwGeo()[k]) return;
const g = this.mwMap(k);
this._mwPan = null;
this.setState({ region: k, hover: null, pick: g.areas[0].key, zi: 0, cx: g.W / 2, cy: g.H / 2, drag: false });
}
mwPick(k) {
if (this._mwDragged) return;
const s = this.mwState(), a = this.mwIndex(s.region).by[k];
if (!a) return;
this.setState(s.zi > 0 ? { pick: k, hover: null, cx: a.x, cy: a.y } : { pick: k, hover: null });
}
mwZoom(dir) {
const s = this.mwState(), zi = Math.max(0, Math.min(3, s.zi + dir));
if (zi === s.zi) return;
const a = this.mwIndex(s.region).by[s.pick];
this.setState(s.zi === 0 && a ? { zi: zi, cx: a.x, cy: a.y } : { zi: zi });
}
mwAreaH(rk, k) {
const me = this, h = this.mwHandlers(), id = rk + '|' + k;
return h.area[id] || (h.area[id] = { pick: function () { me.mwPick(k); }, enter: function () { me.setState({ hover: k }); } });
}
mwHandlers() {
if (this._mwH) return this._mwH;
const me = this, h = { region: {}, area: {} }, Z = [1, 1.6, 2.5, 4];
h.noop = function () {};
h.onRegion = function (e) { me.mwRegion(e.target.value); };
h.onArea = function (e) { me.mwPick(e.target.value); };
h.leave = function () { me.setState({ hover: null }); };
h.zoomIn = function () { me.mwZoom(1); };
h.zoomOut = function () { me.mwZoom(-1); };
h.panStart = function (e) {
const s = me.mwState();
if (s.zi === 0 || e.pointerType !== 'mouse' || e.button !== 0) return;
me._mwPan = { x: e.clientX, y: e.clientY, cx: s.cx, cy: s.cy, moved: false };
};
h.panMove = function (e) {
const p = me._mwPan;
if (!p) return;
const dx = e.clientX - p.x, dy = e.clientY - p.y;
if (!p.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
p.moved = true;
const s = me.mwState(), g = me.mwMap(s.region), z = Z[s.zi], hw = g.W / (2 * z), hh = g.H / (2 * z);
me.setState({ drag: true, cx: Math.max(hw, Math.min(g.W - hw, p.cx - dx / z)), cy: Math.max(hh, Math.min(g.H - hh, p.cy - dy / z)) });
};
h.panEnd = function () {
const p = me._mwPan;
if (!p) return;
me._mwPan = null;
if (p.moved) {
me._mwDragged = true;
setTimeout(function () { me._mwDragged = false; }, 0);
me.setState({ drag: false });
}
};
Object.keys(this.mwData()).forEach(function (k) { h.region[k] = function () { me.mwRegion(k); }; });
return (this._mwH = h);
}
renderVals() {
const me = this, s = this.mwState(), D = this.mwData(), h = this.mwHandlers();
const r = D[s.region] || D.byron, g = this.mwMap(r.key), ix = this.mwIndex(r.key);
const Z = [1, 1.6, 2.5, 4], z = Z[s.zi], W = g.W, H = g.H;
let tx = 0, ty = 0;
if (s.zi > 0) {
tx = Math.round(Math.min(0, Math.max(W - W * z, W / 2 - s.cx * z)));
ty = Math.round(Math.min(0, Math.max(H - H * z, H / 2 - s.cy * z)));
}
const act = s.hover && ix.by[s.hover] ? s.hover : s.pick;
const marks = g.areas.map(function (a) {
const on = a.key === act, hh = me.mwAreaH(r.key, a.key), o = a.off + 'px', sd = a.side;
return { key: a.key, name: a.name, live: a.live, px: a.px, py: a.py, dia: a.dia, bo: -a.dia / 2, fs: a.dia < 20 ? 11 : 12, zx: on ? 2 : 1,
fill: on ? 'rgba(255,255,255,0.28)' : 'rgba(255,255,255,0.08)', stroke: on ? '#FFFFFF' : 'rgba(255,255,255,0.38)', sw: on ? 2 : 1, bg: on ? '#FFFFFF' : 'rgba(8,31,47,0.78)', fg: on ? '#081F2F' : '#FFFFFF',
lv: on || s.zi >= a.z ? 'visible' : 'hidden',
ll: sd === 'right' ? o : sd === 'above' || sd === 'below' || sd === 'br' || sd === 'ar' ? '0' : 'auto',
lr: sd === 'left' ? o : sd === 'bl' || sd === 'al' ? '0' : 'auto',
lt: sd === 'right' || sd === 'left' ? '-8px' : sd === 'below' || sd === 'bl' || sd === 'br' ? o : 'auto',
lb: sd === 'above' || sd === 'al' || sd === 'ar' ? o : 'auto',
ltf: sd === 'above' || sd === 'below' ? 'translateX(-50%)' : 'none',
pressed: a.key === s.pick, pick: hh.pick, enter: hh.enter, aria: a.name + ', ' + a.live + (a.live === 1 ? ' home' : ' homes') + ' for sale' };
});
const m = {}, show = {}, G = this.mwGeo();
Object.keys(G).forEach(function (rk) {
show[rk] = rk === r.key;
G[rk].areas.forEach(function (a) {
const on = rk === r.key && a.key === act, hh = me.mwAreaH(rk, a.key);
m[rk + '_' + a.key] = { fill: on ? 'rgba(255,255,255,0.28)' : 'rgba(255,255,255,0.08)', stroke: on ? '#FFFFFF' : 'rgba(255,255,255,0.38)', sw: on ? 2 : 1, pick: hh.pick, enter: hh.enter };
});
});
show.qld = r.key === 'gc'; show.nsw = !show.qld;
const opts = g.areas.map(function (a) { return { key: a.key, label: a.name + ' (' + a.live + ')' }; });
const A = ix.by[act] || g.areas[0], inc = A.incl || [];
const card = { name: A.name, live: A.live, liveLabel: A.live === 1 ? 'home for sale' : 'homes for sale', l1: A.priced + ' with a price', l2: A.noprice + ' without a price', l3: A.l3,
incl: inc.length === 0 ? '' : 'Includes ' + (inc.length === 1 ? inc[0] : inc.slice(0, -1).join(', ') + ' and ' + inc[inc.length - 1]),
homes: (A.homes || []).map(function (h) { return { addr: h[0], price: h[1], url: 'https://www.realestate.com.au/' + h[2] }; }) };
const areas = r.areas.map(function (a) {
const k = ix.row[a.name] || null, on = !!k && k === act, hh = k ? me.mwAreaH(r.key, k) : null;
return { name: a.name, live: a.live, share: a.share, barW: a.bar + '%', priced: a.priced, noprice: a.noprice, five: a.five, dot: on ? '#FFFFFF' : 'rgba(255,255,255,0.25)', isMap: !!k, noMap: !k,
pick: k ? hh.pick : h.noop, enter: k ? hh.enter : h.noop, leave: k ? h.leave : h.noop };
});
const rb = {};
Object.keys(D).forEach(function (k) {
const on = k === r.key;
rb[k] = { on: on, pick: h.region[k], bg: on ? '#FFFFFF' : 'transparent', fg: on ? '#081F2F' : '#B5BCC1', bd: on ? '#FFFFFF' : 'rgba(255,255,255,0.3)' };
});
const pk = g.pxkm * z;
let km = 0.5;
[1, 2, 5, 10, 20, 50].forEach(function (c) { if (c * pk <= 110) km = c; });
const sea = g.sea;
const v = { tx: tx, ty: ty, w: Math.round(W * z), h: Math.round(H * z), H: H,
seaX: sea ? sea[0] + '%' : '0', seaY: sea ? sea[1] + '%' : '0', seaV: sea ? 'visible' : 'hidden',
tr: s.drag ? 'none' : 'left 0.28s ease, top 0.28s ease, width 0.28s ease, height 0.28s ease', cursor: s.zi > 0 ? (s.drag ? 'grabbing' : 'grab') : 'default',
barW: Math.round(km * pk), barLabel: km === 0.5 ? '500 metres' : km === 1 ? '1 kilometre' : km + ' kilometres', inOff: s.zi === 3, outOff: s.zi === 0, inOp: s.zi === 3 ? 0.4 : 1, outOp: s.zi === 0 ? 0.4 : 1,
note: 'Drawn to scale from official suburb boundaries.' + (g.est ? ' An estate that agents advertise as a suburb is counted in the suburb it sits in.' : ''),
credit: 'Suburb boundaries: Administrative Boundaries \\u00A9 Geoscape Australia, licensed by the Commonwealth of Australia under Creative Commons Attribution 4.0 International (CC BY 4.0).' + (g.src === 'geo+osm' ? ' Shire outline and coastline \\u00A9 OpenStreetMap contributors.' : '') };
return { region: r.key, pick: s.pick, r: r, rb: rb, m: m, show: show, marks: marks, opts: opts, card: card, areas: areas, v: v, leave: h.leave, onRegion: h.onRegion, onArea: h.onArea,
zoomIn: h.zoomIn, zoomOut: h.zoomOut, panStart: h.panStart, panMove: h.panMove, panEnd: h.panEnd };
}
}
</script>'''.replace('@DATA@', js(D)).replace('@GEO@', js(GEOJS))

# ---------------------------------------------------------------- service band and buying guide
# Chris, 12 Dec 2026 23:18-23:31: "Get our luxury property buying guide ... adjusted for Byron / etc (per drop down)",
# "we still need to bring it all back to a buyer's agency service", "Don't explain the website rather get them emotionally
# involved and point out benefits to them". Facts in the guide were checked on government pages on 12 Dec 2026 (see NOTES.md).
BTN_W = 'text-decoration: none; display: inline-flex; align-items: center; gap: 10px; background: #FFFFFF; color: #081F2F; border: 1px solid #FFFFFF; border-radius: 4px; padding: 12px 18px; font-size: 16px; font-weight: 500; line-height: 1.4'
BTN_O = 'text-decoration: none; display: inline-flex; align-items: center; background: transparent; color: #FFFFFF; border: 1px solid rgba(255,255,255,0.4); border-radius: 4px; padding: 12px 18px; font-size: 16px; font-weight: 500; line-height: 1.4'
H2S = 'margin: 0; font-family: %s; font-weight: 500; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1' % HF
CALL = 'https://calendly.com/christian-baumannproperty/30min'
GUIDE_CHECKED = '12 December 2026'   # the day the guide's legal, duty and planning facts were last checked against their sources; NOT the data date (AS_AT). Change it only after re-checking the sources.

def step(n, title, text):
    return ('<div style="background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 24px; display: flex; flex-direction: column; gap: 10px">'
            '<p style="margin: 0; %s">%s</p>'
            '<p style="margin: 0; font-family: %s; font-weight: 500; font-size: 22px; line-height: 1.2">%s</p>'
            '<p style="margin: 0; color: #B5BCC1">%s</p></div>') % (LABEL, n, HF, title, text)

# Chris 23:36-23:37: "To get an advantage, it's crucial to have the contact/network but also knowing the data. Esp. with luxury assets,
# comparables are more tricky to find" and "Add a VSL I think" -> the band says network + data, and carries the slot for his video sales letter.
VIDEO = ('<div style="flex: 1 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 12px">\n'
         '<button type="button" aria-label="Play the video" style="position: relative; width: 100%; aspect-ratio: 16 / 9; padding: 0; font: inherit; color: #FFFFFF; background: #152A3A; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; cursor: pointer; display: flex; align-items: center; justify-content: center">'
         '<span aria-hidden="true" style="display: inline-flex; align-items: center; justify-content: center; width: 72px; height: 72px; border-radius: 64px; background: #FFFFFF"><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="#081F2F"><path d="M8 5v14l11-7z"></path></svg></span>'
         '<span style="position: absolute; left: 20px; bottom: 16px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">[Video: Christian, about 90 seconds]</span>'
         '</button>\n'
         '<p style="margin: 0; font-size: 14px; line-height: 1.6; color: #B5BCC1">Watch how we buy for our clients, in 90 seconds.</p>\n'
         '</div>')
SERVICE = '\n'.join([
    '<section id="service" style="border-top: 1px solid rgba(255,255,255,0.1)">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 32px">',
    '<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 32px 64px">',
    '<div style="flex: 1 1 520px; min-width: 0; display: flex; flex-direction: column; gap: 20px">',
    '<p style="margin: 0; %s">Your buyer\'s agent {{ r.inPlace }}</p>' % LABEL,
    '<h2 style="%s">We find the homes others never see, and make sure you don\'t overpay.</h2>' % H2S,   # 23:47 Chris: the 'network finds / data makes sure' headline "sounds weird"
    '<p style="margin: 0; max-width: 640px; color: #B5BCC1">At the top end, the best homes are rarely advertised and comparable sales are hard to find. You need both: the contacts to hear about a home first, and the numbers to know what it is worth. We bring both, and we work only for you, never for the seller.</p>',
    '<div style="display: flex; flex-wrap: wrap; gap: 12px 16px; align-items: center">',
    '<a href="#off-market-form" style="%s">Submit your brief %s</a>' % (BTN_W, ICON),
    '<a href="%s" style="%s">Book a 30-minute call</a>' % (CALL, BTN_O),
    '</div>',
    '</div>',
    VIDEO,
    '</div>',
    '<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 16px">',
    step('01', 'Your brief', 'Tell us how you want to live and what you will not compromise on. We turn it into a search plan.'),
    step('02', 'The network', 'Every home on the market, plus the ones that never reach the portals, through our network of local agents.'),
    step('03', 'The data', 'Every listing above $3 million tracked daily, and the guide on any home you like tested against recorded sales, so you know what it is really worth.'),
    step('04', 'The checks and the deal', 'We inspect in person, check flood, fire, title and approvals, then negotiate on evidence through to settlement.'),
    '</div>',
    '</div>',
    '</section>',
    ''])

PLUS = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-linecap="round"><path d="M7 2v10M2 7h10"></path></svg>'
def chapter(num, title, paras, cond=None):
    d = ('<details class="mw-g" style="border-top: 1px solid rgba(255,255,255,0.1)">'
         '<summary style="display: flex; align-items: center; gap: 16px; min-height: 44px; padding: 14px 0; cursor: pointer; list-style: none">'
         '<span style="flex: 0 0 28px; %s">%s</span>'
         '<span style="flex: 1 1 auto; font-family: %s; font-weight: 500; font-size: 20px; line-height: 1.3">%s</span>'
         '<span class="mw-x" aria-hidden="true" style="flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border: 1px solid rgba(255,255,255,0.2); border-radius: 64px; transition: transform 0.2s ease">%s</span>'
         '</summary>'
         '<div style="padding: 0 0 22px 44px; max-width: 760px; display: flex; flex-direction: column; gap: 12px; color: #B5BCC1">%s</div>'
         '</details>') % (LABEL, num, HF, title, PLUS, ''.join('<p style="margin: 0">%s</p>' % p for p in paras))
    if cond:
        d = '<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}">\n%s\n</sc-if>' % (cond, 'true' if cond in ('byron', 'nsw') else 'false', d)
    return d

PLAN = ('In New South Wales the planning certificate attached to the contract shows whether flood controls, bush fire prone land or coastal hazards apply to the land. '
        'Read it before you inspect, and get an insurance quote before you sign.')
OVERSEAS = 'Buying from overseas? Until 30 June 2029, foreign persons, including temporary residents, cannot buy an established home in Australia unless an exception applies.'
CHAPTERS = [
    chapter('01', 'Know what it is worth before you fall for it.', [
        '{{ r.noprice }} of the {{ r.live }} homes for sale above $3 million {{ r.inPlace }} carry no advertised price ({{ r.nopct }} on %s). With no number on the listing, the first figure you say sets the negotiation.' % AS_AT,
        'So know the value first. Compare the home with recorded sales, check how long it has been for sale and whether the price has already moved. Market Watch tracks those moves for you every day.']),
    chapter('02', 'Pay for the view, not the risk.', [
        'The best positions here carry the most exposure. On the beachfront it is erosion: Byron Shire Council names beach erosion and shoreline recession as key hazards on its open coast. Creek flats flood, as Mullumbimby and the north of the Shire did in 2022, and forested hinterland blocks can sit on bush fire prone land.',
        PLAN], 'byron'),
    chapter('02', 'Pay for the view, not the risk.', [
        'This region has lived through its flood risk. In February 2022 the Tweed River at Murwillumbah peaked at 6.51 metres and the Wilsons River at Lismore reached 14.4 metres, both above every flood on record. Ask how the home, and the road to it, went in 2022.',
        PLAN], 'nr'),
    chapter('02', 'Pay for the view, not the risk.', [
        'Water is what you pay for here, so check what it can do. The City of Gold Coast sells a flood level search report for any property: compare its designated flood level with the floor level of the home. The City\'s code sets habitable floors at or above that level plus 300 millimetres, so a lower floor is a question to ask.',
        'On the beachfront, building and maintaining the seawall is the owner\'s job, and the City calls a certified seawall the best protection against erosion. Ask for the certification, and get an insurance quote before you sign.'], 'gc'),
    chapter('03', 'Pay only for what is approved.', [
        'In the hinterland, part of the price is often a studio, a cabin, a second dwelling or a pool. Ask for the council approval and the occupation certificate for every building you are paying for, and for the approval to operate the septic system.',
        'Then read the survey. The driveway you arrive on may cross a neighbour\'s land, and an easement can sit exactly where you planned the pool. An unapproved building is a risk you inherit at settlement.'], 'byron'),
    chapter('03', 'Pay only for what is approved.', [
        'On acreage behind Ballina and Lennox Head, part of the price is often a studio, a second dwelling or a pool. Ask for the council approval and the occupation certificate for every building you are paying for, and for the approval to operate the septic system.',
        'In the beachside estates of the Tweed Coast, ask about building covenants and any community or strata levies before you plan changes. Then read the survey for easements and rights of way.'], 'nr'),
    chapter('03', 'Look at the wall before the kitchen.', [
        'On a canal or riverfront home, the revetment wall that holds your land is yours to maintain, along with the pontoon, jetty and boat ramp. The City of Gold Coast warns that walls can collapse if they are not maintained, and it may hold no records for a wall built by the estate\'s developer.',
        'Have an engineer inspect the wall and check the approvals for every structure on the water before you sign. Make sure the canal suits your boat too: size and draft are the owner\'s responsibility.'], 'gc'),
    chapter('04', 'Know how you can use it.', [
        'Planning to holiday-let the home while you are away? Since 23 September 2024, most of Byron Shire limits holiday letting without a host on site to 60 days a year. Two mapped precincts, in and around the Byron Bay town centre and at Brunswick Heads, allow it all year.',
        'Check which side of the line the home sits on before you count the income.'], 'byron'),
    chapter('04', 'Know how you can use it.', [
        'Planning to holiday-let the home while you are away? Ballina Shire limits holiday letting without a host on site to 180 days a year. Tweed Shire had no day limit under the New South Wales rules published in April 2024, and those rules are under review.',
        'Check the current position for the address before you count the income.'], 'nr'),
    chapter('04', 'In an apartment, you buy the building too.', [
        '{{ r.apt }} of the {{ r.live }} homes for sale above $3 million on the Gold Coast are apartments (%s). With an apartment you buy a share of the building, and of its bills.' % AS_AT,
        'Read the body corporate records before you sign: the levies, the sinking fund forecast, any defect reports and the by-laws on letting, pets and renovations.'], 'gc'),
    chapter('05', 'Budget for the duty.', [
        'On a $5 million home, New South Wales transfer duty is $273,237 for contracts dated from 1 July 2026 to 30 June 2027. Above $3,870,000 the premium rate applies: $7 on every $100.',
        'On acreage, the premium rate is worked out only on the share of the value that belongs to the first two hectares, which can change the sum on a hinterland estate. Have your solicitor confirm the figure before you set your limit.'], 'nsw'),
    chapter('05', 'Budget for the duty.', [
        'On a $5 million purchase, Queensland transfer duty is $268,025, or $260,850 with the home concession if you will live there. Above $1 million the rate is $5.75 on every $100.',
        'Add legal fees, a building and pest inspection and the specialist checks, and have your solicitor confirm the figure before you set your limit.'], 'qld'),
    chapter('06', 'Know your rights before you sign.', [
        'A private sale in New South Wales gives you five business days to cool off after exchange, and walking away in that time costs 0.25% of the price. At auction there is no cooling off.',
        'In a contested sale the seller may only accept your offer if you waive the cooling-off period with a certificate from your solicitor. So have the contract reviewed and your checks done before you make the offer, not after.',
        OVERSEAS], 'nsw'),
    chapter('06', 'Know your rights before you sign.', [
        'A private sale in Queensland gives you five business days to cool off, and walking away in that time can cost up to 0.25% of the price. At auction there is no cooling off.',
        'Since 1 August 2025 the seller must hand you a disclosure statement before you sign. It does not have to cover flood history, structural soundness or past building approvals, so those checks are still yours.',
        OVERSEAS], 'qld'),
    chapter('07', 'Ask what is not advertised.', [
        'Some homes never reach the portals. Use our network to hear about them first: less competition, more discretion.',
        'Tell us the property you are after and <a href="#off-market-form">submit your brief</a>.']),
    chapter('08', 'Take someone who is on your side.', [
        'The selling agent works for the seller. We work only for you: we inspect the home in person, look at it with an engineer\'s eye, tell you what it is worth and negotiate the price and terms.',
        'Found your dream home? <a href="#risk-check">Send us the listing</a> before you inspect it.']),
]

def sources(cond, pairs):
    return ('<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}">\n'
            '<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #9CA5AC">Sources: %s</p>\n</sc-if>') % (
        cond, 'true' if cond == 'byron' else 'false', ' || '.join('<a href="%s">%s</a>' % (u, n) for n, u in pairs))
S_REVNSW = ('Revenue NSW', 'https://www.revenue.nsw.gov.au/taxes-duties-levies-royalties/transfer-duty/understanding-transfer-duty/calculate-transfer-duty')
S_NSWGOV = ('NSW Government', 'https://www.nsw.gov.au/housing-and-construction/buying-and-selling-property/buying-property-nsw/contracts-and-deposits')
S_ATO = ('Australian Taxation Office', 'https://www.ato.gov.au/individuals-and-families/investments-and-assets/foreign-resident-investments/foreign-investment-in-australia/types-of-property-a-foreign-person-can-buy')
GUIDE_SOURCES = [
    sources('byron', [S_REVNSW, S_NSWGOV,
                      ('NSW Planning', 'https://www.planning.nsw.gov.au/the-planning-system/housing/short-term-rental-accommodation/byron-shire'),
                      ('Byron Shire Council', 'https://www.byron.nsw.gov.au/Environment-Resilience/Environmental-Hazards/Storms-Coastal-Management/Coastal-hazards-and-storms'), S_ATO]),
    sources('nr', [S_REVNSW, S_NSWGOV,
                   ('NSW Planning', 'https://www.planning.nsw.gov.au/the-planning-system/housing/short-term-rental-accommodation'),
                   ('Ballina Shire Council', 'https://www.ballina.nsw.gov.au/Plan-Build-and-Business/Building-and-Renovations/Short-Term-Rental-Accommodation'),
                   ('Australian Institute for Disaster Resilience', 'https://knowledge.aidr.org.au/resources/flood-flooding-new-south-wales-2022/'), S_ATO]),
    sources('gc', [('Queensland Revenue Office', 'https://qro.qld.gov.au/duties/transfer-duty/calculate/rates/'),
                   ('Queensland Government', 'https://www.qld.gov.au/housing/buying-owning-home/seller-disclosure-scheme'),
                   ('City of Gold Coast, waterways', 'https://www.goldcoast.qld.gov.au/Environment-sustainability/Living-on-our-waterways'),
                   ('City of Gold Coast, flood level search', 'https://www.goldcoast.qld.gov.au/Planning-building/Buying-and-selling-property/Mapping-search/Flood-level-search'),
                   ('City of Gold Coast, seawalls', 'https://www.goldcoast.qld.gov.au/Environment-sustainability/Protecting-our-environment/Managing-our-beaches/Seawalls-artificial-reefs'), S_ATO]),
]

G_INP = 'font: inherit; font-size: 16px; letter-spacing: 0; text-transform: none; color: #FFFFFF; padding: 12px 0; border: 0; border-bottom: 1px solid rgba(255,255,255,0.4); background: transparent'
G_LAB = 'display: flex; flex-direction: column; gap: 8px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
G_BTN = 'align-self: flex-start; display: inline-flex; align-items: center; gap: 10px; font: inherit; font-size: 16px; font-weight: 500; line-height: 1.4; color: #081F2F; background: #FFFFFF; border: 1px solid #FFFFFF; border-radius: 4px; padding: 12px 18px; cursor: pointer'
# 13 Dec 2026 07:46 Chris (screenshot of the eight guide rows): "This is too long, not intriguing enough" -> four numbers per market, each ending in the
# question the guide answers. The eight chapters stay in CHAPTERS above for the guide itself (the PDF, not written yet) and are no longer on the page.
def teaser(fig, text, q):
    return ('<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 20px; padding: 14px 0; border-top: 1px solid rgba(255,255,255,0.1)">'
            '<span style="flex: 0 0 160px; font-family: %s; font-weight: 500; font-size: 30px; line-height: 1.15">%s</span>'
            '<span style="flex: 1 1 240px; min-width: 0; color: #B5BCC1">%s <span style="color: #FFFFFF">%s</span></span></div>') % (HF, fig, text, q)
T_NOPRICE = teaser('{{ r.noprice }} of {{ r.live }}', 'homes above $3 million show no price.', 'What is one really worth?')
T_NSW_DUTY = teaser('$273,237', 'in transfer duty on a $5 million home.', 'Is it in your budget?')
T_QLD_DUTY = teaser('$268,025', 'in transfer duty on a $5 million home.', 'Is it in your budget?')
T_AUCTION = teaser('0 days', 'to cool off when you buy at auction.', 'What has to be checked before you bid?')
TEASER_SETS = [
    ('byron', [T_NOPRICE, T_NSW_DUTY, teaser('60 days', 'a year is the cap on holiday letting in most of the shire when you are not there.', 'Does your plan still work?'), T_AUCTION]),
    ('nr', [T_NOPRICE, T_NSW_DUTY, teaser('180 days', 'a year is the cap on holiday letting in Ballina Shire when you are not there.', 'Does your plan still work?'), T_AUCTION]),
    ('gc', [T_NOPRICE, T_QLD_DUTY, teaser('{{ r.apt }} of {{ r.live }}', 'are apartments. There you buy the building and its bills too.', 'What do the records say?'),
            teaser('3 gaps', 'in what the seller has to tell you: flood history, structural soundness and past building approvals.', 'Who checks them?')]),
]
TEASERS = ['<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}">\n<div style="border-bottom: 1px solid rgba(255,255,255,0.1)">\n%s\n</div>\n</sc-if>' % (k, 'true' if k == 'byron' else 'false', '\n'.join(v)) for k, v in TEASER_SETS]
TEASER_SOURCES = [   # only what the four numbers rest on; the count of homes is Market Watch's own
    sources('byron', [S_REVNSW, S_NSWGOV, ('NSW Planning', 'https://www.planning.nsw.gov.au/the-planning-system/housing/short-term-rental-accommodation/byron-shire')]),
    sources('nr', [S_REVNSW, S_NSWGOV, ('Ballina Shire Council', 'https://www.ballina.nsw.gov.au/Plan-Build-and-Business/Building-and-Renovations/Short-Term-Rental-Accommodation')]),
    sources('gc', [('Queensland Revenue Office', 'https://qro.qld.gov.au/duties/transfer-duty/calculate/rates/'), ('Queensland Government', 'https://www.qld.gov.au/housing/buying-owning-home/seller-disclosure-scheme')]),
]
GUIDE = '\n'.join([
    '<section id="guide" style="border-top: 1px solid rgba(255,255,255,0.1)">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-wrap: wrap; gap: 40px 72px; align-items: flex-start">',
    '<div style="flex: 5 1 560px; min-width: 0; display: flex; flex-direction: column; gap: 28px">',
    '<div style="display: flex; flex-direction: column; gap: 16px">',
    '<p style="margin: 0; %s">Buying guide || {{ r.name }}</p>' % LABEL,
    '<h2 style="%s">Get our {{ r.head }} luxury property buying guide.</h2>' % H2S,
    '<p style="margin: 0; max-width: 680px; color: #B5BCC1">Four numbers to know before you make an offer {{ r.inPlace }}. The guide has the rest.</p>',
    '</div>',
    '<div>',
    '\n'.join(TEASERS),
    '</div>',
    '<div style="display: flex; flex-direction: column; gap: 8px">',
    '<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #9CA5AC">General information, checked on %s. It is not legal, tax or financial advice: confirm duty, planning and contract points with your solicitor before you sign.</p>' % GUIDE_CHECKED,
    '\n'.join(TEASER_SOURCES),
    '</div>',
    '</div>',
    '<form style="flex: 2 1 320px; box-sizing: border-box; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 28px 32px 32px; display: flex; flex-direction: column; gap: 20px">',
    '<h3 style="margin: 0; font-family: %s; font-weight: 500; font-size: 20px; line-height: 1.2">Take the guide with you</h3>' % HF,
    '<p style="margin: 0; font-size: 14px; line-height: 1.6; color: #B5BCC1">The {{ r.head }} guide as a PDF, in your inbox.</p>',
    '<label style="%s">First name<input type="text" autocomplete="given-name" style="%s"></label>' % (G_LAB, G_INP),
    '<label style="%s">Email<input type="email" autocomplete="email" style="%s"></label>' % (G_LAB, G_INP),
    '<button type="button" style="%s">Email me the guide %s</button>' % (G_BTN, ICON),
    '<p style="margin: 0; font-size: 13px; line-height: 1.5; color: #9CA5AC">Your details stay private. See the <a href="https://www.baumannproperty.com.au/privacy-policy">privacy policy</a>.</p>',
    '</form>',
    '</div>',
    '</section>',
    ''])

# ---------------------------------------------------------------- assemble
t = src
t = block(t, '<div style="border-bottom: 1px solid rgba(255,255,255,0.1)">\n<div style="max-width: 1320px; margin: 0 auto; padding: 24px 40px 28px', '</section>', STRIP_HERO, 'markets strip and hero')
t = block(t, '<section id="numbers"', '<section id="moves"', NUMBERS, 'numbers')
t = block(t, '<section id="moves"', '<section id="off-market"', MOVES, 'moves')
t = rep(t, '<p style="margin: 0; font-size: 15px; line-height: 1.6; color: #B5BCC1">{{ r.t1b }}</p>', '', 1, 'trend card 1: the count and one line, nothing else')
t = block(t, '<section id="areas">', '</section>', AREAS, 'areas', end_inclusive=True)
t = block(t, '<script type="text/x-dc" data-dc-script', '</script>', SCRIPT, 'script', end_inclusive=True)
# service band (before off-market), buying guide (before the Risk Check), their sub-nav links and the two style rules the guide's rows need
t = rep(t, '<section id="off-market"', SERVICE + '<section id="off-market"', 1, 'service band')
t = rep(t, '<section id="risk-check"', GUIDE + '<section id="risk-check"', 1, 'buying guide')
NAVA = '<a href="%s" style="text-decoration: none; padding: 12px 0; color: #B5BCC1">%s</a>\n'
t = rep(t, NAVA % ('#moves', 'Latest moves'), NAVA % ('#moves', 'Latest moves') + NAVA % ('#service', 'What we do'), 1, 'sub-nav service link')
t = rep(t, NAVA % ('#areas', 'By area'), NAVA % ('#areas', 'By area') + NAVA % ('#guide', 'Buying guide'), 1, 'sub-nav guide link')
t = rep(t, '.mw-t tbody tr:last-child>*{border-bottom:0}\n', '.mw-t tbody tr:last-child>*{border-bottom:0}\n.mw-g summary::-webkit-details-marker{display:none}\n.mw-g[open] .mw-x{transform:rotate(45deg)}\n', 1, 'guide style rules')
# forms and wording that still carried the old floor and coverage
t = rep(t, '<option>Byron Bay and beachside</option><option>Hinterland</option><option>Brunswick Heads and north</option><option>Lennox Head and south</option><option>Anywhere in the region</option>',
        ''.join('<option>%s</option>' % n for _, n in REG) + '<option>More than one market</option>', 1, 'off-market form markets')
t = rep(t, 'color: #9CA5AC">Area<select', 'color: #9CA5AC">Market<select', 1, 'off-market form label')
# no weekly alert (Chris, 12 Dec 2026): the section and its sub-nav link are removed
a0 = t.index('<section id="alerts"'); a1 = t.index('</section>', a0) + len('</section>')
assert t.count('<section id="alerts"') == 1 and '<section' not in t[a0 + 10:a1]
t = t[:a0].rstrip('\n') + '\n' + t[a1:].lstrip('\n')
t = rep(t, '<a href="#alerts" style="text-decoration: none; padding: 12px 0; color: #B5BCC1">Weekly alert</a>\n', '', 1, 'sub-nav alert link')
assert 'alert' not in t.split('<script type="text/x-dc"')[0].lower(), 'an alert mention is left'
t = rep(t, ' Licensee: Christian Baumann [licence numbers].', '', 1, 'licence line')
# Chris, 12 Dec 2026 23:20: heading and intro in his words ("Found your dream home? I can check it before we inspect it." / "For our clients, we help with ...")
t = rep(t, 'Found a home here? Check it before you inspect.', 'Found your dream home? I can check it before we inspect it.', 1, 'risk check heading')
t = rep(t, 'Paste the listing link. Within 48 hours you receive a one-page brief on flood, coastal and bushfire mapping, title flags and the price guide against recorded sales. It goes to you alone, and nothing from it is ever published.',
        'For our clients, we help with flood, coastal and bushfire mapping, title and planning checks, the price guide against recorded sales, insurance, building and pest inspections, and the negotiation itself. Paste the listing link and your Risk Check comes back within 48 hours. It goes to you alone, and nothing from it is ever published.', 1, 'risk check intro')
t = rep(t, '>Enquire to see them ', '>Enquire for off-market properties ', 1, 'off-market button label')
# Chris, 12 Dec 2026: off-market pitch in his words (network, hidden gems, less competition, more discretion); form asks "What are you after?"
t = rep(t, 'Market Watch only sees the advertised market. A share of homes changes hands without ever reaching the portals, offered quietly to buyers an agent already knows. Buyers with a brief on file hear about those homes first.',
        'Use our network to get hold of the hidden gems that never reach the portals. Less competition, more discretion.', 1, 'off-market pitch')
t = rep(t, 'line-height: 1.2">Request off-market access</h3>', 'line-height: 1.2">What are you after?</h3>', 1, 'off-market form heading')
t = rep(t, '>Request off-market access <span', '>Request off-market support <span', 1, 'off-market form button')
assert 'off-market access' not in t.split('<script type="text/x-dc"')[0], 'an old off-market access label is left'
# Chris, 12 Dec 2026 23:25: corrections go to his own address
t = rep(t, 'write to [corrections email].</p>', 'write to <a href="mailto:christian@baumannproperty.com.au">christian@baumannproperty.com.au</a>.</p>', 1, 'corrections email')
t = rep(t, 'exactly as the selling agent advertised them or as the sale was recorded.', 'exactly as the selling agent advertised them.', 1, 'rule 1')
t = rep(t, 'general information drawn from public listings and sale records.', 'general information drawn from public listings.', 1, 'disclaimer')
# footer (Chris, 13 Dec 2026 00:02, screenshot of the footer's top row + "remove that"): the "Sign up for property insights" form and the "Get Started" column go; the row of small links stays
f0 = t.index('<footer'); f1 = t.index('</footer>', f0)
ft = t[f0:f1]
ga = ft.index('<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 40px 96px">')
gb = ft.index('<div style="border-top: 1px solid rgba(255,255,255,0.1); padding-top: 12px; display: flex; flex-wrap: wrap; justify-content: space-between', ga)
assert 'Sign up for property insights' in ft[ga:gb] and 'Get Started' in ft[ga:gb] and ft[ga:gb].count('<div') == ft[ga:gb].count('</div>')
ft = ft[:ga] + ft[gb:]
ft = rep(ft, '<div style="border-top: 1px solid rgba(255,255,255,0.1); padding-top: 12px; display: flex; flex-wrap: wrap; justify-content: space-between', '<div style="display: flex; flex-wrap: wrap; justify-content: space-between', 1, 'footer links row')
ft = rep(ft, 'padding: 56px 40px 24px; display: flex; flex-direction: column; gap: 40px', 'padding: 12px 40px 24px; display: flex; flex-direction: column; gap: 40px', 1, 'footer padding')
t = t[:f0] + ft + t[f1:]
assert 'Sign up for property insights' not in t and 'Get Started' not in t
# ---------------------------------------------------------------- 13 Dec 2026, 00:33-00:43 Chris
# "seems redundant" (screenshot of the whole off-market block, right under the service band): one pitch only. The block becomes the place where
# "Submit your brief" lands: his form stays as it is, the three figures stay; the second headline, the second pitch and the blurred register go.
a = t.index('<section id="off-market"'); b = t.index('</section>', a); om = t[a:b]
la = om.index('<div style="flex: 3 1 560px'); fa = om.index('<form id="off-market-form"'); left = om[la:fa]
assert left.count('<div') == left.count('</div>'), 'brief: left column not balanced'
gb = left.index('<div style="display: flex; flex-direction: column; gap: 14px">'); ge = left.rstrip().rfind('</div>')
reg = left[gb:ge]
assert reg.count('<div') == reg.count('</div>') and all(x in reg for x in ['Off-market register', 'Enquire for off-market properties', 'Addresses and guides are shared privately']), 'brief: register block not as expected'
left = left[:gb] + left[ge:]
left = rep(left, '>Off-market</p>', '>Your brief</p>', 1, 'brief label')
left = rep(left, '>Sold before it is ever listed.</h2>', '>Submit your brief.</h2>', 1, 'brief heading')
left = rep(left, 'Use our network to get hold of the hidden gems that never reach the portals. Less competition, more discretion.', 'Tell us once what you want. We search for it, on the market and off it.', 1, 'brief line')
assert left.count('<div') == left.count('</div>') and 'Up to 1 in 5' in left and '4.3%' in left
t = t[:a] + om[:la] + left + om[fa:] + t[b:]
t = rep(t, NAVA % ('#off-market', 'Off-market'), NAVA % ('#off-market', 'Your brief'), 1, 'sub-nav brief link')
assert 'Off-market register' not in t and 'Sold before it is ever listed' not in t
# "it still lags the buyer's agency part on it. not sure how to implement next to the data part" (00:43): the service travels with the data.
# 1) a slim bar that stays at the top from the first number to the last, with the one action; 2) one line under each block of data on what
#    having Christian on your side does with it (benefit first); the suburb's list of homes points to the Risk Check.
BAR = '\n'.join([
    '<div style="position: sticky; top: 0; z-index: 30; background: #152A3A; border-top: 1px solid rgba(255,255,255,0.1); border-bottom: 1px solid rgba(255,255,255,0.1)">',
    '<div style="max-width: 1320px; margin: 0 auto; padding: 8px 40px; display: flex; align-items: center; justify-content: space-between; gap: 16px">',
    '<p style="margin: 0; flex: 1 1 0; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 15px; line-height: 1.4"><span style="font-weight: 500">Christian Baumann</span> <span style="color: #B5BCC1">|| your buyer\'s agent {{ r.inPlace }}</span></p>',
    '<a href="#off-market-form" style="flex: 0 0 auto; %s">Submit your brief %s</a>' % (BTN_W, ICON),
    '</div>',
    '</div>',
    ''])
t = rep(t, '<section id="numbers"', BAR + '<section id="numbers"', 1, 'brief bar')
t = rep(t, '.mw-g[open] .mw-x{transform:rotate(45deg)}\n', '.mw-g[open] .mw-x{transform:rotate(45deg)}\n[id]{scroll-margin-top:76px}\n', 1, 'room for the bar above a jump target')
def note(strong, rest):
    return ('<div style="border-top: 1px solid rgba(255,255,255,0.2); padding-top: 18px; display: flex; flex-direction: column; gap: 6px">'
            '<p style="margin: 0; %s">With Christian on your side</p>'
            '<p style="margin: 0; max-width: 900px; font-size: 18px; line-height: 1.5; text-wrap: balance"><span style="font-weight: 500">%s</span> <span style="color: #B5BCC1">%s</span></p></div>') % (LABEL, strong, rest)
FOOT = '<p style="margin: 0; max-width: 980px; font-size: 15px; line-height: 1.6; color: #B5BCC1">Where a guide is a range, its midpoint is used.'
t = rep(t, FOOT, note('{{ r.noprice }} of these {{ r.live }} homes have no price.', 'Before you fall for one, you know what recorded sales say it is worth.') + '\n' + FOOT, 1, 'note under the numbers')
CUT_END = '</table>\n</div>\n</sc-if>\n</div>\n\n<div id="trends"'
t = rep(t, CUT_END, '</table>\n</div>\n</sc-if>\n<sc-if value="{{ r.hasCuts }}" hint-placeholder-val="{{ true }}">' + note('A price cut usually means the seller is ready to talk.', 'You go in with the evidence, so you don\'t overpay.') + '</sc-if>\n</div>\n\n<div id="trends"', 1, 'note under the price cuts')
t = rep(t, SIGNATURE, note('Some homes never show up in these numbers, because they are never advertised.', 'You hear about those too.') + '\n' + SIGNATURE, 1, 'note under the trends')
SEEN_AT = '{{ h.price }}</span></a></sc-for></div></div></div>\n<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #9CA5AC">{{ v.note }}'
t = rep(t, SEEN_AT, '{{ h.price }}</span></a></sc-for></div><p style="margin: 6px 0 0; font-size: 13px; line-height: 1.5; color: #B5BCC1"><span style="font-weight: 500; color: #FFFFFF">Seen one you like?</span> Know its flood, fire, title and approval risks before you inspect. <a href="#risk-check">Request a Risk Check</a></p></div></div>\n<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #9CA5AC">{{ v.note }}', 1, 'risk check pointer under the suburb homes')
assert '·' not in t, 'a middle dot crept in'
left = [x for x in ['$5 million-plus', 'above $5 million', '$5 million and above in each', 'hinterland', 'Hinterland]', 'Recorded sales', 'Mullumbimby', 'Lennox Head'] if x in t.split('<script type="text/x-dc"')[0]]
log.append('     old wording still in the page markup: %s' % left)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'MarketWatch.dc.html'), 'w', encoding='utf-8').write(t)
print('\n'.join(log)); print('bytes', len(t.encode()), 'lines', t.count('\n'), '| data', len(js(D)), 'geo', len(js(GEOJS)), '| holes', len(re.findall(r'\{\{', t)))
