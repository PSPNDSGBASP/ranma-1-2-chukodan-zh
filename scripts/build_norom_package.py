#!/usr/bin/env python3
"""Stage the ROM-free Windows package for the 《亂馬1/2 朱貓團的秘寶》 port.

The package contains the executable, the launcher scripts, the two IPS
patches and the tooling -- but no ROM image at all. The player drops the
clean Japanese dump into roms\\ and the executable patches it at run time
(打補丁.bat is there for players who prefer to do it by hand).
"""
import hashlib
import os
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build-win64")
SRC = os.path.join(ROOT, "release-zh-win64")
STAGE = os.path.join(ROOT, "release-zh-win64-norom")
ZIP = os.path.join(ROOT, "ranma-zh-win64-3lang-norom.zip")
ZIP_NAME = "ranma-zh-win64-3lang-norom.zip"

ROM_HINT = """呢個資料夾係故意留空嘅。

請自己準備「乾淨日文原版 ROM」，改名做 ranma_jp.sfc 放入呢度：

  roms\\ranma_jp.sfc     日文原版（簡體／繁體漢化會由 EXE 自動產生）

原版 ROM 校驗（一定要對得上先 patch 得到）：
  大小 1,572,864 bytes / CRC32 b473f453
  MD5 9cb721e6323e8b0560d8284a70bc871d
  SHA1 9b5bb4b1d71e9fc566d9f8bb7d16431005d7b701
  SHA256 98a7d94481ba3caae94693c2d3a28dd54a4388a9d459975999d473becef477b6

詳情睇 README_ZH.txt。
"""

START_BAT = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
RanmaSNESRecomp.exe
"""

PATCH_BAT = """@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" (
  where python >nul 2>nul && set PY=python
)
if "%PY%"=="" (
  echo.
  echo   搵唔到 Python 3。
  echo   請安裝 Python 3 (https://www.python.org/downloads/windows/)
  echo   或者直接用 EXE 開機，佢會自動幫你打補丁。
  echo.
  pause
  exit /b 1
)

echo.
echo   ==== 《亂馬1/2 朱貓團的秘寶》漢化補丁工具 ====
echo.
echo   請選擇語言版本：
echo     1 = 简体中文 (Simplified Chinese)
echo     2 = 繁體中文 (Traditional Chinese)
echo.
set SEL=
set /p SEL=輸入 1 / 2 再按 Enter:

if "%SEL%"=="1" (set IPS=Ranma_ZH-CN_v2.10.ips& set OUT=ranma_cn.sfc& set LANGNAME=简体中文)
if "%SEL%"=="2" (set IPS=Ranma_ZH-TW_v2.10.ips& set OUT=ranma_tw.sfc& set LANGNAME=繁體中文)
if "!IPS!"=="" (
  echo   冇揀到版本，掰啦。
  pause
  exit /b 1
)

echo.
echo   已選擇：!LANGNAME!
echo.
if "%~1"=="" (
  set BASE=
  set /p BASE=請輸入原版 ROM 完整路徑（可拖檔案入嚟）:
) else (
  set BASE=%~1
)
if "!BASE!"=="" (
  echo   冇指定原版 ROM，掰啦。
  pause
  exit /b 1
)
if not exist "!BASE!" (
  echo   搵唔到：!BASE!
  pause
  exit /b 1
)

if not exist "..\\roms" mkdir "..\\roms"

echo.
echo   正在打補丁（會自動把 1.5 MB 原版擴容到 4 MB 再套用 IPS）...
%PY% ips_tool.py apply "!BASE!" "!IPS!" "..\\roms\\!OUT!"
if errorlevel 1 (
  echo.
  echo   補丁失敗。請檢查原版 ROM 係咪乾淨嘅日版 1.5 MB 檔
  echo   （CRC32 應該係 b473f453）。
  pause
  exit /b 1
)

echo.
echo   搞掂！已經寫入：..\\roms\\!OUT!
echo   依家可以雙擊 開始遊戲.bat，開機後揀返同一個語言版本。
echo.
pause
endlocal
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage():
    if os.path.isdir(SRC):
        shutil.rmtree(SRC)
    os.makedirs(SRC)

    # The executable and the framework's staged data.
    shutil.copy2(os.path.join(BUILD, "RanmaSNESRecomp.exe"), SRC)
    for name in ("assets", "mods"):
        src = os.path.join(BUILD, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(SRC, name))
    for name in ("config.ini", "keybinds.ini"):
        src = os.path.join(BUILD, name)
        if os.path.exists(src):
            shutil.copy2(src, SRC)

    # The patches and the patch tool.
    patches = os.path.join(SRC, "patches")
    os.makedirs(patches)
    for name in ("Ranma_ZH-CN_v2.10.ips", "Ranma_ZH-TW_v2.10.ips", "IPS格式說明.txt"):
        src = os.path.join(ROOT, "patches", name)
        if os.path.exists(src):
            shutil.copy2(src, patches)
    shutil.copy2(os.path.join(ROOT, "scripts", "ips_tool.py"), patches)
    with open(os.path.join(patches, "打補丁.bat"), "w", encoding="utf-8") as f:
        f.write(PATCH_BAT)

    # The player supplies the ROM.
    roms = os.path.join(SRC, "roms")
    os.makedirs(roms)
    with open(os.path.join(roms, "請放原版ROM.txt"), "w", encoding="utf-8") as f:
        f.write(ROM_HINT)

    with open(os.path.join(SRC, "開始遊戲.bat"), "w", encoding="utf-8") as f:
        f.write(START_BAT)

    shutil.copy2(os.path.join(ROOT, "docs", "README_ZH.txt"), SRC)

    # The three-language comparison sheet (the pictures in it come from the
    # port itself, not from the ROM).
    shots = os.path.join(ROOT, "docs", "screenshots")
    if os.path.isdir(shots):
        dst = os.path.join(SRC, "screenshots")
        os.makedirs(dst)
        for n in ("compare_three_langs.png", "shot_jp.png", "shot_cn.png", "shot_tw.png"):
            p = os.path.join(shots, n)
            if os.path.exists(p):
                shutil.copy2(p, dst)
    print("staged", SRC)


def build_zip():
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    shutil.copytree(SRC, STAGE)

    removed = []
    for dirpath, _dirs, files in os.walk(STAGE):
        for fn in files:
            if fn.lower().endswith((".sfc", ".smc", ".bin", ".fig", ".sfc2", ".srm")):
                p = os.path.join(dirpath, fn)
                removed.append(os.path.relpath(p, STAGE))
                os.remove(p)
    print("removed_rom_files=%d" % len(removed))
    for r in removed:
        print("  ", r)

    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, _dirs, files in os.walk(STAGE):
            for fn in files:
                p = os.path.join(dirpath, fn)
                z.write(p, os.path.relpath(p, STAGE))
    size = os.path.getsize(ZIP)
    print("zip %s bytes=%d sha256=%s" % (ZIP, size, sha256(ZIP)))
    return ZIP


if __name__ == "__main__":
    stage()
    build_zip()
