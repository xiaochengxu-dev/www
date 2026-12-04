# AGENTS.md · 小程应用中心

> 打开本仓先读这一页。**公开仓库**：`git push main` = 发布到 <https://www.xiaochengxu.dev>
> （流水线 `webhook/projects/www.sh`）。产品说明与目录见 [README.md](README.md)。

## 提交前跑什么

```powershell
python tools/gen-app-pages.py             # 从 catalog.json 重新生成 apps/<slug>/index.html + 首页卡片/分类
python tools/check-catalog-manifest.py    # catalog 的 permissions/minShellVersion 与各应用 manifest 对齐
python -m http.server 8787               # 推之前先看一眼：http://127.0.0.1:8787/
```

发布第 2 步会挡住这些情况：必需文件缺失、`catalog.json` / `manifest.webmanifest` 不是合法 JSON、
app 缺 `slug/name/url`、`url` 不是 https、`apps/<slug>/index.html` 不存在、首页缺该 app 的卡片
（`data-slug` 检查）、本地静态资源没带 `?v=__BUILD_ID__`、`screenshot` 指向的文件不存在，
以及 **catalog 与线上 manifest 的权限 / 最低壳版本不一致**（`check-catalog-manifest.py`）。

## 坑

- **动作排只有四个动词**：卡片是 `安装 / 打开 / 详情`，详情页是 `安装 / 打开 / 源码 / 复制安装地址`
  （最后一个是 `.btn.quiet` 工具位，不算动词）。`安装` 永远是 primary，其余一律 ghost；
  新标签外链由 CSS 自动加 ↗。文案、顺序、层级都写在 `tools/gen-app-pages.py` 的模板里
  （卡片在 `card_html()`，详情页在 `HEADER`），改完必须重跑生成器，别手改 `apps/*/index.html`。
- **`catalog.json` 是唯一数据源**，详情页**和首页卡片**都是生成物（静态多页，为了被搜索引擎收录、也能被 XShell 直接打开）。
  改了 catalog 不重跑 `gen-app-pages.py`：详情页缺失、首页缺卡片——详情页会在发布第 2 步被挡住，
  首页缺卡片同样会被第 2 步的 `data-slug` 检查挡住，不会半上线，但会白推一次。
- **安装按钮走深链 `xshell://install?url=<manifest>`**，`manifest` 字段就是规范安装地址
  （别改成应用根地址：壳直接吃 manifest，少一跳、少一种「页面改了标签」的失败）。
  协议没注册时浏览器是静默失败，所以每个入口都必须留「复制安装地址」的兜底——
  详情页是独立按钮，首页卡片是先复制再唤起。壳侧契约见 `XShell/docs/xshell-深链与在线安装.md`。
- **`permissions` / `minShellVersion` 必须跟应用 manifest 对得上**：这两列是手写的，
  而真正的门槛在 manifest 的 `x_shell` 里。改应用权限/最低壳版本时同步改 catalog，
  否则 `check-catalog-manifest.py` 会让发布第 2 步失败（这是故意的）。
- 首页 `index.html` 里 `<!-- gen:chips:start/end -->`、`<!-- gen:apps:start/end -->` 两段是生成区，
  **手写的卡片会在下次生成时被覆盖**；`assets/site.js` 只做按 `data-cats` / `data-hay` 的显示隐藏，
  不再 fetch `catalog.json`（无 JS 也能看到全部应用，首屏也没有空网格闪烁）。
- **`sitemap.xml` 也是生成物**（URL 集合 + `lastmod` 都来自 `catalog.json`）。新增 app 不重跑生成器，
  发布第 2 步会报「sitemap 与 catalog 不一致」并挡住。
- **第 2 步还会挡两种「静默坏」**：某个页面漏了 `pwa.js` 或 `<meta name=build-id>`（那一页永远不换版），
  以及本地静态资源没带 `?v=__BUILD_ID__`。第 5 步的详情页路径是从 `catalog.json` 推出来的，
  新增 app 自动纳入自校验，不用再手工 `curl`。
- `screenshot` 也必须一并提交，缺了同样挡在发布前。
- 站点是**静态多页**，不是前端 router：不要为了让详情页「单页化」而改掉 `apps/<slug>/index.html` 的结构。
- **`__BUILD_ID__` 是流水线占位符**：页面里 `${资源}?v=__BUILD_ID__` 和 `<meta name="build-id">` 由
  `webhook/projects/lib/inject-build-id.sh` 换成本次构建号（本地看到占位符是正常的，别手动改成真实值）。
  `sw.js` 首行 `const VERSION = "...";` 的写法也不能改——注入器按这一行 sed 缓存名。
- **manifest 的图标也会被注入 `?v=`**（注入器直接改 JSON，仓库里看不到占位符）：不这样做的话，
  改图标后**已装到桌面**的图标会按旧 URL 缓存最多 7 天，线上看起来像「有的人更新了、有的人没有」。
  所以别把 `manifest.webmanifest` 的 `icons[].src` 写成固定值再手工改——交给注入器。
- **缓存分四层，改 nginx 要同步改断言**：HTML `max-age=0, stale-while-revalidate=86400`（秒开优先，
  缓存里有就先画旧页、后台校验，新鲜度靠 build-id 探针兜底）、`/build.json` `no-store`、
  `/sw.js` `no-cache`、带 `?v=` 的资源一年 `immutable`。
  `webhook/projects/lib/common.sh` 的 `assert_static_delivery`（第 5 步调用）逐条断言，
  两边不一致会直接发布失败（这是故意的：静默降级比发布失败难查得多）。
- **页面里所有本地静态资源都要带 `?v=__BUILD_ID__`**——包括 favicon、apple-touch-icon、卡片图标、截图。
  流水线第 2 步会扫所有 html，漏一个就失败（不带版本号会吃 7 天缓存，发布后变成「新页面 + 旧图标」）。
- **换版靠 `assets/pwa.js`**：注册 SW + 比对 `<meta name="build-id">` 与 `/build.json`，发布后自动刷新。
  新增页面要带上 `pwa.js` 和 `__BUILD_ID__`，否则那个页面永远不会自动换版。
- **`sw.js` 的导航是「缓存优先 + 后台换新」，别改回网络优先**：那等于每次打开都多一个往返，
  而新鲜度已经由 build-id 探针负责（见上一条）。`SHELL` 里的资源 URL 用 `"?v=" + VERSION` 拼，
  预缓存才和页面实际请求的 URL 对得上。发布后客户端的换版路径是：导航时校验 `sw.js`（no-cache）
  → 新 worker 装上即 `skipWaiting` 接管 → `controllerchange` 刷新；最迟 60s 也会被 `/build.json` 兜住。
- **验收夹具不进目录**：`#apps` 只列面向用户的产品。`xshell-test` 这类测试台 / 调试页不收录进
  `catalog.json`（页面申请的 `fs.dir.external` / `win.overlay` 等是真实能力，从目录点进去容易被
  一路批准）。依据与推翻条件见私有仓 `ops/decisions/0003-test-bench-not-in-app-catalog.md`；
  真要曝光只在页脚加「开发者」文字链接，不生成卡片与详情页。
- **顶栏 / 页脚有两份**：`index.html` 里手写一份，`tools/gen-app-pages.py` 模板里还有一份（详情页用它）。
  改导航条目、页脚版权或链接时，**两处一起改再跑一次生成器**，否则首页和详情页会分叉。外壳由三站共用：
  `www` / `plugins` / `xshell-web` 必须同一次一起改，根仓 `node tools/webapp-audit.mjs` 的 WEB-05 会比
  暗/明两套 token、`.wrap`、`.hero` 间距、页脚粘底、导航/页脚文案（GitHub 是纯图标链接，用
  `aria-label` 参与比对）；抓不到 token 直接判红，不会当成一致。窄屏顶栏（≤420px 折成两行）也是三站同一段。
- **图标都是拷贝，没有生成器**：`assets/icons/<slug>.png` 是各应用仓 512 的**同一字节**
  （云匣取 `netdisk/web/icons/icon-512.png`），改应用图标要回那个仓改源、重跑它的生成器、再把 512 拷过来。
  跨仓清单见根仓 `AGENTS.md` §3。
- **小程标（三站共用）只有一份源**：`tools/gen-brand-mark.py` —— 32 网格 / 圆角 7 / 底 `#FF7A45` /
  墨 `#14161A`，一次出 `assets/icons/brand-mark.svg` + `www-192` / `www-512` / `www-maskable-512` /
  `apple-touch-icon` / `favicon.ico`，再拷成 `plugins/assets/icon.png`、`xshell-web/assets/icon.png`
  （三份同一字节）。**别手改这些 PNG/SVG**：这枚标以前是手工栅格、没有源，品牌色从 `#F07A3E`
  改到 `#FF7A45` 时被漏掉过一次，`favicon.ico` 的小尺寸帧里还留着第三种橙 `#FC8041`。
  改几何就改脚本，重跑，再把 192 拷到那两个仓。**口径与居中阈值见 `.github/docs/icon-spec.md`**，
  改完在根仓跑 `node tools/icon-check.mjs`。
