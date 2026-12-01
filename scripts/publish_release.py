#!/usr/bin/env python3
"""Publish the Ranma no Violin port to GitHub.

Creates the repository if it does not exist, publishes the release notes and
uploads the ROM-free Windows package as a release asset. The token is read
from CORE_LAWS.md and never written to disk or to git config.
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
REPO = "ranma-no-violin-zh"
TAG = "v1.0-windows"
ZIP = os.path.join(ROOT, "ranma-zh-win64-3lang-norom.zip")

NOTES = """## 《魔法提琴手》Windows x64 移植版 v1.0

《ハーメルンのバイオリン》（Ranma no Violin，1994）嘅 Windows 原生移植版，
支援 **日本語 / 简体中文 / 繁體中文** 三個語言版本。

移植基於 snesrecomp 靜態重編譯框架（整台 SNES 主機重新編譯／模擬，唔係
逐幀錄影），漢化係 ROM 層面嘅 IPS 補丁，譯文同中文點陣字型由 ROM 自己畫。

### 點樣玩

1. 準備一份合法擁有嘅日文原版 ROM（**1,572,864 bytes / CRC32 `fb500926`**）
2. 改名 `ranma_jp.sfc`，放入解壓後嘅 `roms\\` 資料夾
3. 雙擊 `開始遊戲.bat`，喺語言選擇器揀語言
   （簡體／繁體版本由 EXE 內置嘅 IPS 自動套用，唔使另外打補丁）

### 本次發布內容

| 檔案 | 說明 |
|---|---|
| `ranma-zh-win64-3lang-norom.zip` | Windows x64 免 ROM 版（EXE + 補丁 + 說明） |

⚠️ 本包【唔包含任何 ROM 檔案】，只包含你自己擁有嘅原版 ROM 嘅使用工具。

### 翻譯授權

漢化翻譯 © Ashley Yan，授權 CC BY-NC-SA 4.0（署名 / 非商用 / 相同方式分享）。
移植框架：snesrecomp（RetroPortingToolkit）。遊戲版權屬原版版權方所有。
"""


def tokens():
    out = []
    if os.path.exists(LAWS):
        blob = open(LAWS, encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b", blob):
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def api(method, path, tok, payload=None, raw=False, upload=False):
    cmd = ["curl", "-sS", "-m", "120", "-o", "/tmp/gh_body.json", "-w", "%{http_code}",
           "-X", method, "-H", "Authorization: Bearer " + tok,
           "-H", "Accept: application/vnd.github+json"]
    if upload:
        cmd += ["-H", "Content-Type: application/octet-stream"]
        cmd += ["--data-binary", "@" + payload]
    elif payload is not None:
        cmd += ["-H", "Content-Type: application/json"]
        cmd += ["--data-binary", json.dumps(payload)]
    cmd.append(path)
    code = subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    body = open("/tmp/gh_body.json", "rb").read()
    if raw:
        return code, body
    try:
        return code, json.loads(body.decode("utf-8", "replace"))
    except Exception:
        return code, body[:400]


def pick_token():
    for t in tokens():
        out = subprocess.run(["curl", "-sS", "-m", "30", "-D", "-", "-o", "/dev/null",
                              "-H", "Authorization: Bearer " + t,
                              "https://api.github.com/user"], capture_output=True, text=True).stdout
        if "x-oauth-scopes:" in out:
            line = [l for l in out.splitlines() if l.lower().startswith("x-oauth-scopes")][0]
            if "repo" in line.lower():
                return t
    raise SystemExit("no token with repo scope found")


def main():
    tok = pick_token()
    print("token selected")

    code, body = api("GET", "https://api.github.com/repos/%s/%s" % (OWNER, REPO), tok)
    if code == "404":
        print("creating repo", REPO)
        code, body = api("POST", "https://api.github.com/user/repos", tok, {
            "name": REPO,
            "description": "《魔法提琴手》(Ranma no Violin) SNES 漢化 Windows 移植版",
            "private": False,
            "auto_init": False,
        })
        print("create repo:", code, body.get("full_name") if isinstance(body, dict) else body)
    else:
        print("repo exists:", code)

    code, body = api("GET", "https://api.github.com/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG), tok)
    if code == "404":
        code, body = api("POST", "https://api.github.com/repos/%s/%s/releases" % (OWNER, REPO), tok, {
            "tag_name": TAG,
            "name": "魔法提琴手 v1.0 Windows 移植版",
            "body": NOTES,
            "draft": False,
            "prerelease": False,
        })
        print("create release:", code, body.get("upload_url") if isinstance(body, dict) else body)
        time.sleep(1)
    else:
        print("release exists:", code)

    code, body = api("GET", "https://api.github.com/repos/%s/%s/releases/tags/%s" % (OWNER, REPO, TAG), tok)
    upload_url = body.get("upload_url") if isinstance(body, dict) else None
    if not upload_url:
        raise SystemExit("no upload_url")

    # Replace an existing asset with the same name.
    name = os.path.basename(ZIP)
    assets = body.get("assets", []) if isinstance(body, dict) else []
    for a in assets:
        if a.get("name") == name:
            print("deleting old asset", a["id"])
            api("DELETE", "https://api.github.com/repos/%s/%s/releases/assets/%d" % (OWNER, REPO, a["id"]), tok)
            time.sleep(1)

    url = upload_url.split("{")[0] + "?name=" + name
    code, body = api("POST", url, tok, ZIP, upload=True)
    print("upload asset:", code, (body.get("browser_download_url") if isinstance(body, dict) else body))


if __name__ == "__main__":
    main()
