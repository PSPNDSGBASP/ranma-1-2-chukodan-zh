/*
 * rom_patch.c — apply a bundled IPS translation patch at run time.
 *
 * The player drops the original 《ハーメルンのバイオリン》 dump into roms\
 * and the executable produces the localized image itself, so nobody needs
 * Python or a patch tool on the machine that runs the game.
 *
 * IPS layout (the format both patches use):
 *     "PATCH" magic, then records of
 *         3 bytes  offset (absolute, big-endian)
 *         2 bytes  length (0 means an RLE record: 2 bytes count, 1 byte value)
 *         n bytes  data
 *     terminated by "EOF".
 *
 * Both patches address the target file absolutely and write beyond the end
 * of the 1.5 MB original image, so the image is grown (zero filled) to the
 * size the patch needs before the first record is applied.
 */
#include "rom_patch.h"
#include "patch_data.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

static int read_whole_file(const char *path, unsigned char **out, size_t *out_len)
{
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return 0; }
    long n = ftell(f);
    if (n < 0) { fclose(f); return 0; }
    rewind(f);
    unsigned char *buf = (unsigned char *)malloc((size_t)n ? (size_t)n : 1);
    if (!buf) { fclose(f); return 0; }
    size_t got = fread(buf, 1, (size_t)n, f);
    fclose(f);
    if (got != (size_t)n) { free(buf); return 0; }
    *out = buf;
    *out_len = got;
    return 1;
}

static int write_whole_file(const char *path, const unsigned char *data, size_t len)
{
    FILE *f = fopen(path, "wb");
    if (!f) return 0;
    size_t put = fwrite(data, 1, len, f);
    fclose(f);
    return put == len;
}

static void set_err(char *err, size_t err_max, const char *msg)
{
    if (!err || !err_max) return;
    snprintf(err, err_max, "%s", msg);
}

int ranma_apply_ips(const unsigned char *base, size_t base_len,
                      const unsigned char *ips, size_t ips_len,
                      unsigned char **out, size_t *out_len,
                      char *err, size_t err_max)
{
    if (!base || !ips || !out || !out_len) {
        set_err(err, err_max, "bad arguments");
        return 1;
    }
    if (ips_len < 8 || memcmp(ips, "PATCH", 5) != 0) {
        set_err(err, err_max, "not an IPS file (missing PATCH magic)");
        return 1;
    }

    size_t cap = base_len ? base_len : 1;
    unsigned char *rom = (unsigned char *)malloc(cap);
    if (!rom) { set_err(err, err_max, "out of memory"); return 1; }
    memcpy(rom, base, base_len);

    size_t i = 5;
    while (i < ips_len) {
        if (ips[i] == 'E' && i + 2 < ips_len &&
            ips[i + 1] == 'O' && ips[i + 2] == 'F')
            break;
        if (i + 5 > ips_len) break;
        size_t off = ((size_t)ips[i] << 16) | ((size_t)ips[i + 1] << 8) | (size_t)ips[i + 2];
        size_t size = ((size_t)ips[i + 3] << 8) | (size_t)ips[i + 4];
        i += 5;
        const unsigned char *data = NULL;
        unsigned char *rle = NULL;
        size_t data_len = 0;
        if (size == 0) {
            if (i + 3 > ips_len) { free(rom); set_err(err, err_max, "truncated IPS record"); return 1; }
            size_t count = ((size_t)ips[i] << 8) | (size_t)ips[i + 1];
            unsigned char value = ips[i + 2];
            i += 3;
            rle = (unsigned char *)malloc(count ? count : 1);
            if (!rle) { free(rom); set_err(err, err_max, "out of memory"); return 1; }
            memset(rle, value, count);
            data = rle;
            data_len = count;
        } else {
            if (i + size > ips_len) { free(rom); set_err(err, err_max, "truncated IPS record"); return 1; }
            data = ips + i;
            data_len = size;
            i += size;
        }
        if (off + data_len > cap) {
            size_t need = off + data_len;
            unsigned char *grown = (unsigned char *)realloc(rom, need);
            if (!grown) { free(rom); free(rle); set_err(err, err_max, "out of memory"); return 1; }
            memset(grown + cap, 0, need - cap);
            rom = grown;
            cap = need;
        }
        memcpy(rom + off, data, data_len);
        free(rle);
    }

    *out = rom;
    *out_len = cap;
    return 0;
}

static const char *rom_name_for(int lang)
{
    switch (lang) {
    case RANMA_LANG_JP: return "ranma_jp.sfc";
    case RANMA_LANG_CN: return "ranma_cn.sfc";
    case RANMA_LANG_TW: return "ranma_tw.sfc";
    default: return NULL;
    }
}

static const unsigned char *ips_for(int lang, size_t *len)
{
    switch (lang) {
    case RANMA_LANG_CN:
        *len = kIpsZhCnLen;
        return kIpsZhCn;
    case RANMA_LANG_TW:
        *len = kIpsZhTwLen;
        return kIpsZhTw;
    default:
        *len = 0;
        return NULL;
    }
}

#ifdef _WIN32
static void ensure_roms_dir(const char *exe_dir)
{
    char dir[MAX_PATH];
    snprintf(dir, sizeof dir, "%s\\roms", exe_dir);
    CreateDirectoryA(dir, NULL);
}

static int file_exists(const char *path)
{
    DWORD a = GetFileAttributesA(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}
#else
#include <sys/stat.h>
static void ensure_roms_dir(const char *exe_dir)
{
    char dir[1024];
    snprintf(dir, sizeof dir, "%s/roms", exe_dir);
    mkdir(dir, 0755);
}
static int file_exists(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fclose(f);
    return 1;
}
#endif

int ranma_prepare_rom(const char *exe_dir, int lang,
                       char *out_path, size_t out_max,
                       char *err, size_t err_max)
{
    const char *name = rom_name_for(lang);
    if (!exe_dir || !name || !out_path || !out_max) {
        set_err(err, err_max, "bad arguments");
        return 1;
    }
    ensure_roms_dir(exe_dir);

#ifdef _WIN32
    const char *sep = "\\";
#else
    const char *sep = "/";
#endif

    char target[1024];
    snprintf(target, sizeof target, "%s%sroms%s%s", exe_dir, sep, sep, name);

    /* Already there (the player patched it with the bundled tool, or a
     * previous run wrote it): use it as it is. */
    if (file_exists(target)) {
        snprintf(out_path, out_max, "%s", target);
        return 0;
    }

    /* The Japanese original is the base every patch applies to. */
    char base_path[1024];
    snprintf(base_path, sizeof base_path, "%s%sroms%sranma_jp.sfc",
             exe_dir, sep, sep);
    if (!file_exists(base_path)) {
        snprintf(err, err_max,
                 "搵唔到原版 ROM：roms\\ranma_jp.sfc\n"
                 "請先把你自己嘅日版原版 ROM 放入 roms 資料夾。");
        return 1;
    }

    size_t ips_len = 0;
    const unsigned char *ips = ips_for(lang, &ips_len);
    if (!ips) {
        snprintf(err, err_max, "語言版本唔支援。");
        return 1;
    }

    unsigned char *base = NULL;
    size_t base_len = 0;
    if (!read_whole_file(base_path, &base, &base_len)) {
        set_err(err, err_max, "讀唔到原版 ROM。");
        return 1;
    }

    unsigned char *patched = NULL;
    size_t patched_len = 0;
    int rc = ranma_apply_ips(base, base_len, ips, ips_len,
                               &patched, &patched_len, err, err_max);
    free(base);
    if (rc != 0) return rc;

    if (!write_whole_file(target, patched, patched_len)) {
        free(patched);
        snprintf(err, err_max, "寫唔到 %s", target);
        return 1;
    }
    free(patched);
    snprintf(out_path, out_max, "%s", target);
    return 0;
}
