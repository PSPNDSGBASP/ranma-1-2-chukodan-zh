/*
 * lang_chooser.c - a small Win32 picker for the three dumps.
 *
 * Deliberately plain Win32/GDI: it runs before the framework boots, so it
 * must not fight the framework's SDL/ImGui setup for the video device. A
 * self-contained window that comes up, is clicked, and goes away is the
 * least surprising thing to do here.
 *
 * Picking Simplified or Traditional Chinese does not require a patched ROM
 * on disk: the picker applies the bundled IPS patch to the original image in
 * roms\ and writes the result next to it.
 */
#include "lang_chooser.h"
#include "rom_patch.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

typedef struct {
    const char *file;   /* relative to the executable, ASCII on purpose */
    const wchar_t *label;
    int lang;           /* RANMA_LANG_* */
} LangOption;

static const LangOption kOptions[] = {
    { "roms\\ranma_jp.sfc", L"日本語 (Japanese original)", RANMA_LANG_JP },
    { "roms\\ranma_cn.sfc", L"简体中文 (Simplified Chinese)", RANMA_LANG_CN },
    { "roms\\ranma_tw.sfc", L"繁體中文 (Traditional Chinese)", RANMA_LANG_TW },
};
#define NUM_OPTIONS ((int)(sizeof(kOptions) / sizeof(kOptions[0])))

#define ID_OPTION_BASE 100
#define ID_START       200
#define ID_QUIT        201

static char g_exeDir[MAX_PATH];
static char g_choicePath[MAX_PATH];
static int  g_choiceIndex = -1;
static int  g_quit = 0;
static HWND g_hwnd;
static HWND g_startBtn;
static HWND g_quitBtn;
static HWND g_hint;

static void build_exe_dir(void) {
    char buf[MAX_PATH];
    DWORD n = GetModuleFileNameA(NULL, buf, (DWORD)sizeof(buf));
    if (!n || n >= sizeof(buf)) { g_exeDir[0] = '\0'; return; }
    buf[sizeof(buf) - 1] = '\0';
    char *slash = strrchr(buf, '\\');
    if (slash) *slash = '\0';
    snprintf(g_exeDir, MAX_PATH, "%s", buf);
}

static int option_path(int index, char *out, size_t max_len) {
    if (index < 0 || index >= NUM_OPTIONS) return 0;
    snprintf(out, max_len, "%s\\%s", g_exeDir, kOptions[index].file);
    return 1;
}

static int file_exists(const char *path) {
    DWORD a = GetFileAttributesA(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

/* The remembered choice: one ASCII file name per line in lang.cfg. */
static int read_remembered(int *index) {
    char cfg[MAX_PATH];
    snprintf(cfg, sizeof cfg, "%s\\lang.cfg", g_exeDir);
    FILE *f = fopen(cfg, "rb");
    if (!f) return 0;
    char line[260];
    int found = -1;
    while (fgets(line, sizeof(line), f)) {
        size_t len = strlen(line);
        while (len && (line[len - 1] == '\r' || line[len - 1] == '\n')) line[--len] = '\0';
        for (int i = 0; i < NUM_OPTIONS; ++i) {
            const char *base = strrchr(kOptions[i].file, '\\');
            base = base ? base + 1 : kOptions[i].file;
            if (!strcmp(line, base)) found = i;
        }
    }
    fclose(f);
    if (found < 0) return 0;
    return 1;
}

static void remember(int index) {
    char cfg[MAX_PATH];
    snprintf(cfg, sizeof cfg, "%s\\lang.cfg", g_exeDir);
    const char *base = strrchr(kOptions[index].file, '\\');
    base = base ? base + 1 : kOptions[index].file;
    FILE *f = fopen(cfg, "wb");
    if (!f) return;
    fprintf(f, "%s\n", base);
    fclose(f);
}

static HFONT make_font(int px, int weight) {
    return CreateFontW(-px, 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET,
                       OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                       DEFAULT_PITCH | FF_DONTCARE, L"Microsoft JhengHei UI");
}

static void apply_font(HWND parent, HFONT font) {
    HWND child = GetWindow(parent, GW_CHILD);
    while (child) {
        SendMessageW(child, WM_SETFONT, (WPARAM)font, TRUE);
        child = GetWindow(child, GW_HWNDNEXT);
    }
}

static LRESULT CALLBACK picker_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
    case WM_CREATE: {
        HFONT title = make_font(22, FW_BOLD);
        HFONT body = make_font(17, FW_NORMAL);
        HFONT small = make_font(13, FW_NORMAL);
        g_hint = CreateWindowExW(0, L"STATIC",
            L"請選擇遊戲語言版本：", WS_CHILD | WS_VISIBLE,
            40, 30, 520, 30, hwnd, NULL, NULL, NULL);
        for (int i = 0; i < NUM_OPTIONS; ++i) {
            CreateWindowExW(0, L"BUTTON", kOptions[i].label,
                            WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_PUSHBUTTON,
                            40, 76 + i * 58, 520, 46, hwnd,
                            (HMENU)(INT_PTR)(ID_OPTION_BASE + i), NULL, NULL);
        }
        g_startBtn = CreateWindowExW(0, L"BUTTON", L"開始遊戲",
                                     WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_DEFPUSHBUTTON,
                                     40, 262, 250, 46, hwnd, (HMENU)(INT_PTR)ID_START, NULL, NULL);
        g_quitBtn = CreateWindowExW(0, L"BUTTON", L"離開",
                                    WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_PUSHBUTTON,
                                    310, 262, 250, 46, hwnd, (HMENU)(INT_PTR)ID_QUIT, NULL, NULL);
        CreateWindowExW(0, L"STATIC",
                        L"提示：請先將日版原版 ROM 放入 roms 資料夾，程式會自動打上漢化補丁。",
                        WS_CHILD | WS_VISIBLE,
                        40, 320, 520, 22, hwnd, NULL, NULL, NULL);
        apply_font(hwnd, body);
        SendMessageW(g_hint, WM_SETFONT, (WPARAM)title, TRUE);
        for (HWND c = GetWindow(hwnd, GW_CHILD); c; c = GetWindow(c, GW_HWNDNEXT)) {
            if (GetDlgCtrlID(c) == 0) SendMessageW(c, WM_SETFONT, (WPARAM)small, TRUE);
        }
        return 0;
    }
    case WM_COMMAND: {
        int id = LOWORD(wp);
        if (id >= ID_OPTION_BASE && id < ID_OPTION_BASE + NUM_OPTIONS) {
            g_choiceIndex = id - ID_OPTION_BASE;
            EnableWindow(g_startBtn, TRUE);
            wchar_t note[256];
            swprintf(note, 256, L"已選擇：%s", kOptions[g_choiceIndex].label);
            SetWindowTextW(g_hint, note);
            return 0;
        }
        if (id == ID_START) { DestroyWindow(hwnd); return 0; }
        if (id == ID_QUIT) { g_quit = 1; DestroyWindow(hwnd); return 0; }
        return 0;
    }
    case WM_CLOSE:
        DestroyWindow(hwnd);
        return 0;
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

static int show_picker(void) {
    WNDCLASSEXW wc;
    memset(&wc, 0, sizeof(wc));
    wc.cbSize = sizeof(wc);
    wc.lpfnWndProc = picker_proc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
    wc.lpszClassName = L"RanmaLangPicker";
    RegisterClassExW(&wc);
    g_hwnd = CreateWindowExW(WS_EX_DLGMODALFRAME, wc.lpszClassName,
                             L"魔法提琴手 — 選擇語言版本",
                             WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU,
                             CW_USEDEFAULT, CW_USEDEFAULT, 600, 400,
                             NULL, NULL, wc.hInstance, NULL);
    if (!g_hwnd) return 0;
    ShowWindow(g_hwnd, SW_SHOW);
    UpdateWindow(g_hwnd);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return !g_quit && g_choiceIndex >= 0;
}

/* The language a --lang argument names, or -1. */
static int lang_from_code(const char *code)
{
    if (!code) return -1;
    if (!strcmp(code, "jp") || !strcmp(code, "ja") || !strcmp(code, "jpn")) return RANMA_LANG_JP;
    if (!strcmp(code, "cn") || !strcmp(code, "sc") || !strcmp(code, "zh-cn")) return RANMA_LANG_CN;
    if (!strcmp(code, "tw") || !strcmp(code, "tc") || !strcmp(code, "zh-tw")) return RANMA_LANG_TW;
    return -1;
}

char *ranma_choose_language_rom(int argc, char **argv) {
    int force_picker = 0;
    int wanted_lang = -1;
    /* A ROM named on the command line wins over the picker. */
    for (int i = 1; i < argc; ++i) {
        if (!argv[i] || !argv[i][0]) continue;
        if (!strcmp(argv[i], "--lang")) {
            force_picker = 1;
            /* --lang cn / --lang=cn picks a language without the picker. */
            if (i + 1 < argc && argv[i + 1]) {
                int lang = lang_from_code(argv[i + 1]);
                if (lang >= 0) { wanted_lang = lang; i++; }
            }
            continue;
        }
        if (!strncmp(argv[i], "--lang=", 7)) {
            int lang = lang_from_code(argv[i] + 7);
            if (lang >= 0) wanted_lang = lang;
            continue;
        }
        if (!strcmp(argv[i], "--rom")) return NULL;
        if (argv[i][0] == '-') continue;
        size_t len = strlen(argv[i]);
        if (len > 4 && (!strcmp(argv[i] + len - 4, ".sfc") ||
                        !strcmp(argv[i] + len - 4, ".smc")))
            return NULL;
    }

    /* Headless runs (the test harness) must not block on a window. */
    const char *video = getenv("SDL_VIDEODRIVER");
    int headless = (video && !strcmp(video, "dummy"));
    for (int i = 1; i < argc; ++i)
        if (argv[i] && !strcmp(argv[i], "--no-launcher")) headless = 1;

    build_exe_dir();
    if (!g_exeDir[0]) return NULL;

    /* --lang cn|tw|jp: no window, just prepare that language's image. */
    if (wanted_lang >= 0) {
        char prepared[MAX_PATH];
        char err[512];
        if (ranma_prepare_rom(g_exeDir, wanted_lang,
                               prepared, sizeof prepared, err, sizeof err) != 0) {
            fprintf(stderr, "[Lang] %s\n", err);
            return NULL;
        }
        printf("[Lang] Selected ROM: %s\n", prepared);
        return strdup(prepared);
    }

    if (headless) return NULL;

    /* The original image every patch applies to. */
    char base_path[MAX_PATH];
    snprintf(base_path, sizeof base_path, "%s\\roms\\ranma_jp.sfc", g_exeDir);
    int have_base = file_exists(base_path);

    if (!force_picker) {
        int remembered = -1;
        if (read_remembered(&remembered) && remembered >= 0) {
            char prepared[MAX_PATH];
            char err[512];
            if (ranma_prepare_rom(g_exeDir, kOptions[remembered].lang,
                                   prepared, sizeof prepared, err, sizeof err) == 0) {
                printf("[Lang] Using remembered ROM: %s\n", prepared);
                return strdup(prepared);
            }
        }
    }

    int any = 0;
    for (int i = 0; i < NUM_OPTIONS; ++i) {
        char path[MAX_PATH];
        if (option_path(i, path, sizeof(path)) && file_exists(path)) any = 1;
    }
    if (!any && !have_base) return NULL;   /* nothing to pick: let the framework resolve */

    if (!show_picker()) return NULL;

    char prepared[MAX_PATH];
    char err[512];
    if (ranma_prepare_rom(g_exeDir, kOptions[g_choiceIndex].lang,
                           prepared, sizeof prepared, err, sizeof err) != 0) {
        MessageBoxA(NULL, err, "魔法提琴手", MB_OK | MB_ICONERROR);
        return NULL;
    }
    remember(g_choiceIndex);
    printf("[Lang] Selected ROM: %s\n", prepared);
    return strdup(prepared);
}

#else /* !_WIN32 */

/* No picker on other platforms: the framework's own ROM resolution runs. */
char *ranma_choose_language_rom(int argc, char **argv) {
    (void)argc;
    (void)argv;
    return NULL;
}

#endif /* _WIN32 */
