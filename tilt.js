/* Touch motion (SPEC §11, Matt approved 2026-12-27): the hybrid for
   iPhone and iPad, where there is no hover. On touch-primary devices
   only (hover: none, pointer: coarse), the Work draw wall and the
   Selected Works grid gain a small control row. With motion permission,
   tilting the device steers an outlined look between frames in four
   directions and every landing fires the §8 flash; settling back to
   level flashes again; frames parallax a few pixels against the tilt.
   Without permission the look wanders to a neighbouring frame on its
   own, pausing while the visitor scrolls or taps. Taps keep their
   normal job (opening the photo) and are never hijacked. Desktop is
   untouched, and prefers-reduced-motion disables the whole system. */
(function () {
  if (!window.matchMedia) return;
  var touch = matchMedia('(hover: none) and (pointer: coarse)').matches;
  var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!touch || reduced) return;

  var controls = document.querySelector('[data-tilt-controls]');
  var grid = document.querySelector('[data-tilt]');
  if (!controls || !grid) return;
  var figs = Array.prototype.slice.call(grid.querySelectorAll('figure'));
  if (!figs.length) return;

  controls.hidden = false;
  document.body.classList.add('tilt-ready');

  var onBtn = controls.querySelector('[data-tilt-on]');
  var toggleBtn = controls.querySelector('[data-tilt-toggle]');
  var centreBtn = controls.querySelector('[data-tilt-centre]');
  var note = controls.querySelector('.tilt-note');

  var motionOn = true, tiltLive = false;
  var current = 0, lastFlash = 0, lastInteract = Date.now();
  var gridVisible = false;

  function cols() {
    var top = figs[0].offsetTop, n = 0;
    for (var i = 0; i < figs.length; i++) { if (figs[i].offsetTop === top) n++; else break; }
    return Math.max(1, n);
  }
  function setCurrent(i) {
    figs[current].classList.remove('tilt-current');
    current = Math.max(0, Math.min(figs.length - 1, i));
    figs[current].classList.add('tilt-current');
  }
  setCurrent(0);
  function flash(i) {
    var now = Date.now();
    if (now - lastFlash < 600) return;
    lastFlash = now;
    var img = figs[i].querySelector('img');
    if (!img) return;
    figs[i].classList.remove('go');
    void figs[i].offsetWidth;
    figs[i].classList.add('go');
  }
  figs.forEach(function (f) {
    var img = f.querySelector('img');
    if (img) img.addEventListener('animationend', function () { f.classList.remove('go'); });
  });

  ['touchstart', 'scroll', 'wheel'].forEach(function (ev) {
    window.addEventListener(ev, function () { lastInteract = Date.now(); }, { passive: true });
  });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      gridVisible = entries[0].isIntersecting;
    }, { threshold: 0.2 }).observe(grid);
  } else gridVisible = true;

  // Ambient fallback: the wandering look.
  setInterval(function () {
    if (!motionOn || tiltLive || !gridVisible || document.hidden) return;
    if (Date.now() - lastInteract < 15000) return;
    var C = cols(), c = current % C, r = Math.floor(current / C);
    var rows = Math.ceil(figs.length / C), opts = [];
    [[0, -1], [0, 1], [-1, 0], [1, 0]].forEach(function (d) {
      var nc = c + d[0], nr = r + d[1];
      if (nc >= 0 && nc < C && nr >= 0 && nr < rows) {
        var idx = nr * C + nc;
        if (idx < figs.length) opts.push(idx);
      }
    });
    if (opts.length) {
      var next = opts[Math.floor(Math.random() * opts.length)];
      setCurrent(next);
      flash(next);
    }
  }, 7000);

  // Tilt engine.
  var base = null, smG = null, smB = null, lastSensorAt = 0;
  var armX = true, armY = true, excursion = false, settleStart = 0, lastMoveAt = 0;
  var lastRX = 0, lastRY = 0;

  function drive(rx, ry) {
    lastRX = rx; lastRY = ry;
    grid.style.setProperty('--tx', Math.max(-5, Math.min(5, rx / 12 * 5)).toFixed(1) + 'px');
    grid.style.setProperty('--ty', Math.max(-5, Math.min(5, ry / 12 * 5)).toFixed(1) + 'px');
    var now = Date.now(), C = cols(), c = current % C, r = Math.floor(current / C);
    var rows = Math.ceil(figs.length / C);
    if (Math.abs(rx) > 8 || Math.abs(ry) > 8) excursion = true;
    if (armX && now - lastMoveAt > 380) {
      if (rx > 11 && c < C - 1) { setCurrent(current + 1); armX = false; lastMoveAt = now; flash(current); }
      else if (rx < -11 && c > 0) { setCurrent(current - 1); armX = false; lastMoveAt = now; flash(current); }
    }
    if (armY && now - lastMoveAt > 380) {
      if (ry > 11 && r < rows - 1) { setCurrent(current + C); armY = false; lastMoveAt = now; flash(current); }
      else if (ry < -11 && r > 0) { setCurrent(current - C); armY = false; lastMoveAt = now; flash(current); }
    }
    if (Math.abs(rx) < 8) armX = true;
    if (Math.abs(ry) < 8) armY = true;
    if (excursion && Math.abs(rx) < 2.5 && Math.abs(ry) < 2.5) {
      if (!settleStart) settleStart = now;
      if (now - settleStart > 300) { flash(current); excursion = false; settleStart = 0; }
      else setTimeout(function () { if (settleStart) drive(lastRX, lastRY); }, 110);
    } else settleStart = 0;
  }

  window.addEventListener('deviceorientation', function (e) {
    if (e.beta === null || e.gamma === null) return;
    lastSensorAt = Date.now();
    if (smG === null) { smG = e.gamma; smB = e.beta; }
    smG = smG * 0.8 + e.gamma * 0.2;
    smB = smB * 0.8 + e.beta * 0.2;
    if (!base || !tiltLive || !motionOn) return;
    var rx = smG - base.g, ry = smB - base.b;
    var ang = (screen.orientation && screen.orientation.angle) || 0;
    if (Math.abs(ang) === 90) { var t = rx; rx = ry * (ang > 0 ? 1 : -1); ry = -t * (ang > 0 ? 1 : -1); }
    drive(rx, ry);
  });

  onBtn.addEventListener('click', function () {
    function grant() {
      base = { g: smG || 0, b: smB || 0 };
      setTimeout(function () {
        if (Date.now() - lastSensorAt > 2500) {
          note.textContent = 'Motion did not answer on this device. The wall will still wander on its own.';
          onBtn.disabled = true;
        } else {
          tiltLive = true;
          note.textContent = 'Motion is live. Tilt to steer the outline, settle back to level to flash. This pose is level.';
          flash(current);
        }
      }, 700);
    }
    if (typeof DeviceOrientationEvent !== 'undefined' &&
        typeof DeviceOrientationEvent.requestPermission === 'function') {
      var p1 = DeviceOrientationEvent.requestPermission();
      var p2 = (typeof DeviceMotionEvent !== 'undefined' &&
                typeof DeviceMotionEvent.requestPermission === 'function')
        ? DeviceMotionEvent.requestPermission() : Promise.resolve('granted');
      Promise.all([p1, p2]).then(function (res) {
        if (res[0] === 'granted') grant();
        else note.textContent = 'Motion is off. The wall will still wander on its own, and tapping a photo works as always.';
      }).catch(function () {
        note.textContent = 'Motion is unavailable here. The wall will still wander on its own.';
      });
    } else if ('DeviceOrientationEvent' in window) {
      grant();
    } else {
      note.textContent = 'This device has no motion sensors. The wall will still wander on its own.';
    }
  });

  toggleBtn.addEventListener('click', function () {
    motionOn = !motionOn;
    toggleBtn.textContent = motionOn ? 'Motion on' : 'Motion off';
    toggleBtn.setAttribute('aria-pressed', String(motionOn));
    if (!motionOn) {
      grid.style.setProperty('--tx', '0px');
      grid.style.setProperty('--ty', '0px');
      figs[current].classList.remove('tilt-current');
    } else {
      figs[current].classList.add('tilt-current');
    }
  });

  centreBtn.addEventListener('click', function () {
    if (smG !== null) {
      base = { g: smG, b: smB };
      if (tiltLive) note.textContent = 'Re-centred. This pose is level now.';
    }
  });
})();
