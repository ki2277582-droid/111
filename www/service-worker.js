// 111 — Service Worker：离线缓存核心资源
const CACHE = '111-v2';
const ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE).then(c => c.addAll(ASSETS).catch(() => {})).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

// 离线优先：缓存命中直接返回；网络失败回退缓存。
// DeepSeek API 请求（https://api.deepseek.com）永远走网络，不缓存。
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (url.origin === 'https://api.deepseek.com') return; // 不拦截 AI 请求
  if (e.request.method !== 'GET') return;

  e.respondWith(
    caches.match(e.request).then(cached => {
      const net = fetch(e.request).then(r => {
        if (r && r.status === 200 && url.origin === location.origin) {
          const clone = r.clone();
          caches.open(CACHE).then(c => c.put(e.request, clone)).catch(() => {});
        }
        return r;
      }).catch(() => cached || caches.match('./index.html'));
      return cached || net;
    })
  );
});
