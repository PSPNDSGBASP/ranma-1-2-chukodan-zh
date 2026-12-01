# 《魔法提琴手》Windows 移植版

《ハーメルンのバイオリン》（**Ranma no Violin**，1994 年 SNES 作品）嘅
Windows x64 原生移植版，支援 **日本語 / 简体中文 / 繁體中文**。

移植基於 [snesrecomp](https://github.com/RetroPortingToolkit/snesrecomp) 靜態
重編譯框架：整台遊戲機（65c816 CPU、PPU、DMA、音效）喺 PC 上重新編譯 /
模擬，唔係逐幀錄影，所以反應時間同原機一樣。

漢化係 ROM 層面嘅 IPS 補丁：補丁內含中文點陣字型同改寫過嘅 65c816
程式，所以譯文係真係由 ROM 自己畫出嚟。

## 下載

去 [Releases](https://github.com/PSPNDSGBASP/ranma-no-violin-zh/releases) 攞
`ranma-zh-win64-3lang-norom.zip`。

⚠️ 發布包【唔包含任何 ROM 檔案】。你必須自己準備一份合法擁有嘅日版原版 ROM。

## 點樣玩

1. 解壓 `ranma-zh-win64-3lang-norom.zip`
2. 將日版原版 ROM 改名做 `ranma_jp.sfc`，放入 `roms\` 資料夾
3. 雙擊 `開始遊戲.bat`
4. 喺語言選擇器揀 **日本語 / 简体中文 / 繁體中文**
   （中文版本由 EXE 內置嘅 IPS 補丁即時套用，唔使事先打好補丁，
   亦都唔使裝 Python）

原版 ROM 校驗：

| | |
|---|---|
| 大小 | 1,572,864 bytes（12 Mbit LoROM） |
| CRC32 | `fb500926` |
| MD5 | `5b042f9443d8338e0eb7e2604f9a3363` |
| SHA1 | `9a1451c46b10d1c6b85f1bbd9825805d9171fb2d` |
| SHA256 | `078b9c48524ec20a0ce4bde69c581e446dcacb28033574e344801b4fd2872ad7` |

## 由源碼砌

```bash
git clone https://github.com/PSPNDSGBASP/ranma-no-violin-zh.git
cd ranma-no-violin-zh
# 框架（snesrecomp + recomp-ui）
git submodule update --init --recursive
# 生成 src/patch_data.h（把兩份 IPS 內嵌成 C array）
python3 scripts/gen_patch_data.py
# 用自己嘅 ROM 生成重編譯碼
SNESRECOMP_ROM=/path/to/ranma_jp.sfc ./tools/regen.sh
# 編譯（Windows x64）
cmake -S . -B build-win64 -DCMAKE_TOOLCHAIN_FILE=cmake/mingw-w64-x86_64.cmake \
      -DCMAKE_BUILD_TYPE=Release
cmake --build build-win64 -j
```

## 專案結構

| 位置 | 內容 |
|---|---|
| `src/` | 主程式、語言選擇器、IPS 執行時套用器（`rom_patch.c`） |
| `recomp/` | 分析設定（vectors / symbols） |
| `patches/` | 兩份漢化 IPS 補丁 + 打補丁工具 |
| `scripts/` | 打包、發佈、補丁工具 |
| `docs/README_ZH.txt` | 玩家說明書（隨包附） |

## 授權

- 漢化翻譯（IPS 內嘅譯文同中文點陣字型）：© **Ashley Yan**，
  授權 **CC BY-NC-SA 4.0**（署名 / 非商用 / 相同方式分享）
- 移植框架：[snesrecomp](https://github.com/RetroPortingToolkit/snesrecomp)
- 遊戲本身版權屬原版版權方所有，本 repo 同發布包都唔包含任何遊戲 ROM
