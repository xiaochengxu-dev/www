(function () {
  "use strict";

  var inShell = !!(window.__XSHELL__ || window.XSHELL);
  if (inShell) document.body.classList.add("in-shell");

  function toast(msg) {
    var t = document.getElementById("toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(function () { t.classList.remove("show"); }, 2200);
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

  /* ---------------- 筛选 ----------------
   * 卡片与分类芯片都是静态 HTML（tools/gen-app-pages.py 从 catalog.json 生成），
   * 这里不再 fetch catalog.json、也不再拼 DOM：只按 data-cats / data-hay 显示隐藏。
   * 好处：无 JS 也能看到全部应用，首屏少一次请求，也不会闪一下空网格。
   */
  var grid = document.getElementById("grid");
  var chips = document.getElementById("chips");
  var search = document.getElementById("q");
  var empty = document.getElementById("empty");
  var state = { cat: "all", q: "" };

  function forEach(list, fn) {
    Array.prototype.forEach.call(list, fn);
  }

  function apply() {
    if (!grid) return;
    var shown = 0;
    forEach(grid.querySelectorAll(".card"), function (card) {
      var cats = (card.dataset.cats || "").split(" ").filter(Boolean);
      var okCat = state.cat === "all" || cats.indexOf(state.cat) !== -1;
      var okQ = !state.q || (card.dataset.hay || "").indexOf(state.q) !== -1;
      var visible = okCat && okQ;
      card.hidden = !visible;
      if (visible) shown += 1;
    });
    if (empty) empty.hidden = shown !== 0;
  }

  if (chips) {
    chips.addEventListener("click", function (event) {
      var btn = event.target && event.target.closest ? event.target.closest(".chip") : null;
      if (!btn) return;
      state.cat = btn.dataset.cat || "all";
      forEach(chips.querySelectorAll(".chip"), function (x) {
        var on = x === btn;
        x.classList.toggle("is-on", on);
        x.setAttribute("aria-selected", on ? "true" : "false");
      });
      apply();
    });
  }

  if (search) {
    search.addEventListener("input", function (event) {
      state.q = event.target.value.trim().toLowerCase();
      apply();
    });
  }

  /* 安装 / 打开：卡片是静态的，事件用委托，避免给每张卡单独绑 */
  if (grid) {
    grid.addEventListener("click", function (event) {
      var target = event.target;
      if (!target || !target.closest) return;

      var install = target.closest("[data-install]");
      if (install) {
        var url = install.dataset.install;
        var link = install.dataset.xshell;
        // 先复制、再唤起：协议没注册时浏览器是静默失败，复制是唯一的后路。
        copy(url).then(function () {
          if (link && !inShell) {
            window.location.href = link;
            toast("正在唤起 XShell；没反应就粘贴已复制的安装地址");
          } else {
            toast(inShell ? "已复制安装地址，在壳面板「安装应用」里粘贴" : "已复制安装地址");
          }
        }).catch(function () { toast("复制失败，请手动选择：" + url); });
        return;
      }

      var link = target.closest('a[target="_blank"]');
      if (link && inShell) {
        event.preventDefault();
        toast("在壳里请用面板打开应用（跨域链接会被导航守卫拦截）");
      }
    });
  }

  /* ---------------- 主题 ---------------- */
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
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      applyTheme(currentTheme() === "light" ? "dark" : "light");
    });
  }

  apply();
})();
