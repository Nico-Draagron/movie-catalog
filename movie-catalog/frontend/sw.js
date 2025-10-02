// ==========================================
// Service Worker for Movie Catalog PWA - DISABLED FOR DEBUG
// ==========================================

console.log('Service Worker: DISABLED - No caching, no interception');

// Immediately unregister this service worker
self.addEventListener('install', (event) => {
  console.log('Service Worker: Auto-unregistering...');
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  console.log('Service Worker: Auto-deactivating...');
  
  event.waitUntil(
    caches.keys().then(cacheNames => {
      return Promise.all(
        cacheNames.map(cacheName => {
          console.log('Service Worker: Deleting cache:', cacheName);
          return caches.delete(cacheName);
        })
      );
    }).then(() => {
      console.log('Service Worker: All caches cleared');
      return self.registration.unregister();
    })
  );
});

// DO NOT INTERCEPT ANY REQUESTS - Let them pass through
self.addEventListener('fetch', (event) => {
  // Let all requests pass through without interference
  return;
});