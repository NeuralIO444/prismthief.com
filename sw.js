/* Prism Thief service worker — offline cache.
   Pages: network first, cache fallback. Images: cache first (they are
   content-addressed by name and change rarely). VERSION is a hash of
   everything the worker can serve (tools/make_manifest.py, issue #37),
   restamped on every manifest regeneration — a new stamp retires the
   old cache. */
const VERSION = 'prismthief-fa010fd5b0';
const CORE = ['./', 'index.html', 'selected.html', 'presets.html', 'licensing.html', 'los-angeles.html', 'exhibitions.html', 'merch.html', 'about.html', 'now.html', 'built.html', 'press.html', 'walls.html', 'built.html', 'wall-2026-12.html', 'styles.css', 'script.js', 'contact.js', 'manifest.webmanifest'];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(VERSION).then(cache => cache.addAll(CORE)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin) return;

  if (url.pathname.includes('/images/')) {
    event.respondWith(
      caches.match(event.request).then(hit => hit || fetch(event.request).then(res => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then(cache => cache.put(event.request, copy));
        }
        return res;
      }))
    );
  } else {
    event.respondWith(
      fetch(event.request).then(res => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then(cache => cache.put(event.request, copy));
        }
        return res;
      }).catch(() => caches.match(event.request))
    );
  }
});
