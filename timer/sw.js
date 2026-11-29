/* 아침 순환운동 타이머 · 오프라인 캐시 (v6 · 정적 일러스트 + 실제 MP3) */
const VERSION = 'lymph-timer-v6';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  './images/01-bounce.webp',
  './images/02-tiptoe-reach.webp',
  './images/03-arm-swing.webp',
  './images/04-torso-twist.webp',
  './images/05-golf-swing.webp',
  './images/06-wide-squat.webp',
  './images/07-hip-sway.webp',
  './images/01-bounce.png',
  './images/02-tiptoe-reach.png',
  './images/03-arm-swing.png',
  './images/04-torso-twist.png',
  './images/05-golf-swing.png',
  './images/06-wide-squat.png',
  './images/07-hip-sway.png'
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
        if (res.ok && /\.(mp3|png|webp|json|html)$/.test(url.pathname)) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy));
        }
        return res;
      });
    })
  );
});
