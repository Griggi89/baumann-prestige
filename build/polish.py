#!/usr/bin/env python3
"""The page review of 15 December 2026 (Chris's brief plus his notes that afternoon), applied on top of the live edits in standalone.py.
apply(t, logic, DATA, GEO, CFG, rep, resub, log) -> (t, logic, extra_css). DATA and GEO are changed in place.

What it does, in the order of the brief:
 1 calls to action: "Request a private consult" stays in the hero and on the form only; the bar under the hero is gone; each data section ends with its own next step;
   the hero has that one button (Chris, 17:30: a second one is redundant); the Google reviews badge becomes a quiet line; the page runs hero > numbers > price cuts > proof > where the stock sits >
   buying guide > Risk Check > what we do > private consult > four rules.
 2 hero: the method note moves from the markets bar into the data card; markets not yet covered read "Coming soon" and no longer look like buttons; new subhead.
 3 numbers: one block of six cards (3 by 2), none repeating the hero card, no two leading with the same figure; "With Christian on your side" with his photo sits in the hero, above the Google reviews line (Chris, 17:31).
 4 private consult: one real Google review and one labelled national figure instead of three; a privacy line instead of the tick box; phone marked optional; placeholders.
 5 where the stock sits: "$5m+" column; one price format in every list; the dot in the table marks the suburb selected on the map.
 6 Risk Check: one voice ("we"), who can ask, what is free (the consult) and what is not.
 7 small print at 12px or more and lighter grey.
"""
import re

PHOTO = 'https://cdn.prod.website-files.com/686ccd753cf9e1d8ecb2fb4a/686defd2d19a7867809d5c3e_Profile%20Picture%20Christian%20Baumann%20(2)-p-500.jpg'   # his profile picture, from www.baumannproperty.com.au
REVIEWS = 'https://maps.app.goo.gl/5AdaTo69kgTuXpPd8'
SOLD = 'https://www.realestate.com.au/sold/property-house-nsw-coopers+shoot-152169284'   # sold 21 November 2026; the price is not shown on the listing, so it is not shown here
QUOTE = ('They were professional, supportive and incredibly knowledgeable.', 'Mandy L.')   # a five-star Google review of Baumann Property, read on 15 December 2026

DISPLAY = "font-family: 'Helvetica Now Display', 'Inter Tight', 'Helvetica Neue', Arial, sans-serif; font-weight: 500"
LABEL = 'margin: 0; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
ULINE = 'text-decoration: underline; text-decoration-color: rgba(255,255,255,0.4); text-underline-offset: 4px'
ARROW = '<span aria-hidden="true">&rarr;</span>'
def stars(w):
    return ('<svg role="img" aria-label="Five stars" width="%d" height="%d" viewBox="0 0 82 14" fill="#FBBC04">' % (w, round(w * 14 / 82))
            + ''.join('<path d="M%d 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L%d 11l-4.3 2.3.8-4.8L%d 5.1l4.8-.7z"></path>' % (x, x, x - 7) for x in (7, 24, 41, 58, 75)) + '</svg>')
def nxt(href, words): return '<a class="mw-next" href="%s">%s&nbsp;%s</a>' % (href, words, ARROW)

# ---------------------------------------------------------------- one price format
AMT = re.compile(r'\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million|mil|m|k)?(?![a-z])', re.I)
def money(v):
    v = int(round(v))
    if v % 1000 == 0: return '$%sm' % ('%.3f' % (v / 1e6)).rstrip('0').rstrip('.')
    return '$' + format(v, ',')
def _num(m, borrow=None):
    raw, suf = m.group(1), (m.group(2) or '').lower()
    if not suf and re.fullmatch(r'\d{1,3}(?:,\d{3})*\.\d{3}', raw): raw = raw.replace('.', ',')   # "$3,295.000": a full stop typed for a comma
    v = float(raw.replace(',', ''))
    if not suf and v < 1000 and borrow: suf = borrow                                               # "$3.75 - $3.95 Million"
    return v * (1e6 if suf in ('m', 'mil', 'million') else 1e3 if suf == 'k' else 1)
def short_price(text):
    """The agent's price text in one short format, e.g. 'Guide $9.9m to $10.5m', 'Offers over $4.3m', '$15.95m', 'Auction', 'No price shown'.
    The figures are the agent's own. Wording too loose to shorten safely ('High $3,000,000 range') is left as the agent wrote it."""
    x = (text or '').strip(); low = x.lower(); asis = (x[0].upper() + x[1:]) if x else 'No price shown'
    ms = list(AMT.finditer(x))
    if not ms:
        if 'auction' in low and 'cancel' not in low: return 'Auction'
        if re.search(r"expression'?s? of interest", low): return 'Expressions of interest'
        return 'No price shown'
    if len(ms) > 2 or re.search(r"\b(high|mid|early|low|late)\b|m's\b|\brange\b", low): return asis
    borrow = next(((m.group(2) or '').lower() for m in ms if m.group(2)), None)
    vals = [_num(m, borrow) for m in ms]
    if any(v < 1e6 for v in vals): return asis
    guide = 'guide' in low
    if len(vals) == 2:
        if vals[0] <= vals[1] and re.fullmatch(r'\s*(-|–|—|to)\s*', low[ms[0].end():ms[1].start()]): return ('Guide ' if guide else '') + money(vals[0]) + ' to ' + money(vals[1])
        return asis
    v = money(vals[0])
    if re.search(r'offers?\s+(over|above)|price above|interest above', low): return 'Offers over ' + v
    if re.search(r'offers?\s+from|interest from|^from\b', low): return 'From ' + v
    if re.search(r'offers?\s+on\b', low): return 'Offers on ' + v
    if guide: return 'Guide ' + v
    return v + ('+' if re.match(r'\s*\+', low[ms[0].end():]) else '')

# ---------------------------------------------------------------- the page
def apply(t, logic, DATA, GEO, CFG, rep, resub, log):
    CALL = CFG['chat']
    def one(s, old, new, name):
        n = s.count(old); log.append('%3d  %s' % (n, name)); assert n == 1, (name, n); return s.replace(old, new)
    def sub1(s, pat, new, name, flags=0):
        s2, n = re.subn(pat, new if callable(new) else (lambda mm: new), s, flags=flags); log.append('%3d  %s' % (n, name)); assert n == 1, (name, n); return s2

    # ---- data: card figures and one price format
    n_price = 0
    for k, o in DATA.items():
        m4 = re.match(r'(\d+) of the (\d+) homes asking \$3 million and above are in (.+?)\. (\S.* follows with .+)$', o['t4b']); assert m4 and int(m4.group(2)) == o['live'], (k, o['t4b'])
        o['c4big'] = '%s of %s' % (m4.group(1), m4.group(2)); o['c4b'] = '%s of the homes asking $3 million and above are in %s. %s' % (o['t4big'], m4.group(3), m4.group(4))
        cut = ' The median is %s.' % o['medianFull']; assert o['t6b'].endswith(cut), (k, o['t6b']); o['t6b'] = o['t6b'][:-len(cut)]
        o['noCuts'] = not o['hasCuts']
        for rows, fields in ((o.get('cutRows', []), ('was', 'now')), (o.get('newRows', []), ('price',)), (o.get('goneRows', []), ('price',))):
            for r in rows:
                for f in fields:
                    if r.get(f): r[f] = short_price(r[f]); n_price += 1
    for k, g in GEO.items():
        for a in g['areas']:
            if a.get('l3'): a['l3'] = re.sub(r'\$\d[\d,]*', lambda m: money(float(m.group(0)[1:].replace(',', ''))), a['l3'])
            for h in a.get('homes', []): h[1] = short_price(h[1]); n_price += 1
    log.append('%3d  prices put into one format' % n_price)
    logic = rep(logic, "dot: on ? '#FFFFFF' : 'rgba(255,255,255,0.25)'", "dot: on ? '#FFFFFF' : 'transparent'", 1, 'table dot marks the suburb selected on the map')
    logic = rep(logic, 'fs: a.dia < 20 ? 11 : 12,', 'fs: 12,', 1, 'map: numbers in the smallest circles at 12px')

    # ---- the bar under the hero goes (16:13 Chris, screenshot of the bar: "that might need to go")
    t = sub1(t, r'<div style="position: sticky; top: 0; z-index: 30;[^\n]*\n<div [^\n]*\n<p [^\n]*</p>\n<a href="#off-market-form"[^\n]*</a>\n<details class="mw-menu">[^\n]*</details>\n</div>\n</div>\n', '', 'no bar under the hero')
    t = rep(t, '<a href="#numbers">The numbers</a><a href="#moves">Latest moves</a><a href="#service">What we do</a><a href="#off-market">Private consult</a><a href="#areas">By area</a><a href="#guide">Buying guide</a><a href="#risk-check">Risk Check</a>',
            '<a href="#numbers">The numbers</a><a href="#moves">Price cuts</a><a href="#areas">Where the stock sits</a><a href="#guide">Before you offer</a><a href="#risk-check">Risk Check</a><a href="#service">What we do</a><a href="#off-market">Private consult</a>', 1, 'menu in page order')

    # ---- hero
    m = re.search(r'<p class="mw-ph" style="margin: 0; font-size: 14px; line-height: 1\.6; color: #9CA5AC">(Number of publicly listed residential properties[^<]*)</p>\n', t); assert m, 'method note'
    note = m.group(1); t = t[:m.start()] + t[m.end():]; log.append('  1  method note taken out of the markets bar')
    t = rep(t, '<div style="max-width: 1320px; margin: 0 auto; padding: 24px 40px 28px; display: flex; flex-direction: column; gap: 14px">', '<div style="max-width: 1320px; margin: 0 auto; padding: 14px 40px; display: flex; flex-direction: column; gap: 14px">', 1, 'markets bar: tighter')
    t = sub1(t, r'<span class="mw-ph" style="margin: 0 8px 0 20px;[^"]*">In preparation</span>\n<span class="mw-ph"[^\n]*>Melbourne</span>\n',
              '<span class="mw-ph" aria-disabled="true" style="margin-left: 20px; font-size: 12px; line-height: 1.6; letter-spacing: 0.04em; text-transform: uppercase; color: #7F8A93; cursor: default">Coming soon: Sunshine Coast and Noosa || Brisbane || Sydney || Melbourne</span>\n', 'markets not yet covered: "Coming soon", no pills')
    t = rep(t, ">Your buyer's agent {{ r.inPlace }} || Market Watch</p>", '>Market Watch || {{ r.name }}</p>', 1, 'hero label')
    t = rep(t, '>Let us find and negotiate your dream home.</p>', ">Your buyer's agent for homes above $3 million {{ r.inPlace }}: found first, checked properly, bought at the right price.</p>", 1, 'hero subhead')
    m = re.search(r'<div style="display: flex; flex-wrap: wrap; gap: 12px 16px; align-items: center">\n<a href="#off-market-form"[^\n]*>Request a private consult [^\n]*</a>\n(<a href="[^"]*" style="[^"]*">Book a 30-minute call</a>)\n</div>\n', t)
    assert m, 'service buttons'; t = t[:m.start()] + t[m.end():]; log.append('  1  buttons taken out of "what we do" (the form follows it)')
    # 17:30 Chris, screenshot of the two hero buttons: "that's redundant, only do the first (upper) one" -> the hero keeps "Request a private consult" alone (the review brief had asked for "Book a 30-minute call" beside it)
    # 17:31 Chris, screenshot of the "With Christian on your side" block: "Put that just above the google reviews on the desktop and mobile version" / "on mobile: where 30min call is cucrently"
    # -> the block (his photo, the label and the line) moves from the foot of the numbers into the hero, between the button and the Google reviews line
    wc = re.search(r'<div style="border-top: 1px solid rgba\(255,255,255,0\.2\); padding-top: 18px; display: flex; flex-direction: column; gap: 6px">(<p [^>]*>With Christian on your side</p><p [^\n]*Some homes never show up in these numbers[^\n]*</p>)</div>', t); assert wc, 'with Christian'
    side = ('<div class="mw-side" style="display: flex; align-items: center; gap: 16px; max-width: 640px">'
            '<img src="%s" alt="Christian Baumann" width="60" height="60" style="flex: 0 0 60px; width: 60px; height: 60px; border-radius: 50%%; object-fit: cover; object-position: 50%% 15%%">'
            '<div style="min-width: 0; display: flex; flex-direction: column; gap: 6px">%s</div></div>') % (PHOTO, wc.group(1))
    t = sub1(t, r'<div style="display: flex; flex-wrap: wrap; gap: 12px; align-items: stretch">\n<a href="' + re.escape(REVIEWS) + r'" style="text-decoration: none; display: inline-flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; min-height: 44px; box-sizing: border-box; background: #152A3A;[^"]*"><span>Excellent \|\| 5\.0</span><svg role="img" aria-label="Five stars"[^\n]*</svg><span>120\+ reviews on Google</span></a>',
              '<div class="mw-rev" style="display: flex; flex-direction: column; align-items: flex-start; gap: 14px">\n' + side + '\n'
              + '<a href="%s" style="text-decoration: none; display: inline-flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; min-height: 44px; font-size: 14px; line-height: 1.4; color: #B5BCC1">%s<span style="%s">5.0 from 120+ reviews on Google</span></a>' % (REVIEWS, stars(82), ULINE.replace('0.4', '0.3')),
              'hero: "With Christian on your side" above the reviews, reviews as a quiet line')
    t = sub1(t, r'(<a href=")#trends(" style="display: flex; align-items: baseline; gap: 20px;[^\n]*</a>\n)(</div>\n)',
             lambda mm: mm.group(1) + '#numbers' + mm.group(2) + '<p style="margin: 0; padding: 12px 0 14px; border-top: 1px solid rgba(255,255,255,0.1); font-size: 13px; line-height: 1.5; color: #B5BCC1">' + note + '</p>\n' + mm.group(3), 'hero card: method note inside it')

    # ---- sections, cut apart to be put back in the new order
    a = t.index('<section id="numbers"'); b = t.index('</section>', t.index('<section id="rules"')) + len('</section>')
    S = {mm.group(1): mm.group(0) for mm in re.finditer(r'<section id="([\w-]+)".*?</section>', t[a:b], re.S)}
    assert list(S) == ['numbers', 'moves', 'service', 'off-market', 'areas', 'guide', 'risk-check', 'rules'], list(S)

    # numbers: six cards, 3 by 2, none repeating the hero card
    mv = S['moves']
    foot = re.search(r'<p style="margin: 0; max-width: 980px; font-size: 15px; line-height: 1\.6; color: #B5BCC1">(Where a guide is a range[^<]*)</p>', S['numbers']); assert foot, 'numbers small print'
    counted = re.search(r'<p style="margin: 0; max-width: 400px; font-size: 15px; line-height: 1\.6; color: #9CA5AC">(Counted from the agents\' own listings[^<]*)</p>', S['numbers']); assert counted, 'numbers date line'
    def card(big, title, body, keep=False):   # the classes let phone.py turn the cards into compact tiles on a phone
        return ('<div class="mw-tile" style="background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 24px; display: flex; flex-direction: column; gap: 10px"><p class="mw-tile-n" style="margin: 0; %s; font-size: 40px; line-height: 1">%s</p>'
                '<p class="mw-tile-t" style="margin: 0; %s; font-size: 20px; line-height: 1.25">%s</p><p class="mw-tile-b%s" style="margin: 0; font-size: 15px; line-height: 1.6; color: #B5BCC1">%s</p></div>') % (DISPLAY, big, DISPLAY, title, ' mw-keep' if keep else '', body)
    cards = [card('{{ r.t3big }}', '{{ r.t3t }}', '{{ r.t3b }}'),
             card('{{ r.median }}', 'Median asking price.', '{{ r.medianFull }} across the {{ r.priced }} homes with a price or guide.'),
             card('{{ r.t6big }}', '{{ r.t6t }}', '{{ r.t6b }}'),
             card('{{ r.max }}', 'Highest asking price.', '<a href="{{ r.maxUrl }}" style="display: inline-block; padding: 11px 0; margin: -6px 0; %s">{{ r.maxAddr }}</a>' % ULINE, keep=True),
             card('{{ r.c4big }}', '{{ r.t4t }}', '{{ r.c4b }}'),
             card('{{ r.t5big }}', '{{ r.t5t }}', '{{ r.t5b }}')]
    S['numbers'] = '\n'.join([
        '<section id="numbers" style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 40px">',
        '<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 24px 64px">',
        '<div style="display: flex; flex-direction: column; gap: 16px">',
        '<p style="%s">The market in numbers || {{ r.name }}</p>' % LABEL,
        '<h2 style="margin: 0; %s; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1">Trends in the {{ r.head }} Luxury Market</h2>' % DISPLAY,
        '</div>',
        '<p class="mw-ph" style="margin: 0; max-width: 400px; font-size: 15px; line-height: 1.6; color: #B5BCC1">%s</p>' % counted.group(1),
        '</div>',
        '<div class="mw-grid3">', '\n'.join(cards), '</div>',
        '<p style="margin: 0; max-width: 980px; font-size: 13px; line-height: 1.6; color: #B5BCC1">%s</p>' % foot.group(1),
        '</section>'])
    log.append('  1  numbers: six cards in a 3 by 2 grid')

    # price cuts: the two jump buttons and the trend cards leave; a line for markets with no cuts yet; the next step
    mv = sub1(mv, r'<div style="display: flex; flex-wrap: wrap; gap: 12px">\n<a href="#changes"[^\n]*</a>\n<a href="#trends"[^\n]*</a>\n</div>\n', '', 'price cuts: no jump buttons')
    mv = sub1(mv, r'<div id="trends" style="display: flex; flex-direction: column; gap: 20px">.*?\n</div>\n(?=\n</div>\n</section>)', '', 'price cuts: trend cards moved to the numbers', re.S)
    mv = sub1(mv, r'(<sc-if value="\{\{ r\.hasCuts \}\}" hint-placeholder-val="\{\{ true \}\}"><div style="border-top: 1px solid rgba\(255,255,255,0\.2\); padding-top: 18px;[^\n]*</div></sc-if>\n</div>\n)',
              lambda mm: mm.group(1).replace('</sc-if>\n</div>\n', '</sc-if>\n<sc-if value="{{ r.noCuts }}" hint-placeholder-val="{{ false }}"><p style="margin: 0; color: #B5BCC1">{{ r.t2b }}</p></sc-if>\n</div>\n')
                         + nxt('#areas', 'See where the stock sits') + '\n', 'price cuts: line when there are none, next step')
    S['moves'] = mv

    # proof, between the data sections: a real purchase and the Google rating
    S['proof'] = '\n'.join([
        '<section id="proof" style="background: #152A3A; border-top: 1px solid rgba(255,255,255,0.1)">',
        '<div class="mw-x mw-proof" style="max-width: 1320px; margin: 0 auto; padding: 40px; display: flex; flex-wrap: wrap; align-items: center; gap: 28px 72px">',
        '<div style="flex: 3 1 480px; min-width: 0; display: flex; flex-direction: column; gap: 10px">',
        '<p style="%s">Recent purchase || Byron hinterland</p>' % LABEL,
        '<p style="margin: 0; %s; font-size: clamp(22px, 2.2vw, 30px); line-height: 1.2">Bought for a client in November 2026: a five-acre estate in Coopers Shoot.</p>' % DISPLAY,
        '<p style="margin: 0; font-size: 15px; line-height: 1.6"><a href="%s" style="display: inline-block; padding: 11px 0; %s">See the sold listing on realestate.com.au</a></p>' % (SOLD, ULINE),
        '</div>',
        '<a href="%s" style="flex: 2 1 300px; min-width: 0; text-decoration: none; display: flex; flex-direction: column; gap: 8px">%s<span style="%s; font-size: 20px; line-height: 1.25; color: #FFFFFF">5.0 from 120+ Google reviews</span>'
        '<span style="font-size: 14px; line-height: 1.5; color: #B5BCC1; %s">Read the reviews of Baumann Property</span></a>' % (REVIEWS, stars(118), DISPLAY, ULINE.replace('0.4', '0.3')),
        '</div>',
        '</section>'])
    log.append('  1  proof block: recent purchase and Google rating')

    # where the stock sits
    ar = S['areas']
    ar = one(ar, '>$5m and above</th>', '>$5m+</th>', 'table: "$5m+" column')
    ar = one(ar, 'flex: 0 1 44%; min-width: 0; text-align: right; color: #B5BCC1; font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis', 'flex: 0 1 auto; max-width: 62%; text-align: right; color: #B5BCC1; font-size: 13px', 'suburb list: a price is never cut off')
    ar = sub1(ar, r'(<p style="margin: 0; font-size: 13px; line-height: 1\.6; color: #B5BCC1">Homes advertised for sale at \$3 million and above on [^<]*</p>\n)', lambda mm: mm.group(1) + nxt('#guide', 'Four numbers to know before you offer') + '\n', 'where the stock sits: next step')
    S['areas'] = ar

    # buying guide
    gd = S['guide']
    # 17:53 Chris, screenshot of the "Request the full guide" form: "delete this segment" -> the form is gone. With nothing to request, the section is the four numbers themselves:
    # heading from its own intro line, the rows in two columns on a wide screen, then the next step. (16:47 he had asked for that form to be aligned; that is moot now.)
    gd = sub1(gd, r'<form style="flex: 2 1 320px;.*?</form>\n', '', 'before you offer: no guide form', re.S)
    gd = one(gd, '>Buying guide || {{ r.name }}</p>', '>Before you offer || {{ r.name }}</p>', 'before you offer: label')
    gd = sub1(gd, r'(<h2 [^>]*>)Get our \{\{ r\.head \}\} luxury property buying guide\.</h2>\n<p [^\n]*>Four numbers to know before you make an offer \{\{ r\.inPlace \}\}\. The guide has the rest\.</p>\n',
              lambda mm: mm.group(1) + 'Four numbers to know before you make an offer {{ r.inPlace }}.</h2>\n', 'before you offer: heading')
    gd, n = re.subn(r'(<sc-if value="\{\{ show\.(?:byron|nr|gc) \}\}" hint-placeholder-val="\{\{ (?:true|false) \}\}">\n)<div style="border-bottom: 1px solid rgba\(255,255,255,0\.1\)">', r'\1<div class="mw-rows4" style="border-bottom: 1px solid rgba(255,255,255,0.1)">', gd)
    log.append('%3d  before you offer: rows in two columns' % n); assert n == 3, n
    gd = sub1(gd, r'(<sc-if value="\{\{ show\.gc \}\}" hint-placeholder-val="\{\{ false \}\}">\n<p [^\n]*Queensland Revenue Office[^\n]*</p>\n</sc-if>\n</div>\n)', lambda mm: mm.group(1) + nxt('#risk-check', 'Check a home I like') + '\n', 'before you offer: next step')
    S['guide'] = gd

    # Risk Check: one voice, who can ask, what is free (16:17 Chris: "anyone sending" || "there's nothing free" || "apart from the consult")
    rc = S['risk-check']
    rc = one(rc, '>Found your dream home? I can check it before we inspect it.</h2>', '>Found your dream home? We check it before you inspect it.</h2>', 'Risk Check headline: one voice')
    rc = sub1(rc, r'<p style="margin: 0; color: #B5BCC1">For our clients, we help with[^<]*</p>',
              '<p style="margin: 0; color: #B5BCC1">Anyone can send us a listing. Christian calls you first, and that consult is free. The Risk Check itself is a paid service, and you know the fee before any work starts.</p>\n'
              '<p style="margin: 0; color: #B5BCC1">Within 48 hours of your go-ahead you get the flood, coastal and bushfire mapping, the title and planning checks, and the price guide tested against recorded sales. '
              'It goes to you alone, and nothing from it is ever published.</p>\n'
              "<p style=\"margin: 0; color: #B5BCC1\">As a client of our buyer's service you also get insurance, building and pest inspections, and the negotiation itself.</p>", 'Risk Check: who can ask, what is free')
    rc = one(rc, '<form style="flex: 1 1 420px;', '<form data-mw-form="risk" style="flex: 1 1 420px;', 'Risk Check form named')
    rc = sub1(rc, r'(<label (style="[^"]*")>Email<input type="email" autocomplete="email" (style="[^"]*")></label>)',
              lambda mm: mm.group(1) + '\n<label %s>Phone<input type="tel" autocomplete="tel" placeholder="04xx xxx xxx" %s></label>' % (mm.group(2), mm.group(3)),
              'Risk Check form: phone, so Christian can call')
    S['risk-check'] = rc

    # private consult: tighter, with one real review; the form without the tick box
    oc = S['off-market']
    oc = one(oc, 'Christian will call you for a private conversation, with no obligation.</p>', 'Christian will call you for a free, private conversation, with no obligation.</p>', 'consult: the free part named')
    oc = sub1(oc, r'<div style="display: grid; grid-template-columns: repeat\(auto-fit, minmax\(180px, 1fr\)\); gap: 16px 32px">\n(<div [^\n]*>Up to 1 in 5</p>[^\n]*</div>)\n<div [^\n]*>20\.5%</p>[^\n]*</div>\n<div [^\n]*>4\.3%</p>[^\n]*</div>\n</div>\n',
              '\n'.join([
                  '<figure style="margin: 0; max-width: 560px; border-top: 1px solid rgba(255,255,255,0.2); padding-top: 18px; display: flex; flex-direction: column; gap: 10px">',
                  stars(100),
                  '<blockquote style="margin: 0; %s; font-size: 22px; line-height: 1.35">&ldquo;%s&rdquo;</blockquote>' % (DISPLAY, QUOTE[0]),
                  '<figcaption style="font-size: 14px; line-height: 1.5; color: #B5BCC1">%s || <a href="%s" style="%s">Google review of Baumann Property</a></figcaption>' % (QUOTE[1], REVIEWS, ULINE),
                  '</figure>',
                  '<p style="margin: 0; max-width: 560px; font-size: 14px; line-height: 1.6; color: #B5BCC1"><span style="font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">National context ||</span> '
                  "Up to 1 in 5 Australian homes sell off-market, on the Real Estate Buyers Agents Association of Australia's estimate.</p>",
                  '<a class="mw-next" href="%s">Prefer to pick a time? Book a 30-minute call&nbsp;%s</a>' % (CALL, ARROW), '']), 'consult: review and one labelled national figure')
    oc = one(oc, '<form id="off-market-form" style=', '<form id="off-market-form" data-mw-form="brief" style=', 'consult form named')
    oc = one(oc, '>Phone<input type="tel" autocomplete="tel"', '>Phone (optional)<input type="tel" autocomplete="tel" placeholder="04xx xxx xxx"', 'consult form: phone optional')
    oc = sub1(oc, r'<label style="display: flex; gap: 12px; align-items: flex-start; min-height: 44px; font-size: 14px; line-height: 1\.6; color: #B5BCC1"><input type="checkbox"[^>]*> Contact me to arrange a private consult\.[^<]*</label>\n(<button [^\n]*</button>)\n',
              lambda mm: mm.group(1) + '\n<p style="margin: 0; font-size: 13px; line-height: 1.5; color: #B5BCC1">Your details stay private and every enquiry is confidential. See the <a href="https://www.baumannproperty.com.au/privacy-policy">privacy policy</a>.</p>\n',
              'consult form: privacy line instead of the tick box')
    S['off-market'] = oc

    # four rules: the prices are now shown in one format
    S['rules'] = one(S['rules'], 'Prices, guides and dates exactly as the selling agent advertised them.', "The selling agent's own prices, guides and dates, with prices shown in one short format.", 'rule one: prices in one format')

    order = ['numbers', 'moves', 'proof', 'areas', 'guide', 'risk-check', 'service', 'off-market', 'rules']
    t = t[:a] + '\n\n'.join(S[k] for k in order) + t[b:]
    log.append('  9  sections in the new order: ' + ' > '.join(order))

    # ---- every form field shows an example
    n0 = t.count('placeholder="')
    t = t.replace('<input type="text" autocomplete="given-name" style=', '<input type="text" autocomplete="given-name" placeholder="Your first name" style=')
    t = t.replace('<input type="email" autocomplete="email" style=', '<input type="email" autocomplete="email" placeholder="you@example.com" style=')
    log.append('%3d  placeholders added' % (t.count('placeholder="') - n0)); assert t.count('placeholder="') - n0 == 3, t.count('placeholder="') - n0

    # ---- small print: 12px or more, lighter grey (labels in capitals keep their colour)
    t, n11 = re.subn(r'font-size: 11px', 'font-size: 12px', t)
    def lighter(mm):
        s = mm.group(0)
        return s.replace('color: #9CA5AC', 'color: #B5BCC1') if ('text-transform: uppercase' not in s and re.search(r'font-size: 1[2-4]px', s)) else s
    t, _ = re.subn(r'style="[^"]*color: #9CA5AC[^"]*"', lighter, t)
    log.append('%3d  11px text raised to 12px; small print in lighter grey' % n11)
    ids = set(re.findall(r'\bid="([\w-]+)"', t)); lost = sorted(set(re.findall(r'href="#([\w-]+)"', t)) - ids); assert not lost, lost
    assert 'Request a private consult' in t and t.count('>Request a private consult <span') == 2, t.count('>Request a private consult <span')   # hero and form

    css = ('.mw-grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}\n'
           '@media (max-width:980px){.mw-grid3{grid-template-columns:repeat(2,minmax(0,1fr))}}\n'
           '.mw-next{display:inline-block;padding:11px 0;align-self:flex-start;font-size:16px;font-weight:500;line-height:1.4;color:#FFFFFF;text-decoration:underline;text-decoration-color:rgba(255,255,255,0.4);text-underline-offset:6px}\n'
           '.mw-next:hover{color:#FFFFFF;text-decoration-color:#FFFFFF}\n'
           '.mw-rows4{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:72px}\n'
           '@media (max-width:860px){.mw-rows4{grid-template-columns:minmax(0,1fr)}}\n'
           'input::placeholder{color:#8A949C;opacity:1}')
    import phone   # the phone layout review, on the finished template
    t, logic, css2 = phone.apply(t, logic, DATA, GEO, log)
    import seo     # the search review, last
    t, logic, css3 = seo.apply(t, logic, DATA, GEO, CFG, log)
    return t, logic, css + '\n' + css2 + '\n' + css3
