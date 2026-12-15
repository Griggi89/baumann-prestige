#!/usr/bin/env python3
"""The Market Watch canvas page (MarketWatch.dc.html, written by build5.py) -> the live page as ONE script file.
usage: standalone.py <MarketWatch.dc.html> <out dir> <as-at text, e.g. '15 December 2026'> [config.json]
Writes <out dir>/market-watch.js. The page is drawn by that script inside a shadow root, so the host site's CSS cannot touch it.
Differences from the canvas draft (the 'live edits' below): no video yet, no link to the Prestige home page (not live yet),
the guide form asks for the guide instead of promising an instant PDF, and the forms post to HubSpot."""
import re, json, sys, os, html, datetime
SRC, OUT, ASAT = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'config.json'), encoding='utf-8'))
s = open(SRC, encoding='utf-8').read()
log = []
def rep(t, old, new, expect, name):
    n = t.count(old); log.append('%3d  %s' % (n, name)); assert n == expect, (name, n, expect); return t.replace(old, new)
def resub(t, pat, new, expect, name, flags=0):
    t2, n = re.subn(pat, (lambda m: new) if new is not None else (lambda m: m.group(0).replace('<div style=', '<div class="mw-ph" style=', 1)), t, flags=flags); log.append('%3d  %s' % (n, name)); assert n == expect, (name, n, expect); return t2

# ---------------------------------------------------------------- split the canvas file
css = re.search(r'<style>(.*?)</style>', s, re.S).group(1)
tpl = s[s.index('</helmet>') + len('</helmet>'):s.index('</x-dc>')]
script = s[s.index('<script type="text/x-dc"'):]
i = script.index('class Component extends DCLogic {'); logic = script[i:script.rindex('</script>')].strip()
def cut_json(code, head, tail):
    a = code.index(head) + len(head); b = code.index(tail, a); return code[:code.index(head)], json.loads(code[a:b]), code[b + len(tail):]
pre, DATA, rest = cut_json(logic, 'mwData() { return this._mwD || (this._mwD = ', '); }\n')
logic = pre + 'mwData() { return DATA; }\n' + rest
pre, GEO, rest = cut_json(logic, 'mwGeo() { return this._mwG || (this._mwG = ', '); }\n')
logic = pre + 'mwGeo() { return GEO; }\n' + rest
assert '(this._mwD =' not in logic and '(this._mwG =' not in logic

# ---------------------------------------------------------------- live edits (the website differs from the draft here)
t = tpl
t = resub(t, r'\n<a href="#service" style="text-decoration: none; display: inline-flex; align-items: center; gap: 10px; min-height: 44px;[^\n]*<span>Watch \|\| 90 seconds</span></a>', '', 1, 'hero: no video link yet')
t = resub(t, r'<div style="flex: 1 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 12px">\n<button type="button" aria-label="Play the video"[^\n]*</button>\n<p [^\n]*>Watch how we buy for our clients, in 90 seconds\.</p>\n</div>\n', '', 1, 'service: no video block yet')
t = rep(t, '<a href="Main.dc.html" style="text-decoration: none; padding: 12px 0; color: #B5BCC1">Prestige home</a>\n', '', 1, 'sub-nav: no Prestige home link yet')
t = rep(t, '<a href="Main.dc.html" style="display: inline-flex; align-items: center; padding: 6px 0">', '<a href="#top" style="display: inline-flex; align-items: center; padding: 6px 0">', 1, 'logo link')
t = rep(t, '<a href="Main.dc.html" aria-current="page"', '<a href="#top" aria-current="page"', 1, 'nav: Prestige (this page)')
t = rep(t, '<a href="Main.dc.html" style="text-decoration: none; display: inline-flex; align-items: center; gap: 10px; background: #FFFFFF;', '<a href="%s" style="text-decoration: none; display: inline-flex; align-items: center; gap: 10px; background: #FFFFFF;' % CFG['chat'], 1, "nav: Let's Chat")
assert 'Main.dc.html' not in t
t = resub(t, r'<a href="https://www\.alwaysbeta\.au/"[^>]*>Website by Always Beta</a>', '', 1, 'footer: no agency credit (this page is not theirs)')
t = rep(t, '>Take the guide with you</h3>', '>Request the full guide</h3>', 1, 'guide form heading')
t = rep(t, '>The {{ r.head }} guide as a PDF, in your inbox.</p>', '>The {{ r.head }} buying guide, sent to your inbox by Christian.</p>', 1, 'guide form line')
t = rep(t, '>Email me the guide <span', '>Request the guide <span', 1, 'guide form button')
assert '[Video' not in t and 'Play the video' not in t
# phones: the headline should be on the first screen, so the in-page menu, the markets still in preparation and the strip's small print are hidden on narrow screens
t = rep(t, '<span style="margin: 0 8px 0 20px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">In preparation</span>', '<span class="mw-ph" style="margin: 0 8px 0 20px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase; color: #9CA5AC">In preparation</span>', 1, 'phone: in preparation label')
t = rep(t, '<span style="border: 1px solid rgba(255,255,255,0.1); color: #9CA5AC; border-radius: 64px; padding: 8px 16px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase">', '<span class="mw-ph" style="border: 1px solid rgba(255,255,255,0.1); color: #9CA5AC; border-radius: 64px; padding: 8px 16px; font-size: 12px; letter-spacing: 0.04em; text-transform: uppercase">', 4, 'phone: in preparation chips')
t = rep(t, '<p style="margin: 0; font-size: 14px; line-height: 1.6; color: #9CA5AC">Every residential listing advertised at $3 million and above in each market, checked daily.', '<p class="mw-ph" style="margin: 0; font-size: 14px; line-height: 1.6; color: #9CA5AC">Every residential listing advertised at $3 million and above in each market, checked daily.', 1, 'phone: strip small print')
# 15 Dec Chris: softer enquiry, "request private consult" instead of "submit your brief"
t = rep(t, '>Submit your brief <span', '>Request a private consult <span', 3, 'buttons: request a private consult')
t = rep(t, '<a href="#off-market" style="text-decoration: none; padding: 12px 0; color: #B5BCC1">Your brief</a>', '<a href="#off-market" style="text-decoration: none; padding: 12px 0; color: #B5BCC1">Private consult</a>', 1, 'menu: private consult')
t = rep(t, 'text-transform: uppercase; color: #9CA5AC">Your brief</p>\n<h2', 'text-transform: uppercase; color: #9CA5AC">Private consult</p>\n<h2', 1, 'consult section label')
t = rep(t, '>Submit your brief.</h2>', '>Request a private consult.</h2>', 1, 'consult section heading')
t = rep(t, '>Tell us once what you want. We search for it, on the market and off it.</p>', '>Tell us where you are looking and what matters to you. Christian will call you for a private conversation, with no obligation.</p>', 1, 'consult section line')
t = rep(t, '> Contact me about off-market homes. I agree', '> Contact me to arrange a private consult. I agree', 1, 'consult form consent')
t = rep(t, '>Request off-market support <span', '>Request a private consult <span', 1, 'consult form button')
assert 'Submit your brief' not in t
t = rep(t, '">Your brief</p><p style="margin: 0; color: #B5BCC1">Tell us how you want to live', '">Private consult</p><p style="margin: 0; color: #B5BCC1">Tell us how you want to live', 1, 'step 01: private consult')
t = rep(t, 'in a Risk Check or a brief. They are never published', 'in a Risk Check or a private consult. They are never published', 1, 'risk note: private consult')
assert not re.search(r'>[^<{]*\bbrief\b', t, re.I), 'the word "brief" is still in the page text'
# 15 Dec Chris: "Delete this" (screenshot): the signature under "With Christian on your side" and the small print about homes that leave the search results
t = resub(t, r'<div style="display: flex; flex-direction: column; gap: 2px"><p style="[^"]*">Christian Baumann</p><p style="[^"]*">Director, Baumann Prestige</p></div>\n', '', 1, 'numbers: no signature')
t = resub(t, r'\n<p style="margin: 0; max-width: 980px; font-size: 13px; line-height: 1\.6; color: #9CA5AC">A home that leaves the search results has sold[^\n]*</p>', '', 1, 'numbers: no small print')
# 15 Dec Chris: the suburb picker above the map, "not sure how helpful this is": it goes; a suburb is still chosen on the map or in the table
t = resub(t, r'<div style="[^"]*">\n<label for="mw-area"[^\n]*</label>\n<select id="mw-area"[^\n]*</select>\n</div>\n', '', 1, 'map: no suburb picker')
t = rep(t, 'Choose a suburb from the list or on the map for its numbers and its homes', 'Choose a suburb on the map or in the table for its numbers and its homes', 1, 'map note')
# phones: the map is wider than the screen and scrolls sideways in its box; the box gets a name so the page can open it at the coast side (runtime.js, mapStart)
t = rep(t, '<div style="overflow-x: auto">\n<div onPointerDown="{{ panStart }}"', '<div class="mw-mapscroll" style="overflow-x: auto">\n<div onPointerDown="{{ panStart }}"', 1, 'phone: map box named')
# 15 Dec Chris: the row of in-page links "looks busy ... maybe in a sandwich menu": the row goes, its links move into a menu button in the header and in the sticky bar
m = re.search(r'<div style="position: relative; border-bottom: 1px solid rgba\(255,255,255,0\.1\)">\n<div style="max-width: 1320px; margin: 0 auto; padding: 0 40px; display: flex; flex-wrap: wrap; align-items: center; gap: 0 28px; font-size: 14px">\n(.*?)</div>\n</div>\n', t, re.S)
links = re.findall(r'<a href="(#[\w-]+)"[^>]*>([^<]+)</a>', m.group(1)); assert len(links) == 7, links
t = t[:m.start()] + t[m.end():]; log.append('  1  in-page link row removed (%d links kept for the menu)' % len(links))
MENU = ('<details class="mw-menu"><summary aria-label="Page menu"><svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M3 5.5h14M3 10h14M3 14.5h14"></path></svg></summary>'
        '<div class="mw-menu-panel">' + ''.join('<a href="%s">%s</a>' % (h, l) for h, l in links) + '</div></details>')
def after_link(t, marker, name):
    i = t.index(marker); j = t.index('</a>', i) + 4; log.append('  1  menu button: ' + name); return t[:j] + '\n' + MENU + t[j:]
t = after_link(t, ">Let's Chat <span", 'header')
t = after_link(t, '<div style="position: sticky; top: 0; z-index: 30;', 'sticky bar')
assert t.count('class="mw-menu"') == 2

# ---------------------------------------------------------------- the page review of 15 December (polish.py)
import polish
t, logic, EXTRA_CSS = polish.apply(t, logic, DATA, GEO, CFG, rep, resub, log)

open(os.path.join(os.path.dirname(os.path.abspath(SRC)), 'live_template.html'), 'w', encoding='utf-8').write(t)   # the edited template, kept beside the canvas file for reading

# ---------------------------------------------------------------- template -> tree
VOID = {'img', 'input', 'br', 'hr', 'link', 'meta', 'source', 'wbr'}
TAG = re.compile(r'<(/?)([a-zA-Z][\w:-]*)((?:\s+[^\s=<>"/]+(?:="[^"]*")?)*)\s*>')
ATTR = re.compile(r'([^\s=<>"/]+)(?:="([^"]*)")?')
BLOBS = CFG['images']   # /_blob/<id> -> file under img/
root = ['#root', {}, []]; stack = [root]; pos = 0; forms = 0; n_el = 0
def add_text(x):
    if not x: return
    assert '<' not in x, x[:80]
    x = html.unescape(x)
    if not x.strip(): x = '\n' if '\n' in x else ' '          # collapse pure whitespace
    kids = stack[-1][-1]
    if kids and isinstance(kids[-1], str): kids[-1] += x
    else: kids.append(x)
for m in TAG.finditer(t):
    add_text(t[pos:m.start()]); pos = m.end()
    close, tag, raw = m.group(1), m.group(2), m.group(3)
    if close:
        top = stack.pop(); want = {'#if': 'sc-if', '#for': 'sc-for'}.get(top[0], top[0]); assert want == tag, (want, tag, t[m.start() - 80:m.start() + 40]); continue
    attrs = {}
    for a in ATTR.finditer(raw):
        k, v = a.group(1), html.unescape(a.group(2) or '')
        if k.startswith('hint-placeholder'): continue
        attrs[k] = v
    if tag == 'sc-if':
        v = re.fullmatch(r'\{\{\s*([\w.$]+)\s*\}\}', attrs['value']).group(1); node = ['#if', v, []]
    elif tag == 'sc-for':
        v = re.fullmatch(r'\{\{\s*([\w.$]+)\s*\}\}', attrs['list']).group(1); node = ['#for', v, attrs['as'], []]
    else:
        n_el += 1
        for k in ('src', 'href'):
            if k in attrs and attrs[k].startswith('/_blob/'): attrs[k] = 'img/' + BLOBS[attrs[k]]
        if tag == 'form':
            forms += 1; attrs.setdefault('data-mw-form', ['brief', 'risk', 'guide'][forms - 1]); attrs['novalidate'] = ''   # polish.py names each form, so their order on the page is free
        node = [tag, attrs, []]
    stack[-1][-1].append(node)
    if tag not in VOID: stack.append(node)
add_text(t[pos:])
assert len(stack) == 1, [x[0] for x in stack]
assert forms == 2 and '/_blob/' not in json.dumps(root), forms   # the buying guide form went on 15 December (Chris: "delete this segment")
assert sorted(re.findall(r'"data-mw-form": "(\w+)"', json.dumps(root))) == ['brief', 'risk']
def trim(kids):   # no whitespace-only text at the very edges of the page
    while kids and isinstance(kids[0], str) and not kids[0].strip(): kids.pop(0)
    while kids and isinstance(kids[-1], str) and not kids[-1].strip(): kids.pop()
    return kids
AST = trim(root[2])
holes = set(re.findall(r'\{\{\s*([\w.$]+)\s*\}\}', t))
css = re.sub(r'body\{[^}]*\}\s*', '', css).strip()
css = (':host{all:initial;display:block}\n' + css + '\n@media (max-width:640px){.mw-ph{display:none!important}}\n'
       '.mw-menu{position:relative;flex:0 0 auto}\n'
       '.mw-menu summary{list-style:none;display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;box-sizing:border-box;border:1px solid rgba(255,255,255,0.4);border-radius:4px;color:#FFFFFF;cursor:pointer}\n'
       '.mw-menu summary::-webkit-details-marker{display:none}\n'
       '.mw-menu summary:hover,.mw-menu[open] summary{background:rgba(255,255,255,0.08)}\n'
       '.mw-menu-panel{position:absolute;right:0;top:calc(100% + 8px);z-index:40;min-width:220px;box-sizing:border-box;padding:8px;background:#152A3A;border:1px solid rgba(255,255,255,0.14);border-radius:8px;box-shadow:0 12px 32px rgba(0,0,0,0.35);display:flex;flex-direction:column}\n'
       '.mw-menu-panel a{display:block;padding:10px 14px;border-radius:4px;font-size:15px;line-height:1.4;color:#FFFFFF;text-decoration:none;white-space:nowrap}\n'
       '.mw-menu-panel a:hover{background:rgba(255,255,255,0.07);color:#FFFFFF}\n' + EXTRA_CSS)

# ---------------------------------------------------------------- write the script
def js(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('\u2028', '\\u2028').replace('\u2029', '\\u2029').replace('</', '<\\/')
cfg = {k: CFG[k] for k in ('chat', 'email', 'hubspot', 'paths', 'titles', 'thanks')}; cfg['asAt'] = ASAT
if CFG.get('ads'): cfg['ads'] = CFG['ads']   # conversion labels for the advertising tags
out = open(os.path.join(HERE, 'runtime.js'), encoding='utf-8').read()
built = os.environ.get('MW_BUILT') or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
for k, v in (('@BUILT@', built), ('@ASAT@', ASAT), ('@CFG@', js(cfg)), ('@CSS@', js(css)), ('@AST@', js(AST)), ('@DATA@', js(DATA)), ('@GEO@', js(GEO)), ('@LOGIC@', logic)):
    assert out.count(k) == 1, k; out = out.replace(k, v)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'market-watch.js'), 'w', encoding='utf-8').write(out)
print('\n'.join(log))
print('elements', n_el, '| holes', len(holes), '| script chars', len(out), '| data', len(js(DATA)), 'geo', len(js(GEO)), 'tree', len(js(AST)))
