/* Clockenflap 2026 app - Service Worker
 * 方針: アプリ本体(同一オリジン)は「キャッシュ優先 + 裏で更新」。
 *       天気・為替など外部APIはここでは扱わない（アプリ側で最終値をlocalStorageに保存）。
 * ファイルを更新して公開したら VER の数字を上げると、確実に古いキャッシュが破棄されます。 */
const VER = "cf26-v2";
const CORE = [
const VER = "cf26-v20";
  "./index.html",
  "./manifest.webmanifest",
  "./venue-map.webp",
  "./spotify-data.js",
  "./lib/leaflet/leaflet.js",
  "./lib/leaflet/leaflet.css",
  "./lib/leaflet/images/layers.png",
  "./lib/leaflet/images/layers-2x.png",
  "./lib/leaflet/images/marker-icon.png",
  "./lib/leaflet/images/marker-icon-2x.png",
  "./lib/leaflet/images/marker-shadow.png",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png",
  "./icons/apple-touch-icon.png"
];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VER).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== VER).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

const keyOf = url => url.origin + url.pathname;   // ?tab=map などのクエリは無視して同じキャッシュを使う

async function notifyIfChanged(oldRes, newRes) {
  const a = oldRes.headers.get("etag") || oldRes.headers.get("last-modified");
  const b = newRes.headers.get("etag") || newRes.headers.get("last-modified");
  if (a && b && a !== b) {
    const cs = await self.clients.matchAll();
    cs.forEach(c => c.postMessage("updated"));
  }
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;   // 外部は素通し
  const key = keyOf(url);

  e.respondWith((async () => {
    const cache = await caches.open(VER);
    const hit = await cache.match(key);
    const refresh = fetch(req).then(async r => {
      if (r && r.ok) {
        if (hit) await notifyIfChanged(hit, r);
        await cache.put(key, r.clone());
      }
      return r;
    });
    if (hit) { e.waitUntil(refresh.catch(() => {})); return hit; }
    try { return await refresh; }
    catch (err) {
      if (req.mode === "navigate") { const idx = await cache.match("./index.html"); if (idx) return idx; }
      return new Response("offline", { status: 503, statusText: "offline" });
    }
  })());
});
