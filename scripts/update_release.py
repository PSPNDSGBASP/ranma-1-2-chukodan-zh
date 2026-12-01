#!/usr/bin/env python3
"""Refresh the GitHub release: re-upload the ROM-free package, the two IPS
patches on their own and the three-language comparison sheet, and rewrite
the release notes so all three are listed."""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAWS = "/home/ashleyyan/.openclaw/workspace/CORE_LAWS.md"
OWNER = "PSPNDSGBASP"
REPO = "ranma-no-violin-zh"
TAG = "v1.0-windows"

NOTES = """## 《魔法提琴手》Windows x64 移植版 v1.0

《ハーメルンのバイオリン》（**Ranma no Violin**，1994）嘅 Windows 原生移植版，
支援 **日本語 / 简体中文 / 繁體中文** 三個語言版本。

移植基於 [snesrecomp](https://github.com/RetroPortingToolkit/snesrecomp) 靜態
重編譯框架：整台 SNES 主機（65c816 CPU、PPU、DMA、音效）重新編譯／模擬，
唔係逐幀錄影。漢化係 ROM 層面嘅 IPS 補丁，譯文同中文點陣字型由 ROM 自己畫。

![三語對照](https://github.com/PSPNDSGBASP/ranma-no-violin-zh/raw/main/docs/screenshots/compare_three_langs.png)

### 下載

| 檔案 | 用途 |
|---|---|
| `ranma-zh-win64-3lang-norom.zip` | Windows x64 移植版（EXE + 補丁 + 說明 + 截圖），**唔含 ROM** |
| `Ranma_ZH-CN.ips` | 简体中文 IPS 補丁（淨係想要補丁就下載呢個） |
| `Ranma_ZH-TW.ips` | 繁體中文 IPS 補丁（淨係想要補丁就下載呢個） |
| `compare_three_langs.png` | 三語對照截圖（日 / 簡 / 繁，移植版實際畫面） |

### 點樣玩（移植版）

1. 準備一份合法擁有嘅日文原版 ROM（**1,572,864 bytes / CRC32 `fb500926`**）
2. 解壓 zip，將原版 ROM 改名 `ranma_jp.sfc`，放入 `roms\\`
3. 雙擊 `開始遊戲.bat`，喺語言選擇器揀語言
   （簡體／繁體由 EXE 內置嘅 IPS 即時套用，唔使另外打補丁、唔使裝 Python）

### 點樣用（淨係想要 IPS）

```bash
python3 patches/ips_tool.py apply ranma_jp.sfc Ranma_ZH-CN.ips ranma_cn.sfc
python3 patches/ips_tool.py verify ranma_cn.sfc
```

⚠️ 呢兩份補丁用**絕對 offset**，而且要**由 1.5 MB 擴容到 2 MB** 先套用
（新增 bank 放中文點陣字型 + 翻譯引擎）。詳情睇 repo 內 `patches/IPS格式說明.txt`。

### 授權

漢化翻譯（IPS 內嘅譯文同中文點陣字型）：© **Ashley Yan**，授權
**CC BY-NC-SA 4.0**（署名 / 非商用 / 相同方式共享）。
移植框架：snesrecomp。遊戲版權屬原版版權方所有，本 release **唔包含任何遊戲 ROM**。
"""


def tokens():
    out = []
    if os.path.exists(LAWS):
        blob = open(LAWS, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b", blob):
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def api(method, path, tok, payload=None, upload=False, out="/tmp/gh_body.json"):
    cmd = ["curl", "-sS", "-m", "300", "-o", out, "-w", "%{http_code}",
           "-X", method, "-H", "Authorization: Bearer " + tok,
           "-H", "Accept: application/vnd.github+json"]
    if upload:
        cmd += ["-H", "Content-Type: application/octet-stream", "--data-binary", "@" + payload]
    elif payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(payload)]
    cmd.append(path)
    code = subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    body = open(out, "rb").read()
    try:
        return code, json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return code, body[:300]


def pick_token():
    for t in tokens():
        out = subprocess.run(["curl", "-sS", "-m", "30", "-D", "-", "-o", "/dev/null",
                              "-H", "Authorization: Bearer " + t,
                              "https://api.github.com/user"], capture_output=True, text=True).stdout
        for l in out.splitlines():
            if l.lower().startswith("x-oauth-scopes") and "repo" in l.lower():
                return t
    raise SystemExit("no token with repo scope")


def main():
    tok = pick_token()
    code, rel = api("GET", "https://api.github.com/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG), tok)
    if code != "200":
        raise SystemExit("release not found: %s" % code)
    rid = rel["id"]
    upload_url = rel["upload_url"].split("{")[0]

    code, _ = api("PATCH", "https://api.github.com/repos/%s/%s/releases/%d" % (OWNER, REPO, rid), tok,
                  {"body": NOTES, "name": "魔法提琴手 v1.0 Windows 移植版"})
    print("release notes:", code)

    assets = [
        (os.path.join(ROOT, "ranma-zh-win64-3lang-norom.zip"), "ranma-zh-win64-3lang-norom.zip"),
        (os.path.join(ROOT, "patches", "Ranma_ZH-CN.ips"), "Ranma_ZH-CN.ips"),
        (os.path.join(ROOT, "patches", "Ranma_ZH-TW.ips"), "Ranma_ZH-TW.ips"),
        (os.path.join(ROOT, "docs", "screenshots", "compare_three_langs.png"), "compare_three_langs.png"),
    ]

    existing = {a["name"]: a for a in rel.get("assets", [])}
    for path, name in assets:
        if not os.path.exists(path):
            print("missing", path)
            continue
        if name in existing:
            api("DELETE", "https://api.github.com/repos/%s/%s/releases/assets/%d"
                % (OWNER, REPO, existing[name]["id"]), tok)
            time.sleep(1)
        code, body = api("POST", upload_url + "?name=" + name, tok, path, upload=True)
        print("upload", name, code, (body.get("size") if isinstance(body, dict) else body))


if __name__ == "__main__":
    main()
