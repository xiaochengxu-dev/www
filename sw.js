/* 小程应用中心 Service Worker
 *
 * 版本行由发布流水线改写（webhook/projects/lib/inject-build-id.sh）：
 * 每次发布 `const VERSION` 都变 → 缓存名跟着变 → activate 时旧缓存整体清掉。
 * 这一行必须在行首、且保持 `const VERSION = "...";` 的写法，注入器按它 sed。
 *
 * 策略（门户本身很小，重点是「别让用户停在旧页面」）：
 *   - 导航请求：network-first（断网回缓存，再回兜底页）
 *   - 同源静态资源：stale-while-revalidate（秒开 + 后台换新）
 *   - /build.json：完全不拦（前端靠它判断有没有新版）
 *   - 跨域（各应用站、GitHub 等）：一律不拦
 */
const VERSION = "__BUILD_ID__";
const CACHE = "xcx-www-" + VERSION;
const OFFLINE_FALLBACK = "./404.html";

// 预缓存只放「壳」：资源都带 ?v=<build-id>，缓存名已经按版本隔离，不必预取。
const PRECACHE = [
  "./",
  "./manifest.webmanifest",
  "./favicon.ico"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      // 单个文件拿不到不影响安装：壳能起、页面能开就够用
      return cache.addAll(PRECACHE).catch(function () {});
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        if (key !== CACHE && key.indexOf("xcx-www-") === 0) return caches.delete(key);
        return Promise.resolve(false);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener("message", function (event) {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});

function networkFirst(request) {
  return fetch(request).then(function (response) {
    if (response && response.ok) {
      const copy = response.clone();
      caches.open(CACHE).then(function (cache) { cache.put(request, copy); }).catch(function () {});
    }
    return response;
  }).catch(function () {
    return caches.match(request).then(function (hit) {
      if (hit) return hit;
      return caches.match("./", { ignoreSearch: true });
    }).then(function (hit) {
      if (hit) return hit;
      return caches.match(OFFLINE_FALLBACK);
    }).then(function (hit) {
      if (hit) return hit;
      return new Response(
        "<!doctype html><meta charset=\"utf-8\"><title>离线</title>" +
        "<body style=\"font-family:system-ui;padding:40px;text-align:center\">" +
        "<h1>离线</h1><p>当前网络不可用，联网后重试。</p>",
        { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
      );
    });
  });
}

function staleWhileRevalidate(request) {
  return caches.open(CACHE).then(function (cache) {
    return cache.match(request).then(function (hit) {
      const network = fetch(request).then(function (response) {
        if (response && response.ok) cache.put(request, response.clone()).catch(function () {});
        return response;
      }).catch(function () { return hit; });
      return hit || network;
    });
  });
}

self.addEventListener("fetch", function (event) {
  const request = event.request;
  if (request.method !== "GET") return;

  let url;
  try {
    url = new URL(request.url);
  } catch (e) {
    return;
  }
  if (url.origin !== self.location.origin) return;      // 跨域不拦
  if (url.pathname === "/build.json") return;            // 版本探针永远走网络

  if (request.mode === "navigate") {
    event.respondWith(networkFirst(request));
    return;
  }
  if (/\.(?:css|js|mjs|png|svg|ico|webmanifest|jpe?g|webp|woff2?)$/i.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(request));
  }
});
