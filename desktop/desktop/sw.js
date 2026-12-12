const CACHE = 'hse-dabaa-desktop-v1';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'desktop.css', 'desktop.js',
  'assets/logo-dark-PBSMFZYN.png', 'assets/logo-mark-VENZY6O4.png', 'assets/logo-watanya-color-CMAUDPGE.png', 'assets/logo-watanya-color-OSLFVBBP.png', 'assets/logo-white-2LZDOJWB.png', 'assets/logo-word-PJDNB6HT.png', 'assets/obs-logo.jpg', 'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png',
  'file-37c258e0.docx', 'file-070c81b7.docx', 'file-b607335a.docx',
  'file-e5a93fe2.docx', 'file-4c4ac195.docx', 'file-6cad8f59.docx',
  'file-c13e3d97.docx', 'file-f8150df9.docx', 'file-ba7fbfce.docx',
  'file-47214759.docx', 'file-335c3fe7.docx', 'file-6bbc30c2.docx', 'file-ppe.docx'];

const OK = (res) => !!res && res.ok && res.type !== 'opaque';
self.addEventListener('install', (e) => {
  // كل ملف لوحده: ملف واحد ناقص مايمنعش التثبيت (addAll كانت بتفشل كلها)
  e.waitUntil(caches.open(CACHE)
    .then((c) => Promise.all(CORE.map((u) => c.add(u).catch(() => {}))))
    .then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  const u = new URL(e.request.url);
  if (u.origin !== location.origin) return;
  const isAsset = /\.(js|css)$/.test(u.pathname);
  const shell = e.request.mode === 'navigate' || isAsset || u.pathname.endsWith('/') || /\/index\.html$/.test(u.pathname);
  if (shell) {
    e.respondWith((async () => {
      try {
        const res = await fetch(e.request);
        if (OK(res)) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy)).catch(() => {});
          return res;
        }
        // أي إصدار قديم موجود في الكاش أحسن من شاشة فاضية: لو النسخة الجديدة
        // لسه ماوصلتش للسيرفر (404) نرجّع الملف القديم اللي متكاش بنفس الاسم
        const hit = await caches.match(e.request) || await caches.match(e.request, { ignoreSearch: true });
        return hit || res;
      } catch (err) {
        const hit = await caches.match(e.request) || await caches.match(e.request, { ignoreSearch: true });
        if (hit) return hit;
        if (e.request.mode === 'navigate') {
          const idx = await caches.match('index.html') || await caches.match('index.html', { ignoreSearch: true });
          if (idx) return idx;
        }
        return new Response('', { status: 503, statusText: 'offline' });
      }
    })());
    return;
  }
  e.respondWith((async () => {
    const hit = await caches.match(e.request);
    if (hit) return hit;
    try {
      const res = await fetch(e.request);
      if (OK(res)) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy)).catch(() => {});
      }
      return res;
    } catch (err) {
      return new Response('', { status: 503, statusText: 'offline' });
    }
  })());
});
