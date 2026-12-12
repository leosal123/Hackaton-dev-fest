/* GemMype · Service worker del panel: la página y sus librerías siguen abriendo sin conexión.
   Red primero (siempre lo más reciente) y, si no hay red, la última copia guardada.
   Los datos del negocio (/api/…) NUNCA se guardan aquí: el panel los conserva solo en la pestaña. */
const VERSION = 'gemmype-panel-v2';
const PRECACHE = ['/panel.html', '/panel.js', '/vendor/react.production.min.js', '/vendor/react-dom.production.min.js', '/vendor/htm.umd.js'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((claves) => Promise.all(claves.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api/') || url.pathname.startsWith('/webhook/')) return;
  e.respondWith(
    fetch(e.request)
      .then((r) => {
        if (r.ok) {
          const copia = r.clone();
          caches.open(VERSION).then((c) => c.put(e.request, copia));
        }
        return r;
      })
      .catch(() => caches.match(e.request))
  );
});
