#!/usr/bin/env python3
"""从 catalog.json 生成 /apps/<slug>/ 详情页。

静态多页而不是前端 router：详情页可被搜索引擎收录，也能被 XShell 直接打开。
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
BASE = "https://www.xiaochengxu.dev"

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
<link rel="icon" href="../../favicon.ico" sizes="any">
<link rel="icon" href="../../assets/icons/www-192.png" sizes="192x192">
<meta property="og:type" content="article">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{ogimage}">
<link rel="stylesheet" href="../../assets/site.css?v=__BUILD_ID__">
<script>
  (function () {{ try {{ var t = localStorage.getItem("xcx-theme"); if (t) document.documentElement.dataset.theme = t; }} catch (e) {{}} }})();
</script>
</head>
<body>
<header class="top">
  <div class="wrap top-inner">
    <a class="brand" href="../../"><img src="../../assets/icons/www-192.png" alt="" width="28" height="28"><span>小程 <b>应用中心</b></span></a>
    <div class="header-actions">
      <nav class="nav">
        <a href="../../#apps">应用</a>
        <a href="https://plugins.xiaochengxu.dev/">插件</a>
        <a href="https://xshell.xiaochengxu.dev/">XShell</a>
        <a href="https://github.com/xiaochengxu-dev" rel="noopener">GitHub</a>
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
      <div class="cta">
        <button class="btn primary" id="copy-install" data-url="{url}">复制安装地址</button>
        <a class="btn ghost" href="{url}" target="_blank" rel="noopener">在浏览器打开</a>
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
        <li>复制本页的安装地址。</li>
        <li>打开 XShell 面板 →「安装应用」→ 粘贴地址。</li>
        <li>确认来源、名称和权限，逐项批准。</li>
      </ol>
      <p class="muted">应用是远程 PWA，壳不保存代码；离线能力由应用自己的 Service Worker 负责。</p>
    </section>
    <aside class="info-card">
      <h2>安装信息</h2>
      <dl class="kv">
        <div><dt>安装地址</dt><dd><code>{url}</code></dd></div>
        <div><dt>需要壳版本</dt><dd>{minver}</dd></div>
        <div><dt>权限</dt><dd>{perms}</dd></div>
        <div><dt>数据</dt><dd>{data}</dd></div>
        <div><dt>源码</dt><dd><a href="{repo}" rel="noopener">{repo}</a></dd></div>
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
      <a href="../../licensing/">许可</a>
      <a href="../../terms/">用户协议</a>
      <a href="../../privacy/">隐私</a>
    </span>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="../../assets/detail.js?v=__BUILD_ID__"></script>
<script src="../../assets/pwa.js?v=__BUILD_ID__"></script>
</body>
</html>
"""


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


if __name__ == "__main__":
    main()
