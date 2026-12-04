#!/usr/bin/env python3
"""小程标（A↓）的**唯一视觉源** —— 一份几何，出 SVG + 全尺寸栅格。

    python tools/gen-brand-mark.py

产物（都在本仓，改完一起提交）：

    assets/icons/brand-mark.svg        32 网格矢量源（由本脚本生成，别手改）
    assets/icons/www-192.png           192 圆角透明底 —— 站点 logo / favicon 192 / manifest
    assets/icons/www-512.png           512 圆角透明底 —— manifest
    assets/icons/www-maskable-512.png  512 满版不透明 + 图形 80% 安全区 —— Android 自适应
    assets/icons/apple-touch-icon.png  180 满版不透明 —— iOS（留透明角会变黑边）
    favicon.ico                        16/32/48/64/192 —— 老客户端 / /favicon.ico 兜底

**跨仓拷贝**（三站共用同一枚标，必须同一字节）：

    plugins/assets/icon.png        = assets/icons/www-192.png
    xshell-web/assets/icon.png     = assets/icons/www-192.png

口径跟着「匣」家族：32 网格 / 圆角 7 / 底 #FF7A45 / 墨 #14161A / 主笔画 3.2、细笔 2.6 /
圆头端点 / 满画布（不留透明外边距，否则 28px 下比应用图标小一圈）。

为什么不再手画一张：这枚标之前是「一张手工栅格」，没有源——所以品牌色从 #F07A3E 改成
#FF7A45 时它被漏掉、favicon 小尺寸帧里还留着第三种橙 #FC8041。现在几何只在这里。
"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(REPO, "assets", "icons")

BG = (255, 122, 69, 255)   # #FF7A45
INK = (20, 22, 26, 255)    # #14161A
RADIUS = 7.0               # 32 网格圆角

# 「A」：两条腿 + 横杠；「↓」：竖杆 + 箭头两笔。单位都是 32 网格。
A_LEG_L = ((6.05, 23.4), (10.85, 8.8))
A_LEG_R = ((10.85, 8.8), (15.65, 23.4))
A_BAR = ((7.9, 18.2), (13.8, 18.2))
A_STROKE = 3.2

ARROW_STEM = ((23.45, 9.4), (23.45, 20.4))
ARROW_HEAD = ((20.85, 17.8), (23.45, 20.4), (26.05, 17.8))
ARROW_STROKE = 2.6

SS = 8  # 超采样倍数


def _capsule(draw: ImageDraw.ImageDraw, p0, p1, width: float, k: float, origin=(16.0, 16.0), scale: float = 1.0):
    def P(p):
        x, y = p
        return ((origin[0] + (x - 16.0) * scale) * k, (origin[1] + (y - 16.0) * scale) * k)

    a, b = P(p0), P(p1)
    w = max(1, int(round(width * k * scale)))
    draw.line([a[0], a[1], b[0], b[1]], fill=INK, width=w)
    r = w / 2.0
    for x, y in (a, b):
        draw.ellipse([x - r, y - r, x + r, y + r], fill=INK)


def render(size: int, *, rounded: bool = True, glyph_scale: float = 1.0) -> Image.Image:
    S = size * SS
    k = S / 32.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if rounded:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=RADIUS * k, fill=BG)
    else:
        d.rectangle([0, 0, S - 1, S - 1], fill=BG)

    _capsule(d, *A_LEG_L, A_STROKE, k, scale=glyph_scale)
    _capsule(d, *A_LEG_R, A_STROKE, k, scale=glyph_scale)
    _capsule(d, *A_BAR, A_STROKE, k, scale=glyph_scale)
    _capsule(d, *ARROW_STEM, ARROW_STROKE, k, scale=glyph_scale)
    _capsule(d, *ARROW_HEAD[:2], ARROW_STROKE, k, scale=glyph_scale)
    _capsule(d, *ARROW_HEAD[1:], ARROW_STROKE, k, scale=glyph_scale)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def svg() -> str:
    def path(points) -> str:
        (x, y), *rest = points
        return "M{} {}".format(x, y) + "".join(f" L{x2} {y2}" for x2, y2 in rest)

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" role="img" aria-label="小程">\n'
        f'  <rect width="32" height="32" rx="{RADIUS:g}" fill="#FF7A45"/>\n'
        '  <g fill="none" stroke="#14161A" stroke-linecap="round" stroke-linejoin="round">\n'
        f'    <path d="{path([A_LEG_L[0], A_LEG_R[0], A_LEG_R[1]])}" stroke-width="{A_STROKE:g}"/>\n'
        f'    <path d="{path(A_BAR)}" stroke-width="{A_STROKE:g}"/>\n'
        f'    <path d="{path(ARROW_STEM)}" stroke-width="{ARROW_STROKE:g}"/>\n'
        f'    <path d="{path(ARROW_HEAD)}" stroke-width="{ARROW_STROKE:g}"/>\n'
        "  </g>\n"
        "</svg>\n"
    )


def main() -> None:
    os.makedirs(ICON_DIR, exist_ok=True)
    written = []

    def save(img: Image.Image, path: str) -> None:
        img.save(path, "PNG", optimize=True)
        written.append((os.path.relpath(path, REPO), os.path.getsize(path), img.size))

    with open(os.path.join(ICON_DIR, "brand-mark.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg())
    written.append(("assets/icons/brand-mark.svg", os.path.getsize(os.path.join(ICON_DIR, "brand-mark.svg")), "32 网格"))

    save(render(192), os.path.join(ICON_DIR, "www-192.png"))
    save(render(512), os.path.join(ICON_DIR, "www-512.png"))
    save(render(512, rounded=False, glyph_scale=0.8), os.path.join(ICON_DIR, "www-maskable-512.png"))
    save(render(180, rounded=False), os.path.join(ICON_DIR, "apple-touch-icon.png"))

    ico_base = render(192)
    ico_path = os.path.join(REPO, "favicon.ico")
    ico_base.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (192, 192)])
    written.append(("favicon.ico", os.path.getsize(ico_path), "16/32/48/64/192"))

    for name, size, dim in written:
        print(f"  写入 {name:<34} {size:>6}B  {dim}")


if __name__ == "__main__":
    main()
