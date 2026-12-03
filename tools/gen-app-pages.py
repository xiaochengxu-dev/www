#!/usr/bin/env python3
"""从 catalog.json 生成 /apps/<slug>/ 详情页。

静态多页而不是前端 router：详情页可被搜索引擎收录，也能被 XShell 直接打开。
"""
import html
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CATALOG = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
BASE = "https://www.xiaochengxu.dev"


def install_url(app) -> str:
    """规范安装地址 = manifest URL（壳能直接吃；缺省才退回应用根地址）。"""
    return app.get("manifest") or app["url"]


def deep_link(app) -> str:
    """站点按钮用的深链：`xshell://install?url=<encoded manifest>`（与壳协议约定一致）。"""
    return "xshell://install?url=" + quote(install_url(app), safe="")

HOME = ROOT / "index.html"
# 首页里这两段由本脚本生成：标记之间整段替换，手写的卡片会在下次生成时被覆盖
CHIPS_MARK = ("<!-- gen:chips:start -->", "<!-- gen:chips:end -->")
APPS_MARK = ("<!-- gen:apps:start -->", "<!-- gen:apps:end -->")

HEADER = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} · 小程应用中心</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0B0C0E">
<!-- 发布流水线把 __BUILD_ID__ 换成本次构建号（meta 自证版本 + 资源 ?v= 走一年 immutable） -->
<meta name="build-id" content="__BUILD_ID__">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="../../favicon.ico?v=__BUILD_ID__" sizes="any">
<link rel="icon" href="../../assets/icons/www-192.png?v=__BUILD_ID__" sizes="192x192">
<meta property="og:type" content="article">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimage}">
<link rel="stylesheet" href="../../assets/site.css?v=__BUILD_ID__">
<script>
  (function () {{ try {{ var t = localStorage.getItem("xcx-theme"); if (t) document.documentElement.dataset.theme = t; }} catch (e) {{}} var m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute("content", document.documentElement.dataset.theme === "light" ? "#F4F6FA" : "#0B0C0E"); }})();
</script>
</head>
<body>
<header class="top">
  <div class="wrap top-inner">
    <a class="brand" href="../../"><img src="../../assets/icons/www-192.png?v=__BUILD_ID__" alt="" width="28" height="28"><span>小程 <b>应用中心</b></span></a>
    <div class="header-actions">
      <nav class="nav">
        <a href="../../#apps" aria-current="true">应用</a>
        <a href="https://plugins.xiaochengxu.dev/">插件</a>
        <a href="https://xshell.xiaochengxu.dev/">XShell</a>
        <a class="nav-icon" href="https://github.com/xiaochengxu-dev" rel="noopener" aria-label="GitHub" title="GitHub"><svg viewBox="0 0 16 16" width="17" height="17" aria-hidden="true" focusable="false" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg></a>
      </nav>
      <button class="theme-btn" id="theme-toggle" type="button" aria-label="切换明暗主题">◐</button>
    </div>
  </div>
</header>
<main class="wrap detail-page">
  <a class="back" href="../../#apps">← 全部应用</a>
  <div class="detail-hero">
    <img class="app-icon-lg" src="../../{icon}?v=__BUILD_ID__" alt="" width="96" height="96">
    <div>
      <p class="tagline">{tagline}</p>
      <h1>{name}</h1>
      <p class="lede">{desc}</p>
      <div class="detail-actions">
        <button class="btn primary" id="xshell-install" data-link="{xlink}">安装</button>
        <a class="btn ghost" href="{url}" target="_blank" rel="noopener">打开</a>
        <a class="btn ghost" href="{repo}" target="_blank" rel="noopener">源码</a>
        <button class="btn quiet" id="copy-install" data-url="{install}">复制安装地址</button>
      </div>
    </div>
  </div>
  <img class="shot" src="../../{screenshot}?v=__BUILD_ID__" alt="{name} 界面截图" loading="lazy">
  <div class="two-col">
    <section class="prose">
      <h2>它能做什么</h2>
      <p>{description}</p>
      <div class="tags" style="margin:14px 0 22px">{tags}</div>
      {plugin_block}
      <h2>怎么装进 XShell</h2>
      <ol>
        <li>点上面的「安装」（还没装壳就先装 <a href="https://xshell.xiaochengxu.dev/">XShell</a>）。</li>
        <li>浏览器会问一次「是否打开 XShell」，允许即可。</li>
        <li>在壳里确认来源、名称和权限，逐项批准。没反应就用「复制安装地址」手动粘贴。</li>
      </ol>
      <p class="muted">应用是远程 PWA，壳不保存代码；离线能力由应用自己的 Service Worker 负责。</p>
    </section>
    <aside class="info-card">
      <h2>安装信息</h2>
      <dl class="kv">
        <div><dt>安装地址</dt><dd><code>{install}</code></dd></div>
        <div><dt>需要壳版本</dt><dd>{minver}</dd></div>
        <div><dt>权限</dt><dd>{perms}</dd></div>
        <div><dt>数据</dt><dd>{data}</dd></div>
        <div><dt>许可</dt><dd>MIT · <a href="../../licensing/">查看</a></dd></div>
      </dl>
    </aside>
  </div>
</main>
<footer class="foot">
  <div class="wrap foot-inner">
    <span>© 2026 小程 · xiaochengxu.dev</span>
    <span class="foot-links">
      <a href="https://github.com/xiaochengxu-dev" rel="noopener">开源 · MIT</a>
      <a href="https://www.xiaochengxu.dev/licensing/">许可</a>
      <a href="https://www.xiaochengxu.dev/terms/">用户协议</a>
      <a href="https://www.xiaochengxu.dev/privacy/">隐私</a>
    </span>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="../../assets/detail.js?v=__BUILD_ID__"></script>
<script src="../../assets/pwa.js?v=__BUILD_ID__"></script>
</body>
</html>
"""


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def haystack(app) -> str:
    """筛选用的可搜索文本：名称 + 一句话 + 描述 + 分类 + 标签，全部小写。"""
    parts = [
        app.get("name"),
        app.get("tagline"),
        app.get("description"),
        " ".join(app.get("categories") or []),
        " ".join(app.get("tags") or []),
    ]
    return " ".join(str(p or "") for p in parts).lower()


def card_html(app, index=99) -> str:
    cats = app.get("categories") or []
    tags = "".join(f"<span>{esc(t)}</span>" for t in (app.get("tags") or cats))
    icon = esc(app["icon"].lstrip("./"))
    # 前两张卡片在首屏可见：懒加载反而推迟首屏图（规范 WEB-04：首屏图别 lazy）
    lazy = "" if index < 2 else ' loading="lazy"'
    return f"""      <article class="card" data-slug="{esc(app['slug'])}" data-cats="{esc(' '.join(cats))}" data-hay="{esc(haystack(app))}">
        <div class="card-top">
          <img class="card-icon" src="./{icon}?v=__BUILD_ID__" alt="" width="56" height="56"{lazy}>
          <div><h3>{esc(app['name'])}</h3><p class="tag">{esc(app['tagline'])}</p></div>
        </div>
        <p class="desc">{esc(app['description'])}</p>
        <div class="tags">{tags}</div>
        <div class="card-actions">
          <button class="btn primary" type="button" data-install="{esc(install_url(app))}" data-xshell="{esc(deep_link(app))}">安装</button>
          <a class="btn ghost" href="{esc(app['url'])}" target="_blank" rel="noopener">打开</a>
          <a class="btn ghost" href="./apps/{esc(app['slug'])}/">详情</a>
        </div>
      </article>"""


def replace_block(text: str, mark, body: str) -> str:
    start, end = mark
    i = text.find(start)
    j = text.find(end)
    if i < 0 or j < 0 or j < i:
        raise SystemExit(f"index.html 里找不到生成标记 {start} / {end}（别把标记删了）")
    return text[: i + len(start)] + "\n" + body + "\n      " + text[j:]


def render_home() -> None:
    """把首页的分类芯片与应用卡片写进 index.html。

    以前首页是 JS fetch catalog.json 再画卡片：无 JS 就是空壳、首屏多一个 RTT、
    还会闪一下空网格。现在卡片是静态 HTML，assets/site.js 只负责按
    data-cats / data-hay 显示隐藏。
    """
    apps = CATALOG["apps"]
    cats = []
    for app in apps:
        for c in app.get("categories") or []:
            if c not in cats:
                cats.append(c)

    chips = ['      <button class="chip is-on" data-cat="all" role="tab" aria-selected="true">全部</button>']
    chips += [
        f'      <button class="chip" data-cat="{esc(c)}" role="tab" aria-selected="false">{esc(c)}</button>'
        for c in cats
    ]

    text = HOME.read_text(encoding="utf-8")
    text = replace_block(text, CHIPS_MARK, "\n".join(chips))
    text = replace_block(text, APPS_MARK, "\n".join(card_html(a, i) for i, a in enumerate(apps)))
    HOME.write_text(text, encoding="utf-8")
    print(f"wrote {HOME}（{len(apps)} 张卡片，{len(cats)} 个分类）")
    render_sitemap(apps)


def render_sitemap(apps) -> None:
    """sitemap.xml 也由 catalog 生成。

    以前 lastmod 写死成某一天、新增 app 也不会进 sitemap——手写的东西必然过期。
    这里 URL 集合完全由 catalog 推导，lastmod 取 catalog.updatedAt，
    发布第 2 步会校验「catalog 里每个 slug 都在 sitemap 里」。
    """
    lastmod = str(CATALOG.get("updatedAt") or "")[:10]
    rows = [f'<url><loc>{BASE}/</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>']
    for app in apps:
        rows.append(
            f'<url><loc>{BASE}/apps/{html.escape(app["slug"])}/</loc>'
            f'<lastmod>{lastmod}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>'
        )
    for path, freq in (("terms/", "yearly"), ("privacy/", "yearly"), ("licensing/", "yearly")):
        rows.append(
            f'<url><loc>{BASE}/{path}</loc><lastmod>{lastmod}</lastmod>'
            f'<changefreq>{freq}</changefreq><priority>0.3</priority></url>'
        )
    text = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  '
        + "\n  ".join(rows)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(text, encoding="utf-8")
    print(f"wrote {ROOT / 'sitemap.xml'}（{len(rows)} 条）")


def main():
    for app in CATALOG["apps"]:
        slug = app["slug"]
        out = ROOT / "apps" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        tags = "".join(f"<span>{html.escape(t)}</span>" for t in app.get("tags") or app.get("categories") or [])
        perms = "、".join(app.get("permissions") or []) or "无额外权限"
        plugin_block = ""
        if app.get("plugin"):
            plugin_block = (
                '<h2>可选后端插件</h2><p>云匣可以配一个本地存储服务：'
                f'<a href="{html.escape(app["plugin"])}">XDrive Server</a>'
                "（本地磁盘 / SeaweedFS / 腾讯云 COS）。不装插件时只能浏览静态界面，登录和文件操作不可用。</p>"
            )
        html_text = HEADER.format(
            title=html.escape(app["name"]),
            desc=html.escape(app["tagline"]),
            canonical=f"{BASE}/apps/{slug}/",
            ogimage=f"{BASE}/{app['screenshot']}",
            icon=html.escape(app["icon"].lstrip("./")),
            tagline=html.escape(app["tagline"]),
            name=html.escape(app["name"]),
            description=html.escape(app["description"]),
            url=html.escape(app["url"]),
            install=html.escape(install_url(app)),
            xlink=html.escape(deep_link(app)),
            screenshot=html.escape(app["screenshot"]),
            tags=tags,
            plugin_block=plugin_block,
            minver=html.escape(app.get("minShellVersion") or "—"),
            perms=html.escape(perms),
            data=html.escape(app.get("data") or "—"),
            repo=html.escape(app.get("repo") or "https://github.com/xiaochengxu-dev"),
        )
        out.write_text(html_text, encoding="utf-8")
        print("wrote", out)

    render_home()


if __name__ == "__main__":
    main()
