// Prism Thief — gallery lightbox (arrows + Esc) and service worker
(function () {
  var box = document.getElementById('lightbox');
  var img = document.getElementById('lightbox-img');
  var cap = document.getElementById('lightbox-cap');
  var closeBtn = box ? box.querySelector('.lightbox-close') : null;
  var figs = box ? Array.prototype.slice.call(document.querySelectorAll('.grid figure')) : [];
  var current = -1;
  var lastFocused = null;

  function show(i) {
    if (!figs.length) return;
    if (i < 0) i = figs.length - 1;
    if (i >= figs.length) i = 0;
    current = i;
    var pic = figs[i].querySelector('img');
    var caption = figs[i].querySelector('figcaption');
    img.src = pic.currentSrc || pic.src;
    img.alt = pic.alt;
    var first = caption ? caption.firstChild : null;
    cap.textContent = first ? first.textContent.trim() : pic.alt;
    var exifEl = caption ? caption.querySelector('small.exif') : null;
    if (exifEl && exifEl.textContent.trim()) {
      var span = document.createElement('span');
      span.className = 'exif';
      span.textContent = exifEl.textContent;
      cap.appendChild(span);
    }
  }

  function open(i) {
    lastFocused = document.activeElement;
    show(i);
    box.hidden = false;
    document.body.style.overflow = 'hidden';
    if (closeBtn) closeBtn.focus();
  }

  function close() {
    box.hidden = true;
    img.src = '';
    document.body.style.overflow = '';
    if (lastFocused && lastFocused.focus) lastFocused.focus();
  }

  if (box && img) {
    figs.forEach(function (fig, i) {
      fig.addEventListener('click', function (e) {
        // The caption title links to the canonical photo page; only clicks
        // elsewhere on the figure open the lightbox quick view.
        if (e.target.closest && e.target.closest('a')) return;
        open(i);
      });
      fig.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') {
          e.preventDefault();
          open(i);
        }
      });
    });

    // Close on backdrop click or the close button — not on the photo itself.
    box.addEventListener('click', function (e) {
      if (e.target === box) close();
    });
    if (closeBtn) closeBtn.addEventListener('click', close);
    document.addEventListener('keydown', function (e) {
      if (box.hidden) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowRight') show(current + 1);
      if (e.key === 'ArrowLeft') show(current - 1);
    });
  }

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
