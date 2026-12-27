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

