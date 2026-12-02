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
  var themeBtn = document.getElementById("theme-toggle");
  function currentTheme() {
    return document.documentElement.dataset.theme || "dark";
  }
  function applyTheme(t) {
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem("xcx-theme", t); } catch (e) {}
    if (themeBtn) themeBtn.title = t === "light" ? "切换到深色" : "切换到浅色";
  }
  applyTheme(currentTheme());
  if (themeBtn) themeBtn.addEventListener("click", function () { applyTheme(currentTheme() === "light" ? "dark" : "light"); });
})();
