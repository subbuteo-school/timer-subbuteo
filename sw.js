/* Service worker del TIMER Subbuteo School: l'app funziona anche senza connessione.
   Quando cambi index.html, aumenta il numero di VERSIONE così i telefoni scaricano la nuova. */
const VERSIONE = 'timer-v1';
const FILE = ['./', './index.html', './manifest.json',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png', './icons/apple-touch-icon.png'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSIONE).then((c) => c.addAll(FILE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((k) => Promise.all(k.filter((n) => n !== VERSIONE).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // Pagina: prima la rete (per avere l'ultima versione), se manca la connessione si usa la copia salvata
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then((r) => {
      const copia = r.clone(); caches.open(VERSIONE).then((c) => c.put('./index.html', copia)); return r;
    }).catch(() => caches.match('./index.html')));
    return;
  }

  // Caratteri di Google Fonts: si salvano la prima volta e poi funzionano offline
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    e.respondWith(caches.open(VERSIONE).then((c) => c.match(req).then((salvato) => {
      const rete = fetch(req).then((r) => { if (r.ok || r.type === 'opaque') c.put(req, r.clone()); return r; }).catch(() => salvato);
      return salvato || rete;
    })));
    return;
  }

  // Altri file dell'app: prima la copia salvata, altrimenti la rete
  if (url.origin === location.origin) {
    e.respondWith(caches.match(req).then((salvato) => salvato || fetch(req)));
  }
});
