/*
 * xombie-compositor: draws the Xombie OS graveyard on the HackberryPi Zero
 * 720x720 panel (/dev/fb0) and scales the 320x170 CardputerZero app screen
 * (/run/xombie/fb, written via libxombie-fbshim) into the window in its middle.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define SW 320
#define SH 170
#define ART_W 720
#define ART_H 720
/* Window in the 720x720 artwork where the app screen goes (2x scale). */
#define WIN_X 40
#define WIN_Y 186
#define ART_DIR "/usr/share/xombie/themes/"

static volatile sig_atomic_t running = 1;
static void on_sig(int s) { (void)s; running = 0; }

static char theme[32] = "teal";
#define THEME_FILE "/var/lib/xombie/theme"

static void read_theme(void)
{
    FILE *f = fopen(THEME_FILE, "r");
    char buf[32] = "teal";
    if (f) {
        if (fscanf(f, "%31[a-z]", buf) != 1) strcpy(buf, "teal");
        fclose(f);
    }
    char dir[96];
    snprintf(dir, sizeof(dir), ART_DIR "%s", buf);
    struct stat st;
    if (stat(dir, &st) != 0) strcpy(buf, "teal");
    strcpy(theme, buf);
}

static time_t theme_mtime(void)
{
    struct stat st;
    return stat(THEME_FILE, &st) == 0 ? st.st_mtime : 0;
}

static uint16_t *load_art(const char *name)
{
    char path[256];
    snprintf(path, sizeof(path), ART_DIR "%s/%s", theme, name);
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    uint16_t *buf = malloc(ART_W * ART_H * 2);
    if (buf && fread(buf, 2, ART_W * ART_H, f) != ART_W * ART_H) { free(buf); buf = NULL; }
    fclose(f);
    return buf;
}

static inline uint32_t to32(uint16_t c)
{
    uint32_t r = (c >> 11) & 0x1f, g = (c >> 5) & 0x3f, b = c & 0x1f;
    return 0xff000000u | ((r << 3 | r >> 2) << 16) | ((g << 2 | g >> 4) << 8) | (b << 3 | b >> 2);
}

struct fbout {
    uint8_t *mem;
    int w, h, bpp, stride;
    int ox, oy;     /* where the 720x720 artwork lands on the panel */
    int scale;      /* app screen scale factor */
    int wx, wy;     /* app window origin on the panel */
};

static void put_px(struct fbout *o, int x, int y, uint16_t c)
{
    if (x < 0 || y < 0 || x >= o->w || y >= o->h) return;
    uint8_t *p = o->mem + (size_t)y * o->stride;
    if (o->bpp == 16) ((uint16_t *)p)[x] = c;
    else ((uint32_t *)p)[x] = to32(c);
}

/* Copy artwork rows [y0,y1) onto the panel, skipping the app window. */
static void draw_art(struct fbout *o, const uint16_t *art, int y0, int y1, int skip_window)
{
    if (!art) return;
    for (int y = y0; y < y1; y++) {
        int py = o->oy + y;
        if (py < 0 || py >= o->h) continue;
        for (int x = 0; x < ART_W; x++) {
            int px = o->ox + x;
            if (skip_window && px >= o->wx && px < o->wx + SW * o->scale &&
                py >= o->wy && py < o->wy + SH * o->scale)
                continue;
            put_px(o, px, py, art[y * ART_W + x]);
        }
    }
}

static uint16_t dim16[65536];
static void build_dim(void)
{
    for (uint32_t c = 0; c < 65536; c++) {
        uint32_t r = (c >> 11) & 0x1f, g = (c >> 5) & 0x3f, b = c & 0x1f;
        dim16[c] = (uint16_t)(((r * 13 / 16) << 11) | ((g * 13 / 16) << 5) | (b * 13 / 16));
    }
}

/* Haunted CRT: every second scaled line is a touch darker. */
static void draw_screen(struct fbout *o, const uint16_t *src)
{
    int s = o->scale;
    for (int y = 0; y < SH; y++) {
        const uint16_t *row = src + y * SW;
        for (int dy = 0; dy < s; dy++) {
            int py = o->wy + y * s + dy;
            if (py < 0 || py >= o->h) continue;
            uint8_t *line = o->mem + (size_t)py * o->stride;
            int scan = (s > 1 && dy == s - 1);
            if (o->bpp == 16) {
                uint16_t *d = (uint16_t *)line + o->wx;
                for (int x = 0; x < SW; x++) { uint16_t c = scan ? dim16[row[x]] : row[x]; for (int dx = 0; dx < s; dx++) *d++ = c; }
            } else {
                uint32_t *d = (uint32_t *)line + o->wx;
                for (int x = 0; x < SW; x++) { uint32_t c = to32(scan ? dim16[row[x]] : row[x]); for (int dx = 0; dx < s; dx++) *d++ = c; }
            }
        }
    }
}


/* ---------------- ASCII boot animation ----------------
 * Act 1: scrambled glyphs type out the graveyard (art.txt / art.col).
 * Act 2: a skeleton climbs out of the grave, waves and sinks back into the hole, over and over
 *        (hand.txt / hand.col frames marked LOOP). Some boot mods bring a hand instead: it claws up
 *        and stays; every newly uncovered piece flickers as scrambled glyphs before it settles.
 * All along from act 2: the moving layer (sky.txt / sky.col) loops behind the hand, if the scene has one.
 * Act 3: hold: the fingers twitch, the dead glitch, a cursor blinks under the title. */
#define BC 60
#define BR 36
#define MAXF 120
#define BOOT_DIR "/usr/share/xombie/boot/"
#define MOD_BOOT_DIR "/var/lib/xombie/boot/"   /* a boot-animation mod (Hub > Settings > Mods) */

/* A file of the boot scene: from the boot mod if one is on, else the theme's own scene, else
 * Xombie's. What a scene doesn't bring (usually the hand) comes from Xombie's. */
static const char *bpath(const char *name)
{
    static char buf[4][160], dir[96];
    static int n;
    if (!dir[0]) {
        char t[128];
        snprintf(dir, sizeof(dir), "%s", MOD_BOOT_DIR);
        if (access(MOD_BOOT_DIR "art.txt", R_OK) != 0) {
            snprintf(dir, sizeof(dir), ART_DIR "%s/boot/", theme);
            snprintf(t, sizeof(t), "%sart.txt", dir);
            if (access(t, R_OK) != 0) snprintf(dir, sizeof(dir), "%s", BOOT_DIR);
        }
    }
    char *p = buf[n++ & 3];
    snprintf(p, 160, "%s%s", dir, name);
    if (access(p, R_OK) == 0)
        return p;
    snprintf(p, 160, BOOT_DIR "%s", name);
    return p;
}
#define GRAVE_FLAG "/run/xombie/graveyard"
static char b_txt[BR][BC + 2], b_col[BR][BC + 2];          /* the scene */
static char s_txt[BR][BC], s_col[BR][BC];                  /* what is on screen now */
static char (*h_txt)[BR][BC + 2], (*h_col)[BR][BC + 2];    /* hand frames */
static int h_n, h_rise, h_loop;
#define MAXSKY 90
static char (*k_txt)[BR][BC + 2], (*k_col)[BR][BC + 2];    /* moving layer: bats, snow, blinking lights */
static int k_n, k_every, k_f = -1;
static uint8_t *b_font; static int b_cw, b_ch;
static int b_cells[BR * BC], b_n;
static const char junk[] = "$?%#@!\\^/<>&*+=01375:;";

static int read_grid(FILE *f, char (*dst)[BC + 2])
{
    char line[256];
    for (int r = 0; r < BR; r++) {
        memset(dst[r], ' ', BC); dst[r][BC] = 0;
        if (!fgets(line, sizeof(line), f)) return r > 0;
        size_t n = strcspn(line, "\r\n");
        memcpy(dst[r], line, n > BC ? BC : n);
    }
    return 1;
}

static void hand_load(void)
{
    FILE *ft = fopen(bpath("hand.txt"), "r"), *fc = fopen(bpath("hand.col"), "r");
    int n = 0, rise = 0, n2 = 0, r2 = 0;
    char l1[64] = "", l2[64] = "";          /* header read as a whole line: blank rows after it are data */
    if (ft && fc && fgets(l1, sizeof(l1), ft) && fgets(l2, sizeof(l2), fc) &&
        sscanf(l1, "FRAMES %d RISE %d", &n, &rise) == 2 &&
        sscanf(l2, "FRAMES %d RISE %d", &n2, &r2) == 2 && n == n2 && n > 0 && n <= MAXF && rise <= n) {
        h_txt = calloc(n, sizeof(*h_txt)); h_col = calloc(n, sizeof(*h_col));
        if (h_txt && h_col) {
            int ok = 1;
            for (int i = 0; i < n && ok; i++) ok = read_grid(ft, h_txt[i]) && read_grid(fc, h_col[i]);
            if (ok) { h_n = n; h_rise = rise; h_loop = strstr(l1, "LOOP") != NULL; }
        }
    }
    if (ft) fclose(ft);
    if (fc) fclose(fc);
}

static void sky_load(void)
{
    FILE *ft = fopen(bpath("sky.txt"), "r"), *fc = fopen(bpath("sky.col"), "r");
    int n = 0, every = 0, n2 = 0, e2 = 0;
    char l1[64] = "", l2[64] = "";
    if (ft && fc && fgets(l1, sizeof(l1), ft) && fgets(l2, sizeof(l2), fc) &&
        sscanf(l1, "FRAMES %d EVERY %d", &n, &every) == 2 &&
        sscanf(l2, "FRAMES %d EVERY %d", &n2, &e2) == 2 && n == n2 && n > 0 && n <= MAXSKY && every > 0) {
        k_txt = calloc(n, sizeof(*k_txt)); k_col = calloc(n, sizeof(*k_col));
        if (k_txt && k_col) {
            int ok = 1;
            for (int i = 0; i < n && ok; i++) ok = read_grid(ft, k_txt[i]) && read_grid(fc, k_col[i]);
            if (ok) { k_n = n; k_every = every; }
        }
    }
    if (ft) fclose(ft);
    if (fc) fclose(fc);
}

static int boot_load(void)
{
    FILE *f = fopen(BOOT_DIR "font.bin", "rb");
    if (!f) return 0;
    b_cw = fgetc(f); b_ch = fgetc(f);
    size_t sz = (size_t)95 * b_cw * b_ch;
    b_font = malloc(sz);
    int ok = b_font && b_cw > 0 && b_ch > 0 && fread(b_font, 1, sz, f) == sz;
    fclose(f);
    if (!ok) return 0;
    const char *names[2] = { bpath("art.txt"), bpath("art.col") };
    for (int k = 0; k < 2; k++) {
        f = fopen(names[k], "r");
        if (!f) return 0;
        read_grid(f, k ? b_col : b_txt);
        fclose(f);
    }
    for (int r = 0; r < BR; r++) for (int q = 0; q < BC; q++) {
        s_txt[r][q] = ' '; s_col[r][q] = ' ';
        if (b_txt[r][q] != ' ') b_cells[b_n++] = r * BC + q;
    }
    hand_load();
    sky_load();
    return b_n > 0;
}

static void boot_glyph(struct fbout *o, int cell, int ch, char colr)
{
    int r = cell / BC, q = cell % BC;
    int R = 235, G = 235, B = 235;
    switch (colr) {
    case 'r': R = 235; G = 50;  B = 50;  break;     /* blood / glitch */
    case 'g': R = 158; G = 255; B = 89;  break;     /* matrix green title */
    case 'd': R = 120; G = 130; B = 130; break;     /* carved letters, iron */
    case 'k': R = 38;  G = 120; B = 104; break;     /* pine tree line */
    case 't': R = 52;  G = 104; B = 104; break;     /* sky / clouds */
    case 'f': R = 104; G = 136; B = 142; break;     /* fog */
    case 's': R = 186; G = 200; B = 204; break;     /* stone */
    case 'z': R = 172; G = 214; B = 150; break;     /* zombie flesh */
    case 'n': R = 150; G = 108; B = 66;  break;     /* grave dirt */
    case 'o': R = 255; G = 150; B = 40;  break;     /* flame orange */
    case 'y': R = 255; G = 226; B = 130; break;     /* moon and candle yellow */
    case 'p': R = 178; G = 120; B = 245; break;     /* purple */
    case 'v': R = 92;  G = 62;  B = 150; break;     /* dark violet */
    case 'b': R = 143; G = 205; B = 255; break;     /* ice blue */
    case 'i': R = 58;  G = 88;  B = 150; break;     /* night blue */
    case 'e': R = 56;  G = 170; B = 80;  break;     /* evergreen */
    case 'c': R = 128; G = 72;  B = 40;  break;     /* brown */
    case 'm': R = 255; G = 115; B = 190; break;     /* pink */
    }
    if (ch < 32 || ch > 126) ch = ' ';
    const uint8_t *g = b_font + (size_t)(ch - 32) * b_cw * b_ch;
    int x0 = o->ox + q * b_cw, y0 = o->oy + r * b_ch;
    for (int y = 0; y < b_ch; y++) for (int x = 0; x < b_cw; x++) {
        int a = g[y * b_cw + x];
        put_px(o, x0 + x, y0 + y, (uint16_t)((((R * a / 255) >> 3) << 11) | (((G * a / 255) >> 2) << 5) | ((B * a / 255) >> 3)));
    }
}

static void show_cell(struct fbout *o, int cell, char ch, char c)
{
    int r = cell / BC, q = cell % BC;
    if (s_txt[r][q] == ch && s_col[r][q] == c) return;
    s_txt[r][q] = ch; s_col[r][q] = c;
    boot_glyph(o, cell, ch, c);
}

/* the frame we want: scene with hand frame f on top (f < 0 = no hand) */
static void want(int f, int cell, char *ch, char *c)
{
    int r = cell / BC, q = cell % BC;
    if (f >= 0 && h_txt[f][r][q] != ' ') {
        *ch = h_txt[f][r][q]; *c = h_col[f][r][q];
        if (*c == 'x') *ch = ' ';            /* outline around the hand: empty black cell */
        return;
    }
    if (k_f >= 0 && k_txt[k_f][r][q] != ' ') {
        *ch = k_txt[k_f][r][q]; *c = k_col[k_f][r][q];
        if (*c == 'x') *ch = ' ';
        return;
    }
    *ch = b_txt[r][q]; *c = b_col[r][q];
}

static void boot_step(struct fbout *o)
{
    static int head, frame, hf = -1, hold_tick, nglitch;
    static int glitch[8], flick[BR * BC], nflick;
    frame++;
    for (int i = 0; i < nglitch; i++) { char ch, c; want(hf, glitch[i], &ch, &c); s_txt[glitch[i] / BC][glitch[i] % BC] = 0; show_cell(o, glitch[i], ch, c); }
    nglitch = 0;
    for (int i = 0; i < nflick; i++) { char ch, c; want(hf, flick[i], &ch, &c); show_cell(o, flick[i], ch, c); }
    nflick = 0;

    /* Act 1: type the scene, scrambled letters running ahead of the cursor */
    if (head < b_n) {
        int speed = b_n / 140 + 1;                                   /* about 5 seconds */
        for (int i = 0; i < speed && head < b_n; i++) {
            int cell = b_cells[head++];
            show_cell(o, cell, b_txt[cell / BC][cell % BC], b_col[cell / BC][cell % BC]);
        }
        for (int i = 0; i < 26 && head + i < b_n; i++) {
            int cell = b_cells[head + i];
            s_txt[cell / BC][cell % BC] = 0;
            boot_glyph(o, cell, junk[rand() % (sizeof(junk) - 1)], (rand() & 3) ? 'g' : 'w');
        }
        return;
    }

    if (k_n > 0 && frame % k_every == 0) {                            /* the moving layer's next frame */
        k_f = (k_f + 1) % k_n;
        for (int cell = 0; cell < BR * BC; cell++) { char ch, c; want(hf, cell, &ch, &c); show_cell(o, cell, ch, c); }
    }

    /* Act 2: whatever lives in the grave comes out */
    int target = hf;
    if (h_n > 0 && h_loop) { if (frame % 3 == 0) target = (hf + 1) % h_n; }
    else if (h_n > 0 && hf < h_rise - 1) { if (frame % 3 == 0) target = hf + 1; }
    else if (h_n > h_rise) {                                         /* Act 3: fingers twitch now and then */
        hold_tick++;
        if (hold_tick % 70 == 0) target = h_rise;
        else if (hold_tick % 70 == 9) target = h_rise - 1;
    }
    if (target != hf) {
        for (int cell = 0; cell < BR * BC; cell++) {
            char ch, c, oc, occ;
            want(target, cell, &ch, &c);
            want(hf, cell, &oc, &occ);
            if (ch == oc && c == occ) continue;
            int newly_hand = target >= 0 && h_txt[target][cell / BC][cell % BC] != ' ' &&
                             (hf < 0 || h_txt[hf][cell / BC][cell % BC] == ' ');
            if (newly_hand && (c == 'z' || (h_loop && c != 'x' && rand() % 9 == 0))) {                            /* flicker in as scrambled glyphs */
                s_txt[cell / BC][cell % BC] = 0;
                boot_glyph(o, cell, junk[rand() % (sizeof(junk) - 1)], (rand() & 1) ? 'g' : c);
                flick[nflick++] = cell;
            } else {
                show_cell(o, cell, ch, c);
            }
        }
        hf = target;
    }

    if (rand() % 4 == 0) {                                           /* the dead twitch */
        int n = 1 + rand() % 5;
        for (int i = 0; i < n && nglitch < 8; i++) {
            int c = b_cells[rand() % b_n];
            glitch[nglitch++] = c;
            s_txt[c / BC][c % BC] = 0;
            boot_glyph(o, c, junk[rand() % (sizeof(junk) - 1)], 'r');
        }
    }
    int cur = b_cells[b_n - 1] + 2;                                  /* blinking cursor after the tagline */
    if (cur % BC > 1 && cur < BR * BC) { s_txt[cur / BC][cur % BC] = 0; boot_glyph(o, cur, (frame / 12) % 2 ? '#' : ' ', 'g'); }
}

static int all_zero(const uint16_t *p, size_t n)
{
    for (size_t i = 0; i < n; i++) if (p[i]) return 0;
    return 1;
}

static double now(void)
{
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static int hdmi_connected(void)
{
    char path[96], st[16];
    for (int c = 0; c < 4; c++) {
        snprintf(path, sizeof path, "/sys/class/drm/card%d-HDMI-A-1/status", c);
        FILE *f = fopen(path, "r");
        if (!f) continue;
        int ok = fgets(st, sizeof st, f) && strncmp(st, "connected", 9) == 0;
        fclose(f);
        if (ok) return 1;
    }
    return 0;
}

int main(int argc, char **argv)
{
    const char *fbdev = argc > 1 ? argv[1] : "/dev/fb0";
    signal(SIGTERM, on_sig); signal(SIGINT, on_sig);

    /* Shared 320x170 app screen. */
    mkdir("/run/xombie", 0755);
    int sfd = open("/run/xombie/fb", O_RDWR | O_CREAT, 0666);
    if (sfd < 0) { perror("xombie: /run/xombie/fb"); return 1; }
    fchmod(sfd, 0666);
    size_t ssize = SW * SH * 2;
    if (ftruncate(sfd, ssize) != 0) { perror("ftruncate"); return 1; }
    uint16_t *shared = mmap(NULL, ssize, PROT_READ, MAP_SHARED, sfd, 0);
    if (shared == MAP_FAILED) { perror("mmap shared"); return 1; }
    uint16_t *last = calloc(1, ssize);

    /* Wait for the panel. */
    int ffd = -1;
    for (int i = 0; i < 600 && ffd < 0; i++) {
        ffd = open(fbdev, O_RDWR);
        if (ffd < 0) usleep(100000);
    }
    if (ffd < 0) { perror("xombie: open fb"); return 1; }
    struct fb_var_screeninfo v; struct fb_fix_screeninfo fx;
    if (ioctl(ffd, FBIOGET_VSCREENINFO, &v) || ioctl(ffd, FBIOGET_FSCREENINFO, &fx)) { perror("fb ioctl"); return 1; }
    ioctl(ffd, FBIOBLANK, FB_BLANK_UNBLANK);

    struct fbout o = { .w = v.xres, .h = v.yres, .bpp = v.bits_per_pixel, .stride = fx.line_length };
    /* A TV on HDMI: the kernel makes one picture wide enough for both screens (e.g. 1280x720)
       and the 720x720 panel shows only its left part. Center on the TV's full width instead;
       the panel is switched off once the desktop docks to the TV anyway. */
    if (hdmi_connected() && v.xres_virtual > v.xres &&
        fx.line_length >= v.xres_virtual * (v.bits_per_pixel / 8)) {
        o.w = v.xres_virtual;
        if (v.yres_virtual > v.yres && (size_t)fx.line_length * v.yres_virtual <= fx.smem_len) o.h = v.yres_virtual;
        printf("xombie: HDMI connected, using the %dx%d picture\n", o.w, o.h);
    }
    if (o.bpp != 16 && o.bpp != 32) { fprintf(stderr, "xombie: unsupported %d bpp\n", o.bpp); return 1; }
    o.mem = mmap(NULL, fx.smem_len, PROT_READ | PROT_WRITE, MAP_SHARED, ffd, 0);
    if (o.mem == MAP_FAILED) { perror("mmap fb"); return 1; }
    o.ox = (o.w - ART_W) / 2; o.oy = (o.h - ART_H) / 2;
    o.scale = (o.w / SW < o.h / SH) ? o.w / SW : o.h / SH;
    if (o.scale < 1) o.scale = 1;
    if (o.scale > 2) o.scale = 2;
    if (o.w >= ART_W && o.h >= ART_H) { o.wx = o.ox + WIN_X; o.wy = o.oy + WIN_Y; }
    else { o.wx = (o.w - SW * o.scale) / 2; o.wy = (o.h - SH * o.scale) / 2; }
    printf("xombie: panel %dx%d %dbpp, app window %dx%d at %d,%d\n",
           o.w, o.h, o.bpp, SW * o.scale, SH * o.scale, o.wx, o.wy);
    fflush(stdout);

    build_dim();
    srand((unsigned)time(NULL));

    read_theme();                                    /* the theme picks the boot scene */
    /* Power-on: play the boot animation until the graveyard is asked for (or we are stopped
       because the desktop took over the screen). The Cardputer launcher may already be
       running in the background; it stays hidden until /run/xombie/graveyard exists. */
    if (access(GRAVE_FLAG, F_OK) != 0 && boot_load()) {
        memset(o.mem, 0, fx.smem_len);
        while (running && access(GRAVE_FLAG, F_OK) != 0) {
            boot_step(&o);
            usleep(33000);
        }
    }
    read_theme();
    time_t tm = theme_mtime();
    uint16_t *art = load_art("graveyard.rgb565");
    uint16_t *art_eyes = load_art("graveyard-eyes.rgb565");
    uint16_t *art_bolt = load_art("graveyard-lightning.rgb565");
    uint16_t *art_boot = load_art("rising.rgb565"); /* full artwork incl. window */

    int booting = 1;
    memset(o.mem, 0, fx.smem_len);
    draw_art(&o, art_boot ? art_boot : art, 0, ART_H, 0);

    double t_full = now(), t_blink = now(), t_theme = now();
    double t_bolt = now() + 20 + rand() % 40;
    int eyes = 0;
    while (running) {
        double t = now();
        if (t - t_theme > 2.0) { /* "Haunt Theme" switched? */
            t_theme = t;
            time_t m = theme_mtime();
            if (m != tm) {
                tm = m; read_theme();
                free(art); free(art_eyes); free(art_bolt); free(art_boot);
                art = load_art("graveyard.rgb565"); art_eyes = load_art("graveyard-eyes.rgb565");
                art_bolt = load_art("graveyard-lightning.rgb565"); art_boot = load_art("rising.rgb565");
                if (booting) draw_art(&o, art_boot ? art_boot : art, 0, ART_H, 0);
                else { draw_art(&o, art, 0, ART_H, 1); draw_screen(&o, last); }
            }
        }
        if (booting && !all_zero(shared, SW * SH)) {
            booting = 0;
            draw_art(&o, art, 0, ART_H, 1);
            memset(last, 0xff, ssize);
        }
        if (!booting) {
            if (memcmp(shared, last, ssize) != 0) {
                memcpy(last, shared, ssize);
                draw_screen(&o, last);
            }
            /* Something lurks among the graves: eyes open now and then. */
            if (art_eyes && t - t_blink > (eyes ? 2.5 : 6.0 + rand() % 6)) {
                eyes = !eyes; t_blink = t;
                draw_art(&o, eyes ? art_eyes : art, 560, ART_H, 1);
            }
            /* Lightning: a double flash every half minute or so. */
            if (art_bolt && t > t_bolt) {
                draw_art(&o, art_bolt, 0, ART_H, 1); usleep(80000);
                draw_art(&o, art, 0, ART_H, 1); usleep(90000);
                draw_art(&o, art_bolt, 0, ART_H, 1); usleep(60000);
                draw_art(&o, eyes && art_eyes ? art_eyes : art, 0, ART_H, 1);
                t_bolt = now() + 25 + rand() % 50;
            }
            if (t - t_full > 5.0) { /* repaint in case the console scribbled */
                t_full = t;
                draw_art(&o, eyes && art_eyes ? art_eyes : art, 0, ART_H, 1);
                draw_screen(&o, last);
            }
        }
        usleep(33000);
    }
    return 0;
}
