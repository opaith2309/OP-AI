/* Minimal service worker. It never caches, so it can never serve stale files after a deploy.
   Bump VERSION to force every browser to install this file again. */
const VERSION = 'v2';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
