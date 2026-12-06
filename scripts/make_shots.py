#!/usr/bin/env python3
"""Rebuild the Ranma screenshot set with an explicit Traditional-Chinese font.

The first attempt picked DejaVu (no CJK glyphs) and every Chinese caption came
out as tofu boxes. This version hard-codes Noto Sans CJK TC (index 3 of the
.ttc) and has no font fallback chain that can silently pick a non-CJK face.
"""
import os
from PIL import Image, ImageDraw, ImageFont

SRC = "/tmp/shots"
OUT = "/home/ashleyyan/.openclaw/workspace/projects/ranma-recomp/docs/screenshots"
CJK_TTC = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_INDEX = 3          # 3 = Noto Sans CJK TC (Traditional Chinese)
LANGS = [("jp", "日本語 (Original)"), ("cn", "简体中文 (ZH-CN v2.10)"), ("tw", "繁體中文 (ZH-TW v2.10)")]
SCENES = ["01_boot", "03", "04"]

os.makedirs(OUT, exist_ok=True)

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(CJK_TTC, size, index=CJK_INDEX)
    return _fonts[size]


def crop(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    return im.crop(((w - 960) // 2, (h - 720) // 2, (w - 960) // 2 + 960, (h - 720) // 2 + 720))


for code, label in LANGS:
    tiles = [crop(os.path.join(SRC, f"{code}_{s}.png")) for s in SCENES
             if os.path.exists(os.path.join(SRC, f"{code}_{s}.png"))]
    if not tiles:
        continue
    w = sum(t.width for t in tiles) + 20 * (len(tiles) + 1)
    h = max(t.height for t in tiles) + 90
    strip = Image.new("RGB", (w, h), (18, 18, 22))
    d = ImageDraw.Draw(strip)
    d.text((20, 22), f"亂馬1/2 朱貓團的秘寶  —  {label}", font=font(34), fill=(255, 255, 255))
    x = 20
    for t in tiles:
        strip.paste(t, (x, 70))
        x += t.width + 20
    strip.save(os.path.join(OUT, f"shot_{code}.png"))
    print("wrote", f"shot_{code}.png", strip.size)

tiles = {(c, s): crop(os.path.join(SRC, f"{c}_{s}.png")).resize((480, 360), Image.LANCZOS)
         for c, _ in LANGS for s in SCENES
         if os.path.exists(os.path.join(SRC, f"{c}_{s}.png"))}

if tiles:
    cw, ch = 480, 360
    W = 300 + len(SCENES) * (cw + 16) + 16
    H = 100 + len(LANGS) * (ch + 44) + 16
    m = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(m)
    d.text((18, 20), "亂馬1/2 朱貓團的秘寶 (Ranma 1/2 - Akanekodan) — Windows x64 port",
           font=font(30), fill=(255, 255, 255))
    for r, (code, label) in enumerate(LANGS):
        y = 100 + r * (ch + 44)
        d.text((18, y + ch // 2 - 16), label, font=font(26), fill=(200, 210, 255))
        for c, scene in enumerate(SCENES):
            t = tiles.get((code, scene))
            if t:
                m.paste(t, (300 + c * (cw + 16), y))
    m.save(os.path.join(OUT, "compare_three_langs.png"))
    print("wrote compare_three_langs.png", m.size)
