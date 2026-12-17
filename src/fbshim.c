/*
 * Xombie OS framebuffer shim (LD_PRELOAD via /etc/ld.so.preload).
 *
 * CardputerZero apps draw to a 320x170 RGB565 ST7789 framebuffer. The
 * HackberryPi Zero has a 720x720 DPI panel. This shim makes the path
 * /dev/fb_lcd resolve to a shared 320x170 buffer (/run/xombie/fb), and
 * answers the framebuffer ioctls for it. xombie-compositor scales that
 * buffer onto the real panel. Every other file and ioctl is untouched.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <stdarg.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#define XFB_PATH "/dev/fb_lcd"
#define XFB_BACKING "/run/xombie/fb"
#define XFB_W 320
#define XFB_H 170

static int is_fb_path(const char *p) { return p && strcmp(p, XFB_PATH) == 0; }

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
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(path, flags, mode);
}

int open64(const char *path, int flags, ...)
{
    static int (*real)(const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "open64");
    if (is_fb_path(path)) return open_backing(flags);
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(path, flags, mode);
}

int openat(int dirfd, const char *path, int flags, ...)
{
    static int (*real)(int, const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "openat");
    if (is_fb_path(path)) return open_backing(flags);
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(dirfd, path, flags, mode);
}

int openat64(int dirfd, const char *path, int flags, ...)
{
    static int (*real)(int, const char *, int, ...);
    if (!real) real = dlsym(RTLD_NEXT, "openat64");
    if (is_fb_path(path)) return open_backing(flags);
    mode_t mode = 0;
    if (flags & (O_CREAT | O_TMPFILE)) { va_list ap; va_start(ap, flags); mode = va_arg(ap, mode_t); va_end(ap); }
    return real(dirfd, path, flags, mode);
}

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
