# 亂馬1/2 朱貓團的秘寶 — Windows x64 原生移植

《亂馬1/2 朱貓團的秘寶》（日版原名《らんま1/2 赤猫技風法》，Ranma 1/2 - Akanekodan
Teki Hihou，Toei 1994）嘅 Windows x64 原生移植（snesrecomp），
附 **簡體中文 (ZH-CN v2.10)** 同 **繁體中文 (ZH-TW v2.10)** 兩套漢化，開機即揀語言。

![三語對照](docs/screenshots/compare_three_langs.png)

## 點玩（玩家三步）

1. 自己準備**乾淨日版原版 ROM**（1.5 MB，LoROM），改名做 `ranma_jp.sfc`
   放入 `roms\` 資料夾。
2. 雙擊 `開始遊戲.bat`（或 `RanmaSNESRecomp.exe`）。
3. 喺語言選擇器揀 **日本語 / 简体中文 / 繁體中文** —— 簡繁漢化由 EXE 即場套用
   （內嵌補丁），唔需要另外裝 Python 或 patch 工具。選擇會記入 `lang.cfg`。

### 原版 ROM 校驗（一定要對得上）

| | |
|---|---|
| 大小 | 1,572,864 bytes (1.50 MB) |
| CRC32 | `b473f453` |
| MD5 | `9cb721e6323e8b0560d8284a70bc871d` |
| SHA1 | `9b5bb4b1d71e9fc566d9f8bb7d16431005d7b701` |
| SHA256 | `98a7d94481ba3caae94693c2d3a28dd54a4388a9d459975999d473becef477b6` |

## 漢化補丁（兩隻 IPS 都喺 `patches/`）

| 語言 | 補丁 | 輸出大小 | CRC32 | SHA256 |
|---|---|---|---|---|
| 简体中文 ZH-CN v2.10 | `Ranma_ZH-CN_v2.10.ips` | 4,194,304 | `899a35ec` | `38c45501…79b0d` |
| 繁體中文 ZH-TW v2.10 | `Ranma_ZH-TW_v2.10.ips` | 4,194,304 | `135c128f` | `d2102269…58b2d` |

> ⚠️ 補丁唔係打落 1.5 MB 原版，而係打落**擴容到 4 MB** 嘅映像
> （漢化嘅中文字型同新寫嘅 65c816 程式擺喺原版冇嘅 LoROM bank `$30`+）。
> `patches/ips_tool.py` 會自動做齊「擴容 + 打補丁 + 驗證」，唔使你操心：

```bash
python3 patches/ips_tool.py apply "原版.sfc" patches/Ranma_ZH-CN_v2.10.ips roms/ranma_cn.sfc
python3 patches/ips_tool.py apply "原版.sfc" patches/Ranma_ZH-TW_v2.10.ips roms/ranma_tw.sfc
python3 patches/ips_tool.py verify roms/ranma_cn.sfc     # 核對 crc32 / sha256
```

想手動用 Flips / Lunar IPS / Rom Patcher JS 都得 —— 補丁用**絕對 offset**，
標準 IPS 語義（`PATCH` … `EOF`，`length == 0` = RLE：2 bytes count + 1 byte value）。
不過記得**先擴容到 4 MB**再套，詳見 `patches/IPS格式說明.txt`。

## 內容

```
RanmaSNESRecomp.exe     主程式（Windows x64，靜態連結，免安裝）
開始遊戲.bat            雙擊即玩
roms\                   放你自己嘅 ranma_jp.sfc（呢個 repo 唔會提供 ROM）
patches\                兩個 IPS 補丁 + ips_tool.py + 打補丁.bat + 格式說明
docs\README_ZH.txt      中文說明（詳細）
docs\screenshots\       三語截圖 + 對照圖
```

## 由原始碼編譯

```bash
git clone https://github.com/PSPNDSGBASP/ranma-1-2-chukodan-zh
cd ranma-1-2-chukodan-zh
git submodule update --init --recursive      # snesrecomp / recomp-ui

# 1) 由你自己嘅 ROM 生成 recompiler 輸出（src/gen）—— 唔會入 git
SNESRECOMP_ROM=/path/to/ranma_zh_cn.sfc tools/regen.sh

# 2) Windows x64（MinGW-w64 交叉編譯）
cmake -S . -B build-win64 -DCMAKE_TOOLCHAIN_FILE=cmake/mingw-w64-x86_64.cmake -DCMAKE_BUILD_TYPE=Release
cmake --build build-win64 -j$(nproc)
```

`src/gen/`、`recomp/funcs.h`、ROM 同補丁輸出嘅映像一律唔入版控（見 `.gitignore`）。

## 專案設定重點（方便接手）

- 卡帶：**LoROM**，漢化後映像 4 MB；向量 `RESET $8000` / `NMI $8133` / `IRQ $8184`（little-endian）。
- `rom_identity.txt`：乾淨日版原版（1.5 MB）嘅 identity；三個 revision digest（日/簡/繁）
  喺 `src/main.c` 嘅 `kRomRevisions[]`。
- `recomp/bank00.cfg` + `recomp/symbols.toml`：LLE-first seed。
  ⚠️ 三個 vector **唔可以全部 `force_lle`** —— analyser 會冇 root 而 emit 唔到任何嘢。
  現時只 `force_lle` RESET/NMI，IRQ 留返做 analyser 嘅 root。
- `src/rom_patch.c`：runtime IPS applier（會自動擴容到補丁需要嘅大小）。
- 漢化作者：**Ashley Yan**（見 `docs/README_ZH.txt`）。

## 版權

- 程式碼：見 `LICENSE`。
- 漢化補丁（`patches/*.ips`）：**CC BY-NC-SA 4.0**，作者 Ashley Yan。
- 唔提供任何 ROM 映像。原版遊戲版權屬 Toei / 原權利人所有。
