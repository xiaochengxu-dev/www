(function () {
  "use strict";

  var state = { apps: [], cat: "all", q: "" };
  var inShell = !!(window.__XSHELL__ || window.XSHELL);
  if (inShell) document.body.classList.add("in-shell");

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function toast(msg) {
    var t = document.getElementById("toast");
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(function () { t.classList.remove("show"); }, 2200);
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy") ? resolve() : reject(new Error("copy failed")); }
      catch (e) { reject(e); }
      finally { document.body.removeChild(ta); }
    });
  }

  function chip(cat) {
    var b = document.createElement("button");
    b.className = "chip" + (state.cat === cat ? " is-on" : "");
    b.dataset.cat = cat;
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", state.cat === cat ? "true" : "false");
    b.textContent = cat === "all" ? "全部" : cat;
    b.addEventListener("click", function () {
      state.cat = cat;
      document.querySelectorAll("#chips .chip").forEach(function (x) {
        x.classList.toggle("is-on", x.dataset.cat === cat);
        x.setAttribute("aria-selected", x.dataset.cat === cat ? "true" : "false");
      });
      render();
    });
    return b;
  }

  function visible(app) {
    if (state.cat !== "all" && (app.categories || []).indexOf(state.cat) === -1) return false;
    if (!state.q) return true;
    var hay = [app.name, app.tagline, app.description, (app.categories || []).join(" "), (app.tags || []).join(" ")]
      .join(" ").toLowerCase();
    return hay.indexOf(state.q.toLowerCase()) !== -1;
  }

  function card(app) {
    var el = document.createElement("article");
    el.className = "card";
    el.innerHTML =
      '<div class="card-top">' +
        '<img class="card-icon" src="' + esc(app.icon) + '" alt="" width="56" height="56" loading="lazy">' +
        '<div><h3>' + esc(app.name) + '</h3><p class="tag">' + esc(app.tagline) + '</p></div>' +
      '</div>' +
      '<p class="desc">' + esc(app.description) + '</p>' +
      '<div class="tags">' + (app.categories || []).map(function (c) {
        return "<span>" + esc(c) + "</span>";
      }).join("") + '</div>' +
      '<div class="card-actions">' +
        '<button class="btn primary" data-install="' + esc(app.url) + '">安装</button>' +
        '<a class="btn ghost" href="' + esc(app.url) + '" target="_blank" rel="noopener">打开</a>' +
        '<button class="btn ghost" data-detail="' + esc(app.slug) + '">详情</button>' +
      '</div>';
    var install = el.querySelector("[data-install]");
    install.addEventListener("click", function () {
      copy(app.url).then(function () {
        toast(inShell ? "已复制安装地址，在壳面板「安装应用」里粘贴" : "已复制安装地址");
      }).catch(function () { toast("复制失败，请手动选择：" + app.url); });
    });
    el.querySelector("[data-detail]").addEventListener("click", function () { openDetail(app); });
    el.querySelector("a[target]").addEventListener("click", function (e) {
      if (inShell) {
        e.preventDefault();
        toast("在壳里请用面板打开应用（跨域链接会被导航守卫拦截）");
      }
    });
    return el;
  }

  function render() {
    var grid = document.getElementById("grid");
    var list = state.apps.filter(visible);
    grid.textContent = "";
    list.forEach(function (app) { grid.appendChild(card(app)); });
    document.getElementById("empty").hidden = list.length !== 0;
  }

  function openDetail(app) {
    var d = document.getElementById("detail");
    document.getElementById("d-icon").src = app.icon;
    document.getElementById("d-name").textContent = app.name;
    document.getElementById("d-tag").textContent = app.tagline;
    document.getElementById("d-desc").textContent = app.description;
    document.getElementById("d-url").textContent = app.url;
    document.getElementById("d-min").textContent = app.minShellVersion ? "XShell ≥ " + app.minShellVersion : "无";
    document.getElementById("d-perms").textContent = (app.permissions && app.permissions.length)
      ? app.permissions.join("、") : "无额外权限";
    document.getElementById("d-data").textContent = app.data || "—";
    document.getElementById("d-open").href = app.url;
    var repo = document.getElementById("d-repo");
    if (app.repo) { repo.href = app.repo; repo.hidden = false; } else { repo.hidden = true; }
    document.getElementById("d-install").onclick = function () {
      copy(app.url).then(function () { toast("已复制安装地址"); })
        .catch(function () { toast("复制失败：" + app.url); });
    };
    if (typeof d.showModal === "function") d.showModal(); else d.setAttribute("open", "");
  }

  function boot(data) {
    state.apps = data.apps || [];
    var cats = [];
    state.apps.forEach(function (a) {
      (a.categories || []).forEach(function (c) { if (cats.indexOf(c) === -1) cats.push(c); });
    });
    var chips = document.getElementById("chips");
    chips.textContent = "";
    chips.appendChild(chip("all"));
    cats.forEach(function (c) { chips.appendChild(chip(c)); });
    render();
  }

  document.getElementById("q").addEventListener("input", function (e) {
    state.q = e.target.value.trim();
    render();
  });
  var close = document.getElementById("d-close");
  close.addEventListener("click", function () { document.getElementById("detail").close(); });
  document.getElementById("detail").addEventListener("click", function (e) {
    if (e.target === e.currentTarget) e.currentTarget.close();
  });

  fetch("./catalog.json", { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(boot)
    .catch(function (e) {
      document.getElementById("grid").innerHTML =
        '<p class="empty">目录加载失败：' + esc(e.message) + '。请确认 catalog.json 可访问。</p>';
    });
})();
