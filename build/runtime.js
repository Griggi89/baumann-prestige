/*! Baumann Prestige || Market Watch || built @BUILT@ || data as at @ASAT@ */
(function () {
'use strict';
if (window.__baumannMarketWatch) return;
window.__baumannMarketWatch = true;
var SCRIPT = document.currentScript;
var BASE = SCRIPT && SCRIPT.src ? SCRIPT.src.split('?')[0].replace(/[^\/]*$/, '') : '';
var CFG = @CFG@;
var USER = window.BaumannMarketWatch || {};
for (var ck in USER) if (Object.prototype.hasOwnProperty.call(USER, ck)) CFG[ck] = USER[ck];
var CSS = @CSS@;
var T = @AST@;
var DATA = @DATA@;
var GEO = @GEO@;
var SVGNS = 'http://www.w3.org/2000/svg';

/* ---------- the page's own logic (same code as the design draft) ---------- */
class DCLogic {
  constructor() { this.state = null; this._u = null; }
  setState(p) { this.state = Object.assign({}, this.state || {}, p); if (this._u) this._u(); }
}
@LOGIC@

/* ---------- a small template runtime: {{ holes }}, conditions and lists ---------- */
var HOLE = /\{\{\s*([\w.$]+)\s*\}\}/g;
var EVENTS = { onClick: 'click', onMouseEnter: 'mouseenter', onMouseLeave: 'mouseleave', onFocus: 'focus', onBlur: 'blur', onChange: 'change',
  onPointerDown: 'pointerdown', onPointerMove: 'pointermove', onPointerUp: 'pointerup', onPointerLeave: 'pointerleave' };
function Scope(parent, vars) { this.p = parent; this.v = vars; }
function look(scope, path) {
  var k = path[0], s = scope, v;
  while (s) { if (s.v && Object.prototype.hasOwnProperty.call(s.v, k)) { v = s.v[k]; break; } s = s.p; }
  for (var i = 1; i < path.length && v != null; i++) v = v[path[i]];
  return v;
}
function compile(str) {
  var parts = [], last = 0, m; HOLE.lastIndex = 0;
  while ((m = HOLE.exec(str))) { if (m.index > last) parts.push(str.slice(last, m.index)); parts.push(m[1].split('.')); last = HOLE.lastIndex; }
  if (last < str.length) parts.push(str.slice(last));
  return parts;
}
function fill(parts, scope) {
  var out = '';
  for (var i = 0; i < parts.length; i++) { var p = parts[i]; if (typeof p === 'string') out += p; else { var v = look(scope, p); out += v == null || v === false ? '' : v; } }
  return out;
}
function Block(scope) { this.s = scope; this.u = []; }
Block.prototype.run = function () { for (var i = 0; i < this.u.length; i++) this.u[i](); };
function clear(start, end) { var x = start, nx; while (x && x !== end) { nx = x.nextSibling; x.parentNode.removeChild(x); x = nx; } }
function build(list, parent, block, ns) { for (var i = 0; i < list.length; i++) node(list[i], parent, block, ns); }
function node(n, parent, block, ns) {
  if (typeof n === 'string') {
    if (n.indexOf('{{') < 0) { parent.appendChild(document.createTextNode(n)); return; }
    var parts = compile(n), tn = document.createTextNode(''), last = null;
    parent.appendChild(tn);
    block.u.push(function () { var s = fill(parts, block.s); if (s !== last) { tn.data = s; last = s; } });
    return;
  }
  var tag = n[0];
  if (tag === '#if') return cond(n, parent, block, ns);
  if (tag === '#for') return loop(n, parent, block, ns);
  var cns = tag === 'svg' ? SVGNS : ns;
  var el = cns ? document.createElementNS(cns, tag) : document.createElement(tag);
  var attrs = n[1] || {}, late = [];
  for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) { var up = attr(el, k, attrs[k], block, tag); if (up) late.push(up); }
  build(n[2] || [], el, block, tag === 'foreignObject' ? null : cns);
  for (var i = 0; i < late.length; i++) block.u.push(late[i]);
  parent.appendChild(el);
}
function attr(el, k, v, block, tag) {
  if (EVENTS[k]) {
    var path = compile(v)[0];
    el.addEventListener(EVENTS[k], function (e) { var f = look(block.s, path); if (typeof f === 'function') f(e); });
    return null;
  }
  if (v.indexOf('{{') < 0) { if (k === 'src' && v.indexOf('img/') === 0) v = BASE + v; el.setAttribute(k, v); return null; }
  var parts = compile(v), whole = parts.length === 1 && typeof parts[0] !== 'string', last;
  if (k === 'value' && tag === 'select') return function () { var val = look(block.s, parts[0]); val = val == null ? '' : String(val); if (el.value !== val) el.value = val; };
  block.u.push(function () {
    var val = whole ? look(block.s, parts[0]) : fill(parts, block.s);
    if (val === last) return;
    last = val;
    if (k === 'disabled') el.disabled = !!val;
    else if (val == null) el.removeAttribute(k);
    else el.setAttribute(k, String(val));
  });
  return null;
}
function cond(n, parent, block, ns) {
  var path = n[1].split('.'), kids = n[2], end = document.createComment(''), start = null, child = null;
  parent.appendChild(end);
  block.u.push(function () {
    var on = !!look(block.s, path);
    if (on && !child) {
      child = new Block(block.s); start = document.createComment('');
      var f = document.createDocumentFragment(); f.appendChild(start); build(kids, f, child, ns);
      end.parentNode.insertBefore(f, end);
    } else if (!on && child) { clear(start, end); child = null; start = null; }
    if (child) child.run();
  });
}
function loop(n, parent, block, ns) {
  var path = n[1].split('.'), as = n[2], kids = n[3], end = document.createComment(''), items = [];
  parent.appendChild(end);
  block.u.push(function () {
    var list = look(block.s, path) || [];
    for (var i = 0; i < list.length; i++) {
      var it = items[i];
      if (!it) {
        var v = {}; v[as] = list[i];
        it = items[i] = { b: new Block(new Scope(block.s, v)), start: document.createComment('') };
        var f = document.createDocumentFragment(); f.appendChild(it.start); build(kids, f, it.b, ns);
        end.parentNode.insertBefore(f, end);
      } else it.b.s.v[as] = list[i];
      it.b.run();
    }
    while (items.length > list.length) clear(items.pop().start, end);
  });
}

/* ---------- which market opens first ---------- */
var KEYS = { byron: 'byron', 'byron-bay': 'byron', 'byron-shire': 'byron', nr: 'nr', 'northern-rivers': 'nr', gc: 'gc', 'gold-coast': 'gc', goldcoast: 'gc' };
function firstMarket() {
  var want = (SCRIPT && SCRIPT.getAttribute('data-market')) || CFG.market || '';
  try { var q = new URLSearchParams(location.search).get('market'); if (q) want = q; } catch (e) {}
  want = String(want).toLowerCase().trim();
  if (KEYS[want] && DATA[KEYS[want]]) return KEYS[want];
  var here = location.pathname.replace(/\/+$/, '');
  for (var k in CFG.paths || {}) if (CFG.paths[k] === here && DATA[k]) return k;
  return 'byron';
}

/* ---------- enquiry forms ---------- */
function say(form, btn, msg, ok) {
  var p = form.querySelector('[data-mw-status]');
  if (!p) { p = document.createElement('p'); p.setAttribute('data-mw-status', ''); p.setAttribute('role', 'status'); p.style.cssText = 'margin:0;font-size:14px;line-height:1.5'; btn.parentNode.insertBefore(p, btn.nextSibling); }
  p.style.color = ok ? '#FFFFFF' : '#F2B8B5'; p.textContent = msg;
}
function fields(form) {
  var out = { byLabel: {}, consent: null }, labels = form.querySelectorAll('label');
  for (var i = 0; i < labels.length; i++) {
    var c = labels[i].querySelector('input,select,textarea'); if (!c) continue;
    if (c.type === 'checkbox') { out.consent = c; continue; }
    var t = labels[i].firstChild && labels[i].firstChild.nodeType === 3 ? labels[i].firstChild.data : labels[i].textContent;
    out.byLabel[t.trim().replace(/\s*\(optional\)$/i, '')] = c;   // "Phone (optional)" is still the phone field
  }
  return out;
}
/* ---------- signals for the advertising and analytics tags the site carries (Meta pixel, Google tag, HubSpot) ----------
   Added 15 December 2026 for re-targeting. No personal details are sent: only that a market was viewed, a consult was
   clicked, a form was sent, a listing was opened. Each call is silent when its tag is not on the page. */
var MK = { byron: 'Byron', nr: 'NorthernRivers', gc: 'GoldCoast', 'Byron Shire': 'Byron', 'Northern Rivers': 'NorthernRivers', 'Gold Coast': 'GoldCoast' };
function signal(kind, d) {
  d = d || {}; var m = MK[d.market] || '', ads = CFG.ads || {};
  try {   // Meta holds this pixel in its restricted category, which drops extra details: the market goes in the event name
    if (typeof window.fbq === 'function') {
      if (kind === 'view') { window.fbq('trackCustom', 'PrestigeView'); if (m) window.fbq('trackCustom', 'PrestigeView' + m); }
      else if (kind === 'consult') window.fbq('trackCustom', 'PrestigeConsultClick');
      else if (kind === 'lead') { window.fbq('track', 'Lead'); window.fbq('trackCustom', { risk: 'PrestigeRiskCheckRequest', consult: 'PrestigeConsultBooked' }[d.form] || 'PrestigeCallbackRequest'); }
      else if (kind === 'listing') window.fbq('trackCustom', 'PrestigeListingClick');
      else if (kind === 'engaged') window.fbq('trackCustom', 'PrestigeEngaged');
    }
  } catch (e) {}
  try {
    if (typeof window.gtag === 'function') {
      if (kind === 'lead') {
        if (ads.googleLead) window.gtag('event', 'conversion', { send_to: ads.googleLead, value: 1.0, currency: 'AUD' });   // Google Ads: "Submit lead form"
        window.gtag('event', 'generate_lead', { form_name: d.form || '', market: m });
      } else {
        var name = { view: 'prestige_view', consult: 'consult_click', listing: 'listing_click', engaged: 'prestige_engaged' }[kind];
        if (name) window.gtag('event', name, { market: m });
      }
    }
  } catch (e) {}
}
function pageView(k) {   // a market switch changes the address without loading a page, so the tags are told about the new one
  try { var q = window._hsq = window._hsq || []; q.push(['setPath', location.pathname + location.search]); q.push(['trackPageView']); } catch (e) {}
  try { if (typeof window.fbq === 'function') window.fbq('track', 'PageView'); } catch (e) {}
  try { if (typeof window.gtag === 'function') window.gtag('event', 'page_view', { page_location: location.href, page_title: document.title }); } catch (e) {}
  signal('view', { market: k });
}
function cookie(name) { var m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)')); return m ? decodeURIComponent(m[1]) : ''; }
function submit(form, btn, marketName) {
  if (form.getAttribute('data-mw-busy')) return;
  var kind = form.getAttribute('data-mw-form'), f = fields(form), L = f.byLabel, val = function (k) { return L[k] ? String(L[k].value || '').trim() : ''; };
  var email = val('Email'), first = val('First name'), phone = val('Phone'), link = val('Listing link');
  if (L['First name'] && !first) { say(form, btn, 'Please add your first name.'); L['First name'].focus(); return; }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { say(form, btn, 'Please add a valid email address.'); L['Email'].focus(); return; }
  if (L['Listing link'] && !/^https?:\/\/\S+\.\S+/i.test(link)) { say(form, btn, 'Please paste the link to the listing.'); L['Listing link'].focus(); return; }
  if (kind === 'risk' && L['Phone'] && phone.replace(/\D/g, '').length < 8) { say(form, btn, 'Please add your phone number so Christian can call you.'); L['Phone'].focus(); return; }
  if (f.consent && !f.consent.checked) { say(form, btn, 'Please tick the box so we may contact you.'); f.consent.focus(); return; }
  var what = { brief: 'Private consult request', guide: 'Buying guide request', risk: 'Risk Check request' }[kind] || 'Enquiry';
  var lines = ['Baumann Prestige Market Watch: ' + what, 'Market on the page: ' + marketName];
  for (var k in L) if (k !== 'Email' && k !== 'First name' && k !== 'Phone' && val(k)) lines.push(k + ': ' + val(k));
  lines.push('Page: ' + location.href.split('#')[0]);
  var done = function () {
    form.removeAttribute('data-mw-busy');
    say(form, btn, CFG.thanks[kind] || 'Thank you. Christian will be in touch shortly.', true);
    for (var k in L) if (L[k].tagName !== 'SELECT') L[k].value = '';
    if (f.consent) f.consent.checked = false;
    signal('lead', { form: kind, market: marketName });
  };
  var fail = function () {
    form.removeAttribute('data-mw-busy');
    say(form, btn, 'Sorry, that did not send. Please email ' + CFG.email + ' instead.');
  };
  var hs = CFG.hubspot || {};
  if (!hs.portal || !hs.form) {   // no form endpoint configured: hand the enquiry to the visitor's own email
    location.href = 'mailto:' + CFG.email + '?subject=' + encodeURIComponent(what + ' || Baumann Prestige') + '&body=' + encodeURIComponent(lines.concat(['First name: ' + first, 'Email: ' + email, 'Phone: ' + phone]).join('\n'));
    return;
  }
  form.setAttribute('data-mw-busy', '1'); say(form, btn, 'Sending...', true);
  var body = { fields: [{ name: 'email', value: email }], context: { pageUri: location.href, pageName: document.title } };
  if (first) body.fields.push({ name: 'firstname', value: first });
  if (phone) body.fields.push({ name: 'phone', value: phone });
  body.fields.push({ name: hs.message || 'message', value: lines.join('\n') });
  var hutk = cookie('hubspotutk'); if (hutk) body.context.hutk = hutk;
  fetch('https://' + (hs.host || 'api.hsforms.com') + '/submissions/v3/integration/submit/' + hs.portal + '/' + hs.form, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .then(function (r) { if (r.ok) done(); else fail(); }, fail);
}

/* ---------- start ---------- */
function start() {
  var holder = SCRIPT && SCRIPT.parentNode ? (SCRIPT.closest && SCRIPT.closest('.w-embed')) || SCRIPT : null;
  var host = document.querySelector('[data-mw-host]');
  if (!host) { host = document.createElement('div'); host.setAttribute('data-mw-host', ''); if (holder && holder.parentNode) holder.parentNode.insertBefore(host, holder); else document.body.appendChild(host); }
  if (!document.querySelector('link[href*="family=Inter"]')) {
    var pc = document.createElement('link'); pc.rel = 'preconnect'; pc.href = 'https://fonts.gstatic.com'; pc.crossOrigin = ''; document.head.appendChild(pc);
    var gf = document.createElement('link'); gf.rel = 'stylesheet'; gf.href = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@500;600&display=swap'; document.head.appendChild(gf);
  }
  var root = host.attachShadow({ mode: 'open' });
  var st = document.createElement('style'); st.textContent = CSS; root.appendChild(st);
  var comp = new Component(); comp.state = { region: firstMarket() };
  var scope = new Scope(null, {}), block = new Block(scope), box = document.createDocumentFragment(), pending = false, vals = null;
  build(T, box, block, null);
  root.appendChild(box);
  function sync() {   // the brief form's market follows the market on the page until the visitor chooses one
    var sel = root.querySelector('#off-market-form select');
    if (sel && !sel._mwTouched) for (var i = 0; i < sel.options.length; i++) if (sel.options[i].text === vals.r.name) sel.selectedIndex = i;
  }
  var shown = null;
  function showTab() {   // narrow screens: the market tabs are one row that scrolls sideways, and the chosen market's tab is brought into view
    var tabs = root.querySelector('.mw-tabs'), on = tabs && tabs.querySelector('a[aria-current="true"]');
    if (!on || tabs.scrollWidth <= tabs.clientWidth + 2) return;
    var a = on.getBoundingClientRect(), b = tabs.getBoundingClientRect();
    if (a.right > b.right - 16) tabs.scrollLeft += a.right - b.right + 20; else if (a.left < b.left + 16) tabs.scrollLeft -= b.left - a.left + 20;
  }
  var wide = window.matchMedia ? window.matchMedia('(min-width:641px)') : null;
  function areasOpen() {   // "Areas we cover": open cards on a wide screen, a list that opens on a tap on a phone
    var ds = root.querySelectorAll('details.mw-area');
    for (var i = 0; i < ds.length; i++) if (!ds[i]._mwSet) { ds[i]._mwSet = true; ds[i].open = !wide || wide.matches; }
  }
  function render() {
    pending = false; vals = scope.v = comp.renderVals();
    for (var mk in vals.rb) vals.rb[mk].href = (CFG.paths || {})[mk] || '#top';   // each market tab is a real link to that market's own page
    block.run(); sync(); areasOpen();
    if (vals.region !== shown) { shown = vals.region; showTab(); }
  }
  comp._u = function () { if (!pending) { pending = true; (window.requestAnimationFrame || setTimeout)(render); } };
  var setRegion = comp.mwRegion.bind(comp);
  comp.mwRegion = function (k) {
    var before = comp.state && comp.state.region;
    setRegion(k);
    try {   // each market has its own address: the address bar and the tab title follow the market shown
      var P = CFG.paths || {}, here = location.pathname.replace(/\/+$/, ''), known = false;
      for (var x in P) if (P[x].split('?')[0] === here) known = true;
      if (known && P[k] && P[k] !== here + location.search) history.replaceState(null, '', P[k]);
      if (CFG.titles && CFG.titles[k]) document.title = CFG.titles[k];
    } catch (e) {}
    if (k !== before) pageView(k);
  };
  function fitMap() {   // the map is drawn to the width of its column, so it never needs a sideways scroll
    var mf = root.querySelector('.mw-mapfit'), w = mf ? Math.floor(mf.clientWidth) : 0;
    if (!w || w === comp._mwBox) return false;
    comp._mwBox = w; return true;
  }
  fitMap(); render();
  if (fitMap()) comp._u();
  window.addEventListener('resize', function () { if (fitMap()) comp._u(); });
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function go(id, smooth) { var t = id && root.getElementById(id); if (t) t.scrollIntoView({ behavior: smooth && !calm ? 'smooth' : 'auto', block: 'start' }); return !!t; }
  function closeMenus(t) {   // the page menu shuts after a choice, on a click elsewhere and on Escape
    var open = root.querySelectorAll('details.mw-menu[open]');
    for (var i = 0; i < open.length; i++) if (!t || !open[i].contains(t) || (t.closest && t.closest('.mw-menu-panel a'))) open[i].removeAttribute('open');
  }
  /* Bookings (16 December 2026, Chris's brief). The site already loads Calendly's popup script. A consult link opens that
     popup over the page instead of leaving it, and Calendly's frame then tells the page when a booking is finished. That is
     counted as a lead through signal('lead'), once per booking, however often the message arrives. The link keeps its
     address: with no Calendly script, or on a ctrl, cmd, shift or middle click, it opens Calendly's own page as before. */
  function book(e, url) {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button) return false;
    try {
      var C = window.Calendly;
      if (!C || typeof C.initPopupWidget !== 'function') return false;
      C.initPopupWidget({ url: url });
      e.preventDefault();
      return true;
    } catch (x) { return false; }
  }
  var booked = window.__mwBooked = window.__mwBooked || { keys: {}, last: 0, on: false };   // shared, should the script ever run twice
  if (!booked.on) {
    booked.on = true;
    window.addEventListener('message', function (e) {
      if (e.origin !== 'https://calendly.com' || !e.data || e.data.event !== 'calendly.event_scheduled') return;
      var p = e.data.payload || {}, key = (p.invitee && p.invitee.uri) || (p.event && p.event.uri) || '', now = Date.now();
      if (now - booked.last < 5000 || (key ? booked.keys[key] : now - booked.last < 60000)) return;   // the same booking, told again
      if (key) booked.keys[key] = 1;
      booked.last = now;
      signal('lead', { form: 'consult', market: comp.state.region });
    });
  }
  document.addEventListener('click', function (e) { if (!host.contains(e.target)) closeMenus(null); });
  root.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMenus(null); });
  root.addEventListener('click', function (e) {
    var t = e.target; if (!t || !t.closest) return;
    closeMenus(t);
    var mkt = t.closest('a[data-mw-market]');   // a market tab: switch in place on a plain click; a new tab or window gets the real page
    if (mkt) { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); comp.mwRegion(mkt.getAttribute('data-mw-market')); return; }
    var a = t.closest('a[href^="#"]');
    if (a) { var id = a.getAttribute('href').slice(1); if (go(id, true)) { e.preventDefault(); try { history.replaceState(null, '', '#' + id); } catch (x) {} } return; }
    var out = t.closest('a[href]'), u = null;   // listings and sources open in a new tab, so the visitor keeps this page
    try { if (out) u = new URL(out.getAttribute('href'), location.href); } catch (x) {}
    if (u && /^https?:$/.test(u.protocol) && u.hostname !== location.hostname && !/(^|\.)baumannproperty\.com\.au$/.test(u.hostname)) {
      if (/(^|\.)calendly\.com$/.test(u.hostname)) {
        signal('consult', { market: comp.state.region });   // the click is a signal only; the lead is counted when the booking is finished (below)
        if (book(e, u.href)) return;   // Calendly's popup opened over this page
      } else if (/(^|\.)realestate\.com\.au$/.test(u.hostname)) signal('listing', { market: comp.state.region });
      out.setAttribute('target', '_blank'); out.setAttribute('rel', 'noopener');   // also the booking page when Calendly's script has not loaded
      return;
    }
    var b = t.closest('form[data-mw-form] button');
    if (b) { e.preventDefault(); submit(b.closest('form'), b, vals.r.name); }
  });
  root.addEventListener('submit', function (e) { var f = e.target; if (f && f.getAttribute && f.getAttribute('data-mw-form')) { e.preventDefault(); submit(f, f.querySelector('button'), vals.r.name); } });
  root.addEventListener('change', function (e) { var t = e.target; if (t && t.tagName === 'SELECT' && t.closest('#off-market-form')) t._mwTouched = true; });
  var fb = document.querySelectorAll('[data-mw-fallback]'); for (var i = 0; i < fb.length; i++) if (fb[i].parentNode) fb[i].parentNode.removeChild(fb[i]);   // the plain version in the page source gives way to the full page (one main heading at a time)
  if (location.hash.length > 1) setTimeout(function () { go(decodeURIComponent(location.hash.slice(1)), false); }, 60);
  window.BaumannMarketWatchReady = { asAt: CFG.asAt, market: comp.state.region };
  signal('view', { market: comp.state.region });
  var seen = false, t0 = Date.now();
  function engaged() {   // half the page read and half a minute spent: a visitor worth showing an ad to
    if (seen) return; var de = document.documentElement;
    if (Date.now() - t0 >= 30000 && (window.pageYOffset + window.innerHeight) / Math.max(1, de.scrollHeight) >= 0.5) { seen = true; signal('engaged', { market: comp.state.region }); }
  }
  window.addEventListener('scroll', engaged, { passive: true }); setTimeout(engaged, 30500);
}
if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
