# 小程应用中心（www.xiaochengxu.dev）

XShell 的应用入口：静态门户 + 应用目录。零构建、零依赖，`catalog.json` 是唯一数据源。

## 目录

```
index.html            门户（应用网格 + 分类芯片由 tools/gen-app-pages.py 生成）
sw.js                 Service Worker（缓存名/版本由发布流水线注入）
assets/pwa.js         SW 注册 + build-id 探针（发布后自动换版）
catalog.json          应用目录（门户渲染源 / 未来壳内商店共用）
manifest.webmanifest  www 自身可装进 XShell
assets/               css / js / icons / og / shots
404.html
robots.txt / sitemap.xml
```

## 本地预览

```powershell
python -m http.server 8787
# http://127.0.0.1:8787/
```

## 发布

`push main` → `webhook.xiaochengxu.dev` → `projects/www.sh`：

1. 同步仓库
2. 校验 `catalog.json` / manifest / 页面引用
3. 注入 build-id（meta / `?v=` / sw.js VERSION / build.json），生成 `.gz` / `.br` 预压缩
4. rsync 到香港 `/srv/sites/xiaochengxu/www/releases/<build-id>/`，切换 `current`
5. 公网自校验：页面 meta、build.json、sw.js 版本、gzip/brotli 命中、缓存头

**没有版本目录、没有下载页**：应用永远指向线上最新版。

## catalog.json

```json
{
  "schemaVersion": 1,
  "apps": [{
    "slug": "markdown-editor",
    "name": "墨匣 XNote",
    "tagline": "本地优先的 Markdown 编辑器",
    "description": "……",
    "url": "https://markdown-editor.xiaochengxu.dev/",
    "manifest": "https://markdown-editor.xiaochengxu.dev/manifest.webmanifest",
    "icon": "./assets/icons/markdown-editor.png",
    "minShellVersion": "0.2",
    "permissions": ["fs.dir.external"],
    "categories": ["写作"],
    "data": "文档保存在本机",
    "repo": "https://github.com/xiaochengxu-dev/markdown-editor"
  }]
}
```

新增应用：加一条 catalog + 一张 512 图标，页面自动出现。

> 只收**面向用户的产品**。验收夹具 / 测试台（例如 `xshell-test`）不收录——它们申请真实桌面能力，
> 被当产品安装会误导用户；需要时只在页脚加开发者链接。决策见私有仓 `ops/decisions/0003-*`。
