#!/usr/bin/env python3
"""The search review of 15 December 2026 (the brief Chris pasted at 17:52), applied last, on the template that polish.py and phone.py finished.
apply(t, logic, DATA, GEO, CFG, log) -> (t, logic, css). DATA and CFG are changed in place.
static(k) -> the same copy as plain HTML and structured data for the page source (what a search engine reads before the script runs).

Where the pasted brief and Chris's own words that day disagree, his words win:
 - offer: 16:17 "there's nothing free" / "apart from the consult" -> the free thing is the private consult; the Risk Check is paid. So no "free private read" button
   and no "within 24 hours". The button stays "Request a private consult" (top, middle and bottom of the page).
 - 17:31 he moved "With Christian on your side" (an off-market line) into the hero himself. It stays; off-market is kept out of the new copy except one supporting line.
 - the brief's page titles are longer than its own 60-character limit, so shorter ones are used here.
One location per page: Byron Bay (with the Northern Rivers as a second view) at /prestige, the Gold Coast at /prestige/gold-coast. The market tabs are real links.
"""
import re, json, os, html

SITE = 'https://www.baumannproperty.com.au'
REVIEWS = 'https://maps.app.goo.gl/5AdaTo69kgTuXpPd8'
SOLD = 'https://www.realestate.com.au/sold/property-house-nsw-coopers+shoot-152169284'   # sold 21 November 2026, price not shown on the listing
QUOTE = ('They were professional, supportive and incredibly knowledgeable.', 'Mandy L.')   # the one Google review quoted on the page
PATHS = {'byron': '/prestige', 'gc': '/prestige/gold-coast', 'nr': '/prestige?market=northern-rivers'}

# Sources read on 15 December 2026 for the planning facts below
SRC = {
    'byron_flood': ('Byron Shire Council: floodplains', 'https://www.byron.nsw.gov.au/Environment-Resilience/Emergency-Recovery/Floods/Floodplains'),
    'byron_coast': ('Byron Shire Council: coastal hazards', 'https://www.byron.nsw.gov.au/Environment-Resilience/Environmental-Hazards/Storms-Coastal-Management/Coastal-hazards-and-storms'),
    'rfs': ('NSW Rural Fire Service: bush fire prone land', 'https://www.rfs.nsw.gov.au/plan-and-prepare/building-on-bush-fire-prone-land/bush-fire-prone-land'),
    'ballina_flood': ('Ballina Shire Council: floodplain management', 'https://ballina.nsw.gov.au/floodplain-management'),
    'gc_flood': ('City of Gold Coast: flood maps', 'https://www.goldcoast.qld.gov.au/Planning-building/Flood-maps'),
    'gc_wall': ('City of Gold Coast: waterfront revetment walls', 'https://www.goldcoast.qld.gov.au/Planning-building/Development-applications/DA-types/Operational-works/Waterfront-revetment-walls'),
    'gc_maps': ('City of Gold Coast: natural hazard mapping', 'https://www.goldcoast.qld.gov.au/Planning-building/Buying-and-selling-property/Mapping-search'),
}
TICKS = [('Data and due diligence', ', so you pay for the view, not the risk.'), ('An expert negotiator', ", so you don't overpay."), ('Local connections', ", so you don't miss the homes that are never advertised.")]
GUARANTEE = 'Baumann Property also gives a satisfaction guarantee: your money back if you are not satisfied, up until your purchase goes unconditional.'
FAQ_CHECK = ('What is a fair value and risk check, and what does it cost?',
             'It is a short written read on one home you are considering: what it is worth against recorded sales, and what the flood, bushfire, coastal and title checks show. On this page it is called a Risk Check. '
             'The first conversation with Christian is free and private. The Risk Check itself is a paid service, and you know the fee before any work starts.')
FAQ_SELLERS = ('Do you act for sellers?', 'No. We act only for the buyer. We list no property for sale and take no payment from sellers or selling agents.')
NORTH = [   # the nine areas of the Byron Bay page: name, the suburbs counted for it, text, optional link
    ('Wategos', None, 'A few streets below the Cape Byron lighthouse, facing north over the beach. Homes here rarely come up, so each price guide is tested against the few recorded sales there are.'),
    ('Suffolk Park', [('byron', 'Suffolk Park')], 'Beachside streets along Tallow Beach, south of Byron Bay. Tallow Creek is one of the four floodplains the council maps, so the flood check comes first.'),
    ('Broken Head', [('byron', 'Broken Head')], 'Rainforest and beach between Suffolk Park and Lennox Head, beside the Broken Head Nature Reserve. Here the bushfire mapping matters as much as the view.'),
    ('Coopers Shoot', [('byron', 'Coopers Shoot')], 'The ridge behind Byron Bay, with acreage and ocean views. In November 2026 we bought a five-acre estate here for a client.', (SOLD, 'See the sold listing on realestate.com.au')),
    ('Byron hinterland', [('byron', 'Ewingsdale'), ('byron', 'Myocum'), ('byron', 'Coorabell'), ('byron', 'Federal')],
     'Byron hinterland acreage runs through Ewingsdale, Myocum, Coorabell and Federal. Byron Bay acreage for sale above $3 million is checked for bushfire mapping, title and what may be built.'),
    ('Bangalow', [('byron', 'Bangalow')], 'A heritage village in the hinterland. As your buyers agent in Bangalow, we weigh restored homes and acreage against recorded sales, not asking prices.'),
    ('Newrybar', [('nr', 'Newrybar')], 'A hinterland village between Bangalow and Lennox Head, known for its acreage estates. Title and planning are read before the price is.'),
    ('Lennox Head', [('nr', 'Lennox Head')], 'A beach town in Ballina Shire, south of Broken Head. As your buyers agent in Lennox Head, we check beachfront lots for coastal hazard and low-lying lots for flood.'),
    ('Ballina', [('nr', 'Ballina')], 'The river town where the Richmond River meets the ocean, with riverine, tidal and flash flooding on record. As your buyers agent in Ballina, we start with the flood mapping.'),
]
def north(place, places, titlecase):
    return {
        'kw': place,
        'h1': 'Independent Buyers Agent for %s Prestige Homes' % place,
        'chip': 'Market Watch || the %s luxury market, tracked move by move' % ('Byron' if place == 'Byron Bay' else place),
        'sub': 'Baumann Prestige is the independent buyers agent %s buyers turn to for luxury homes above $3 million. Your buyers advocate, Byron Bay based, from first search to settlement.' % place,
        'ticks': [("Your %s buyer's agent" % place, ', acting only for you, never for the seller.')] + TICKS,
        'pIntro': 'Luxury homes in %s are hard to value: many show no price and comparable sales are few. As a luxury buyers agent for %s, we test the price and the property before you commit, and we act only for you.' % (places, place),
        'pCards': [
            ('Fair value assessment', 'Every home you like is tested against recorded sales and the asking prices tracked on this page, so you know what it is worth when no price is shown.'),
            ('Independent property risk check', 'Flood risk in %s, coastal erosion risk and bushfire risk are checked on the exact lot, along with title, planning and building condition. '
             'Byron Shire has four major floodplains, each with its own council flood study, and coastal erosion planning controls that date from 1988.' % place),
            ('Negotiation on evidence', "We negotiate with the selling agent on the evidence, from the first offer through to settlement, so you don't overpay."),
            ('Off-market access', 'Off-market property in %s: where a home is offered quietly, you hear about it through our network of agents. The checks stay the same.' % place),
        ],
        'pSrc': ['byron_flood', 'byron_coast', 'rfs', 'ballina_flood'],
        'kwAreas': 'Byron Bay and the Northern Rivers',
        'subH': 'Byron Bay luxury real estate, pocket by pocket',
        'subIntro': 'Luxury houses in Byron Bay, the hinterland and the Northern Rivers sit in a handful of pockets. Each has its own price logic and its own risks, so each gets its own checks.',
        'areas': NORTH,
        'faqH': 'Buying a prestige home in %s: common questions' % place,
        'faq': [
            ("Is it worth paying for a buyer's agent in %s?" % place,
             "At this price level, usually yes. Many %s homes above $3 million are advertised with no price, comparable sales are few, and the selling agent works for the seller. "
             "A buyer's agent works only for you: a fair value assessment, independent risk checks and negotiation on evidence. %s" % (place, GUARANTEE)),
            ("How does a buyer's agent help with prestige homes over $3 million?",
             'In three ways. A fair value assessment tests the home against recorded sales, which matters most when no price is shown. An independent property risk check covers flood, bushfire, coastal erosion, title, planning and building condition before you commit. '
             'Then we negotiate on the evidence through to settlement. Where a home is offered off-market, you hear about that too.'),
            FAQ_CHECK,
            ('What risks should I check before buying in %s (flood, coastal erosion, bushfire)?' % place,
             'Three come up most. Flood, on low-lying and creek-side land: Byron Shire alone has four major floodplains. Coastal erosion, on beachfront and dune-side lots: the council has applied coastal erosion controls since 1988. '
             'Bushfire, on hinterland and bush-edge blocks: the state maps bush fire prone land. Each can affect what you may build, what insurance costs and what the home is worth, so we check the exact lot, not the suburb.'),
            ('Can you help if I am buying from Sydney or Melbourne?',
             'Yes. The service is built for buyers who live in Sydney, Melbourne or overseas. Christian lives in Byron Bay, inspects each home in person and reports back with the evidence, so you travel only for the homes worth seeing. '
             'He is a licensed real estate agent in every Australian state.'),
            FAQ_SELLERS,
        ],
    }
COPY = {
    'byron': dict(north('Byron Bay', 'Byron Bay', True),
                  title='Byron Bay Buyers Agent || Baumann Prestige',
                  description='Independent buyers agent for luxury homes: Byron Bay, Northern Rivers, Gold Coast. Fair value and risk checked before you buy. Request a private consult.'),
    'nr': dict(north('Northern Rivers', 'the Northern Rivers', True),
               title='Northern Rivers Buyers Agent || Baumann Prestige',
               description='Independent buyers agent for luxury homes in the Northern Rivers and Byron Bay. Fair value and risk checked before you buy. Request a private consult.'),
    'gc': {
        'kw': 'Gold Coast',
        'title': 'Gold Coast Buyers Agent || Baumann Prestige',
        'description': 'Independent buyers agent for luxury homes on the Gold Coast. We act only for the buyer. Request a private consult.',
        'h1': 'Independent Prestige Buyers Agent for the Gold Coast',
        'chip': 'Market Watch || the Gold Coast luxury market, tracked move by move',
        'sub': 'Baumann Prestige is the independent buyers agent Gold Coast buyers turn to for prestige and waterfront homes above $3 million. We act only for the buyer, we are not a selling agent.',
        'ticks': [('Your Gold Coast buyers agent', ': a buyers advocate, Gold Coast wide, from Sovereign Islands to Burleigh Heads.')] + TICKS,
        'pIntro': 'Most prestige firms on the Gold Coast sell property. We do the opposite. As a prestige buyers agent for the Gold Coast, we test the price and the property before you commit. '
                  'With luxury homes on the Gold Coast, much of the risk sits at the waterline, so that is where we look hardest.',
        'pCards': [
            ('Fair value assessment', 'Every home you like is tested against recorded sales and the asking prices tracked on this page, so you know what it is worth when no price is shown.'),
            ('Waterfront risk check', 'Gold Coast waterfront homes are checked for flood level, storm tide, the canal revetment wall and building condition, along with title and planning. '
             'On the Gold Coast the owner of waterfront land is responsible for maintaining its revetment wall.'),
            ('Negotiation on evidence', "We negotiate with the selling agent on the evidence, from the first offer through to settlement, so you don't overpay."),
            ('Off-market access', 'Off-market property on the Gold Coast: where a home is offered quietly, you hear about it through our network of agents. The checks stay the same.'),
        ],
        'pSrc': ['gc_flood', 'gc_wall', 'gc_maps'],
        'kwAreas': 'Gold Coast',
        'subH': 'Gold Coast luxury real estate, suburb by suburb',
        'subIntro': 'Prestige property on the Gold Coast runs from canal estates in the north to beachfront streets in the south. Each has its own price logic and its own risks, so each gets its own checks.',
        'areas': [
            ('Sovereign Islands', [('gc', 'Sovereign Islands')], 'Bridge-linked islands at Paradise Point, with large homes on the Broadwater. The revetment wall, the pontoon and the flood level are checked before the view.'),
            ('Hope Island', [('gc', 'Hope Island')], 'Golf and canal estates in the north of the city. Body corporate rules and levies are read alongside the flood level.'),
            ('Sanctuary Cove', [('gc', 'Sanctuary Cove')], 'A gated marina and golf community at Hope Island. We read the community levies and by-laws as closely as the home itself.'),
            ('Broadbeach Waters', [('gc', 'Broadbeach Waters')], 'Canal-front streets behind Broadbeach. On a canal lot the owner maintains the revetment wall, so its condition goes into the price.'),
            ('Mermaid Beach', [('gc', 'Mermaid Beach')], 'Beachfront streets that include Hedges Avenue. Coastal erosion mapping and recorded sales set the range, not the asking price.'),
            ('Burleigh Heads', [('gc', 'Burleigh Heads')], 'The headland, the national park and the beachfront towers beside it. In older buildings, body corporate records and building condition come first.'),
        ],
        'faqH': 'Buying a prestige home on the Gold Coast: common questions',
        'faq': [
            ('Is it worth paying for a buyers agent on the Gold Coast?',
             'At this price level, usually yes. Most prestige firms on the Gold Coast are selling agents, and many homes above $3 million are advertised with no price. '
             'A buyers agent, also called a buyers advocate, works only for you: a fair value assessment, independent risk checks and negotiation on evidence. ' + GUARANTEE),
            ('How does a buyers agent help with prestige and waterfront homes over $3 million?',
             'In three ways. A fair value assessment tests the home against recorded sales, which matters most when no price is shown. A waterfront risk check covers flood level, storm tide, the canal revetment wall, title, planning and building condition before you commit. '
             'Then we negotiate on the evidence through to settlement. Where a home is offered off-market, you hear about that too.'),
            FAQ_CHECK,
            ('What risks should I check before buying a waterfront home on the Gold Coast?',
             'Four come up most. Flood: the City of Gold Coast issues a flood level search report for a property. Storm tide, which the council flood mapping takes into account. The canal revetment wall, which the owner of waterfront land must maintain. '
             'And building condition, checked by an independent inspection. Each can affect what you may build, what insurance costs and what the home is worth.'),
            ('Can you help if I am buying from Sydney or Melbourne?',
             'Yes. The service is built for buyers who live in Sydney, Melbourne or overseas. Christian lives in Byron Bay, inspects Gold Coast homes in person and reports back with the evidence, so you travel only for the homes worth seeing. '
             'He is a licensed real estate agent in every Australian state.'),
            FAQ_SELLERS,
        ],
    },
}
TRUST = ['We act only for the buyer and take nothing from sellers or selling agents.',
         'Satisfaction guarantee: your money back if you are not satisfied, up until your purchase goes unconditional.',
         'Founder Christian Baumann is an engineer (Bachelor of Engineering, Master of Science) and former McKinsey consultant who lives in Byron Bay.',
         'Licensed real estate agent in every Australian state.']
for _k, _c in COPY.items():
    assert len(_c['title']) < 60 and len(_c['description']) < 155, (_k, len(_c['title']), len(_c['description']))
    assert all('BPI' not in v and '·' not in v for v in [_c['h1'], _c['sub'], _c['pIntro'], _c['subIntro']] + [a for q in _c['faq'] for a in q] + [x[2] for x in _c['areas']])

def _live():   # homes for sale above $3 million by suburb, as the agents name them (work/mw_data.json, written by data.py)
    here = os.path.dirname(os.path.abspath(__file__)); work = os.environ.get('MW_WORK', os.path.join(here, 'work'))
    d = json.load(open(os.path.join(work, 'mw_data.json'), encoding='utf-8'))
    return {rk: {r['name']: r['live'] for r in o['areasFull']} for rk, o in d.items()}
def _count(live, parts):
    if not parts: return ''
    n = sum(live.get(rk, {}).get(name, 0) for rk, name in parts)
    where = '' if len(parts) == 1 else ' across ' + ', '.join(p[1] for p in parts[:-1]) + ' and ' + parts[-1][1]
    return ('No homes' if n == 0 else '1 home' if n == 1 else '%d homes' % n) + ' for sale above $3 million' + where

DISPLAY = "font-family: 'Helvetica Now Display', 'Inter Tight', 'Helvetica Neue', Arial, sans-serif; font-weight: 500"
LABEL = 'margin: 0; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC'
H2 = 'margin: 0; %s; font-size: clamp(28px, 3.1vw, 44px); line-height: 1.1' % DISPLAY
ULINE = 'text-decoration: underline; text-decoration-color: rgba(255,255,255,0.4); text-underline-offset: 4px'
def stars(w):
    return ('<svg role="img" aria-label="Five stars" width="%d" height="%d" viewBox="0 0 82 14" fill="#FBBC04">' % (w, round(w * 14 / 82))
            + ''.join('<path d="M%d 0l2.2 4.4 4.8.7-3.5 3.4.8 4.8L%d 11l-4.3 2.3.8-4.8L%d 5.1l4.8-.7z"></path>' % (x, x, x - 7) for x in (7, 24, 41, 58, 75)) + '</svg>')

def apply(t, logic, DATA, GEO, CFG, log):
    def one(old, new, name, n=1):
        nonlocal t
        c = t.count(old); log.append('%3d  %s' % (c, name)); assert c == n, (name, c, n); t = t.replace(old, new)
    def sub(pat, new, name, n=1, flags=0):
        nonlocal t
        t, c = re.subn(pat, new if callable(new) else (lambda mm: new), t, flags=flags); log.append('%3d  %s' % (c, name)); assert c == n, (name, c, n)

    # ---- the copy goes into the data, one set for each market shown
    live = _live()
    for k, c in COPY.items():
        o = DATA[k]
        for f in ('kw', 'h1', 'chip', 'sub', 'pIntro', 'kwAreas', 'subH', 'subIntro', 'faqH'): o[f] = c[f]
        o['ticks'] = [{'b': b, 't': x} for b, x in c['ticks']]
        o['pCards'] = [{'n': '%02d' % (i + 1), 't': a, 'b': b} for i, (a, b) in enumerate(c['pCards'])]
        o['pSrc'] = [{'name': SRC[s][0], 'url': SRC[s][1], 'sep': '' if i == len(c['pSrc']) - 1 else ' || '} for i, s in enumerate(c['pSrc'])]
        o['subs'] = [{'name': a[0], 'count': _count(live, a[1]), 'text': a[2], 'hasLink': len(a) > 3, 'link': a[3][0] if len(a) > 3 else '', 'linkText': a[3][1] if len(a) > 3 else ''} for a in c['areas']]
        o['faq'] = [{'q': q, 'a': a} for q, a in c['faq']]
    CFG['paths'] = dict(PATHS); CFG['titles'] = {k: c['title'] for k, c in COPY.items()}
    log.append('%3d  markets given their search copy' % len(COPY))

    # ---- market tabs: real links, one page for each location
    for k, label in (('byron', 'Byron Shire'), ('nr', 'Northern Rivers'), ('gc', 'Gold Coast')):
        one('<button type="button" aria-pressed="{{ rb.%s.on }}" onClick="{{ rb.%s.pick }}" style="font: inherit; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; min-height: 44px; border-radius: 64px; padding: 8px 16px; cursor: pointer; '
            'border: 1px solid {{ rb.%s.bd }}; color: {{ rb.%s.fg }}; background: {{ rb.%s.bg }}">%s</button>' % (k, k, k, k, k, label),
            '<a href="{{ rb.%s.href }}" data-mw-market="%s" aria-current="{{ rb.%s.on }}" style="display: inline-flex; align-items: center; box-sizing: border-box; text-decoration: none; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; '
            'min-height: 44px; border-radius: 64px; padding: 8px 16px; cursor: pointer; border: 1px solid {{ rb.%s.bd }}; color: {{ rb.%s.fg }}; background: {{ rb.%s.bg }}">%s</a>' % (k, k, k, k, k, k, label), 'market tab is a link: ' + k)

    # ---- hero: the search heading, the opening lines and the ticks, one set per market
    one('>Market Watch || {{ r.name }}</p>', '>{{ r.chip }}</p>', 'hero label carries the old headline')
    one('>The {{ r.head }} Luxury Market, tracked move by move.</h1>', '>{{ r.h1 }}</h1>', 'main heading')
    one(">Your buyer's agent for homes above $3 million {{ r.inPlace }}<span class=\"mw-ph\">: found first, checked properly, bought at the right price</span>.</p>", '>{{ r.sub }}</p>', 'opening lines')
    m = re.search(r'(<ul class="mw-ticks" [^>]*>\n)(<li [^\n]*</li>)\n<li [^\n]*</li>\n<li [^\n]*</li>\n(</ul>)', t); assert m, 'ticks'
    li = m.group(2); lead = '<span style="font-weight: 500; color: #FFFFFF">Local connections</span>, so you don\'t miss the homes that are never advertised.'; assert li.count(lead) == 1
    t = t[:m.start()] + m.group(1) + '<sc-for list="{{ r.ticks }}" as="k" hint-placeholder-count="4">\n' + li.replace(lead, '<span style="font-weight: 500; color: #FFFFFF">{{ k.b }}</span>{{ k.t }}') + '\n</sc-for>\n' + m.group(3) + t[m.end():]
    log.append('  1  ticks from the copy')
    btn = re.search(r'<a href="#off-market-form" style="[^"]*">Request a private consult <span [^\n]*</span></a>', t); assert btn, 'consult button'

    # ---- "what we do" becomes "How we protect you before you buy", with the middle call to action
    card = 'background: #152A3A; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 20px 24px 24px; display: flex; flex-direction: column; gap: 10px'
    protect = '\n'.join([
        '<section id="protect" style="border-top: 1px solid rgba(255,255,255,0.1)">',
        '<div class="mw-x mw-y" style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 32px">',
        '<div style="display: flex; flex-direction: column; gap: 20px; max-width: 900px">',
        '<p style="%s">Prestige buyers agent || {{ r.kw }}</p>' % LABEL,
        '<h2 style="%s">How we protect you before you buy</h2>' % H2,
        '<p style="margin: 0; max-width: 760px; color: #B5BCC1">{{ r.pIntro }}</p>',
        '</div>',
        '<div class="mw-cards" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 16px">',
        '<sc-for list="{{ r.pCards }}" as="c" hint-placeholder-count="4">',
        '<div style="%s"><p style="%s">{{ c.n }}</p><h3 style="margin: 0; %s; font-size: 22px; line-height: 1.2">{{ c.t }}</h3><p style="margin: 0; color: #B5BCC1">{{ c.b }}</p></div>' % (card, LABEL, DISPLAY),
        '</sc-for>',
        '</div>',
        '<div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px 32px">',
        btn.group(0),
        '<p style="margin: 0; font-size: 13px; line-height: 1.6; color: #B5BCC1">Sources: <sc-for list="{{ r.pSrc }}" as="s" hint-placeholder-count="3"><a href="{{ s.url }}">{{ s.name }}</a>{{ s.sep }}</sc-for></p>',
        '</div>',
        '</div>',
        '</section>'])
    sub(r'<section id="service".*?</section>', protect, '"what we do" is now "How we protect you before you buy"', 1, re.S)

    # ---- the proof band becomes the reviews block
    reviews = '\n'.join([
        '<section id="reviews" style="background: #152A3A; border-top: 1px solid rgba(255,255,255,0.1)">',
        '<div class="mw-x mw-proof" style="max-width: 1320px; margin: 0 auto; padding: 48px 40px; display: flex; flex-wrap: wrap; align-items: center; gap: 32px 72px">',
        '<div style="flex: 3 1 480px; min-width: 0; display: flex; flex-direction: column; gap: 16px">',
        '<p style="%s">Google reviews || Baumann Property</p>' % LABEL,
        '<h2 style="margin: 0; %s; font-size: clamp(26px, 2.8vw, 40px); line-height: 1.1">120+ Five-Star Google Reviews</h2>' % DISPLAY,
        '<figure style="margin: 0; max-width: 620px; display: flex; flex-direction: column; gap: 10px">',
        stars(100),
        '<blockquote style="margin: 0; %s; font-size: 22px; line-height: 1.35">&ldquo;%s&rdquo;</blockquote>' % (DISPLAY, QUOTE[0]),
        '<figcaption style="font-size: 14px; line-height: 1.5; color: #B5BCC1">%s || Google review of Baumann Property</figcaption>' % QUOTE[1],
        '</figure>',
        '<a class="mw-next" href="%s">Read the reviews on Google&nbsp;<span aria-hidden="true">&rarr;</span></a>' % REVIEWS,
        '</div>',
        '<div style="flex: 2 1 320px; min-width: 0; background: #081F2F; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 24px; display: flex; flex-direction: column; gap: 10px">',
        '<p style="%s">Recent purchase || Byron hinterland</p>' % LABEL,
        '<p style="margin: 0; %s; font-size: 22px; line-height: 1.25">Bought for a client in November 2026: a five-acre estate in Coopers Shoot.</p>' % DISPLAY,
        '<p style="margin: 0; font-size: 15px; line-height: 1.6"><a href="%s" style="display: inline-block; padding: 11px 0; %s">See the sold listing on realestate.com.au</a></p>' % (SOLD, ULINE),
        '</div>',
        '</div>',
        '</section>'])
    sub(r'<section id="proof".*?</section>', reviews, 'reviews block: "120+ Five-Star Google Reviews"', 1, re.S)

    # ---- private consult: the review moved up, so the facts a buyer checks sit beside the form
    trust = ('<ul style="list-style: none; margin: 0; padding: 18px 0 0; max-width: 600px; border-top: 1px solid rgba(255,255,255,0.2); display: flex; flex-direction: column; gap: 10px; color: #B5BCC1">\n'
             + '\n'.join('<li style="display: flex; align-items: baseline; gap: 12px"><span aria-hidden="true" style="flex: 0 0 14px; display: inline-flex; transform: translateY(2px)"><svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="#FFFFFF" '
                         'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 7.5l3 3 6-7"></path></svg></span><span>%s</span></li>' % x for x in TRUST) + '\n</ul>\n')
    sub(r'<figure style="margin: 0; max-width: 560px; border-top: 1px solid rgba\(255,255,255,0\.2\);.*?</figure>\n<p [^\n]*>National context \|\|</span>[^\n]*</p>\n', trust, 'consult: who you are dealing with, beside the form', 1, re.S)

    # ---- two new sections: the areas, and the questions
    suburbs = '\n'.join([
        '<section id="suburbs" style="border-top: 1px solid rgba(255,255,255,0.1)">',
        '<div class="mw-x mw-y" style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-direction: column; gap: 32px">',
        '<div style="display: flex; flex-direction: column; gap: 16px; max-width: 900px">',
        '<p style="%s">Areas we cover || {{ r.kwAreas }}</p>' % LABEL,
        '<h2 style="%s">{{ r.subH }}</h2>' % H2,
        '<p style="margin: 0; max-width: 760px; color: #B5BCC1">{{ r.subIntro }}</p>',
        '</div>',
        '<div class="mw-sub3">',
        '<sc-for list="{{ r.subs }}" as="u" hint-placeholder-count="9">',
        '<details class="mw-area"><summary><h3>{{ u.name }}</h3><span>{{ u.count }}</span></summary><p>{{ u.text }} <sc-if value="{{ u.hasLink }}" hint-placeholder-val="{{ false }}"><a href="{{ u.link }}">{{ u.linkText }}</a></sc-if></p></details>',
        '</sc-for>',
        '</div>',
        '</div>',
        '</section>'])
    faq = '\n'.join([
        '<section id="faq" style="border-top: 1px solid rgba(255,255,255,0.1)">',
        '<div class="mw-x mw-y" style="max-width: 1320px; margin: 0 auto; padding: 56px 40px; display: flex; flex-wrap: wrap; gap: 32px 72px">',
        '<div style="flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; gap: 16px">',
        '<p style="%s">Questions || {{ r.kw }}</p>' % LABEL,
        '<h2 style="margin: 0; %s; font-size: clamp(26px, 2.8vw, 40px); line-height: 1.1">{{ r.faqH }}</h2>' % DISPLAY,
        '</div>',
        '<div class="mw-faq" style="flex: 2 1 560px; min-width: 0">',
        '<sc-for list="{{ r.faq }}" as="q" hint-placeholder-count="6">',
        '<details><summary>{{ q.q }}</summary><p>{{ q.a }}</p></details>',
        '</sc-for>',
        '</div>',
        '</div>',
        '</section>'])

    # ---- small wording
    # 18:09 Chris, screenshot of the transfer duty row: "can you always say an estimate of (never quote exact figures, depends on purchasing structure etc)"
    one('>$273,237</span>', '>$273,000</span>', 'transfer duty as an estimate: New South Wales', 2)
    one('>$268,025</span>', '>$268,000</span>', 'transfer duty as an estimate: Queensland')
    # 18:20 Chris: '$273,000 is an estimate of the transfer duty on a $5 million home; ask your accountant'
    one('>in transfer duty on a $5 million home. <span', '>is an estimate of the transfer duty on a $5 million home; ask your accountant. <span', 'transfer duty: "an estimate of", ask your accountant', 3)
    one('>Before you offer || {{ r.name }}</p>', '>From the {{ r.head }} luxury property buying guide</p>', 'four numbers: the label points to the guide (18:02 Chris: indicate there is a report, without offering it)')
    one('<a href="#numbers">The numbers</a><a href="#moves">Price cuts</a><a href="#areas">Where the stock sits</a><a href="#guide">Before you offer</a><a href="#risk-check">Risk Check</a><a href="#service">What we do</a><a href="#off-market">Private consult</a>',
        '<a href="#numbers">The numbers</a><a href="#moves">Price cuts</a><a href="#protect">How we protect you</a><a href="#areas">Where the stock sits</a><a href="#suburbs">Areas we cover</a><a href="#guide">Before you offer</a>'
        '<a href="#risk-check">Risk Check</a><a href="#faq">Questions</a><a href="#off-market">Private consult</a>', 'menu in the new page order')

    # ---- order: hero > numbers > price cuts > how we protect you > where the stock sits > areas we cover > four numbers > Risk Check > reviews > questions > private consult > rules
    a = t.index('<section id="numbers"'); b = t.index('</section>', t.index('<section id="rules"')) + len('</section>')
    S = {mm.group(1): mm.group(0) for mm in re.finditer(r'<section id="([\w-]+)".*?</section>', t[a:b], re.S)}
    assert list(S) == ['numbers', 'moves', 'reviews', 'areas', 'guide', 'risk-check', 'protect', 'off-market', 'rules'], list(S)
    S['suburbs'] = suburbs; S['faq'] = faq
    order = ['numbers', 'moves', 'protect', 'areas', 'suburbs', 'guide', 'risk-check', 'reviews', 'faq', 'off-market', 'rules']
    t = t[:a] + '\n\n'.join(S[k] for k in order) + t[b:]
    log.append(' %d  sections in the search order: %s' % (len(order), ' > '.join(order)))
    ids = set(re.findall(r'\bid="([\w-]+)"', t)); lost = sorted(set(re.findall(r'href="#([\w-]+)"', t)) - ids); assert not lost, lost
    assert t.count('<h1') == 1 and t.count('>Request a private consult <span') == 3   # one main heading; the call to action at the top, in the middle and on the form
    # 18:55 Chris (screenshot of "Fees & FAQ" in the header): "Can you hide this on the prestige side?"
    # -> the Prestige pages carry no Fees & FAQ link: header, phone menu and footer
    sub(r'\s*<a class="mw-navl" href="https://www\.baumannproperty\.com\.au/fees-faq"[^>]*>Fees &amp; FAQ</a>', '', 'no Fees & FAQ link: header')
    one('<a class="mw-site" href="https://www.baumannproperty.com.au/fees-faq">Fees &amp; FAQ</a>', '', 'no Fees & FAQ link: phone menu')
    sub(r'\s*<a href="https://www\.baumannproperty\.com\.au/fees-faq"[^>]*>Fees &amp; FAQ</a>', '', 'no Fees & FAQ link: footer')
    assert 'fees-faq' not in t and 'Fees &amp; FAQ' not in t and 'Fees & FAQ' not in t
    # 18:56 Chris: "link private consult to this calendly link https://calendly.com/christian-baumannproperty/30min" /
    # "all requests toward consult to this link please". 19:06 he chose to keep the form, as a call-back form.
    CAL = 'https://calendly.com/christian-baumannproperty/30min'
    assert CFG.get('chat') == CAL, CFG.get('chat')
    one('<a href="#off-market-form" style="text-decoration: none; display: inline-flex;', '<a href="%s" style="text-decoration: none; display: inline-flex;' % CAL, 'consult buttons open Calendly: hero and middle', 2)
    one('<a href="#off-market">Private consult</a>', '<a href="%s">Private consult</a>' % CAL, 'menu: Private consult opens Calendly')
    cbtn = re.search(r'<a href="%s" style="[^"]*">Request a private consult <span [^\n]*</span></a>' % re.escape(CAL), t); assert cbtn, 'Calendly consult button'
    one('<p style="margin: 0; color: #B5BCC1">Tell us where you are looking and what matters to you. Christian will call you for a free, private conversation, with no obligation.</p>\n</div>',
        '<p style="margin: 0; color: #B5BCC1">Pick a time that suits you for a free, private 30-minute call with Christian, with no obligation.</p>\n<div class="mw-cta2">' + cbtn.group(0) + '</div>\n</div>',
        'consult section: its button opens Calendly')
    one('<a class="mw-next" href="%s">Prefer to pick a time? Book a 30-minute call&nbsp;<span aria-hidden="true">&rarr;</span></a>\n' % CAL, '', 'consult section: the small booking link became the button')
    one('line-height: 1.2">What are you after?</h3>', 'line-height: 1.2">Prefer a call back?</h3>', 'call-back form: heading')
    one('cursor: pointer">Request a private consult <span', 'cursor: pointer">Ask Christian to call me <span', 'call-back form: button')
    assert t.count('>Request a private consult <span') == 3 and 'href="#off-market-form"' not in t and t.count(CAL) == 5, (t.count('>Request a private consult <span'), t.count(CAL))   # Calendly: header chat, hero, middle, menu, consult section

    css = '\n'.join([
        '.mw-sub3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 48px}',
        '.mw-area{border-top:1px solid rgba(255,255,255,0.14);padding:18px 0 22px}',
        '.mw-area summary{list-style:none;display:flex;flex-direction:column;gap:6px}',
        '.mw-area summary::-webkit-details-marker{display:none}',
        ".mw-area h3{margin:0;font-family:'Helvetica Now Display','Inter Tight','Helvetica Neue',Arial,sans-serif;font-weight:500;font-size:20px;line-height:1.25}",
        '.mw-area summary span{font-size:12px;line-height:1.5;letter-spacing:0.04em;text-transform:uppercase;color:#9CA5AC}',
        '.mw-area p{margin:8px 0 0;font-size:15px;line-height:1.6;color:#B5BCC1}',
        '@media (min-width:641px){.mw-area summary{pointer-events:none}}',
        '@media (max-width:980px){.mw-sub3{grid-template-columns:repeat(2,minmax(0,1fr))}}',
        '@media (max-width:640px){',
        '.mw-sub3{grid-template-columns:minmax(0,1fr)}',
        '.mw-area{padding:0}',
        '.mw-area summary{cursor:pointer;position:relative;min-height:44px;box-sizing:border-box;padding:12px 32px 12px 0;gap:2px}',
        '.mw-area summary::after{content:"+";position:absolute;right:2px;top:12px;font-size:22px;line-height:1;color:#B5BCC1}',
        '.mw-area[open] summary::after{content:"\\2212"}',
        '.mw-area p{margin:0;padding:0 0 16px}',
        '}',
        '.mw-faq details{border-top:1px solid rgba(255,255,255,0.14)}',
        '.mw-faq details:last-child{border-bottom:1px solid rgba(255,255,255,0.14)}',
        ".mw-faq summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:flex-start;gap:20px;min-height:44px;box-sizing:border-box;padding:16px 0;font-family:'Helvetica Now Display','Inter Tight','Helvetica Neue',Arial,sans-serif;font-weight:500;font-size:19px;line-height:1.35}",
        '.mw-faq summary::-webkit-details-marker{display:none}',
        '.mw-faq summary::after{content:"+";flex:0 0 auto;font-size:22px;line-height:1.2;color:#B5BCC1}',
        '.mw-faq details[open] summary::after{content:"\\2212"}',
        '.mw-faq p{margin:0;padding:0 0 18px;max-width:760px;color:#B5BCC1}',
        '.mw-tabs>a{flex:0 0 auto;white-space:nowrap}',
        '@media (max-width:640px){.mw-cta2 a{display:flex!important;justify-content:center}}'])
    return t, logic, css

# ---------------------------------------------------------------- the same copy for the page source
def _e(s): return html.escape(s, quote=False)
def static(k):
    """{'title', 'description', 'canonical', 'head', 'body'}: what goes in the page settings and the page code so the copy is in the page source.
    The body is a plain version of the page that shows only until the script has drawn the full one (the script removes it)."""
    c = COPY[k]; path = PATHS[k]; url = SITE + path
    other = [(PATHS['gc'], 'Gold Coast buyers agent || prestige and waterfront homes')] if k != 'gc' else [(PATHS['byron'], 'Byron Bay buyers agent || prestige homes in Byron Bay and the Northern Rivers')]
    p = 'margin:0 0 14px;color:#B5BCC1'; h2 = "margin:40px 0 12px;font:500 28px/1.15 'Inter Tight','Helvetica Neue',Arial,sans-serif;color:#FFFFFF"; h3 = "margin:22px 0 6px;font:500 20px/1.25 'Inter Tight','Helvetica Neue',Arial,sans-serif;color:#FFFFFF"
    a = 'color:#FFFFFF'
    B = ['<div data-mw-fallback style="max-width:820px;margin:0 auto;padding:32px 20px 64px;background:#081F2F;color:#FFFFFF;font:400 16px/1.6 Inter,\'Helvetica Neue\',Arial,sans-serif">',
         '<p style="margin:0 0 20px;font-size:13px;letter-spacing:0.04em;text-transform:uppercase;color:#9CA5AC">Baumann Prestige || a trading name of Baumann Property Pty Ltd</p>',
         '<h1 style="margin:0 0 16px;font:500 40px/1.08 \'Inter Tight\',\'Helvetica Neue\',Arial,sans-serif">%s</h1>' % _e(c['h1']),
         '<p style="margin:0 0 14px;font-size:19px;line-height:1.45">%s</p>' % _e(c['sub']),
         '<ul style="margin:0 0 20px;padding:0 0 0 20px;color:#B5BCC1">' + ''.join('<li><strong style="color:#FFFFFF;font-weight:500">%s</strong>%s</li>' % (_e(b), _e(x)) for b, x in c['ticks']) + '</ul>',
         '<p style="%s"><a style="%s" href="https://calendly.com/christian-baumannproperty/30min">Request a private consult</a> || <a style="%s" href="%s">120+ Five-Star Google Reviews</a></p>' % (p, a, a, REVIEWS),
         '<h2 style="%s">How we protect you before you buy</h2>' % h2, '<p style="%s">%s</p>' % (p, _e(c['pIntro']))]
    for title, body in c['pCards']: B += ['<h3 style="%s">%s</h3>' % (h3, _e(title)), '<p style="%s">%s</p>' % (p, _e(body))]
    B += ['<p style="%s;font-size:13px">Sources: %s</p>' % (p, ' || '.join('<a style="%s" href="%s">%s</a>' % (a, SRC[s][1], _e(SRC[s][0])) for s in c['pSrc'])),
          '<h2 style="%s">%s</h2>' % (h2, _e(c['subH'])), '<p style="%s">%s</p>' % (p, _e(c['subIntro']))]
    for ar in c['areas']:
        B += ['<h3 style="%s">%s</h3>' % (h3, _e(ar[0])), '<p style="%s">%s%s</p>' % (p, _e(ar[2]), (' <a style="%s" href="%s">%s</a>' % (a, ar[3][0], _e(ar[3][1]))) if len(ar) > 3 else '')]
    B += ['<h2 style="%s">120+ Five-Star Google Reviews</h2>' % h2,
          '<p style="%s">&ldquo;%s&rdquo; %s || Google review of Baumann Property. <a style="%s" href="%s">Read the reviews on Google</a>.</p>' % (p, _e(QUOTE[0]), _e(QUOTE[1]), a, REVIEWS),
          '<h2 style="%s">%s</h2>' % (h2, _e(c['faqH']))]
    for q, ans in c['faq']: B += ['<h3 style="%s">%s</h3>' % (h3, _e(q)), '<p style="%s">%s</p>' % (p, _e(ans))]
    B += ['<h2 style="%s">Who you are dealing with</h2>' % h2, '<ul style="margin:0 0 20px;padding:0 0 0 20px;color:#B5BCC1">' + ''.join('<li>%s</li>' % _e(x) for x in TRUST) + '</ul>',
          '<p style="%s">Also from Baumann Prestige: %s</p>' % (p, ' || '.join('<a style="%s" href="%s">%s</a>' % (a, SITE + pp, _e(lab)) for pp, lab in other)),
          '<p style="%s;font-size:13px">Market Watch, the daily count of homes for sale above $3 million, loads on this page with its script. General information only, not financial advice.</p>' % p,
          '</div>']
    faqld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': ans}} for q, ans in c['faq']]}
    places = ['Byron Bay', 'Bangalow', 'Suffolk Park', 'Broken Head', 'Coopers Shoot', 'Newrybar', 'Lennox Head', 'Ballina'] if k != 'gc' else ['Gold Coast', 'Sovereign Islands', 'Hope Island', 'Sanctuary Cove', 'Broadbeach Waters', 'Mermaid Beach', 'Burleigh Heads']
    # 15 Dec: organisation details machines can read (who Baumann Prestige belongs to, the founder, the public profiles). Facts only, no star-rating markup.
    ORG, PERSON, PRESTIGE = SITE + '/#organization', SITE + '/#christian-baumann', SITE + '/prestige#organization'
    svc = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Organization', '@id': ORG, 'name': 'Baumann Property', 'legalName': 'Baumann Property Pty Ltd', 'url': SITE + '/',
         'description': "Independent buyer's agency based in Byron Bay, New South Wales. It acts only for property buyers, never for sellers, across Australia.",
         'address': {'@type': 'PostalAddress', 'addressLocality': 'Byron Bay', 'addressRegion': 'NSW', 'addressCountry': 'AU'},
         'areaServed': {'@type': 'Country', 'name': 'Australia'}, 'founder': {'@id': PERSON},
         'sameAs': ['https://www.linkedin.com/company/baumann-property', 'https://www.instagram.com/baumannproperty', REVIEWS]},
        {'@type': 'Person', '@id': PERSON, 'name': 'Christian Baumann', 'jobTitle': 'Founder and Director', 'worksFor': {'@id': ORG},
         'description': 'Founder and director of Baumann Property. Licensed real estate agent in every Australian state, engineer (Bachelor of Engineering, Master of Science) and former McKinsey consultant.',
         'sameAs': ['https://www.linkedin.com/in/christian-baumann-73b4ba159']},
        {'@type': 'Organization', '@id': PRESTIGE, 'name': 'Baumann Prestige', 'url': SITE + '/prestige',
         'description': "The buyer's agency of Baumann Property for luxury homes in Byron Bay, the Northern Rivers and the Gold Coast.",
         'parentOrganization': {'@id': ORG}, 'founder': {'@id': PERSON}},
        {'@type': 'Service', '@id': url + '#service', 'serviceType': "Buyer's agent for prestige homes", 'name': c['h1'], 'url': url, 'description': c['description'], 'provider': {'@id': PRESTIGE},
         'areaServed': [{'@type': 'Place', 'name': '%s, %s, Australia' % (x, 'Queensland' if k == 'gc' else 'New South Wales')} for x in places]}]}
    ld = lambda o: '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'
    head = '\n'.join(['<link rel="canonical" href="%s">' % url, ld(faqld), ld(svc)])   # no star-rating markup: a business's own reviews are not eligible, and the brief says not to add it
    return {'title': c['title'], 'description': c['description'], 'canonical': url, 'head': head, 'body': '\n'.join(B)}

if __name__ == '__main__':   # python3 build/seo.py <out dir>: writes the page-source files to paste into the site's page settings
    import sys
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k, name in (('byron', 'prestige'), ('gc', 'prestige-gold-coast')):
        s = static(k)
        open(os.path.join(out, name + '.head.html'), 'w', encoding='utf-8').write(s['head'] + '\n')
        open(os.path.join(out, name + '.body.html'), 'w', encoding='utf-8').write(s['body'] + '\n')
        # 16 Dec 11:58 Chris (the WhatsApp preview of /prestige): "also add Gold Coast to it". The title a shared link shows (Open Graph) names both
        # markets on the main Prestige page; the search title stays on Byron Bay, as his search brief ranks it first, and the Gold Coast has its own page.
        share = {'prestige': 'Byron Bay and Gold Coast Buyers Agent || Baumann Prestige'}.get(name, s['title'])
        open(os.path.join(out, name + '.settings.json'), 'w', encoding='utf-8').write(json.dumps({'title': s['title'], 'shareTitle': share, 'description': s['description'], 'canonical': s['canonical']}, ensure_ascii=False, indent=1) + '\n')
        print(name, '| title', len(s['title']), 'chars | description', len(s['description']), 'chars | head', len(s['head']), '| body', len(s['body']))
