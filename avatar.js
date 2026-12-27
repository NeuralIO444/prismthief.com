// Prism Thief — the About page avatar: eyes that follow the pointer,
// a wink on click, and a blink at random intervals (Matt, 2026-12-27).
//
// The face is layered: a pupil-less base image (images/avatar-eyes.*),
// two pupil elements that slide inside the lenses, and two full-face
// shade frames (images/avatar-blink.jpg, images/avatar-wink.jpg) that
// swap in for a blink or a wink. Pupil travel is capped as a fraction
// of the face's size, so the pupils can never cross the glasses frames.
//
// With prefers-reduced-motion the follow, blink, and idle glance stay
// off; the click wink remains, since the visitor asked for it directly.
(function () {
  var face = document.querySelector('.avatar-face');
  if (!face) return;
  var pupils = face.querySelectorAll('.avatar-pupil');
  if (!pupils.length) return;
  var reduced = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var busy = false;
  var lastPointer = 0;

  function setPupils(fx, fy) {
    var w = face.clientWidth;
    var x = (fx * w).toFixed(1) + 'px';
    var y = (fy * w).toFixed(1) + 'px';
    for (var i = 0; i < pupils.length; i++) {
      pupils[i].style.transform =
        'translate(-50%, -50%) translate(' + x + ', ' + y + ')';
    }
  }

  function shade(cls, ms) {
    if (busy) return;
    busy = true;
    face.classList.add(cls);
    setTimeout(function () {
      face.classList.remove(cls);
      busy = false;
    }, ms);
  }

  face.addEventListener('click', function () { shade('wink-on', 300); });

  if (reduced) return;

  document.addEventListener('pointermove', function (e) {
    lastPointer = Date.now();
    var r = face.getBoundingClientRect();
    var dx = e.clientX - (r.left + r.width / 2);
    var dy = e.clientY - (r.top + r.height / 2);
    var dist = Math.sqrt(dx * dx + dy * dy) || 1;
    var mag = Math.min(dist / 260, 1);
    setPupils((dx / dist) * 0.042 * mag, (dy / dist) * 0.028 * mag);
  });

  (function blinkLoop() {
    setTimeout(function () {
      if (!document.hidden) shade('blink-on', 180);
      blinkLoop();
    }, 2500 + Math.random() * 3500);
  })();

  // Idle glance: with no pointer steering, he looks left, centre,
  // right, centre — the sequence that carries the effect on touch
  // devices, where there is no pointer to follow.
  var glance = [[-0.04, 0], [0, 0], [0.04, 0], [0, 0]];
  setInterval(function () {
    if (Date.now() - lastPointer < 6000 || busy || document.hidden) return;
    var i = 0;
    (function step() {
      if (i >= glance.length) return;
      setPupils(glance[i][0], glance[i][1]);
      i++;
      setTimeout(step, 850);
    })();
  }, 7000);
})();
