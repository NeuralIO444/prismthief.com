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

