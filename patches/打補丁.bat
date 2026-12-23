@echo off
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
echo   ==== 《魔法提琴手》漢化補丁工具 ====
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

if not exist "..\roms" mkdir "..\roms"

echo.
echo   正在打補丁（會自動把 1.5 MB 原版擴容到 2 MB 再套用 IPS）...
%PY% ips_tool.py apply "!BASE!" "!IPS!" "..\roms\!OUT!"
if errorlevel 1 (
  echo.
  echo   補丁失敗。請檢查原版 ROM 係咪乾淨嘅日版 1.5 MB 檔
  echo   （CRC32 應該係 b473f453）。
  pause
  exit /b 1
)

echo.
echo   搞掂！已經寫入：..\roms\!OUT!
echo   依家可以雙擊 開始遊戲.bat，開機後揀返同一個語言版本。
echo.
pause
endlocal
