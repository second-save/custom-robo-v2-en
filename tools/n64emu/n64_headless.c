/*
 * n64_headless.c - Minimal headless Libretro frontend for N64 QA (parallel_n64 + Angrylion).
 * Compiles with: clang -O2 -Wall -I/opt/homebrew/opt/libpng/include -L/opt/homebrew/opt/libpng/lib -lpng -ldl
 */
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <dlfcn.h>
#include <errno.h>
#include <png.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

/* ---- Minimal libretro ABI definitions ---- */
#define RETRO_API_VERSION 1
#define RETRO_DEVICE_NONE 0
#define RETRO_DEVICE_JOYPAD 1
#define RETRO_DEVICE_ANALOG 5

#define RETRO_DEVICE_ID_JOYPAD_B 0
#define RETRO_DEVICE_ID_JOYPAD_Y 1
#define RETRO_DEVICE_ID_JOYPAD_SELECT 2
#define RETRO_DEVICE_ID_JOYPAD_START 3
#define RETRO_DEVICE_ID_JOYPAD_UP 4
#define RETRO_DEVICE_ID_JOYPAD_DOWN 5
#define RETRO_DEVICE_ID_JOYPAD_LEFT 6
#define RETRO_DEVICE_ID_JOYPAD_RIGHT 7
#define RETRO_DEVICE_ID_JOYPAD_A 8
#define RETRO_DEVICE_ID_JOYPAD_X 9
#define RETRO_DEVICE_ID_JOYPAD_L 10
#define RETRO_DEVICE_ID_JOYPAD_R 11
#define RETRO_DEVICE_ID_JOYPAD_L2 12
#define RETRO_DEVICE_ID_JOYPAD_R2 13
#define RETRO_DEVICE_ID_JOYPAD_L3 14
#define RETRO_DEVICE_ID_JOYPAD_R3 15
#define RETRO_DEVICE_ID_JOYPAD_MASK 256

#define RETRO_DEVICE_INDEX_ANALOG_LEFT 0
#define RETRO_DEVICE_INDEX_ANALOG_RIGHT 1
#define RETRO_DEVICE_ID_ANALOG_X 0
#define RETRO_DEVICE_ID_ANALOG_Y 1

#define RETRO_MEMORY_SAVE_RAM 0
#define RETRO_MEMORY_SYSTEM_RAM 2

enum retro_pixel_format {
    RETRO_PIXEL_FORMAT_0RGB1555 = 0,
    RETRO_PIXEL_FORMAT_XRGB8888 = 1,
    RETRO_PIXEL_FORMAT_RGB565 = 2
};

enum retro_log_level {
    RETRO_LOG_DEBUG = 0,
    RETRO_LOG_INFO,
    RETRO_LOG_WARN,
    RETRO_LOG_ERROR
};

#define RETRO_ENVIRONMENT_SET_ROTATION 1
#define RETRO_ENVIRONMENT_GET_OVERSCAN 2
#define RETRO_ENVIRONMENT_GET_CAN_DUPE 3
#define RETRO_ENVIRONMENT_SET_MESSAGE 6
#define RETRO_ENVIRONMENT_SHUTDOWN 7
#define RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL 8
#define RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY 9
#define RETRO_ENVIRONMENT_SET_PIXEL_FORMAT 10
#define RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS 11
#define RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK 12
#define RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE 13
#define RETRO_ENVIRONMENT_SET_HW_RENDER 14
#define RETRO_ENVIRONMENT_GET_VARIABLE 15
#define RETRO_ENVIRONMENT_SET_VARIABLES 16
#define RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE 17
#define RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME 18
#define RETRO_ENVIRONMENT_GET_LIBRETRO_PATH 19
#define RETRO_ENVIRONMENT_SET_FRAME_TIME_CALLBACK 21
#define RETRO_ENVIRONMENT_SET_AUDIO_CALLBACK 22
#define RETRO_ENVIRONMENT_GET_RUMBLE_INTERFACE 23
#define RETRO_ENVIRONMENT_GET_INPUT_DEVICE_CAPABILITIES 24
#define RETRO_ENVIRONMENT_GET_LOG_INTERFACE 27
#define RETRO_ENVIRONMENT_GET_PERF_INTERFACE 28
#define RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY 31
#define RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO 32
#define RETRO_ENVIRONMENT_SET_CONTROLLER_INFO 35
#define RETRO_ENVIRONMENT_SET_MEMORY_MAPS 36
#define RETRO_ENVIRONMENT_SET_GEOMETRY 37
#define RETRO_ENVIRONMENT_SET_SUPPORT_ACHIEVEMENTS 42
#define RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS 44
#define RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE 47
#define RETRO_ENVIRONMENT_GET_INPUT_BITMASKS 51
#define RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION 52
#define RETRO_ENVIRONMENT_SET_CORE_OPTIONS 53
#define RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL 54
#define RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY 55
#define RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER 56
#define RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2 67
#define RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL 68

struct retro_variable {
    const char *key;
    const char *value;
};

struct retro_input_descriptor {
    unsigned port;
    unsigned device;
    unsigned index;
    unsigned id;
    const char *description;
};

struct retro_log_callback {
    void (*log)(enum retro_log_level level, const char *fmt, ...);
};

struct retro_game_geometry {
    unsigned base_width;
    unsigned base_height;
    unsigned max_width;
    unsigned max_height;
    float aspect_ratio;
};

struct retro_system_timing {
    double fps;
    double sample_rate;
};

struct retro_system_av_info {
    struct retro_game_geometry geometry;
    struct retro_system_timing timing;
};

struct retro_game_info {
    const char *path;
    const void *data;
    size_t size;
    const char *meta;
};

typedef bool (*retro_environment_t)(unsigned cmd, void *data);
typedef void (*retro_video_refresh_t)(const void *data, unsigned width, unsigned height, size_t pitch);
typedef void (*retro_audio_sample_t)(int16_t left, int16_t right);
typedef size_t (*retro_audio_sample_batch_t)(const int16_t *data, size_t frames);
typedef void (*retro_input_poll_t)(void);
typedef int16_t (*retro_input_state_t)(unsigned port, unsigned device, unsigned index, unsigned id);

/* ---- Frontend state ---- */
typedef struct {
    char key[128];
    char val[128];
} CoreOpt;

typedef struct {
    int duration;
    uint16_t joypad_mask; /* bits 0..15 for RETRO_DEVICE_ID_JOYPAD_* */
    int16_t ax;
    int16_t ay;
    int16_t cx;
    int16_t cy;
} RouteStep;

typedef struct {
    int frame;
    uint32_t addr;
    uint8_t *data;
    size_t len;
    bool is_pin;
} MemPatch;

typedef struct {
    int frame;
    uint32_t addr;
    size_t len;
} MemRead;

static CoreOpt g_opts[64];
static int g_nopts = 0;

static char g_out_dir[1024] = ".";
static char g_sys_dir[1024] = ".";
static char g_save_dir[1024] = ".";
static FILE *g_logf = NULL;
static FILE *g_audio = NULL; /* --audio: raw s16 stereo at the core's sample rate */
static bool g_verbose = false;

static enum retro_pixel_format g_pixfmt = RETRO_PIXEL_FORMAT_0RGB1555;
static uint8_t *g_fb = NULL; /* always stored as tightly-packed RGB24 (width*height*3) */
static unsigned g_fb_w = 0;
static unsigned g_fb_h = 0;
static size_t g_fb_cap = 0;
static bool g_has_frame = false;

static uint16_t g_cur_joypad = 0;
static int16_t g_cur_ax = 0, g_cur_ay = 0;
static int16_t g_cur_cx = 0, g_cur_cy = 0;

static void (*p_retro_init)(void);
static void (*p_retro_deinit)(void);
static void (*p_retro_set_environment)(retro_environment_t);
static void (*p_retro_set_video_refresh)(retro_video_refresh_t);
static void (*p_retro_set_audio_sample)(retro_audio_sample_t);
static void (*p_retro_set_audio_sample_batch)(retro_audio_sample_batch_t);
static void (*p_retro_set_input_poll)(retro_input_poll_t);
static void (*p_retro_set_input_state)(retro_input_state_t);
static void (*p_retro_set_controller_port_device)(unsigned, unsigned);
static void (*p_retro_get_system_av_info)(struct retro_system_av_info *);
static bool (*p_retro_load_game)(const struct retro_game_info *);
static void (*p_retro_unload_game)(void);
static void (*p_retro_run)(void);
static size_t (*p_retro_serialize_size)(void);
static bool (*p_retro_serialize)(void *, size_t);
static bool (*p_retro_unserialize)(const void *, size_t);
static void *(*p_retro_get_memory_data)(unsigned);
static size_t (*p_retro_get_memory_size)(unsigned);

static void log_msg(const char *fmt, ...) {
    va_list ap;
    if (!g_logf) return;
    va_start(ap, fmt);
    vfprintf(g_logf, fmt, ap);
    va_end(ap);
    fputc('\n', g_logf);
    fflush(g_logf);
}

static void core_log_cb(enum retro_log_level level, const char *fmt, ...) {
    if (!g_verbose && level < RETRO_LOG_WARN) return;
    if (!g_logf) return;
    va_list ap;
    fprintf(g_logf, "[core %d] ", (int)level);
    va_start(ap, fmt);
    vfprintf(g_logf, fmt, ap);
    va_end(ap);
    fflush(g_logf);
}

static void set_opt(const char *k, const char *v) {
    for (int i = 0; i < g_nopts; i++) {
        if (strcmp(g_opts[i].key, k) == 0) {
            snprintf(g_opts[i].val, sizeof(g_opts[i].val), "%s", v);
            return;
        }
    }
    if (g_nopts < (int)(sizeof(g_opts) / sizeof(g_opts[0]))) {
        snprintf(g_opts[g_nopts].key, sizeof(g_opts[g_nopts].key), "%s", k);
        snprintf(g_opts[g_nopts].val, sizeof(g_opts[g_nopts].val), "%s", v);
        g_nopts++;
    }
}

static const char *get_opt(const char *k) {
    for (int i = 0; i < g_nopts; i++) {
        if (strcmp(g_opts[i].key, k) == 0) return g_opts[i].val;
    }
    return NULL;
}

static bool env_cb(unsigned cmd, void *data) {
    switch (cmd) {
        case RETRO_ENVIRONMENT_GET_CAN_DUPE:
            *(bool *)data = true;
            return true;
        case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
            *(const char **)data = g_sys_dir;
            return true;
        case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
            *(const char **)data = g_save_dir;
            return true;
        case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: {
            enum retro_pixel_format fmt = *(const enum retro_pixel_format *)data;
            if (fmt == RETRO_PIXEL_FORMAT_XRGB8888 ||
                fmt == RETRO_PIXEL_FORMAT_RGB565 ||
                fmt == RETRO_PIXEL_FORMAT_0RGB1555) {
                g_pixfmt = fmt;
                if (g_verbose) log_msg("pixel_format=%d", (int)fmt);
                return true;
            }
            return false;
        }
        case RETRO_ENVIRONMENT_GET_VARIABLE: {
            struct retro_variable *var = (struct retro_variable *)data;
            const char *v = var && var->key ? get_opt(var->key) : NULL;
            if (v) {
                var->value = v;
                return true;
            }
            return false;
        }
        case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
            *(bool *)data = false;
            return true;
        case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: {
            struct retro_log_callback *cb = (struct retro_log_callback *)data;
            cb->log = core_log_cb;
            return true;
        }
        case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS: {
            if (g_verbose) {
                const struct retro_input_descriptor *d = (const struct retro_input_descriptor *)data;
                while (d && d->description) {
                    if (d->port == 0) {
                        log_msg("input_desc port=%u dev=%u idx=%u id=%u desc=%s",
                                d->port, d->device, d->index, d->id, d->description);
                    }
                    d++;
                }
            }
            return true;
        }
        case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS:
            return false;
        case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
            *(unsigned *)data = 2;
            return true;
        case RETRO_ENVIRONMENT_SET_VARIABLES:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY:
        case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
        case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
        case RETRO_ENVIRONMENT_SET_MEMORY_MAPS:
        case RETRO_ENVIRONMENT_SET_SUPPORT_ACHIEVEMENTS:
        case RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS:
        case RETRO_ENVIRONMENT_SET_ROTATION:
        case RETRO_ENVIRONMENT_SET_GEOMETRY:
        case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
            return true;
        case RETRO_ENVIRONMENT_GET_OVERSCAN:
            *(bool *)data = false;
            return true;
        case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
            *(int *)data = g_audio ? 3 : 1; /* bit 0 video, bit 1 audio */
            return true;
        case RETRO_ENVIRONMENT_GET_RUMBLE_INTERFACE:
        case RETRO_ENVIRONMENT_SET_HW_RENDER:
        case RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER:
            return false;
        default:
            return false;
    }
}

static void video_cb(const void *data, unsigned width, unsigned height, size_t pitch) {
    if (!data || width == 0 || height == 0) return;
    size_t need = (size_t)width * height * 3;
    if (need > g_fb_cap) {
        free(g_fb);
        g_fb = (uint8_t *)malloc(need);
        g_fb_cap = need;
    }
    g_fb_w = width;
    g_fb_h = height;
    g_has_frame = true;

    const uint8_t *src = (const uint8_t *)data;
    uint8_t *dst = g_fb;
    for (unsigned y = 0; y < height; y++) {
        const uint8_t *row = src + (size_t)y * pitch;
        if (g_pixfmt == RETRO_PIXEL_FORMAT_XRGB8888) {
            const uint32_t *px = (const uint32_t *)row;
            for (unsigned x = 0; x < width; x++) {
                uint32_t c = px[x];
                *dst++ = (c >> 16) & 0xFF;
                *dst++ = (c >> 8) & 0xFF;
                *dst++ = c & 0xFF;
            }
        } else if (g_pixfmt == RETRO_PIXEL_FORMAT_RGB565) {
            const uint16_t *px = (const uint16_t *)row;
            for (unsigned x = 0; x < width; x++) {
                uint16_t c = px[x];
                uint8_t r = (c >> 11) & 0x1F;
                uint8_t g = (c >> 5) & 0x3F;
                uint8_t b = c & 0x1F;
                *dst++ = (r << 3) | (r >> 2);
                *dst++ = (g << 2) | (g >> 4);
                *dst++ = (b << 3) | (b >> 2);
            }
        } else {
            const uint16_t *px = (const uint16_t *)row;
            for (unsigned x = 0; x < width; x++) {
                uint16_t c = px[x];
                uint8_t r = (c >> 10) & 0x1F;
                uint8_t g = (c >> 5) & 0x1F;
                uint8_t b = c & 0x1F;
                *dst++ = (r << 3) | (r >> 2);
                *dst++ = (g << 3) | (g >> 2);
                *dst++ = (b << 3) | (b >> 2);
            }
        }
    }
}

static size_t audio_batch_cb(const int16_t *data, size_t frames) {
    if (g_audio) fwrite(data, 4, frames, g_audio);
    return frames;
}
static void audio_sample_cb(int16_t left, int16_t right) {
    int16_t lr[2] = { left, right };
    audio_batch_cb(lr, 1);
}
static void input_poll_cb(void) {}

static int16_t input_state_cb(unsigned port, unsigned device, unsigned index, unsigned id) {
    if (port != 0) return 0;
    if (device == RETRO_DEVICE_JOYPAD) {
        if (id == RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)g_cur_joypad;
        if (id < 16) return (g_cur_joypad >> id) & 1;
        return 0;
    }
    if (device == RETRO_DEVICE_ANALOG) {
        if (index == RETRO_DEVICE_INDEX_ANALOG_LEFT) {
            return (id == RETRO_DEVICE_ID_ANALOG_X) ? g_cur_ax : g_cur_ay;
        }
        if (index == RETRO_DEVICE_INDEX_ANALOG_RIGHT) {
            return (id == RETRO_DEVICE_ID_ANALOG_X) ? g_cur_cx : g_cur_cy;
        }
    }
    return 0;
}

static bool save_png(const char *path) {
    if (!g_has_frame || !g_fb || g_fb_w == 0 || g_fb_h == 0) return false;
    FILE *fp = fopen(path, "wb");
    if (!fp) return false;
    png_structp png = png_create_write_struct(PNG_LIBPNG_VER_STRING, NULL, NULL, NULL);
    if (!png) { fclose(fp); return false; }
    png_infop info = png_create_info_struct(png);
    if (!info) { png_destroy_write_struct(&png, NULL); fclose(fp); return false; }
    if (setjmp(png_jmpbuf(png))) {
        png_destroy_write_struct(&png, &info);
        fclose(fp);
        return false;
    }
    png_init_io(png, fp);
    png_set_IHDR(png, info, g_fb_w, g_fb_h, 8, PNG_COLOR_TYPE_RGB,
                 PNG_INTERLACE_NONE, PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
    png_write_info(png, info);
    png_bytep *rows = (png_bytep *)malloc(sizeof(png_bytep) * g_fb_h);
    for (unsigned y = 0; y < g_fb_h; y++) {
        rows[y] = g_fb + (size_t)y * g_fb_w * 3;
    }
    png_write_image(png, rows);
    png_write_end(png, NULL);
    free(rows);
    png_destroy_write_struct(&png, &info);
    fclose(fp);
    return true;
}

static int mkdir_p(const char *path) {
    char tmp[1024];
    snprintf(tmp, sizeof(tmp), "%s", path);
    for (char *p = tmp + 1; *p; p++) {
        if (*p == '/') {
            *p = 0;
            mkdir(tmp, 0755);
            *p = '/';
        }
    }
    return mkdir(tmp, 0755) == 0 || errno == EEXIST ? 0 : -1;
}

/* Parse button tokens under parallel-n64-alt-map = enabled */
static void parse_buttons(const char *spec, RouteStep *st) {
    st->joypad_mask = 0;
    st->ax = st->ay = st->cx = st->cy = 0;
    if (!spec || strcmp(spec, "-") == 0 || strcmp(spec, "none") == 0) return;

    char buf[512];
    snprintf(buf, sizeof(buf), "%s", spec);
    char *saveptr = NULL;
    for (char *tok = strtok_r(buf, "+,", &saveptr); tok; tok = strtok_r(NULL, "+,", &saveptr)) {
        for (char *p = tok; *p; p++) *p = (char)tolower((unsigned char)*p);
        if (strcmp(tok, "a") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_B);
        else if (strcmp(tok, "b") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_Y);
        else if (strcmp(tok, "l") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_SELECT);
        else if (strcmp(tok, "start") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_START);
        else if (strcmp(tok, "up") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_UP);
        else if (strcmp(tok, "down") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_DOWN);
        else if (strcmp(tok, "left") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_LEFT);
        else if (strcmp(tok, "right") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_RIGHT);
        else if (strcmp(tok, "cd") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_A);
        else if (strcmp(tok, "cu") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_X);
        else if (strcmp(tok, "cl") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_L);
        else if (strcmp(tok, "cr") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_R);
        else if (strcmp(tok, "z") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_L2);
        else if (strcmp(tok, "r") == 0) st->joypad_mask |= (1u << RETRO_DEVICE_ID_JOYPAD_R2);
        else if (strncmp(tok, "ax=", 3) == 0) st->ax = (int16_t)atoi(tok + 3);
        else if (strncmp(tok, "ay=", 3) == 0) st->ay = (int16_t)atoi(tok + 3);
    }
}

static int parse_hex_bytes(const char *hex, uint8_t **out_buf) {
    size_t n = strlen(hex);
    if (n == 0 || (n % 2) != 0) return -1;
    size_t len = n / 2;
    uint8_t *buf = (uint8_t *)malloc(len);
    for (size_t i = 0; i < len; i++) {
        unsigned v = 0;
        if (sscanf(hex + i * 2, "%2x", &v) != 1) { free(buf); return -1; }
        buf[i] = (uint8_t)v;
    }
    *out_buf = buf;
    return (int)len;
}

static uint32_t norm_n64_addr(uint32_t a) {
    if ((a & 0xE0000000u) == 0x80000000u || (a & 0xE0000000u) == 0xA0000000u) {
        return a & 0x1FFFFFFFu;
    }
    return a;
}

static uint8_t read_rdram_be(const uint8_t *ram, size_t ram_sz, uint32_t paddr, bool word_swap) {
    uint32_t idx = word_swap ? (paddr ^ 3u) : paddr;
    if (idx >= ram_sz) return 0;
    return ram[idx];
}

static void write_rdram_be(uint8_t *ram, size_t ram_sz, uint32_t paddr, uint8_t val, bool word_swap) {
    uint32_t idx = word_swap ? (paddr ^ 3u) : paddr;
    if (idx < ram_sz) ram[idx] = val;
}

/* Detect whether parallel_n64 stores RDRAM word-swapped (little-endian 32-bit words) */
static bool detect_rdram_word_swap(const uint8_t *ram, size_t ram_sz, const uint8_t *rom, size_t rom_sz) {
    if (!ram || ram_sz < 0x100000 || !rom || rom_sz < 0x1040) return true;
    /* At boot, N64 ROM 0x1000..0x1040 is copied to RDRAM physical 0x025C00 (or check 0x000000 vs 0x025C00) */
    uint32_t target_paddr = 0x025C00;
    bool match_direct = true;
    bool match_swap = true;
    for (uint32_t i = 0; i < 32; i++) {
        uint8_t want = rom[0x1000 + i];
        if (ram[target_paddr + i] != want) match_direct = false;
        if (ram[(target_paddr + i) ^ 3u] != want) match_swap = false;
    }
    if (match_swap && !match_direct) return true;
    if (match_direct && !match_swap) return false;
    return true; /* arm64/x86_64 Mupen64Plus uses host-endian 32-bit RDRAM words */
}

static int cmp_int(const void *a, const void *b) {
    int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);
}

static bool has_int(const int *arr, int n, int val) {
    for (int i = 0; i < n; i++) if (arr[i] == val) return true;
    return false;
}

int main(int argc, char **argv) {
    const char *core_path = "tools/n64emu/cores/parallel_n64_libretro.dylib";
    const char *rom_path = NULL;
    const char *state_in = NULL;
    const char *state_out = NULL;
    const char *sav_in = NULL;
    const char *sav_out = NULL;
    const char *route_file = NULL;
    const char *route_str = NULL;
    const char *mash_key = "a";
    int mash_every = 0;
    int total_frames = -1;
    int shot_every = 0;
    int state_every = 0;
    int shots[512];
    int nshots = 0;
    int ram_dumps[128];
    int nram_dumps = 0;
    MemPatch patches[256];
    int npatches = 0;
    MemRead reads[256];
    int nreads = 0;
    int swap_mode = -1; /* -1 auto, 0 no swap, 1 word swap */

    /* Default core options: pure software Angrylion + CXD4 + cached_interpreter + alt-map */
    set_opt("parallel-n64-gfxplugin", "angrylion");
    set_opt("parallel-n64-rspplugin", "cxd4");
    set_opt("parallel-n64-cpucore", "cached_interpreter");
    set_opt("parallel-n64-angrylion-vioverlay", "Unfiltered");
    set_opt("parallel-n64-angrylion-multithread", "all threads");
    set_opt("parallel-n64-angrylion-sync", "Medium");
    set_opt("parallel-n64-angrylion-deinterlace", "weave");
    set_opt("parallel-n64-screensize", "320x240");
    set_opt("parallel-n64-pak1", "none");
    set_opt("parallel-n64-alt-map", "enabled");
    set_opt("parallel-n64-disable_expmem", "disabled");
    set_opt("parallel-n64-boot-device", "Default");
    set_opt("parallel-n64-allow-unaligned-dma", "Allow Unaligned");

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--core") == 0 && i + 1 < argc) core_path = argv[++i];
        else if (strcmp(argv[i], "--rom") == 0 && i + 1 < argc) rom_path = argv[++i];
        else if (strcmp(argv[i], "--out") == 0 && i + 1 < argc) snprintf(g_out_dir, sizeof(g_out_dir), "%s", argv[++i]);
        else if (strcmp(argv[i], "--frames") == 0 && i + 1 < argc) total_frames = atoi(argv[++i]);
        else if (strcmp(argv[i], "--shot-every") == 0 && i + 1 < argc) shot_every = atoi(argv[++i]);
        else if (strcmp(argv[i], "--shots") == 0 && i + 1 < argc) {
            char *s = strdup(argv[++i]), *tok = NULL, *sp = NULL;
            for (tok = strtok_r(s, ",", &sp); tok && nshots < 512; tok = strtok_r(NULL, ",", &sp)) shots[nshots++] = atoi(tok);
            free(s);
        }
        else if (strcmp(argv[i], "--state-in") == 0 && i + 1 < argc) state_in = argv[++i];
        else if (strcmp(argv[i], "--state-out") == 0 && i + 1 < argc) state_out = argv[++i];
        else if (strcmp(argv[i], "--state-every") == 0 && i + 1 < argc) state_every = atoi(argv[++i]);
        else if (strcmp(argv[i], "--sav-in") == 0 && i + 1 < argc) sav_in = argv[++i];
        else if (strcmp(argv[i], "--sav-out") == 0 && i + 1 < argc) sav_out = argv[++i];
        else if (strcmp(argv[i], "--route") == 0 && i + 1 < argc) route_file = argv[++i];
        else if (strcmp(argv[i], "--route-str") == 0 && i + 1 < argc) route_str = argv[++i];
        else if (strcmp(argv[i], "--mash") == 0 && i + 1 < argc) mash_every = atoi(argv[++i]);
        else if (strcmp(argv[i], "--mash-key") == 0 && i + 1 < argc) mash_key = argv[++i];
        else if (strcmp(argv[i], "--ram-dump-at") == 0 && i + 1 < argc) {
            char *s = strdup(argv[++i]), *tok = NULL, *sp = NULL;
            for (tok = strtok_r(s, ",", &sp); tok && nram_dumps < 128; tok = strtok_r(NULL, ",", &sp)) ram_dumps[nram_dumps++] = atoi(tok);
            free(s);
        }
        else if (strcmp(argv[i], "--ram-swap") == 0) swap_mode = 1;
        else if (strcmp(argv[i], "--no-ram-swap") == 0) swap_mode = 0;
        else if (strcmp(argv[i], "--verbose") == 0) g_verbose = true;
        else if (strcmp(argv[i], "--audio") == 0 && i + 1 < argc) {
            g_audio = fopen(argv[++i], "wb");
            if (!g_audio) { fprintf(stderr, "cannot write %s\n", argv[i]); return 2; }
        }
        else if (strcmp(argv[i], "--opt") == 0 && i + 1 < argc) {
            char *eq = strchr(argv[++i], '=');
            if (eq) {
                *eq = 0;
                set_opt(argv[i], eq + 1);
            }
        }
        else if (strcmp(argv[i], "--poke") == 0 && i + 1 < argc && npatches < 256) {
            char *arg = strdup(argv[++i]);
            char *c1 = strchr(arg, ':');
            char *c2 = c1 ? strchr(c1 + 1, ':') : NULL;
            if (c1 && c2) {
                *c1 = 0; *c2 = 0;
                patches[npatches].frame = atoi(arg);
                patches[npatches].addr = (uint32_t)strtoul(c1 + 1, NULL, 16);
                int len = parse_hex_bytes(c2 + 1, &patches[npatches].data);
                if (len > 0) {
                    patches[npatches].len = (size_t)len;
                    patches[npatches].is_pin = false;
                    npatches++;
                }
            }
            free(arg);
        }
        else if (strcmp(argv[i], "--pin") == 0 && i + 1 < argc && npatches < 256) {
            char *arg = strdup(argv[++i]);
            char *c1 = strchr(arg, ':');
            if (c1) {
                *c1 = 0;
                patches[npatches].frame = 1;
                patches[npatches].addr = (uint32_t)strtoul(arg, NULL, 16);
                int len = parse_hex_bytes(c1 + 1, &patches[npatches].data);
                if (len > 0) {
                    patches[npatches].len = (size_t)len;
                    patches[npatches].is_pin = true;
                    npatches++;
                }
            }
            free(arg);
        }
        else if (strcmp(argv[i], "--read-mem") == 0 && i + 1 < argc && nreads < 256) {
            char *arg = strdup(argv[++i]);
            char *c1 = strchr(arg, ':');
            char *c2 = c1 ? strchr(c1 + 1, ':') : NULL;
            if (c1 && c2) {
                *c1 = 0; *c2 = 0;
                reads[nreads].frame = atoi(arg);
                reads[nreads].addr = (uint32_t)strtoul(c1 + 1, NULL, 16);
                reads[nreads].len = (size_t)strtoul(c2 + 1, NULL, 0);
                nreads++;
            }
            free(arg);
        }
    }

    if (!rom_path) {
        fprintf(stderr, "usage: n64_headless --rom ROM --out DIR [--frames N] ...\n");
        return 2;
    }

    mkdir_p(g_out_dir);
    snprintf(g_sys_dir, sizeof(g_sys_dir), "%s", g_out_dir);
    snprintf(g_save_dir, sizeof(g_save_dir), "%s", g_out_dir);
    char log_path[1200];
    snprintf(log_path, sizeof(log_path), "%s/log.txt", g_out_dir);
    g_logf = fopen(log_path, "w");

    /* Parse route */
    RouteStep steps[2048];
    int nsteps = 0;
    int route_total = 0;
    if (route_file) {
        FILE *rf = fopen(route_file, "r");
        if (!rf) { fprintf(stderr, "cannot open route %s\n", route_file); return 2; }
        char line[512];
        while (fgets(line, sizeof(line), rf) && nsteps < 2048) {
            char *hash = strchr(line, '#');
            if (hash) *hash = 0;
            char *p = line;
            while (*p && isspace((unsigned char)*p)) p++;
            if (!*p) continue;
            int dur = 0;
            char btns[256] = "-";
            if (sscanf(p, "%d %255s", &dur, btns) >= 1 && dur > 0) {
                steps[nsteps].duration = dur;
                parse_buttons(btns, &steps[nsteps]);
                route_total += dur;
                nsteps++;
            }
        }
        fclose(rf);
    } else if (route_str) {
        char *s = strdup(route_str), *tok = NULL, *sp = NULL;
        for (tok = strtok_r(s, ";", &sp); tok && nsteps < 2048; tok = strtok_r(NULL, ";", &sp)) {
            while (*tok && isspace((unsigned char)*tok)) tok++;
            if (!*tok) continue;
            int dur = 0;
            char btns[256] = "-";
            if (sscanf(tok, "%d %255s", &dur, btns) >= 1 && dur > 0) {
                steps[nsteps].duration = dur;
                parse_buttons(btns, &steps[nsteps]);
                route_total += dur;
                nsteps++;
            }
        }
        free(s);
    }
    if (total_frames < 0) total_frames = (route_total > 0) ? route_total : 300;

    RouteStep mash_step = {0};
    parse_buttons(mash_key, &mash_step);

    /* Load ROM */
    FILE *romf = fopen(rom_path, "rb");
    if (!romf) { fprintf(stderr, "cannot open rom %s\n", rom_path); return 2; }
    fseek(romf, 0, SEEK_END);
    size_t rom_sz = (size_t)ftell(romf);
    fseek(romf, 0, SEEK_SET);
    uint8_t *rom_buf = (uint8_t *)malloc(rom_sz);
    if (fread(rom_buf, 1, rom_sz, romf) != rom_sz) { fprintf(stderr, "short read on rom\n"); return 2; }
    fclose(romf);

    /* Load core */
    void *dl = dlopen(core_path, RTLD_LAZY);
    if (!dl) { fprintf(stderr, "dlopen %s failed: %s\n", core_path, dlerror()); return 2; }
    p_retro_init = dlsym(dl, "retro_init");
    p_retro_deinit = dlsym(dl, "retro_deinit");
    p_retro_set_environment = dlsym(dl, "retro_set_environment");
    p_retro_set_video_refresh = dlsym(dl, "retro_set_video_refresh");
    p_retro_set_audio_sample = dlsym(dl, "retro_audio_sample"); /* fallback unused */
    p_retro_set_audio_sample = dlsym(dl, "retro_set_audio_sample");
    p_retro_set_audio_sample_batch = dlsym(dl, "retro_set_audio_sample_batch");
    p_retro_set_input_poll = dlsym(dl, "retro_set_input_poll");
    p_retro_set_input_state = dlsym(dl, "retro_set_input_state");
    p_retro_set_controller_port_device = dlsym(dl, "retro_set_controller_port_device");
    p_retro_get_system_av_info = dlsym(dl, "retro_get_system_av_info");
    p_retro_load_game = dlsym(dl, "retro_load_game");
    p_retro_unload_game = dlsym(dl, "retro_unload_game");
    p_retro_run = dlsym(dl, "retro_run");
    p_retro_serialize_size = dlsym(dl, "retro_serialize_size");
    p_retro_serialize = dlsym(dl, "retro_serialize");
    p_retro_unserialize = dlsym(dl, "retro_unserialize");
    p_retro_get_memory_data = dlsym(dl, "retro_get_memory_data");
    p_retro_get_memory_size = dlsym(dl, "retro_get_memory_size");

    p_retro_set_environment(env_cb);
    p_retro_init();
    p_retro_set_video_refresh(video_cb);
    p_retro_set_audio_sample(audio_sample_cb);
    p_retro_set_audio_sample_batch(audio_batch_cb);
    p_retro_set_input_poll(input_poll_cb);
    p_retro_set_input_state(input_state_cb);

    struct retro_game_info ginfo = { rom_path, rom_buf, rom_sz, NULL };
    if (!p_retro_load_game(&ginfo)) {
        fprintf(stderr, "retro_load_game failed\n");
        return 2;
    }
    if (p_retro_set_controller_port_device) {
        p_retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    }

    struct retro_system_av_info av = {0};
    p_retro_get_system_av_info(&av);
    log_msg("av base=%ux%u max=%ux%u fps=%.2f rate=%.0f",
            av.geometry.base_width, av.geometry.base_height,
            av.geometry.max_width, av.geometry.max_height, av.timing.fps, av.timing.sample_rate);

    /* Optional battery save load */
    if (sav_in) {
        void *sram = p_retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
        size_t sram_sz = p_retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
        if (sram && sram_sz > 0) {
            FILE *sf = fopen(sav_in, "rb");
            if (sf) {
                size_t got = fread(sram, 1, sram_sz, sf);
                fclose(sf);
                log_msg("sav_in loaded %zu/%zu bytes", got, sram_sz);
            }
        }
    }

    /* Optional savestate load (parallel_n64 initializes execution on first retro_run) */
    if (state_in) {
        p_retro_run();
        FILE *sf = fopen(state_in, "rb");
        if (!sf) { fprintf(stderr, "cannot open state-in %s\n", state_in); return 2; }
        fseek(sf, 0, SEEK_END);
        size_t ssz = (size_t)ftell(sf);
        fseek(sf, 0, SEEK_SET);
        void *sbuf = malloc(ssz);
        if (fread(sbuf, 1, ssz, sf) != ssz) { fprintf(stderr, "short state-in read\n"); return 2; }
        fclose(sf);
        if (!p_retro_unserialize(sbuf, ssz)) {
            fprintf(stderr, "retro_unserialize failed (size=%zu)\n", ssz);
            free(sbuf);
            return 2;
        }
        free(sbuf);
        log_msg("state_in loaded %zu bytes", ssz);
    }

    qsort(shots, (size_t)nshots, sizeof(int), cmp_int);
    qsort(ram_dumps, (size_t)nram_dumps, sizeof(int), cmp_int);

    int step_idx = 0;
    int step_rem = (nsteps > 0) ? steps[0].duration : 0;
    bool swap_resolved = (swap_mode >= 0);
    bool word_swap = (swap_mode == 1);

    /* A loaded state already has the game in RAM; a cold boot needs a few frames */
    const int swap_from = state_in ? 1 : 10;

    for (int f = 1; f <= total_frames; f++) {
        /* Resolve current input */
        if (step_idx < nsteps) {
            g_cur_joypad = steps[step_idx].joypad_mask;
            g_cur_ax = steps[step_idx].ax;
            g_cur_ay = steps[step_idx].ay;
            g_cur_cx = steps[step_idx].cx;
            g_cur_cy = steps[step_idx].cy;
            step_rem--;
            if (step_rem <= 0) {
                step_idx++;
                if (step_idx < nsteps) step_rem = steps[step_idx].duration;
            }
        } else if (mash_every > 0) {
            int rel = (f - route_total - 1) % mash_every;
            if (rel < 6) {
                g_cur_joypad = mash_step.joypad_mask;
                g_cur_ax = mash_step.ax; g_cur_ay = mash_step.ay;
                g_cur_cx = mash_step.cx; g_cur_cy = mash_step.cy;
            } else {
                g_cur_joypad = 0; g_cur_ax = g_cur_ay = g_cur_cx = g_cur_cy = 0;
            }
        } else {
            g_cur_joypad = 0; g_cur_ax = g_cur_ay = g_cur_cx = g_cur_cy = 0;
        }

        /* Apply pre-frame RDRAM pokes/pins if RDRAM exists */
        uint8_t *ram = (uint8_t *)p_retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
        size_t ram_sz = p_retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM);
        if (ram && ram_sz > 0) {
            if (!swap_resolved && f >= swap_from) {
                word_swap = detect_rdram_word_swap(ram, ram_sz, rom_buf, rom_sz);
                swap_resolved = true;
                log_msg("rdram size=%zu word_swap=%d", ram_sz, (int)word_swap);
            }
            for (int pi = 0; pi < npatches; pi++) {
                if ((patches[pi].is_pin && f >= patches[pi].frame) || (!patches[pi].is_pin && f == patches[pi].frame)) {
                    uint32_t base = norm_n64_addr(patches[pi].addr);
                    for (size_t k = 0; k < patches[pi].len; k++) {
                        write_rdram_be(ram, ram_sz, base + (uint32_t)k, patches[pi].data[k], word_swap);
                    }
                }
            }
        }

        p_retro_run();

        ram = (uint8_t *)p_retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
        ram_sz = p_retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM);
        if (ram && ram_sz > 0) {
            if (!swap_resolved && f >= swap_from) {
                word_swap = detect_rdram_word_swap(ram, ram_sz, rom_buf, rom_sz);
                swap_resolved = true;
                log_msg("rdram size=%zu word_swap=%d", ram_sz, (int)word_swap);
            }
            for (int ri = 0; ri < nreads; ri++) {
                if (reads[ri].frame == f) {
                    uint32_t base = norm_n64_addr(reads[ri].addr);
                    fprintf(g_logf, "MEM %d %08X ", f, reads[ri].addr);
                    for (size_t k = 0; k < reads[ri].len; k++) {
                        fprintf(g_logf, "%02X", read_rdram_be(ram, ram_sz, base + (uint32_t)k, word_swap));
                    }
                    fputc('\n', g_logf);
                    fflush(g_logf);
                }
            }
            if (has_int(ram_dumps, nram_dumps, f)) {
                char rpath[1200];
                snprintf(rpath, sizeof(rpath), "%s/ram_%06d.bin", g_out_dir, f);
                FILE *rf = fopen(rpath, "wb");
                if (rf) {
                    uint8_t *be = (uint8_t *)malloc(ram_sz);
                    for (size_t off = 0; off < ram_sz; off++) {
                        be[off] = read_rdram_be(ram, ram_sz, (uint32_t)off, word_swap);
                    }
                    fwrite(be, 1, ram_sz, rf);
                    free(be);
                    fclose(rf);
                    log_msg("ram_dump frame=%d size=%zu", f, ram_sz);
                }
            }
        }

        if ((shot_every > 0 && (f % shot_every) == 0) || has_int(shots, nshots, f)) {
            char spath[1200];
            snprintf(spath, sizeof(spath), "%s/f%06d.png", g_out_dir, f);
            save_png(spath);
        }

        if (state_every > 0 && (f % state_every) == 0) {
            size_t ssz = p_retro_serialize_size();
            void *sbuf = malloc(ssz);
            if (p_retro_serialize(sbuf, ssz)) {
                char stpath[1200];
                snprintf(stpath, sizeof(stpath), "%s/s%06d.state", g_out_dir, f);
                FILE *sf = fopen(stpath, "wb");
                if (sf) { fwrite(sbuf, 1, ssz, sf); fclose(sf); }
            }
            free(sbuf);
        }
    }

    /* Final screenshot */
    char final_path[1200];
    snprintf(final_path, sizeof(final_path), "%s/final.png", g_out_dir);
    if (!save_png(final_path)) {
        fprintf(stderr, "warning: no final video frame produced\n");
    }

    if (state_out) {
        size_t ssz = p_retro_serialize_size();
        void *sbuf = malloc(ssz);
        if (!p_retro_serialize(sbuf, ssz)) {
            fprintf(stderr, "retro_serialize failed\n");
            free(sbuf);
            return 2;
        }
        FILE *sf = fopen(state_out, "wb");
        if (!sf) { fprintf(stderr, "cannot write state-out %s\n", state_out); free(sbuf); return 2; }
        fwrite(sbuf, 1, ssz, sf);
        fclose(sf);
        free(sbuf);
        log_msg("state_out saved %zu bytes to %s", ssz, state_out);
    }

    if (sav_out) {
        void *sram = p_retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
        size_t sram_sz = p_retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
        if (sram && sram_sz > 0) {
            FILE *sf = fopen(sav_out, "wb");
            if (sf) { fwrite(sram, 1, sram_sz, sf); fclose(sf); }
            log_msg("sav_out saved %zu bytes", sram_sz);
        }
    }

    log_msg("done frames=%d fb=%ux%u", total_frames, g_fb_w, g_fb_h);
    p_retro_unload_game();
    p_retro_deinit();
    dlclose(dl);
    free(g_fb);
    free(rom_buf);
    if (g_audio) fclose(g_audio);
    if (g_logf) fclose(g_logf);
    return 0;
}
