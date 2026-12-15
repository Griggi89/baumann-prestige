/*! Baumann Prestige || Market Watch loader. Fetches the page script again every two hours so each morning's figures show up; this small file itself can stay cached. */
(function () {
  var me = document.currentScript, base = me.src.split('?')[0].replace(/[^\/]*$/, ''), d = new Date(), s = document.createElement('script');
  s.src = base + 'market-watch.js?v=' + d.getUTCFullYear() + '-' + (d.getUTCMonth() + 1) + '-' + d.getUTCDate() + '-' + Math.floor(d.getUTCHours() / 2);
  var m = me.getAttribute('data-market');
  if (m) s.setAttribute('data-market', m);
  (document.body || document.documentElement).appendChild(s);
})();
