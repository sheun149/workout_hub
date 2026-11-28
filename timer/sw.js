/* 아침 순환운동 타이머 · 오프라인 캐시 (v5 · 3D 클레이 애니메이션 WebP + 실제 MP3) */
const VERSION = 'lymph-timer-v5';
const CORE = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
  './anim/step-01.webp',
  './anim/step-02.webp',
  './anim/step-03.webp',
  './anim/step-04.webp',
  './anim/step-05.webp',
  './anim/step-06.webp',
  './anim/step-07.webp',
  './anim/step-01.png',
  './anim/step-02.png',
  './anim/step-03.png',
  './anim/step-04.png',
  './anim/step-05.png',
  './anim/step-06.png',
  './anim/step-07.png'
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
