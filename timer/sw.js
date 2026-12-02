/* 아침 순환운동 타이머 · 오프라인 캐시 (v12 · 13동작 + 루틴 선택/드래그 편집) */
const VERSION = 'lymph-timer-v12';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './icon-maskable-512.png',
  './images/01-hop.webp',
  './images/02-body-wave.webp',
  './images/03-arm-swing.webp',
  './images/04-trunk-twist.webp',
  './images/05-high-twist.webp',
  './images/06-golf-swing.webp',
  './images/07-march.webp',
  './images/08-plie.webp',
  './images/09-punches.webp',
  './images/10-kicks.webp',
  './images/11-curtsey.webp',
  './images/12-good-morning-squat.webp',
  './images/13-side-push.webp',
  './audio/sfx-bell.wav',
  './audio/dance-pop.mp3',
  './audio/party-beat.mp3'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(VERSION).then((c) => c.addAll(CORE)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put('./index.html', copy));
          return res;
        })
        .catch(() => caches.match('./index.html').then((r) => r || caches.match('./')))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res.ok && /\.(mp3|wav|png|webp|json|html)$/.test(url.pathname)) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy));
        }
        return res;
      });
    })
  );
});
