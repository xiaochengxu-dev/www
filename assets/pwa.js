/* 小程应用中心：PWA 注册 + 发布后自动换版
 *
 * 两条独立的换版通道，任何一条生效就够：
 *   1. Service Worker：新 worker 接管（controllerchange）→ 刷新
 *   2. build-id：页面 <meta name="build-id"> vs /build.json 不一致 → 刷新
 * 第二条在还没装上 SW、或 SW 被浏览器禁用时仍然有效。
 *
 * 每个 build 只自动刷一次（localStorage 记账），避免刷新循环。
 */
(function () {
  "use strict";

  var POLL_MS = 60000;
  var RELOAD_KEY = "xcx:reload-for:";
  var reloading = false;

  function reloadNow() {
    if (reloading) return;
    reloading = true;
    window.location.reload();
  }

  function pageBuildId() {
    var meta = document.querySelector('meta[name="build-id"]');
    var id = meta && (meta.getAttribute("content") || "");
    if (!id || id.indexOf("__") === 0) return "";   // 占位符 = 本地开发/未注入
    return id;
  }

  /* ---------------- 1. Service Worker ---------------- */

  if ("serviceWorker" in navigator && window.isSecureContext) {
    // 首次安装也会触发 controllerchange，但那次不该白刷一遍页面
    var hadController = !!navigator.serviceWorker.controller;

    navigator.serviceWorker.addEventListener("controllerchange", function () {
      if (!hadController) {
        hadController = true;
        return;
      }
      reloadNow();
    });

    navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" })
      .then(function (reg) {
        function takeOver() {
          if (reg.waiting) reg.waiting.postMessage({ type: "SKIP_WAITING" });
        }
        takeOver();
        reg.addEventListener("updatefound", function () {
          var installing = reg.installing;
          if (!installing) return;
          installing.addEventListener("statechange", function () {
            if (installing.state === "installed" && navigator.serviceWorker.controller) takeOver();
          });
        });
        // 回到前台时顺手问一次有没有新 worker（浏览器自己也会周期性检查）
        document.addEventListener("visibilitychange", function () {
          if (document.visibilityState !== "visible") return;
          reg.update().catch(function () {});
        });
      })
      .catch(function () { /* 不安全上下文 / 隐私模式：静默降级 */ });
  }

  /* ---------------- 2. build-id 轮询 ---------------- */

  function checkBuild() {
    var current = pageBuildId();
    if (!current || document.visibilityState === "hidden") return;

    fetch("/build.json?t=" + Date.now(), { cache: "no-store" })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (info) {
        var next = info && info.buildId;
        if (!next || next === current) return;
        try {
          if (localStorage.getItem(RELOAD_KEY + next)) return;  // 这个版本已经刷过
          localStorage.setItem(RELOAD_KEY + next, String(Date.now()));
        } catch (e) { /* 存储被禁：直接刷，靠 build.json 比对不会死循环 */ }
        reloadNow();
      })
      .catch(function () { /* 离线或 build.json 不可达 */ });
  }

  checkBuild();
  setInterval(checkBuild, POLL_MS);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") checkBuild();
  });
  window.addEventListener("pageshow", function (event) {
    if (event.persisted) checkBuild();   // 从 bfcache 回来也要比对
  });
})();
