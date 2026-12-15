/*! Baumann Prestige || Market Watch loader. Asks which build is current (build.json, never taken from the browser cache), then loads that build of the page script, so new figures and edits show up straight away. */
(function () {
  var me = document.currentScript, base = me.src.split('?')[0].replace(/[^\/]*$/, ''), done = false;
  function load(v) {
    if (done) return;
    done = true;
    var s = document.createElement('script'), m = me.getAttribute('data-market');
    s.src = base + 'market-watch.js?v=' + encodeURIComponent(v);
    if (m) s.setAttribute('data-market', m);
    (document.body || document.documentElement).appendChild(s);
  }
  var d = new Date(), bucket = d.getUTCFullYear() + '-' + (d.getUTCMonth() + 1) + '-' + d.getUTCDate() + '-' + Math.floor(d.getUTCHours() / 2);
  var timer = setTimeout(function () { load(bucket); }, 1500);
  try {
    fetch(base + 'build.json', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (b) { clearTimeout(timer); load((b.asAt || '') + '-' + (b.rev || bucket)); }, function () { clearTimeout(timer); load(bucket); });
  } catch (e) { clearTimeout(timer); load(bucket); }
})();
