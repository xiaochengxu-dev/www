(function () {
  "use strict";
  function toast(msg) {
    var t = document.getElementById("toast");
    t.textContent = msg; t.classList.add("show");
    clearTimeout(toast._t); toast._t = setTimeout(function () { t.classList.remove("show"); }, 2200);
  }
  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy") ? resolve() : reject(new Error("copy failed")); }
      catch (e) { reject(e); }
      finally { document.body.removeChild(ta); }
    });
  }
  var btn = document.getElementById("copy-install");
  if (btn) {
    btn.addEventListener("click", function () {
      copy(btn.dataset.url).then(function () { toast("已复制安装地址"); })
        .catch(function () { toast("复制失败：" + btn.dataset.url); });
    });
  }
  // 「在 XShell 中安装」：走自定义协议唤起壳（壳那边只预填，权限仍要用户批准）。
  // 没装壳 / 没注册协议时浏览器会静默失败，所以按钮旁边必须一直留着「复制安装地址」。
  var xbtn = document.getElementById("xshell-install");
  if (xbtn) {
    xbtn.addEventListener("click", function () {
      if (window.__XSHELL__ || window.XSHELL) {
        toast("已在 XShell 里，直接用面板「安装应用」即可");
        return;
      }
      window.location.href = xbtn.dataset.link;
      setTimeout(function () { toast("没反应？点「复制安装地址」手动粘贴"); }, 1500);
    });
  }
  var themeBtn = document.getElementById("theme-toggle");
  function currentTheme() {
    return document.documentElement.dataset.theme || "dark";
  }
  function applyTheme(t) {
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem("xcx-theme", t); } catch (e) {}
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", t === "light" ? "#F4F6FA" : "#0B0C0E");
    if (themeBtn) themeBtn.title = t === "light" ? "切换到深色" : "切换到浅色";
  }
  applyTheme(currentTheme());
  if (themeBtn) themeBtn.addEventListener("click", function () { applyTheme(currentTheme() === "light" ? "dark" : "light"); });
})();
