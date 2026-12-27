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

