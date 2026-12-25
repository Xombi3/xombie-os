/*
 * Xombie OS framebuffer shim (LD_PRELOAD via /etc/ld.so.preload).
 *
 * CardputerZero apps draw to a 320x170 RGB565 ST7789 framebuffer. The
 * HackberryPi Zero has a 720x720 DPI panel. This shim makes the path
 * /dev/fb_lcd resolve to a shared 320x170 buffer (/run/xombie/fb), and
 * answers the framebuffer ioctls for it. xombie-compositor scales that
 * buffer onto the real panel. Every other file and ioctl is untouched.
 *
 * Build: aarch64-linux-gnu-gcc -O2 -shared -fPIC -o libxombie-fbshim.so fbshim.c -ldl
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <stdarg.h>
#include <stdlib.h>
#include <strings.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

#define XFB_PATH "/dev/fb_lcd"
#define XFB_BACKING "/run/xombie/fb"
#define XFB_W 320
#define XFB_H 170

/* Apps started by xombie-run also get the real framebuffer devices (/dev/fb0, /dev/fb1)
 * redirected: many Cardputer apps have /dev/fb0 built in and ignore LV_LINUX_FBDEV_DEVICE, so
 * without this they draw on a screen nobody sees. Two ways a process counts as "inside an app":
 *   - XOMBIE_FB_ALSO is set (xombie-run sets it for the app it starts), or
 *   - /run/xombie/app.pid names a live xombie-run, for helpers the app starts through sudo or
 *     systemd (those lose the environment). Nothing else draws to /dev/fb0 while an app window
 *     is open: the boot compositor is long gone by then and the desktop uses DRM, not fbdev.
 * Each redirect is noted once per process in /run/xombie/fb-redirect.log, for troubleshooting. */
#define XFB_MARK "/run/xombie/app.pid"
#define XFB_LOG "/run/xombie/fb-redirect.log"

static int app_window_live(void)
{
    static int (*real_open)(const char *, int, ...);
    if (!real_open) real_open = dlsym(RTLD_NEXT, "open");
    int fd = real_open(XFB_MARK, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return 0;
    char buf[24] = {0};
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) return 0;
    long pid = strtol(buf, NULL, 10);
    if (pid <= 1) return 0;
    char proc[40];
    snprintf(proc, sizeof(proc), "/proc/%ld", pid);
    struct stat st;
    return stat(proc, &st) == 0;
}

static void note_redirect(const char *path)
{
    static char done[4][16];
    for (int i = 0; i < 4; i++) if (strncmp(done[i], path, 15) == 0) return;
    for (int i = 0; i < 4; i++) if (!done[i][0]) { strncpy(done[i], path, 15); break; }
    static int (*real_open)(const char *, int, ...);
    if (!real_open) real_open = dlsym(RTLD_NEXT, "open");
    int fd = real_open(XFB_LOG, O_WRONLY | O_APPEND | O_CREAT | O_CLOEXEC, 0666);
    if (fd < 0) return;
    char comm[32] = "?", line[160];
    int cf = real_open("/proc/self/comm", O_RDONLY | O_CLOEXEC);
    if (cf >= 0) { ssize_t k = read(cf, comm, sizeof(comm) - 1); if (k > 0) comm[k - (comm[k-1] == '\n')] = 0; close(cf); }
    int len = snprintf(line, sizeof(line), "%ld pid %d (%s, uid %d): %s -> %s\n",
                       (long)time(NULL), (int)getpid(), comm, (int)getuid(), path,
                       strncmp(path, "SDL", 3) == 0 ? "full-screen desktop window" : "Xombie app screen");
    if (len > 0 && write(fd, line, len) < 0) { /* nothing to do */ }
    fchmod(fd, 0666);
    close(fd);
}

static int in_app(void)
{
    const char *also = getenv("XOMBIE_FB_ALSO");
    return (also && *also) || app_window_live();
}

/* Cardputer apps also look the screen up in /proc/fb and /sys/class/graphics/fb0 (size, stride,
 * name). Inside an app those answer for the 320x170 app screen: xombie-run writes the answers to
 * /run/xombie/fbsys/ (virtual_size, stride, bits_per_pixel, name, modes, proc_fb). Returns the
 * file to open instead, or NULL. */
static const char *fake_info_path(const char *p, char *buf, size_t n)
{
    if (!p) return NULL;
    const char *attr = NULL;
    if (strcmp(p, "/proc/fb") == 0) attr = "proc_fb";
    else if (strncmp(p, "/sys/class/graphics/fb", 22) == 0 && (p[22] == '0' || p[22] == '1') && p[23] == '/')
        attr = p + 24;
    if (!attr || !*attr || strchr(attr, '/') || !in_app()) return NULL;
    snprintf(buf, n, "/run/xombie/fbsys/%s", attr);
    struct stat st;
    return stat(buf, &st) == 0 ? buf : NULL;
}

static int is_fb_path(const char *p)
{
    if (!p) return 0;
    if (strcmp(p, XFB_PATH) == 0) return 1;
    if (strcmp(p, "/dev/fb0") != 0 && strcmp(p, "/dev/fb1") != 0) return 0;   /* common case: not a screen */
    if (!in_app()) return 0;
    note_redirect(p);
    return 1;
}

static int is_ours(int fd)
{
    struct stat a, b;
    if (fstat(fd, &a) != 0 || !S_ISREG(a.st_mode)) return 0;
    if (stat(XFB_BACKING, &b) != 0) return 0;
    return a.st_dev == b.st_dev && a.st_ino == b.st_ino;
}

static int open_backing(int flags)
{
    static int (*real_open)(const char *, int, ...);
    if (!real_open) real_open = dlsym(RTLD_NEXT, "open");
    flags &= ~(O_CREAT | O_TRUNC | O_EXCL);
    int fd = real_open(XFB_BACKING, flags);
    if (fd < 0) {                                   /* missing: create it at full size */
        fd = real_open(XFB_BACKING, (flags & ~O_ACCMODE) | O_RDWR | O_CREAT, 0666);
        if (fd < 0) return fd;
    }
    /* never hand out a buffer smaller than one frame: mmap past the end means SIGBUS */
    struct stat st;
    if (fstat(fd, &st) == 0 && st.st_size < (off_t)XFB_W * XFB_H * 2) {
        int rw = real_open(XFB_BACKING, O_RDWR);
        if (rw >= 0) { if (ftruncate(rw, (off_t)XFB_W * XFB_H * 2) == 0) fchmod(rw, 0666); close(rw); }
    }
    return fd;
}

int open(const char *path, int flags, ...)
{
    static int (*real)(const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "open");
    if (is_fb_path(path)) return open_backing(flags);
    char alt[96];
    const char *fake = fake_info_path(path, alt, sizeof(alt));
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(fake ? fake : path, flags, mode);
}

int open64(const char *path, int flags, ...)
{
    static int (*real)(const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "open64");
    if (is_fb_path(path)) return open_backing(flags);
    char alt[96];
    const char *fake = fake_info_path(path, alt, sizeof(alt));
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(fake ? fake : path, flags, mode);
}

int openat(int dirfd, const char *path, int flags, ...)
{
    static int (*real)(int, const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "openat");
    if (is_fb_path(path)) return open_backing(flags);
    char alt[96];
    const char *fake = fake_info_path(path, alt, sizeof(alt));
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(dirfd, fake ? fake : path, flags, mode);
}

int openat64(int dirfd, const char *path, int flags, ...)
{
    static int (*real)(int, const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "openat64");
    if (is_fb_path(path)) return open_backing(flags);
    char alt[96];
    const char *fake = fake_info_path(path, alt, sizeof(alt));
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(dirfd, fake ? fake : path, flags, mode);
}

/* Some Cardputer apps (SDL games such as Freedoom Zero) render straight to the panel with SDL's
 * KMSDRM driver. On the HackberryPi the panel belongs to the desktop, so KMSDRM can't start there.
 * Inside an app such a program gets a full-screen desktop window instead: xombie-run passes the
 * desktop's address as XOMBIE_WAYLAND_DISPLAY. Runs once when each program starts. */
__attribute__((constructor)) static void sdl_to_window(void)
{
    const char *drv = getenv("SDL_VIDEODRIVER");
    if (!drv || strcasecmp(drv, "kmsdrm") != 0) return;          /* almost every program stops here */
    const char *wl = getenv("XOMBIE_WAYLAND_DISPLAY");
    if (!wl || !*wl || !in_app()) return;
    setenv("WAYLAND_DISPLAY", wl, 1);
    setenv("SDL_VIDEODRIVER", "wayland", 1);
    note_redirect("SDL KMSDRM");                                 /* logged as "-> Xombie app screen" */
}

static FILE *fopen_common(const char *name, const char *path, const char *how)
{
    static FILE *(*real_fopen)(const char *, const char *), *(*real_fopen64)(const char *, const char *);
    FILE *(*real)(const char *, const char *);
    if (name[5] == '6') { if (!real_fopen64) real_fopen64 = dlsym(RTLD_NEXT, "fopen64"); real = real_fopen64; }
    else { if (!real_fopen) real_fopen = dlsym(RTLD_NEXT, "fopen"); real = real_fopen; }
    if (is_fb_path(path)) {
        int fd = open_backing(O_RDWR);                /* makes sure the buffer exists at full size */
        if (fd >= 0) close(fd);
        return real(XFB_BACKING, how);
    }
    char alt[96];
    const char *fake = fake_info_path(path, alt, sizeof(alt));
    return real(fake ? fake : path, how);
}
FILE *fopen(const char *path, const char *how) { return fopen_common("fopen", path, how); }
FILE *fopen64(const char *path, const char *how) { return fopen_common("fopen64", path, how); }

int access(const char *path, int mode)
{
    static int (*real)(const char *, int);
    if (!real) real = dlsym(RTLD_NEXT, "access");
    if (is_fb_path(path)) return real(XFB_BACKING, mode);
    return real(path, mode);
}

static void fill_var(struct fb_var_screeninfo *v)
{
    memset(v, 0, sizeof(*v));
    v->xres = v->xres_virtual = XFB_W;
    v->yres = v->yres_virtual = XFB_H;
    v->bits_per_pixel = 16;
    v->red.offset = 11;  v->red.length = 5;
    v->green.offset = 5; v->green.length = 6;
    v->blue.offset = 0;  v->blue.length = 5;
    v->height = v->width = -1;
    v->activate = FB_ACTIVATE_NOW;
    v->pixclock = 100000;
}

static void fill_fix(struct fb_fix_screeninfo *f)
{
    memset(f, 0, sizeof(*f));
    strncpy(f->id, "fb_st7789v", sizeof(f->id) - 1);
    f->smem_len = XFB_W * XFB_H * 2;
    f->type = FB_TYPE_PACKED_PIXELS;
    f->visual = FB_VISUAL_TRUECOLOR;
    f->line_length = XFB_W * 2;
}

int ioctl(int fd, unsigned long req, ...)
{
    static int (*real)(int, unsigned long, ...);
    if (!real) real = dlsym(RTLD_NEXT, "ioctl");
    va_list ap; va_start(ap, req); void *arg = va_arg(ap, void *); va_end(ap);

    if (((req >> 8) & 0xff) == 'F' && is_ours(fd)) {
        switch (req) {
        case FBIOGET_VSCREENINFO: fill_var(arg); return 0;
        case FBIOGET_FSCREENINFO: fill_fix(arg); return 0;
        case FBIOPUT_VSCREENINFO: if (arg) fill_var(arg); return 0;
        default: return 0; /* FBIOPAN_DISPLAY, FBIOBLANK, FBIO_WAITFORVSYNC ... */
        }
    }
    return real(fd, req, arg);
}
