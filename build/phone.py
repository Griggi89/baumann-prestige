#!/usr/bin/env python3
"""The phone layout review of 15 December 2026 (the brief Chris pasted at 16:32), applied after polish.py on the finished template.
apply(t, logic, DATA, GEO, log) -> (t, logic, css). DATA and GEO are changed in place.

 1 header: under 768px the logo, "Let's Chat" and the menu sit on one row and the site links move into the menu; the market tabs are one row that scrolls sideways.
 2 the page cannot scroll sideways (its cause, the bar under the hero, went in polish.py; the page wrapper clips as a safety net).
 3 hero: headline, short subhead and both buttons come first, the ticks follow, and the photo is a band of its own.
 4 price cuts: each row is a card on a narrow screen: address, "Was > Now (down %)", date and agency.
 5 stat cards: compact tiles, two to a row.
 6 where the stock sits: the table keeps Area, For sale and Share; the map is drawn to the width of its column, with circles spaced again for a phone
   and a 44px tap area each; the homes list shows five with a "Show all" button, the guide on its own line, never cut off.
 7 tap areas of text links reach 44px; small print stays at 13px or more.
 8 forms: full-width buttons, 16px fields.
"""
import re, math

PHONE = 0.69   # the map on a 360px-wide phone: 318px of its 460. Wider phones use the same layout with more room.

def lbox(x, y, r, w, side):   # a label's box beside its circle (same as geo3.py)
    return {'right': (x + r + 5, y - 8, x + r + 5 + w, y + 8), 'left': (x - r - 5 - w, y - 8, x - r - 5, y + 8), 'above': (x - w / 2, y - r - 19, x + w / 2, y - r - 3), 'below': (x - w / 2, y + r + 3, x + w / 2, y + r + 19),
            'bl': (x - w, y + r + 3, x, y + r + 19), 'br': (x, y + r + 3, x + w, y + r + 19), 'al': (x - w, y - r - 19, x, y - r - 3), 'ar': (x, y - r - 19, x + w, y - r - 3)}[side]
def hit(b, c, pad=2): return not (b[2] + pad <= c[0] or c[2] + pad <= b[0] or b[3] + pad <= c[1] or c[3] + pad <= b[1])

def safe_side(x, y, r, w, W, H, placed):   # where a label can sit inside the box when it has to show before its own zoom level (the selected suburb's label always shows)
    for side in [placed, 'right', 'left', 'below', 'above', 'br', 'bl', 'ar', 'al']:
        bx = lbox(x, y, r, w, side)
        if bx[0] >= 3 and bx[1] >= 3 and bx[2] <= W - 3 and bx[3] <= H - 3: return side
    return placed
def off(dia, side): return math.ceil(dia / 2) + (5 if side in ('right', 'left') else 3)

def phone_map(g):
    """Circles eased apart and labels placed again for a narrow box, the way geo3.py does it for the full-size map. Returns {area key: {px, py, dia, side, off, z}}."""
    P = PHONE; W, H = g['W'] * P, g['H'] * P; Z = [1, 1.6, 2.5, 4]
    A = [{'key': a['key'], 'x': a['x'] * P, 'y': a['y'] * P, 'dia': max(16, round(a['dia'] * 0.8)), 'w': round(6.6 * len(a['name']) + 1)} for a in g['areas']]
    for a in A: a['ox'], a['oy'] = a['x'], a['y']
    for it in range(200):                                              # ease overlapping circles apart, at most 14 px from the starting spot
        moved = False
        for i in range(len(A)):
            for j in range(i + 1, len(A)):
                a, c = A[i], A[j]; dx, dy = c['x'] - a['x'], c['y'] - a['y']; dist = math.hypot(dx, dy) or 0.01; need = (a['dia'] + c['dia']) / 2 + 1.5
                if dist < need:
                    push = (need - dist) / 2; ux, uy = dx / dist, dy / dist; wa = c['dia'] / (a['dia'] + c['dia']); wc = 1 - wa
                    a['x'] -= ux * push * 2 * wa; a['y'] -= uy * push * 2 * wa; c['x'] += ux * push * 2 * wc; c['y'] += uy * push * 2 * wc; moved = True
        for a in A:
            dx, dy = a['x'] - a['ox'], a['y'] - a['oy']; d = math.hypot(dx, dy)
            if d > 14: a['x'] = a['ox'] + dx / d * 14; a['y'] = a['oy'] + dy / d * 14
            a['x'] = min(W - a['dia'] / 2 - 2, max(a['dia'] / 2 + 2, a['x'])); a['y'] = min(H - a['dia'] / 2 - 2, max(a['dia'] / 2 + 2, a['y']))
        if not moved: break
    over = [(W - 106, H - 56, W, H), (0, H - 44, 140, H)]              # the zoom buttons (side by side on the narrow map, so they cover no circle) and the scale bar
    sea = None
    if g.get('sea'):                                                   # "Pacific Ocean" moves left far enough to fit the narrow box
        sea = [min(g['sea'][0], round(100 - 108 / W * 100, 1)), g['sea'][1]]
        if sea[0] < g['sea'][0] and sea[1] >= 10: sea[1] = round(sea[1] - 4.5, 1)   # moved left, it would sit on the headland below it: a little higher keeps it on open water
        sx, sy = sea[0] * W / 100, sea[1] * H / 100; over.append((sx - 2, sy - 2, sx + 104, sy + 18))
    for zi, z in enumerate(Z):
        bub = [(a['x'] * z - a['dia'] / 2, a['y'] * z - a['dia'] / 2, a['x'] * z + a['dia'] / 2, a['y'] * z + a['dia'] / 2) for a in A]
        placed = [lbox(a['x'] * z, a['y'] * z, a['dia'] / 2, a['w'], a['side']) for a in A if 'side' in a]
        for i, a in enumerate(A):
            if 'side' in a: continue
            for side in ['right', 'left', 'below', 'above', 'br', 'bl', 'ar', 'al']:
                bx = lbox(a['x'] * z, a['y'] * z, a['dia'] / 2, a['w'], side)
                if zi == 0 and (bx[0] < 3 or bx[1] < 3 or bx[2] > W - 3 or bx[3] > H - 3 or any(hit(bx, o, 0) for o in over)): continue
                if any(hit(bx, c) for j, c in enumerate(bub) if j != i) or any(hit(bx, c) for c in placed): continue
                a['side'] = side; a['z'] = zi; placed.append(bx); break
    out = {}
    for a in A:
        if 'side' not in a: a['side'] = 'right'; a['z'] = len(Z)
        o = out[a['key']] = {'px': round(a['x'] / W * 100, 2), 'py': round(a['y'] / H * 100, 2), 'dia': a['dia'], 'side': a['side'], 'off': off(a['dia'], a['side']), 'z': a['z']}
        if a['z'] > 0:
            s0 = safe_side(a['x'], a['y'], a['dia'] / 2, a['w'], W, H, a['side'])
            if s0 != a['side']: o['s0'] = s0; o['o0'] = off(a['dia'], s0)
    return out, sea

AMT = re.compile(r'\$\s?(\d[\d,]*(?:\.\d+)?)\s*(m|k)?(?![a-z])', re.I)
def mid(text):   # the middle of a price text that polish.py has already put into the short format ("$6.4m", "Guide $9.9m to $10.5m")
    v = [float(n.replace(',', '')) * (1e6 if (u or '').lower() == 'm' else 1e3 if (u or '').lower() == 'k' else 1) for n, u in AMT.findall(text or '')]
    v = [x for x in v if x >= 1e6]
    return sum(v[:2]) / len(v[:2]) if v else None

def apply(t, logic, DATA, GEO, log):
    def one(old, new, name, n=1):
        nonlocal t
        c = t.count(old); log.append('%3d  %s' % (c, name)); assert c == n, (name, c, n); t = t.replace(old, new)
    def sub(pat, new, name, n=1, flags=0):
        nonlocal t
        t, c = re.subn(pat, new if callable(new) else (lambda mm: new), t, flags=flags); log.append('%3d  %s' % (c, name)); assert c == n, (name, c, n)
    def js(old, new, name):
        nonlocal logic
        c = logic.count(old); log.append('%3d  %s' % (c, name)); assert c == 1, (name, c); logic = logic.replace(old, new)

    # ---- data: how far each price cut went, and the phone's own map layout
    for k, o in DATA.items():
        for r in o.get('cutRows', []):
            a0, a1 = mid(r.get('was')), mid(r.get('now'))
            r['down'] = '(down %d%%)' % round((a0 - a1) * 100 / a0) if a0 and a1 and a1 < a0 and round((a0 - a1) * 100 / a0) >= 1 else ''
    n_ph = 0
    for k, g in GEO.items():
        ph, sea = phone_map(g)
        if sea: g['seaPh'] = sea
        for a in g['areas']:
            a['ph'] = ph[a['key']]; n_ph += 1
            if a['z'] > 0:   # the full-size layout gets the same safe side for a label shown early
                s0 = safe_side(a['x'], a['y'], a['dia'] / 2, round(6.6 * len(a['name']) + 1), g['W'], g['H'], a['side'])
                if s0 != a['side']: a['s0'] = s0; a['o0'] = off(a['dia'], s0)
        log.append('     phone map %-5s labels by zoom %s of %d' % (k, [sum(1 for a in g['areas'] if a['ph']['z'] <= i) for i in range(4)], len(g['areas'])))
    log.append('%3d  map areas given a phone layout' % n_ph)

    # ---- the page's logic: the map is drawn to the width it has; five homes first, then "Show all"
    js('mwAreaH(rk, k) {', 'mwK(g) { const w = this._mwBox; return w ? Math.max(0.5, Math.min(1, (w - 2) / g.W)) : 1; }\nmwAreaH(rk, k) {', 'map: scale from the width of its column')
    js('const Z = [1, 1.6, 2.5, 4], z = Z[s.zi], W = g.W, H = g.H;', 'const Z = [1, 1.6, 2.5, 4], z = Z[s.zi], k = me.mwK(g), ph = k < 0.86, W = g.W * k, H = g.H * k;', 'map: scaled width and height')
    js('tx = Math.round(Math.min(0, Math.max(W - W * z, W / 2 - s.cx * z)));', 'tx = Math.round(Math.min(0, Math.max(W - W * z, W / 2 - s.cx * k * z)));', 'map: scaled pan x')
    js('ty = Math.round(Math.min(0, Math.max(H - H * z, H / 2 - s.cy * z)));', 'ty = Math.round(Math.min(0, Math.max(H - H * z, H / 2 - s.cy * k * z)));', 'map: scaled pan y')
    js("const on = a.key === act, hh = me.mwAreaH(r.key, a.key), o = a.off + 'px', sd = a.side;",
       "const L = ph && a.ph ? a.ph : a, on = a.key === act, hh = me.mwAreaH(r.key, a.key), early = on && s.zi === 0 && !!L.s0, o = (early ? L.o0 : L.off) + 'px', sd = early ? L.s0 : L.side;", 'map: phone layout when narrow; a label shown early stays inside the box')
    js('const sea = g.sea;', 'const sea = ph && g.seaPh ? g.seaPh : g.sea;', 'map: sea label fits the narrow box')
    js('return { key: a.key, name: a.name, live: a.live, px: a.px, py: a.py, dia: a.dia, bo: -a.dia / 2, fs: 12, zx: on ? 2 : 1,', 'return { key: a.key, name: a.name, live: a.live, px: L.px, py: L.py, dia: L.dia, bo: -L.dia / 2, fs: 12, zx: on ? 2 : 1,', 'map: circle spot and size from the layout in use')
    js("lv: on || s.zi >= a.z ? 'visible' : 'hidden',", "lv: on || s.zi >= L.z ? 'visible' : 'hidden', lbg: on ? 'rgba(8,31,47,0.94)' : 'transparent',", 'map: labels from the layout in use; the selected one on a dark chip')
    js('const v = { tx: tx, ty: ty, w: Math.round(W * z), h: Math.round(H * z), H: H,', 'const v = { tx: tx, ty: ty, w: Math.round(W * z), h: Math.round(H * z), H: Math.round(H), W: Math.round(W),', 'map: box size')
    js('const pk = g.pxkm * z;', 'const pk = g.pxkm * z * k;', 'map: scale bar')
    js('inOp: s.zi === 3 ? 0.4 : 1,', "zdir: ph ? 'row-reverse' : 'column', inOp: s.zi === 3 ? 0.4 : 1,", 'map: zoom buttons side by side when narrow')
    js('me.setState({ drag: true, cx: Math.max(hw, Math.min(g.W - hw, p.cx - dx / z)), cy: Math.max(hh, Math.min(g.H - hh, p.cy - dy / z)) });',
       'const kk = z * me.mwK(g);\nme.setState({ drag: true, cx: Math.max(hw, Math.min(g.W - hw, p.cx - dx / kk)), cy: Math.max(hh, Math.min(g.H - hh, p.cy - dy / kk)) });', 'map: drag follows the pointer at any size')
    js("homes: (A.homes || []).map(function (h) { return { addr: h[0], price: h[1], url: 'https://www.realestate.com.au/' + h[2] }; }) };",
       "homes: null };\nconst allH = (A.homes || []).map(function (h) { return { addr: h[0], price: h[1], url: 'https://www.realestate.com.au/' + h[2] }; }), openH = !!s.more && act === s.pick;\n"
       "card.homes = openH ? allH : allH.slice(0, 5); card.hasMore = allH.length > 5; card.open = openH ? 'true' : 'false'; card.moreLabel = openH ? 'Show the first 5' : 'Show all ' + allH.length; card.toggle = h.more;", 'homes list: five first')
    js('h.zoomOut = function () { me.mwZoom(-1); };', 'h.zoomOut = function () { me.mwZoom(-1); };\nh.more = function () { me.setState({ more: !me.mwState().more }); };', 'homes list: "Show all" handler')
    js('this.setState(s.zi > 0 ? { pick: k, hover: null, cx: a.x, cy: a.y } : { pick: k, hover: null });', 'this.setState(s.zi > 0 ? { pick: k, hover: null, more: false, cx: a.x, cy: a.y } : { pick: k, hover: null, more: false });', 'homes list: closes on another suburb')
    js('this.setState({ region: k, hover: null, pick: g.areas[0].key, zi: 0, cx: g.W / 2, cy: g.H / 2, drag: false });', 'this.setState({ region: k, hover: null, more: false, pick: g.areas[0].key, zi: 0, cx: g.W / 2, cy: g.H / 2, drag: false });', 'homes list: closes on another market')

    # ---- page wrapper and section paddings
    one('<div style="background: #081F2F; color: #FFFFFF; font-family:', '<div class="mw-page" style="background: #081F2F; color: #FFFFFF; font-family:', 'page wrapper named')
    sub(r'(<(?:div|section|nav)\b[^>]*?) style="((?:position: relative; )?max-width: 1320px; margin: 0 auto; padding: (\d+)px 40px(?: \d+px)?;)',
        lambda m: '%s class="mw-x%s" style="%s' % (m.group(1), ' mw-y' if int(m.group(3)) >= 56 else '', m.group(2)), 'section paddings named', 13)

    # ---- header
    h0 = t.index('<header '); h1 = t.index('</header>'); head = t[h0:h1]
    head, c = re.subn(r'<a (href="[^"]*"(?: aria-current="page")? style="[^"]*">(?:Home|Our Process|Fees &amp; FAQ|Prestige)</a>)', r'<a class="mw-navl" \1', head); assert c == 4, c
    head, c = re.subn(r'<a (href="[^"]*" style="[^"]*">Let\'s Chat )', r'<a class="mw-chat" \1', head); assert c == 1, c
    t = t[:h0] + head + t[h1:]; log.append('  5  header links named')
    one('<nav aria-label="Baumann Property" class="mw-x"', '<nav aria-label="Baumann Property" class="mw-x mw-nav"', 'header row named')
    one('<a href="#top" style="display: inline-flex; align-items: center; padding: 6px 0"><img ', '<a class="mw-logo" href="#top" style="display: inline-flex; align-items: center; padding: 6px 0"><img ', 'logo named')
    one('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 28px; font-size: 16px">', '<div class="mw-navr" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px 28px; font-size: 16px">', 'header right side named')
    one('<div class="mw-menu-panel">', '<div class="mw-menu-panel"><a class="mw-site" href="https://www.baumannproperty.com.au/">Home</a><a class="mw-site" href="https://www.baumannproperty.com.au/process">Our Process</a>'
        '<a class="mw-site" href="https://www.baumannproperty.com.au/fees-faq">Fees &amp; FAQ</a><span class="mw-site mw-menu-h">On this page</span>', 'menu: site links for narrow screens')

    # ---- market tabs
    one('class="mw-x" style="max-width: 1320px; margin: 0 auto; padding: 14px 40px; display: flex; flex-direction: column; gap: 14px">', 'class="mw-x mw-tabsbar" style="max-width: 1320px; margin: 0 auto; padding: 14px 40px; display: flex; flex-direction: column; gap: 14px">', 'market tabs bar named')
    one('<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px">\n<span style="margin-right: 8px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">Markets</span>',
        '<div class="mw-tabs" style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px">\n<span class="mw-ph" style="margin-right: 8px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">Markets</span>', 'market tabs: one row')

    # ---- hero
    one('<div style="position: relative; overflow: hidden">\n<sc-if value="{{ show.byron }}"', '<div class="mw-hero" style="position: relative; overflow: hidden">\n<sc-if value="{{ show.byron }}"', 'hero named')
    for rk, hint in (('byron', 'true'), ('nr', 'false'), ('gc', 'false')):
        one('<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}"><img src=' % (rk, hint), '<sc-if value="{{ show.%s }}" hint-placeholder-val="{{ %s }}"><img class="mw-hi mw-hi-%s" src=' % (rk, hint, rk), 'hero photo named: ' + rk)
    one('<div aria-hidden="true" style="position: absolute; inset: 0; background: linear-gradient(180deg, rgba(8,31,47,0.15) 0%', '<div class="mw-hero-shade" aria-hidden="true" style="position: absolute; inset: 0; background: linear-gradient(180deg, rgba(8,31,47,0.15) 0%', 'hero shade named')
    one('<div class="mw-x mw-y" style="position: relative; max-width: 1320px; margin: 0 auto; padding: 64px 40px 56px; display: flex; flex-wrap: wrap; gap: 48px 80px; align-items: flex-end">',
        '<div class="mw-hero-in" style="position: relative; max-width: 1320px; margin: 0 auto; padding: 64px 40px 56px; display: flex; flex-wrap: wrap; gap: 48px 80px; align-items: flex-end">', 'hero content named')
    one('<div style="flex: 5 1 620px; display: flex; flex-direction: column; gap: 28px">', '<div class="mw-hero-copy" style="flex: 5 1 620px; display: flex; flex-direction: column; gap: 28px">', 'hero copy named')
    one('<p style="margin: 0; align-self: flex-start; padding: 8px 16px; border-radius: 64px;', '<p class="mw-ph" style="margin: 0; align-self: flex-start; padding: 8px 16px; border-radius: 64px;', 'hero label: not on phones (the tabs above say it)')
    one('<h1 style="', '<h1 class="mw-h1" style="', 'headline named')
    one('<div style="display: flex; flex-direction: column; gap: 14px; max-width: 700px">', '<div class="mw-lead" style="display: flex; flex-direction: column; gap: 14px; max-width: 700px">', 'hero lead named')
    one('<p style="margin: 0; font-size: 20px; line-height: 1.4; color: #FFFFFF">Your buyer\'s agent for homes above $3 million {{ r.inPlace }}: found first, checked properly, bought at the right price.</p>',
        '<p class="mw-sub" style="margin: 0; font-size: 20px; line-height: 1.4; color: #FFFFFF">Your buyer\'s agent for homes above $3 million {{ r.inPlace }}<span class="mw-ph">: found first, checked properly, bought at the right price</span>.</p>', 'subhead: short on phones')
    one('<ul style="list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; color: #B5BCC1">', '<ul class="mw-ticks" style="list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; color: #B5BCC1">', 'ticks named')
    one('<div style="display: flex; flex-wrap: wrap; gap: 12px 16px; align-items: center">\n<a href="#off-market-form"', '<div class="mw-cta" style="display: flex; flex-wrap: wrap; gap: 12px 16px; align-items: center">\n<a href="#off-market-form"', 'hero buttons named')
    one('<div style="display: flex; flex-wrap: wrap; gap: 12px; align-items: stretch">\n<a href="https://maps.app.goo.gl/', '<div class="mw-rev" style="display: flex; flex-wrap: wrap; gap: 12px; align-items: stretch">\n<a href="https://maps.app.goo.gl/', 'hero reviews line named')
    one('<div style="flex: 3 1 340px; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 8px; display: flex; flex-direction: column">',
        '<div class="mw-hero-card" style="flex: 3 1 340px; background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 8px; display: flex; flex-direction: column">', 'hero card named')
    one('<p style="position: absolute; right: 40px; bottom: 10px; margin: 0;', '<p class="mw-hero-credit" style="position: absolute; right: 40px; bottom: 10px; margin: 0;', 'photo credits named', 3)

    # ---- price cuts: a card for each row on a narrow screen
    one('<div style="overflow-x: auto">\n<table class="mw-t" aria-label="Price cuts on current listings"', '<div class="mw-cutwrap" style="overflow-x: auto">\n<table class="mw-t" aria-label="Price cuts on current listings"', 'price cuts table named')
    sub(r'(aria-label="Price cuts on current listings".*?</table>\n</div>\n)(</sc-if>)',
        lambda m: m.group(1) + '<div class="mw-cutcards">\n<sc-for list="{{ r.cutRows }}" as="m" hint-placeholder-count="3">\n'
                  '<div class="mw-cutcard"><a href="{{ m.url }}">{{ m.addr }}</a><p class="mw-cut-p">Was {{ m.was }} <span aria-hidden="true">&rarr;</span> Now {{ m.now }} <span class="mw-cut-d">{{ m.down }}</span></p>'
                  '<p class="mw-cut-m">{{ m.when }} || {{ m.agency }}</p></div>\n</sc-for>\n</div>\n' + m.group(2), 'price cuts: cards for narrow screens', 1, re.S)

    # ---- where the stock sits
    one('<table class="mw-t" aria-label="Homes for sale by area"', '<table class="mw-t mw-areas" aria-label="Homes for sale by area"', 'suburb table named')
    one(' The $5 million column counts homes with a price or guide at that level, using the midpoint where a guide is a range.', '<span class="mw-ph"> The $5 million column counts homes with a price or guide at that level, using the midpoint where a guide is a range.</span>', 'table note: the $5m sentence only where the column shows')
    one('<div class="mw-mapscroll" style="overflow-x: auto">', '<div class="mw-mapfit" style="overflow: hidden">', 'map: no sideways scroll')
    one('style="position: relative; width: 460px; height: {{ v.H }}px;', 'style="position: relative; width: {{ v.W }}px; max-width: 100%; height: {{ v.H }}px;', 'map: box as wide as its column')
    mk = '<sc-for list="{{ marks }}" as="a" hint-placeholder-count="6">\n<div style="position: absolute; left: {{ a.px }}%; top: {{ a.py }}%; width: 0; height: 0; z-index: {{ a.zx }}">'
    one(mk, '<sc-for list="{{ marks }}" as="a" hint-placeholder-count="6">\n<div class="mw-hit" aria-hidden="true" onClick="{{ a.pick }}" style="position: absolute; left: {{ a.px }}%; top: {{ a.py }}%; width: 44px; height: 44px; margin: -22px 0 0 -22px; border-radius: 50%; cursor: pointer"></div>\n</sc-for>\n' + mk,
        'map: a 44px tap area under each circle')
    one('<div style="position: absolute; right: 8px; bottom: 8px; display: flex; flex-direction: column; gap: 6px"><button type="button" aria-label="Zoom in"',
        '<div style="position: absolute; right: 8px; bottom: 8px; z-index: 3; display: flex; flex-direction: {{ v.zdir }}; gap: 6px"><button type="button" aria-label="Zoom in"', 'map: zoom buttons above the circles')
    one('white-space: nowrap; font-size: 12px; line-height: 16px; font-weight: 500; color: #FFFFFF; text-shadow: 0 0 4px #071B29, 0 0 4px #071B29, 0 0 2px #071B29; visibility: {{ a.lv }}; pointer-events: none">{{ a.name }}</span>',
        'white-space: nowrap; font-size: 12px; line-height: 16px; font-weight: 500; color: #FFFFFF; text-shadow: 0 0 4px #071B29, 0 0 4px #071B29, 0 0 2px #071B29; background: {{ a.lbg }}; box-shadow: 0 0 0 3px {{ a.lbg }}; border-radius: 2px; visibility: {{ a.lv }}; pointer-events: none">{{ a.name }}</span>',
        'map: the selected suburb name stays readable over other names')
    one('<div style="max-height: 266px; overflow-y: auto; display: flex; flex-direction: column">', '<div style="display: flex; flex-direction: column">', 'homes list: no scroll box')
    one('<a href="{{ h.url }}" style="display: flex; align-items: center; gap: 10px; min-height: 44px;', '<a class="mw-home" href="{{ h.url }}" style="display: flex; align-items: center; gap: 10px; min-height: 44px;', 'homes list: row named')
    sub(r'<span style="flex: 1 1 auto; min-width: 0; (text-decoration: underline; text-decoration-color: rgba\(255,255,255,0\.4\); text-underline-offset: 4px)">\{\{ h\.addr \}\}</span><span style="[^"]*">\{\{ h\.price \}\}</span></a></sc-for></div>',
        lambda m: '<span class="mw-home-t"><span class="mw-home-a" style="%s">{{ h.addr }}</span><span class="mw-home-p">{{ h.price }}</span></span></a></sc-for></div>' % m.group(1)
                  + '<sc-if value="{{ card.hasMore }}" hint-placeholder-val="{{ false }}"><button type="button" class="mw-more" aria-expanded="{{ card.open }}" onClick="{{ card.toggle }}">{{ card.moreLabel }}</button></sc-if>',
        'homes list: guide on its own line when narrow, "Show all" button')

    # ---- card grids (what we do, four rules)
    sub(r'<div style="(display: grid; grid-template-columns: repeat\(auto-fit, minmax\((?:230|250)px, 1fr\)\); gap: 16px)">', lambda m: '<div class="mw-cards" style="%s">' % m.group(1), 'card grids named', 2)

    css = '\n'.join([
        '.mw-page{overflow-x:hidden;overflow-x:clip}',
        'input:not([type=checkbox]),select,textarea{font-size:16px}',
        'p a,figcaption a{padding:15px 0}',   # a text link's tap area reaches 44px; inline padding does not move the lines
        '.mw-site{display:none!important}',
        '.mw-menu-h{margin-top:6px;padding:12px 14px 4px;border-top:1px solid rgba(255,255,255,0.14);font-size:12px;line-height:1.4;letter-spacing:0.04em;text-transform:uppercase;color:#9CA5AC}',
        '.mw-hit{display:none}',
        '@media (hover:none),(pointer:coarse),(max-width:860px){.mw-hit{display:block}}',
        '.mw-cutcards{display:none}',
        '.mw-home-t{flex:1 1 auto;min-width:0;display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:2px 14px}',
        '.mw-home-a{min-width:0}',
        '.mw-home-p{margin-left:auto;text-align:right;color:#B5BCC1;font-size:13px}',
        '.mw-more{align-self:flex-start;margin-top:10px;min-height:44px;box-sizing:border-box;padding:10px 16px;font:inherit;font-size:14px;font-weight:500;line-height:1.4;color:#FFFFFF;background:transparent;border:1px solid rgba(255,255,255,0.4);border-radius:4px;cursor:pointer}',
        '.mw-more:hover{background:rgba(255,255,255,0.08)}',
        '@media (max-width:1080px){',   # header: one row, the site links inside the menu (below this width the full row of links would wrap)
        '.mw-nav{flex-wrap:nowrap!important;gap:8px 12px!important}',
        '.mw-navl{display:none!important}',
        'a.mw-site,span.mw-site{display:block!important}',
        '.mw-navr{flex:0 0 auto;flex-wrap:nowrap!important;gap:8px!important}',
        '.mw-logo{flex:0 1 auto;min-width:0}',
        '.mw-menu-panel{max-height:calc(100vh - 96px);overflow-y:auto}',
        '}',
        '@media (max-width:900px){',   # hero: copy first, then the photo as a band of its own, then the figures
        '.mw-hero{display:flex;flex-direction:column}',
        '.mw-hero-shade{display:none}',
        '.mw-hero-in,.mw-lead{display:contents!important}',
        '.mw-hero-copy{order:1;flex:0 0 auto!important;padding:40px 40px 32px}',
        '.mw-h1{order:1}', '.mw-sub{order:2}', '.mw-cta{order:3}', '.mw-rev{order:4}', '.mw-ticks{order:5}',
        '.mw-hi{order:2;position:static!important;width:100%!important;height:260px!important}',
        '.mw-hi-byron{object-position:88% 0!important}',
        '.mw-hi-nr{object-position:50% 50%!important}',
        '.mw-hi-gc{object-position:75% 50%!important}',
        '.mw-hero-credit{order:3;position:static!important;margin:6px 40px 0!important;text-align:right}',
        '.mw-hero-card{order:4;flex:0 0 auto!important;margin:20px 40px 40px}',
        '}',
        '@media (max-width:860px){',   # price cuts: cards, not a table
        '.mw-cutwrap{display:none}',
        '.mw-cutcards{display:flex;flex-direction:column;border-top:1px solid rgba(255,255,255,0.4)}',
        '.mw-cutcard{display:flex;flex-direction:column;gap:2px;padding:4px 0 14px;border-bottom:1px solid rgba(255,255,255,0.1)}',
        '.mw-cutcard a{align-self:flex-start;padding:11px 0 7px;font-weight:500;text-decoration:underline;text-decoration-color:rgba(255,255,255,0.4);text-underline-offset:4px}',
        '.mw-cut-p{margin:0;font-size:15px;line-height:1.5}',
        '.mw-cut-d{color:#B5BCC1;white-space:nowrap}',
        '.mw-cut-m{margin:0;font-size:13px;line-height:1.5;color:#B5BCC1}',
        '}',
        '@media (max-width:640px){',   # phones
        '.mw-x{padding-left:20px!important;padding-right:20px!important}',
        '.mw-y{padding-top:40px!important;padding-bottom:40px!important;row-gap:32px!important}',
        '.mw-tabsbar{padding-top:8px!important;padding-bottom:8px!important}',
        '.mw-tabs{flex-wrap:nowrap!important;gap:8px!important;overflow-x:auto;scrollbar-width:none;margin:0 -20px;padding:0 20px}',
        '.mw-tabs::-webkit-scrollbar{display:none}',
        '.mw-tabs>button{flex:0 0 auto;white-space:nowrap}',
        '.mw-hero-copy{padding:22px 20px 20px;gap:14px!important}',
        '.mw-h1{font-size:30px!important;line-height:1.08!important}',
        '.mw-sub{font-size:17px!important}',
        '.mw-cta{flex-direction:column;flex-wrap:nowrap!important;align-items:stretch!important;gap:10px!important}',
        '.mw-cta a{justify-content:center}',
        '.mw-ticks{font-size:15px}',
        '.mw-hi{height:200px!important}',
        '.mw-hero-credit{margin:6px 20px 0!important}',
        '.mw-hero-card{margin:18px 20px 32px}',
        '.mw-grid3{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}',
        '.mw-tile{padding:14px!important;gap:6px!important}',
        '.mw-tile-n{font-size:26px!important}',
        '.mw-tile-t{font-size:15px!important;line-height:1.3!important}',
        '.mw-tile-b{display:none}',
        '.mw-tile-b.mw-keep{display:block;font-size:13px!important}',
        '.mw-proof{padding-top:32px!important;padding-bottom:32px!important}',
        '.mw-areas{min-width:0!important}',
        '.mw-areas th:nth-child(n+4),.mw-areas td:nth-child(n+4){display:none}',
        '.mw-home{align-items:flex-start!important;padding:9px 0!important}',
        '.mw-home>span:first-child{margin-top:6px}',
        '.mw-home-t{flex-direction:column;flex-wrap:nowrap;align-items:flex-start;gap:2px}',
        '.mw-home-a{display:block;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
        '.mw-home-p{margin-left:0;text-align:left}',
        '.mw-more{width:100%}',
        '.mw-cards{gap:10px!important}',
        '.mw-cards>div{padding:16px 18px!important;gap:6px!important}',
        'form[data-mw-form="guide"],form[data-mw-form="brief"]{padding:20px!important}',
        'form[data-mw-form] button{width:100%;justify-content:center;white-space:nowrap}',
        '}',
        '@media (max-width:480px){',   # small phones: the lockup without the adviser badge (the left 59.9% of the real logo file), so the row fits
        '.mw-nav{padding:8px 16px!important}',
        '.mw-logo{overflow:hidden;width:clamp(100px,38vw,160px)}',
        '.mw-logo img{width:calc(clamp(100px,38vw,160px) / 0.599)!important;max-width:none!important}',
        '.mw-chat{min-height:44px;box-sizing:border-box;padding:8px 12px!important;font-size:15px!important;gap:8px!important;white-space:nowrap}',
        '}',
        '@media (max-width:350px){.mw-chat span{display:none!important}}'])
    return t, logic, css
