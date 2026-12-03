#!/usr/bin/env python3
"""catalog.json ↔ 各应用 manifest 一致性检查。

为什么要这一步：`catalog.json` 里的 `permissions` / `minShellVersion` 是**手写**的，
应用 manifest 里还有一份真的。两边不一致时，站点会告诉用户「需要壳 0.3」，而壳实际会
因为 `min_shell_version: 0.5` 拒绝安装——用户看到的是「装不上」，且没有任何线索。

规则（与 `XShell/docs/xshell-深链与在线安装.md` §2.6 一致）：

1. `manifest`（缺省退回 `url`）必须是 https，且能拉到合法 JSON；
2. `permissions` 是「给用户看的子集」：catalog 里写的必须都在 manifest 的
   `x_shell.permissions` 里（少写不算错，多写才是错）；
3. manifest 声明了 `x_shell.min_shell_version` 时，catalog 的 `minShellVersion`
   必须与它相等（manifest 没写 = 不设门槛，catalog 可留空或写 0.0）。

用法：
    python tools/check-catalog-manifest.py            # 联网检查（发布流水线第 2 步）
    python tools/check-catalog-manifest.py --offline  # 只查本地字段，不联网（开发用）
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog.json"
TIMEOUT = 8
UA = "xcx-catalog-check/1 (+https://www.xiaochengxu.dev/)"


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        body = resp.read()
    # manifest 有时带 BOM；`utf-8-sig` 两种都能吃。
    return json.loads(body.decode("utf-8-sig"))


def main() -> int:
    offline = "--offline" in sys.argv[1:]
    apps = json.loads(CATALOG.read_text(encoding="utf-8")).get("apps") or []
    if not apps:
        print("catalog.json 没有 apps", file=sys.stderr)
        return 1

    errors, warnings = [], []
    for app in apps:
        slug = app.get("slug") or "?"
        manifest_url = app.get("manifest") or app.get("url")
        if not manifest_url or not str(manifest_url).startswith("https://"):
            errors.append(f"{slug}: manifest/url 必须是 https（{manifest_url}）")
            continue
        if offline:
            continue
        try:
            manifest = fetch_json(manifest_url)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            errors.append(f"{slug}: 拉不到 manifest（{manifest_url}）：{exc}")
            continue

        x_shell = manifest.get("x_shell") or {}
        declared = x_shell.get("permissions") or []
        listed = app.get("permissions") or []

        extra = [p for p in listed if p not in declared]
        if extra:
            errors.append(
                f"{slug}: catalog 写了 manifest 没声明的权限 {extra}"
                f"（manifest 实际声明：{declared}）"
            )

        manifest_min = x_shell.get("min_shell_version")
        catalog_min = app.get("minShellVersion")
        if manifest_min and catalog_min and manifest_min != catalog_min:
            errors.append(
                f"{slug}: 最低壳版本不一致 catalog={catalog_min} manifest={manifest_min}"
                "（按 manifest 改 catalog，否则用户会照着站点装一个装不上的应用）"
            )
        if manifest_min and not catalog_min:
            errors.append(f"{slug}: manifest 要求壳 ≥ {manifest_min}，但 catalog 没写 minShellVersion")
        if catalog_min and not manifest_min and catalog_min not in ("0.0", "0"):
            warnings.append(f"{slug}: catalog 写 minShellVersion={catalog_min}，但 manifest 没设门槛")

        # 权限只是子集关系，但「一个都没对上」通常是 manifest 结构变了，值得提醒。
        if listed and not any(p in declared for p in listed):
            errors.append(f"{slug}: catalog 的权限与 manifest 完全对不上（manifest：{declared}）")

    for w in warnings:
        print(f"warning: {w}")
    if errors:
        for e in errors:
            print(f"error: {e}", file=sys.stderr)
        print(f"catalog 与 manifest 不一致：{len(errors)} 项", file=sys.stderr)
        return 1

    print(f"catalog 与 manifest 一致：{len(apps)} 个应用" + ("（离线模式，只查字段）" if offline else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
