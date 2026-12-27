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

