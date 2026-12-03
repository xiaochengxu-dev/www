/* 小程应用中心 Service Worker
 *
 * 版本行由发布流水线改写（webhook/projects/lib/inject-build-id.sh）：
 * 每次发布 `const VERSION` 都变 → 缓存名跟着变 → activate 时旧缓存整体清掉。
 * 这一行必须在行首、且保持 `const VERSION = "...";` 的写法，注入器按它 sed。
 *
 * 策略（与 markdown-editor / netdisk 等站点保持一致）：
 *   导航 HTML      缓存优先 + 后台换新：命中就秒回，同时后台取新 HTML 写回缓存；
 *                  没命中（本版本第一次打开）才等网络，上限 4s
 *   css/js/图片    缓存优先：资源都带 ?v=<build-id>，同一版本内字节不会变，
 *                  回源只能拿 304，白花一次往返
 *   /build.json    不拦：版本探针，assets/pwa.js 靠它发现新版并刷新
 *   /sw.js         不拦：更新交给浏览器
 *   跨域            不拦
 *
 * 为什么导航不是「网络优先」：那等于每次打开都先交一次完整往返，用户装了 PWA
 * 还是要等。页面新鲜度由 build-id 探针独立保证（pwa.js 每 60s + 回到前台比对），
 * 所以导航可以先把手上这版画出来。
 */
const VERSION = "__BUILD_ID__";

const CACHE_PREFIX = "xcx-www-";
const CACHE = CACHE_PREFIX + VERSION;
/* 本版本第一次打开时「等网络」的上限：超了就先给缓存/离线页，别无限转圈 */
const NAV_TIMEOUT = 4000;

/* 预缓存：壳 + 首屏资源。资源 URL 带 ?v=<build-id>，所以每个版本各存一份。 */
const SHELL = [
  "./",
  "./assets/site.css?v=" + VERSION,
  "./assets/site.js?v=" + VERSION,
  "./assets/pwa.js?v=" + VERSION,
  "./manifest.webmanifest",
  "./favicon.ico"
];

const ASSET_RE = /\.(?:css|js|mjs|png|svg|ico|webmanifest|jpe?g|webp|woff2?)$/i;

self.addEventListener("install", function (event) {
  event.waitUntil((async function () {
    const cache = await caches.open(CACHE);
    for (const url of SHELL) {
      try {
        // no-cache = 带条件请求：同一版本重装时没变的文件回 304，不重下
        const res = await fetch(new Request(url, { cache: "no-cache" }));
        if (res && res.ok) await cache.put(url, res);
      } catch (err) {
        /* 单个文件失败不阻断安装：宁可少一个图标，也不要整站没有 SW */
      }
    }
    // 立即接管：新版本上线后不必等用户关掉所有标签页
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", function (event) {
  event.waitUntil((async function () {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter(function (key) { return key.indexOf(CACHE_PREFIX) === 0 && key !== CACHE; })
      .map(function (key) { return caches.delete(key); }));
    await self.clients.claim();
  })());
});

self.addEventListener("message", function (event) {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});

function delay(ms) {
  return new Promise(function (resolve) { setTimeout(function () { resolve(null); }, ms); });
}

/* waitUntil 只在事件存活期内可调用，放在 await 之后可能已经过了窗口。
 * 后台换新失败最多丢掉一次预热，绝不能让异常冒泡影响本次响应。 */
function extendLife(event, promise) {
  try {
    event.waitUntil(promise);
  } catch (err) {
    /* 事件已结束：忽略 */
  }
}

/* 页面键去掉查询串：?nocache=1 这类只是参数，不该各存一份 HTML */
function pageKey(url) {
  return url.origin + url.pathname;
}

/* 取一份新 HTML 写回缓存；超时/失败返回 null（由调用方决定回退到缓存还是离线页） */
async function refreshShell(cache, request, key, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(function () { controller.abort(); }, timeoutMs);
  try {
    const res = await fetch(request, { signal: controller.signal, cache: "no-cache" });
    if (res && res.ok) await cache.put(key, res.clone());
    return res;
  } catch (err) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

async function handleNavigate(event) {
  const request = event.request;
  const url = new URL(request.url);
  const key = pageKey(url);
  const cache = await caches.open(CACHE);
  const cached = (await cache.match(key)) || (await cache.match(request, { ignoreSearch: true }));

  const refresh = refreshShell(cache, request, key, 20000);

  if (cached) {
    // 后台换新不能随响应结束而中断
    extendLife(event, refresh);
    return cached;
  }

  // 本版本第一次打开：等网络，最多 NAV_TIMEOUT
  const fresh = await Promise.race([refresh, delay(NAV_TIMEOUT)]);
  if (fresh) return fresh;

  extendLife(event, refresh);
  const shell = await cache.match("./");
  if (shell) return shell;
  return offlinePage();
}

async function handleAsset(event) {
  const request = event.request;
  const cache = await caches.open(CACHE);
  let hit = await cache.match(request);
  if (!hit) hit = await cache.match(request, { ignoreSearch: true });
  if (hit) return hit;

  try {
    const res = await fetch(request);
    if (res && res.ok && res.type === "basic") await cache.put(request, res.clone());
    return res;
  } catch (err) {
    return new Response("离线且没有缓存：" + new URL(request.url).pathname, {
      status: 504,
      headers: { "Content-Type": "text/plain; charset=utf-8" }
    });
  }
}

function offlinePage() {
  return new Response(
    "<!doctype html><html lang=\"zh-CN\"><meta charset=\"utf-8\">" +
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">" +
    "<title>离线 · 小程应用中心</title>" +
    "<body style=\"font-family:system-ui,-apple-system,sans-serif;background:#0B0C0E;color:#e8e8ea;" +
    "display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0\">" +
    "<div style=\"text-align:center;padding:24px\"><h1 style=\"font-size:22px\">现在离线</h1>" +
    "<p style=\"color:#9aa0aa;font-size:14px\">网络恢复后刷新即可。应用本身是远程 PWA，" +
    "断网时打不开属正常。</p></div></body></html>",
    { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }
  );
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
  if (url.origin !== self.location.origin) return;   // 跨域（应用站、GitHub）不拦
  if (url.pathname === "/sw.js") return;             // 更新交给浏览器
  if (url.pathname === "/build.json") return;        // 版本探针必须每次打到网络

  if (request.mode === "navigate") {
    event.respondWith(handleNavigate(event));
    return;
  }
  if (ASSET_RE.test(url.pathname)) {
    event.respondWith(handleAsset(event));
  }
});
