# AGENTS.md · 小程应用中心

> 打开本仓先读这一页。**公开仓库**：`git push main` = 发布到 <https://www.xiaochengxu.dev>
> （流水线 `webhook/projects/www.sh`）。产品说明与目录见 [README.md](README.md)。

## 提交前跑什么

```powershell
python tools/gen-app-pages.py    # 从 catalog.json 重新生成 apps/<slug>/index.html
python -m http.server 8787       # 推之前先看一眼：http://127.0.0.1:8787/
```

发布第 2 步会挡住这些情况：必需文件缺失、`catalog.json` / `manifest.webmanifest` 不是合法 JSON、
app 缺 `slug/name/url`、`url` 不是 https、`apps/<slug>/index.html` 不存在、`screenshot` 指向的文件不存在。

## 坑

- **`catalog.json` 是唯一数据源**，详情页是生成物（静态多页，为了被搜索引擎收录、也能被 XShell 直接打开）。
  改了 catalog 不重跑 `gen-app-pages.py`，线上就会出现「目录有、详情页没有」——会在发布第 2 步被挡住，
  不会半上线，但会白推一次。
- **`www.sh` 第 5 步的线上自校验路径是写死的**（`/apps/markdown-editor/` 等四条）。新增 app 不会自动加进去，
  所以「自校验通过」不代表新 app 的详情页可达；新增 app 后手工 `curl` 一次。
- `screenshot` 也必须一并提交，缺了同样挡在发布前。
- 站点是**静态多页**，不是前端 router：不要为了让详情页「单页化」而改掉 `apps/<slug>/index.html` 的结构。
