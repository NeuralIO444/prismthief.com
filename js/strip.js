// Forthcoming strip rotation (issue #58) — the homepage strip cycles
// the UPCOMING exhibitions, parsed live from exhibitions.html: the
// h3.shows-group headed "UPCOMING" and the li entries of the ul.shows
// that follows it (span.show-name + span.show-detail, the detail split
// on its em dash into place and date). Awaiting Decision and
// Previously never enter the rotation. Each entry renders as
// NAME · place · date (name · place when the entry has no date). If
// the fetch fails or yields fewer than two entries, the strip keeps
// its server-rendered entry and never rotates. The change is a
// shutter blink (opacity out in 40ms, 120ms of dark, swap) landing
// with a vertical gate weave and a camera flash; reduced-motion
// systems get an instant swap instead. Rotation pauses while the
// document is hidden.
(function () {
  var strip = document.querySelector('.section.forthcoming');
  var showEl = strip ? strip.querySelector('.forth-show') : null;
  if (!strip || !showEl) return;
  var glowEl = strip.querySelector('.forth-glow');
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var HOLD_MS = 10000;
  var entries = [];
  var idx = 0;
  var timer = null;
  var busy = false;

  function clean(s) { return s.replace(/\s+/g, ' ').trim(); }

  function formatEntry(li) {
    var nameEl = li.querySelector('.show-name');
    var detailEl = li.querySelector('.show-detail');
    if (!nameEl || !detailEl) return null;
    var name = clean(nameEl.textContent).toUpperCase();
    var detail = clean(detailEl.textContent);
    if (!name || !detail) return null;
    var parts = detail.split(/\s+—\s+/);
    var place = parts[0];
    var date = parts.length > 1 ? parts.slice(1).join(' — ') : '';
    return date ? name + ' · ' + place + ' · ' + date : name + ' · ' + place;
  }

  function parseUpcoming(doc) {
    var heads = doc.querySelectorAll('.shows-group');
    for (var i = 0; i < heads.length; i++) {
      if (clean(heads[i].textContent) !== 'UPCOMING') continue;
      var list = heads[i].nextElementSibling;
      if (!list || !list.classList.contains('shows')) return [];
      var out = [];
      var items = list.querySelectorAll('li');
      for (var j = 0; j < items.length; j++) {
        var entry = formatEntry(items[j]);
        if (entry) out.push(entry);
      }
      return out;
    }
    return [];
  }

  function advance() {
    if (busy || entries.length < 2) return;
    var next = (idx + 1) % entries.length;
    if (reduced) {
      idx = next;
      showEl.textContent = entries[idx];
      return;
    }
    busy = true;
    showEl.style.transition = 'opacity .04s linear';
    showEl.style.opacity = '0';
    setTimeout(function () {
      idx = next;
      showEl.textContent = entries[idx];
      showEl.style.opacity = '1';
      showEl.classList.remove('forth-weave');
      showEl.classList.remove('forth-flash-text');
      if (glowEl) glowEl.classList.remove('forth-flash-glow');
      void showEl.offsetWidth;
      showEl.classList.add('forth-weave');
      showEl.classList.add('forth-flash-text');
      if (glowEl) glowEl.classList.add('forth-flash-glow');
      setTimeout(function () { busy = false; }, 900);
    }, 160);
  }

  function start() {
    if (timer || entries.length < 2) return;
    timer = setInterval(advance, HOLD_MS);
  }

  function stop() {
    if (timer) { clearInterval(timer); timer = null; }
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) stop(); else start();
  });

  fetch('exhibitions.html')
    .then(function (r) {
      if (!r.ok) throw new Error('exhibitions fetch failed');
      return r.text();
    })
    .then(function (html) {
      var doc = new DOMParser().parseFromString(html, 'text/html');
      var parsed = parseUpcoming(doc);
      if (parsed.length < 2) return;
      entries = parsed;
      // The server-rendered line is entry 1; if the list's head has
      // drifted from it, the list wins so the rotation starts true.
      if (entries[0] !== clean(showEl.textContent)) showEl.textContent = entries[0];
      idx = 0;
      if (!document.hidden) start();
    })
    .catch(function () { /* static strip: the server-rendered entry stands */ });
})();
