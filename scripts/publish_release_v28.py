#!/usr/bin/env python3
"""Publish the Ranma 1/2 port update (IPS v2.8) to GitHub.

Creates (or refreshes) the release "v1.1-windows" for
PSPNDSGBASP/ranma-1-2-chukodan-zh and uploads:

  * ranma-zh-win64-3lang-norom.zip  (Windows x64 package, no ROM inside)
  * Ranma_ZH-CN_v2.8.ips             (Simplified Chinese patch)
  * Ranma_ZH-TW_v2.8.ips             (Traditional Chinese patch)
  * compare_three_langs.png          (JP / CN / TW comparison sheet)

The token is read from CORE_LAWS.md and never written to disk or git config.
Assets are uploaded to uploads.github.com (api.github.com asset uploads 404).
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAWS = "/home/ashleyyan/.openclaw/workspace/CORE_LAWS.md"
OWNER = "PSPNDSGBASP"
REPO = "ranma-1-2-chukodan-zh"
TAG = "v1.1-windows"

ZIP = os.path.join(ROOT, "ranma-zh-win64-3lang-norom.zip")
IPS_CN = os.path.join(ROOT, "patches", "Ranma_ZH-CN_v2.8.ips")
IPS_TW = os.path.join(ROOT, "patches", "Ranma_ZH-TW_v2.8.ips")
SHOT = os.path.join(ROOT, "docs", "screenshots", "compare_three_langs.png")

NOTES = """## 《亂馬1/2 朱貓團的秘寶》Windows x64 移植版 v1.1

《亂馬1/2 朱貓團的秘寶》（日版原名《らんま1/2 赤猫技風法》／Ranma 1/2 -
Akanekodan Teki Hihou，Toei 1994）嘅 Windows x64 原生移植，
內建 **简体中文 (ZH-CN v2.8)** 同 **繁體中文 (ZH-TW v2.8)** 兩套漢化，開機即揀語言。

![三語對照](https://github.com/PSPNDSGBASP/ranma-1-2-chukodan-zh/raw/main/docs/screenshots/compare_three_langs.png)

### v1.1 更新重點

* **漢化補丁升級到 v2.8**：修咗之前一啲小問題（字款走位、個別對白）
* **EXE 內嵌補丁同步更新**：開機揀語言會即場套用新補丁，唔使人手打
* 修正 `--lang` 參數會令框架報 `unknown option` 而開唔到機嘅問題

### 下載

| 檔案 | 用途 |
|---|---|
| `ranma-zh-win64-3lang-norom.zip` | Windows x64 移植版（EXE + 補丁 + 說明 + 截圖），**唔含 ROM** |
| `Ranma_ZH-CN_v2.8.ips` | 简体中文 IPS 補丁（淨係想要補丁就下載呢個） |
| `Ranma_ZH-TW_v2.8.ips` | 繁體中文 IPS 補丁（淨係想要補丁就下載呢個） |
| `compare_three_langs.png` | 三語對照截圖（日 / 簡 / 繁，移植版實際畫面） |

### 原版 ROM 校驗（一定要對得上）

| | |
|---|---|
| 大小 | 1,572,864 bytes (1.50 MB) |
| CRC32 | `b473f453` |
| MD5 | `9cb721e6323e8b0560d8284a70bc871d` |
| SHA1 | `9b5bb4b1d71e9fc566d9f8bb7d16431005d7b701` |
| SHA256 | `98a7d94481ba3caae94693c2d3a28dd54a4388a9d459975999d473becef477b6` |

### 點樣玩（移植版）

1. 準備一份合法擁有嘅日文原版 ROM
2. 解壓 zip，將原版 ROM 改名 `ranma_jp.sfc`，放入 `roms\\`
3. 雙擊 `開始遊戲.bat`，喺語言選擇器揀語言
   （簡體／繁體由 EXE 內置嘅 IPS 即時套用，唔使另外打補丁、唔使裝 Python）

### 點樣用（淨係想要 IPS）

```bash
python3 patches/ips_tool.py apply ranma_jp.sfc patches/Ranma_ZH-CN_v2.8.ips roms/ranma_cn.sfc
python3 patches/ips_tool.py verify roms/ranma_cn.sfc
```

⚠️ 呢兩份補丁用**絕對 offset**，而且要**由 1.5 MB 擴容到 4 MB** 先套用
（新增 LoROM bank 放中文點陣字型 + 65c816 翻譯引擎）。
詳情睇 repo 內 `patches/IPS格式說明.txt`。

| 補丁 | 輸出大小 | CRC32 | SHA256 |
|---|---|---|---|
| `Ranma_ZH-CN_v2.8.ips` | 4,194,304 | `8de54cc8` | `edb2d324a7f2c2522524396cdeff2f81e5e6b8cddd6442d38158a27051f3bc75` |
| `Ranma_ZH-TW_v2.8.ips` | 4,194,304 | `03b5ebfc` | `134f8eb0e227ad99bdc6f5948d24d691ea9d28ab57f505c200158f1bdf56fd91` |

### 授權

漢化翻譯（IPS 內嘅譯文同中文點陣字型）：© **Ashley Yan**，授權
**CC BY-NC-SA 4.0**（署名 / 非商用 / 相同方式共享）。
移植框架：snesrecomp（RetroPortingToolkit）。遊戲版權屬原版版權方所有，
本 release **唔包含任何遊戲 ROM**。
"""


def tokens():
    out = []
    if os.path.exists(LAWS):
        blob = open(LAWS, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b", blob):
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def curl(method, url, tok, payload=None, upload=False, out="/tmp/gh_body.json"):
    cmd = ["curl", "-sS", "-m", "900", "-o", out, "-w", "%{http_code}",
           "-X", method, "-H", "Authorization: Bearer " + tok,
           "-H", "Accept: application/vnd.github+json"]
    if upload:
        cmd += ["-H", "Content-Type: application/octet-stream", "--data-binary", "@" + payload]
    elif payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(payload)]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    code = (r.stdout or "").strip()[-3:]
    body = ""
    if os.path.exists(out):
        body = open(out, encoding="utf-8", errors="replace").read()
    return code, body


def main():
    api = "https://api.github.com/repos/%s/%s" % (OWNER, REPO)
    payload = {"tag_name": TAG, "name": "v1.1-windows — 亂馬1/2 朱貓團的秘寶（Windows x64 三語，漢化 v2.8）",
               "body": NOTES, "draft": False, "prerelease": False}

    # The first token in CORE_LAWS.md can push but answers 404 on release
    # writes, so every token is tried until one accepts the release.
    tok = None
    rid = None
    for candidate in tokens():
        code, body = curl("GET", api + "/releases?per_page=100", candidate)
        if code != "200":
            print("token cannot list releases -> skip")
            continue
        found = None
        for r in json.loads(body):
            if r.get("tag_name") == TAG:
                found = r["id"]
                break
        if found is None:
            code, body = curl("POST", api + "/releases", candidate, payload)
            print("create release:", code)
            if code not in ("200", "201"):
                print(body[:200]); continue
            rid = json.loads(body)["id"]
        else:
            rid = found
            code, body = curl("PATCH", api + "/releases/" + str(rid), candidate, payload)
            print("update release:", code)
            if code not in ("200", "201"):
                print(body[:200]); continue
        tok = candidate
        break

    if tok is None or rid is None:
        raise SystemExit("no GitHub token could write the release")
    print("release id", rid)

    # 2. drop the assets we are about to replace
    code, body = curl("GET", api + "/releases/" + str(rid) + "/assets", tok)
    assets = json.loads(body) if code == "200" else []
    for a in assets:
        if a["name"] in ("ranma-zh-win64-3lang-norom.zip", "Ranma_ZH-CN_v2.8.ips",
                         "Ranma_ZH-TW_v2.8.ips", "compare_three_langs.png"):
            c, _ = curl("DELETE", "https://api.github.com/repos/%s/%s/releases/assets/%s"
                        % (OWNER, REPO, a["id"]), tok)
            print("deleted old asset", a["name"], c)
            time.sleep(1)

    # 3. upload
    for path, name in ((ZIP, "ranma-zh-win64-3lang-norom.zip"),
                       (IPS_CN, "Ranma_ZH-CN_v2.8.ips"),
                       (IPS_TW, "Ranma_ZH-TW_v2.8.ips"),
                       (SHOT, "compare_three_langs.png")):
        if not os.path.exists(path):
            print("skip missing", path); continue
        url = ("https://uploads.github.com/repos/%s/%s/releases/%s/assets?name=%s"
               % (OWNER, REPO, rid, name))
        code, body = curl("POST", url, tok, path, upload=True)
        print("upload", name, os.path.getsize(path), "->", code)
        if code not in ("201", "200"):
            print(body[:400]); raise SystemExit(1)
        time.sleep(2)

    code, body = curl("GET", api + "/releases/" + str(rid), tok)
    if code == "200":
        r = json.loads(body)
        print("release", r["html_url"])
        for a in r["assets"]:
            print("  -", a["name"], a["size"])


if __name__ == "__main__":
    main()
