// Prism Thief — Selected Works sequence view and service worker.
// (The old quick-view lightbox was replaced by the shared photo viewer
// in the issue #52 block below; the sequence keeps its own stepper.)
(function () {
  var figs = Array.prototype.slice.call(document.querySelectorAll('.grid figure'));

  // Sequence view — the gallery as one full-bleed series, stepped frame by
  // frame (SPEC.md: a darkroom, not a feed). Only furniture: the frame's
  // title and its position in the series. Arrows and swipe step; Esc (or a
  // click on the empty backdrop, or a downward swipe) returns to the index.
  var seq = document.getElementById('sequence');
  var seqImg = document.getElementById('sequence-img');
  var seqTitle = document.getElementById('sequence-title');
  var seqPos = document.getElementById('sequence-pos');
  var seqOpenBtn = document.getElementById('sequence-open');
  var seqCurrent = -1;
  var seqReturnFocus = null;

  function seqShow(i) {
    if (!figs.length) return;
    if (i < 0) i = figs.length - 1;
    if (i >= figs.length) i = 0;
    seqCurrent = i;
    var pic = figs[i].querySelector('img');
    var caption = figs[i].querySelector('figcaption');
    var first = caption ? caption.firstChild : null;
    seqImg.src = pic.currentSrc || pic.src;
    seqImg.alt = pic.alt;
    seqTitle.textContent = first ? first.textContent.trim() : pic.alt;
    seqPos.textContent = (i + 1) + ' / ' + figs.length;
  }

  function seqOpen() {
    seqReturnFocus = document.activeElement;
    seqShow(0);
    seq.hidden = false;
    document.body.style.overflow = 'hidden';
    seq.focus();
  }

  function seqClose() {
    seq.hidden = true;
    seqImg.src = '';
    document.body.style.overflow = '';
    if (seqReturnFocus && seqReturnFocus.focus) seqReturnFocus.focus();
  }

  if (seq && seqImg && seqOpenBtn) {
    seqOpenBtn.addEventListener('click', seqOpen);
    seq.addEventListener('click', function (e) {
      if (e.target === seq) seqClose();
    });
    document.addEventListener('keydown', function (e) {
      if (seq.hidden) return;
      if (e.key === 'Escape') seqClose();
      if (e.key === 'ArrowRight') seqShow(seqCurrent + 1);
      if (e.key === 'ArrowLeft') seqShow(seqCurrent - 1);
      if (e.key === 'Tab') { e.preventDefault(); seq.focus(); }
    });
    var touchX = null;
    var touchY = null;
    seq.addEventListener('touchstart', function (e) {
      var t = e.changedTouches[0];
      touchX = t.clientX;
      touchY = t.clientY;
    }, { passive: true });
    seq.addEventListener('touchend', function (e) {
      if (touchX === null) return;
      var t = e.changedTouches[0];
      var dx = t.clientX - touchX;
      var dy = t.clientY - touchY;
      touchX = touchY = null;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) {
        seqShow(seqCurrent + (dx < 0 ? 1 : -1));
      } else if (dy > 70 && Math.abs(dy) > Math.abs(dx)) {
        seqClose();
      }
    }, { passive: true });
  }

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('sw.js').catch(function () { /* offline is a bonus, never an error */ });
    });
  }
})();

// Photo viewer (issue #52) — one lightbox for the homepage Work draw
// and the Selected Works grid. Clicking a frame opens the viewer
// instead of leaving for the source post (draw) or the photo page
// (Selected); the caption comes from each figure's data attributes,
// which the draw and gallery templates emit. The star is one per
// visitor per photo, kept in localStorage, and starring sends a
// GoatCounter event. No public count is displayed yet — the readout
// plugs into prismThiefViewer.setStarCount when the D1 backend lands.
(function () {
  var SUBSCRIBE_URL = 'https://prismthief.substack.com/subscribe';
  var STAR_STORE = 'pt-stars-v1';
  var drawFigs = Array.prototype.slice.call(document.querySelectorAll('.draw-grid figure'));
  var selFigs = Array.prototype.slice.call(document.querySelectorAll('.grid figure'));
  if (!drawFigs.length && !selFigs.length) return;

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  var box = el('div', 'viewer');
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-modal', 'true');
  box.setAttribute('aria-label', 'Photo viewer');
  box.hidden = true;
  var closeBtn = el('button', 'viewer-close', '×');
  closeBtn.setAttribute('aria-label', 'Close');
  var prevBtn = el('button', 'viewer-arrow viewer-prev', '‹');
  prevBtn.setAttribute('aria-label', 'Previous photo');
  var nextBtn = el('button', 'viewer-arrow viewer-next', '›');
  nextBtn.setAttribute('aria-label', 'Next photo');
  var img = el('img', 'viewer-img');
  img.alt = '';
  var bar = el('div', 'viewer-bar');
  var capBox = el('div', 'viewer-cap');
  var nameEl = el('div', 'viewer-name');
  var metaEl = el('div', 'viewer-meta');
  var waitEl = el('p', 'viewer-waitlist');
  waitEl.hidden = true;
  var waitLink = el('a', null, 'Print drops go to the list first');
  waitLink.href = SUBSCRIBE_URL;
  waitLink.target = '_blank';
  waitLink.rel = 'noopener';
  waitEl.appendChild(waitLink);
  capBox.appendChild(nameEl);
  capBox.appendChild(metaEl);
  capBox.appendChild(waitEl);
  var rightBox = el('div', 'viewer-right');
  var starBtn = el('button', 'viewer-star');
  starBtn.setAttribute('aria-label', 'Star this photo');
  starBtn.setAttribute('aria-pressed', 'false');
  var starGlyph = el('span', 'viewer-star-glyph', '☆');
  var starCount = el('span', 'viewer-star-count');
  starCount.hidden = true;
  starBtn.appendChild(starGlyph);
  starBtn.appendChild(starCount);
  var countEl = el('span', 'viewer-count');
  rightBox.appendChild(starBtn);
  rightBox.appendChild(countEl);
  bar.appendChild(capBox);
  bar.appendChild(rightBox);
  box.appendChild(closeBtn);
  box.appendChild(prevBtn);
  box.appendChild(img);
  box.appendChild(nextBtn);
  box.appendChild(bar);
  document.body.appendChild(box);

  // Star memory. Storage can throw (private mode, disabled storage) —
  // the in-memory map still carries the session, so the viewer never
  // breaks over a failed read or write.
  function loadStars() {
    try {
      return JSON.parse(window.localStorage.getItem(STAR_STORE)) || {};
    } catch (e) {
      return {};
    }
  }
  function saveStars() {
    try {
      window.localStorage.setItem(STAR_STORE, JSON.stringify(stars));
    } catch (e) { /* session-only stars; nothing to do */ }
  }
  var stars = loadStars();

  var currentSet = null;
  var current = -1;
  var lastFocused = null;
  var waitlistShown = false;

  // Viewer preload (issue #53): once the viewer is open, the previous
  // and next photos load quietly so stepping feels instant; the window
  // slides with show(). Nothing preloads from the grids, and a
  // data-saver or slow connection preloads nothing at all.
  var preloaded = {};

  function dataLimited() {
    try {
      var c = navigator.connection;
      if (!c) return false;
      if (c.saveData) return true;
      return c.effectiveType === 'slow-2g' || c.effectiveType === '2g';
    } catch (e) {
      return false;
    }
  }

  function preloadNeighbors() {
    if (!currentSet || current < 0 || dataLimited()) return;
    var n = currentSet.length;
    [current - 1, current + 1].forEach(function (i) {
      var j = ((i % n) + n) % n;
      if (j === current) return;
      var pic = currentSet[j].querySelector('img');
      var url = pic ? (pic.currentSrc || pic.src) : '';
      if (!url || preloaded[url]) return;
      preloaded[url] = 1;
      var im = new Image();
      im.src = url;
    });
  }

  // Linger rungs (issue #53): how long a photo holds a visitor, counted
  // only while the photo is on screen in the open viewer and the page
  // is visible — a hidden tab or a locked phone pauses the clock.
  // GoatCounter events fire at 3s, 10s and 30s of accumulated visible
  // time, at most once per rung per viewing. Nothing is displayed.
  var LINGER_RUNGS = [3000, 10000, 30000];
  var lingerTimer = null;
  var lingerKey = '';
  var lingerMs = 0;
  var lingerLast = 0;
  var lingerFired = {};

  function gcEvent(path) {
    if (window.goatcounter && typeof window.goatcounter.count === 'function') {
      try {
        window.goatcounter.count({ path: path, event: true });
      } catch (e) { /* analytics never breaks the page */ }
    }
  }

  function lingerTick() {
    var now = Date.now();
    if (document.visibilityState === 'visible' && lingerKey) {
      lingerMs += now - lingerLast;
      for (var i = 0; i < LINGER_RUNGS.length; i++) {
        var rung = LINGER_RUNGS[i];
        if (lingerMs >= rung && !lingerFired[rung]) {
          lingerFired[rung] = 1;
          gcEvent('/linger/' + lingerKey + '/' + (rung / 1000));
        }
      }
    }
    lingerLast = now;
  }

  function lingerBegin(key) {
    lingerKey = key || '';
    lingerMs = 0;
    lingerFired = {};
    lingerLast = Date.now();
    if (!lingerTimer) lingerTimer = window.setInterval(lingerTick, 250);
  }

  function lingerEnd() {
    if (lingerTimer) {
      window.clearInterval(lingerTimer);
      lingerTimer = null;
    }
    lingerKey = '';
    lingerMs = 0;
    lingerFired = {};
  }

  function figData(fig) {
    var d = fig.dataset || {};
    return {
      key: d.file || d.key || '',
      name: d.name || '',
      date: d.date || '',
      place: d.place || '',
      pos: d.pos || '',
      link: d.link || '',
      linkLabel: d.linkLabel || ''
    };
  }

  function renderStar(key) {
    var on = !!stars[key];
    starGlyph.textContent = on ? '★' : '☆';
    starBtn.classList.toggle('on', on);
    starBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
  }

  // D1 hook (issue #52 follow-up): when the star-count backend lands,
  // prismThiefViewer.setStarCount(key, n) reveals the numeric count
  // beside the star for the photo currently on screen.
  window.prismThiefViewer = {
    setStarCount: function (key, n) {
      if (currentSet && current >= 0 && figData(currentSet[current]).key === key) {
        starCount.textContent = n;
        starCount.hidden = false;
      }
    }
  };

  function show(i) {
    if (!currentSet || !currentSet.length) return;
    if (i < 0) i = currentSet.length - 1;
    if (i >= currentSet.length) i = 0;
    current = i;
    var fig = currentSet[i];
    var pic = fig.querySelector('img');
    var d = figData(fig);
    img.src = pic.currentSrc || pic.src;
    preloaded[img.src] = 1;
    img.alt = pic.alt;
    nameEl.textContent = d.name || pic.alt;
    metaEl.textContent = '';
    var parts = [];
    if (d.date) parts.push(d.date);
    if (d.place) parts.push(d.place);
    if (d.pos) parts.push(d.pos);
    if (parts.length) metaEl.appendChild(document.createTextNode(parts.join(' · ')));
    if (d.link) {
      if (parts.length) metaEl.appendChild(document.createTextNode(' · '));
      var a = document.createElement('a');
      a.href = d.link;
      a.textContent = d.linkLabel || d.link;
      if (/^https?:\/\//.test(d.link)) {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      metaEl.appendChild(a);
    }
    countEl.textContent = (i + 1) + ' / ' + currentSet.length;
    renderStar(d.key);
    lingerBegin(d.key);
    preloadNeighbors();
  }

  function open(set, i) {
    currentSet = set;
    lastFocused = document.activeElement;
    show(i);
    box.hidden = false;
    document.body.style.overflow = 'hidden';
    closeBtn.focus();
  }

  function close() {
    lingerEnd();
    box.hidden = true;
    img.src = '';
    document.body.style.overflow = '';
    if (lastFocused && lastFocused.focus) lastFocused.focus();
  }

  function bindSet(figs) {
    figs.forEach(function (fig, i) {
      fig.addEventListener('click', function (e) {
        // Real links under/inside each Selected frame (title, PRINT,
        // license) navigate directly instead of opening the viewer.
        if (e.target.closest && e.target.closest('.photo-link, .print-btn, .license-btn')) return;
        if (e.target.closest && e.target.closest('.frame-trigger, .draw-grid figure a')) {
          e.preventDefault();
          open(figs, i);
          return;
        }
        // Keep clicking bare image area (if any) working as a fallback.
        if (e.target && e.target.tagName === 'IMG') {
          e.preventDefault();
          open(figs, i);
        }
      });
      fig.addEventListener('keydown', function (e) {
        if (e.target.closest && e.target.closest('.photo-link, .print-btn, .license-btn, .frame-trigger')) return;
        if (e.key === ' ' || e.key === 'Spacebar') {
          var anchor = e.target.closest && e.target.closest('a');
          if (anchor && fig.closest('.draw-grid')) {
            e.preventDefault();
            open(figs, i);
          }
        }
      });
    });
  }
  bindSet(drawFigs);
  bindSet(selFigs);

  starBtn.addEventListener('click', function () {
    if (!currentSet || current < 0) return;
    var key = figData(currentSet[current]).key;
    if (!key) return;
    if (stars[key]) {
      delete stars[key];
      saveStars();
    } else {
      stars[key] = 1;
      saveStars();
      if (window.goatcounter && typeof window.goatcounter.count === 'function') {
        try {
          window.goatcounter.count({ path: '/star/' + key, event: true });
        } catch (e) { /* analytics never breaks the page */ }
      }
      // Owner's rule (issue #52): the waitlist line appears only after
      // a visitor's first star of the session, and at most once.
      if (!waitlistShown) {
        waitlistShown = true;
        waitEl.hidden = false;
      }
    }
    renderStar(key);
  });

  prevBtn.addEventListener('click', function () { show(current - 1); });
  nextBtn.addEventListener('click', function () { show(current + 1); });
  closeBtn.addEventListener('click', close);
  box.addEventListener('click', function (e) {
    if (e.target === box) close();
  });
  function trapTab(e) {
    var nodes = Array.prototype.slice.call(
      box.querySelectorAll('button, a[href], [tabindex]:not([tabindex="-1"])')
    ).filter(function (el) {
      return !el.disabled && !el.hidden && el.offsetParent !== null;
    });
    if (!nodes.length) return;
    var first = nodes[0];
    var last = nodes[nodes.length - 1];
    if (e.shiftKey && (document.activeElement === first || !box.contains(document.activeElement))) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && (document.activeElement === last || !box.contains(document.activeElement))) {
      e.preventDefault();
      first.focus();
    }
  }
  document.addEventListener('keydown', function (e) {
    if (box.hidden) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowRight') show(current + 1);
    if (e.key === 'ArrowLeft') show(current - 1);
    if (e.key === 'Tab') trapTab(e);
  });
  var touchX = null;
  var touchY = null;
  box.addEventListener('touchstart', function (e) {
    var t = e.changedTouches[0];
    touchX = t.clientX;
    touchY = t.clientY;
  }, { passive: true });
  box.addEventListener('touchend', function (e) {
    if (touchX === null) return;
    var t = e.changedTouches[0];
    var dx = t.clientX - touchX;
    var dy = t.clientY - touchY;
    touchX = touchY = null;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) {
      show(current + (dx < 0 ? 1 : -1));
    }
  }, { passive: true });
})();

// New-wall line (issue #53) — homepage only. The draw template stamps
// the current draw month on the Work header (data-draw-month); a
// returning visitor whose last-seen month is older sees the one quiet
// line under the header, once per rotation. A first visit stores the
// month silently. Storage failures (private mode) leave the line
// hidden and never break the page.
(function () {
  var head = document.querySelector('[data-draw-month]');
  var line = document.querySelector('.draw-new');
  if (!head || !line) return;
  var STORE = 'pt-wall-v1';
  var current = head.getAttribute('data-draw-month');
  if (!current) return;
  function seenMonth() {
    try {
      return window.localStorage.getItem(STORE);
    } catch (e) {
      return null;
    }
  }
  function markSeen(month) {
    try {
      window.localStorage.setItem(STORE, month);
    } catch (e) { /* session-only memory; nothing to do */ }
  }
  var last = seenMonth();
  if (last === null) {
    markSeen(current);
  } else if (last < current) {
    line.hidden = false;
    markSeen(current);
  }
})();

// Right-click block (issue #52): no save menu on gallery photographs —
// the draw grid, the Selected grid, photo pages and the viewer image.
// Scoped to those image contexts only; the rest of the page is normal.
(function () {
  var CONTEXTS = ['.draw-grid', '.grid', '.photo-full', '.viewer'];
  document.addEventListener('contextmenu', function (e) {
    var t = e.target;
    if (!t || t.tagName !== 'IMG' || !t.closest) return;
    for (var i = 0; i < CONTEXTS.length; i++) {
      if (t.closest(CONTEXTS[i])) {
        e.preventDefault();
        return;
      }
    }
  });
})();

// Random frame — pull one photograph from the gallery and go to its
// page. The slug comes from the site's own gallery.json; the
// destination is built only from that slug, never from page input.
(function () {
  var btn = document.getElementById('random-frame');
  if (!btn) return;
  btn.addEventListener('click', function () {
    fetch('gallery.json')
      .then(function (r) { return r.json(); })
      .then(function (data) {
        var photos = (data && data.photos) || [];
        if (!photos.length) { window.location.href = 'selected.html'; return; }
        var pick = photos[Math.floor(Math.random() * photos.length)];
        window.location.href = 'photo/' + pick.slug + '.html';
      })
      .catch(function () { window.location.href = 'selected.html'; });
  });
})();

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
