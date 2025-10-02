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
  
  event.waitUntil(
    caches.keys()
      .then(cacheNames => {
        return Promise.all(
          cacheNames.map(cacheName => {
            if (cacheName !== STATIC_CACHE && cacheName !== DYNAMIC_CACHE) {
              console.log('Service Worker: Deleting old cache:', cacheName);
              return caches.delete(cacheName);
            }
          })
        );
      })
      .then(() => {
        console.log('Service Worker: Activated successfully');
        return self.clients.claim();
      })
  );
});

// ==========================================
// Fetch Event - Handle Requests
// ==========================================
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  
  // Handle different types of requests
  if (request.method === 'GET') {
    if (isStaticFile(request.url)) {
      // Static files - Cache first strategy
      event.respondWith(cacheFirstStrategy(request));
    } else if (isAPIRequest(request.url)) {
      // API requests - Network first with cache fallback
      event.respondWith(networkFirstStrategy(request));
    } else {
      // Other requests - Network first
      event.respondWith(networkFirstStrategy(request));
    }
  } else if (request.method === 'POST' || request.method === 'PUT' || request.method === 'DELETE') {
    // Handle write operations
    event.respondWith(handleWriteOperation(request));
  }
});

// ==========================================
// Caching Strategies
// ==========================================

// Cache First Strategy (for static files)
async function cacheFirstStrategy(request) {
  try {
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    const networkResponse = await fetch(request);
    if (networkResponse.ok) {
      const cache = await caches.open(STATIC_CACHE);
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    console.error('Cache first strategy failed:', error);
    return new Response('Offline - Resource not available', { status: 503 });
  }
}

// Network First Strategy (for API and dynamic content)
async function networkFirstStrategy(request) {
  try {
    const networkResponse = await fetch(request);
    
    if (networkResponse.ok && request.method === 'GET') {
      const cache = await caches.open(DYNAMIC_CACHE);
      cache.put(request, networkResponse.clone());
    }
    
    return networkResponse;
  } catch (error) {
    console.log('Network failed, trying cache:', error);
    
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
      return cachedResponse;
    }
    
    // Return offline page for navigation requests
    if (request.mode === 'navigate') {
      return caches.match('/index.html');
    }
    
    return new Response(JSON.stringify({
      error: 'Offline',
      message: 'No network connection and no cached version available'
    }), {
      status: 503,
      headers: { 'Content-Type': 'application/json' }
    });
  }
}

// Handle Write Operations (POST, PUT, DELETE)
async function handleWriteOperation(request) {
  try {
    const response = await fetch(request);
    
    if (response.ok) {
      // Clear relevant caches after successful write operations
      await clearDynamicCache();
    }
    
    return response;
  } catch (error) {
    console.error('Write operation failed:', error);
    
    // Store failed requests for retry when online
    await storeFailedRequest(request);
    
    return new Response(JSON.stringify({
      error: 'Offline',
      message: 'Operation queued for when connection is restored'
    }), {
      status: 202,
      headers: { 'Content-Type': 'application/json' }
    });
  }
}

// ==========================================
// Background Sync - Retry Failed Requests
// ==========================================
self.addEventListener('sync', (event) => {
  if (event.tag === 'retry-failed-requests') {
    event.waitUntil(retryFailedRequests());
  }
});

async function retryFailedRequests() {
  try {
    const db = await openIndexedDB();
    const failedRequests = await getFailedRequests(db);
    
    for (const requestData of failedRequests) {
      try {
        const request = new Request(requestData.url, {
          method: requestData.method,
          headers: requestData.headers,
          body: requestData.body
        });
        
        const response = await fetch(request);
        
        if (response.ok) {
          // Remove successful request from queue
          await removeFailedRequest(db, requestData.id);
          
          // Notify clients about successful sync
          const clients = await self.clients.matchAll();
          clients.forEach(client => {
            client.postMessage({
              type: 'SYNC_SUCCESS',
              data: requestData
            });
          });
        }
      } catch (error) {
        console.error('Failed to retry request:', error);
      }
    }
  } catch (error) {
    console.error('Background sync failed:', error);
  }
}

// ==========================================
// Utility Functions
// ==========================================

function isStaticFile(url) {
  return url.includes('.css') || 
         url.includes('.js') || 
         url.includes('.html') || 
         url.includes('.png') || 
         url.includes('.jpg') || 
         url.includes('.svg') ||
         url.includes('.ico');
}

function isAPIRequest(url) {
  return url.includes('/api/');
}

async function clearDynamicCache() {
  const cache = await caches.open(DYNAMIC_CACHE);
  const keys = await cache.keys();
  return Promise.all(keys.map(key => cache.delete(key)));
}

async function storeFailedRequest(request) {
  try {
    const requestData = {
      id: Date.now(),
      url: request.url,
      method: request.method,
      headers: Object.fromEntries(request.headers.entries()),
      body: request.method !== 'GET' ? await request.text() : null,
      timestamp: Date.now()
    };
    
    const db = await openIndexedDB();
    const transaction = db.transaction(['failed_requests'], 'readwrite');
    const store = transaction.objectStore('failed_requests');
    await store.add(requestData);
    
    // Register for background sync
    await self.registration.sync.register('retry-failed-requests');
  } catch (error) {
    console.error('Failed to store failed request:', error);
  }
}

// IndexedDB helpers
function openIndexedDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('MovieCatalogDB', 1);
    
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
    
    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains('failed_requests')) {
        db.createObjectStore('failed_requests', { keyPath: 'id' });
      }
    };
  });
}

function getFailedRequests(db) {
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(['failed_requests'], 'readonly');
    const store = transaction.objectStore('failed_requests');
    const request = store.getAll();
    
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  });
}

function removeFailedRequest(db, id) {
  return new Promise((resolve, reject) => {
    const transaction = db.transaction(['failed_requests'], 'readwrite');
    const store = transaction.objectStore('failed_requests');
    const request = store.delete(id);
    
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve();
  });
}

// ==========================================
// Push Notifications (if implemented)
// ==========================================
self.addEventListener('push', (event) => {
  const options = {
    body: event.data ? event.data.text() : 'New movie added to catalog!',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/badge-72x72.png',
    tag: 'movie-catalog',
    actions: [
      {
        action: 'view',
        title: 'View Movies',
        icon: '/icons/view-icon.png'
      },
      {
        action: 'close',
        title: 'Close',
        icon: '/icons/close-icon.png'
      }
    ]
  };
  
  event.waitUntil(
    self.registration.showNotification('Movie Catalog', options)
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  
  if (event.action === 'view') {
    event.waitUntil(
      clients.openWindow('/')
    );
  }
});

// ==========================================
// Periodic Background Sync (if supported)
// ==========================================
self.addEventListener('periodicsync', (event) => {
  if (event.tag === 'sync-movies') {
    event.waitUntil(syncMoviesData());
  }
});

async function syncMoviesData() {
  try {
    // Sync latest movies data
    const response = await fetch('/api/movies?limit=10&sortBy=created_at&sortOrder=DESC');
    if (response.ok) {
      const cache = await caches.open(DYNAMIC_CACHE);
      cache.put('/api/movies', response.clone());
    }
  } catch (error) {
    console.error('Periodic sync failed:', error);
  }
}

console.log('Service Worker: Loaded successfully');