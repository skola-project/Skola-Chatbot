const CACHE_NAME = 'skola-chatbot-v37';
const ASSETS = [
  './',
  './index.html',
  './app/',
  './app/index.html',
  './app/skola-chat.html',
  './news.html',
  './install.html',
  './settings.html',
  './ubuntu-font.css',
  './font/Ubuntu/Ubuntu-Light.ttf',
  './font/Ubuntu/Ubuntu-LightItalic.ttf',
  './font/Ubuntu/Ubuntu-Regular.ttf',
  './font/Ubuntu/Ubuntu-Medium.ttf',
  './font/Ubuntu/Ubuntu-Bold.ttf',
  './font/Ubuntu/Ubuntu-Italic.ttf',
  './font/Ubuntu/Ubuntu-MediumItalic.ttf',
  './font/Ubuntu/Ubuntu-BoldItalic.ttf',
  './site-theme.css',
  './site-theme.css?v=2',
  './downloads/skola-qyal-windows.zip',
  './downloads/skola-qyal-macos.zip',
  './downloads/skola-qyal-linux.zip',
  './terms.html',
  './privacy.html',
  './cookies.html',
  './404.html',
  './icon.png',
  './icon-pfp.png',
  './manifest.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return Promise.allSettled(ASSETS.map(url => cache.add(url)));
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => {
      return Promise.all(
        keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
      );
    })
  );
  self.clients.claim();
});

// Network-first for same-origin navigation & files, never intercept external AI API calls
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const reqUrl = new URL(event.request.url);
  if (reqUrl.origin !== self.location.origin) return;

  event.respondWith(
    fetch(event.request)
      .then((networkRes) => {
        if (networkRes && networkRes.ok) {
          const clone = networkRes.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        }
        return networkRes;
      })
      .catch(() => caches.match(event.request).then((cached) => cached || caches.match('./index.html')))
  );
});
