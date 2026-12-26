/*
 * xombie-keys: one clean keyboard for the CardputerZero launcher in graveyard mode.
 *
 * Merges every HackberryPi input device (BlackBerry keyboard interfaces + trackpad)
 * into a single uinput keyboard named "Xombie Keys":
 *   trackpad swipe -> arrow keys, trackpad press -> Enter, right click -> Tab,
 *   middle click -> Esc, menu key -> Tab, every normal key passes through unchanged.
 * Runs only while the graveyard is on screen (PartOf=xombie-compositor.service).
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <stdarg.h>
#include <sys/stat.h>
#include <unistd.h>

#define MAXDEV 32
/* "tca8418" is the CardputerZero's keyboard chip: several Cardputer apps only accept a keyboard
 * whose name contains it, so the virtual keyboard carries it too. */
#define NAME "Xombie Keys tca8418"

static volatile sig_atomic_t running = 1;
static void on_sig(int s) { (void)s; running = 0; }

struct src { int fd; char path[300]; int rx, ry; };
static struct src devs[MAXDEV];
static int ndev;
static int ufd = -1;
static int thresh = 30;
static int grab;
static pid_t owner;
static long long last_arrow_ms;
static int alt_down, type_mode;
#define MODE_FILE "/run/xombie/keys-mode"
static void write_mode(void)
{
    FILE *f = fopen(MODE_FILE, "w");
    if (f) { fputs(type_mode ? "type\n" : "move\n", f); fclose(f); }
}

#define BIT(arr, b) ((arr[(b) / 8] >> ((b) % 8)) & 1)

/* Log to the SD card's boot drive (readable on a PC as F:\xombie-logs\keys.txt) so key problems can be
 * diagnosed even after a forced power-off. Small, synced line by line, capped per run. */
#define KEYLOG "/boot/firmware/xombie-logs/keys.txt"
static int klog_lines;
static void klog(const char *fmt, ...)
{
#ifndef UNIT_TEST
    if (klog_lines++ > 400) return;
    mkdir("/boot/firmware/xombie-logs", 0755);
    FILE *f = fopen(KEYLOG, "a");
    if (!f) return;
    time_t t = time(NULL); struct tm tm; localtime_r(&t, &tm);
    fprintf(f, "%02d:%02d:%02d ", tm.tm_hour, tm.tm_min, tm.tm_sec);
    va_list ap; va_start(ap, fmt); vfprintf(f, fmt, ap); va_end(ap);
    fputc('\n', f); fflush(f); fsync(fileno(f)); fclose(f);
#else
    (void)fmt;
#endif
}

static void go_home(const char *why)
{
    klog("HOME (%s): closing app window pid %d", why, (int)owner);
    fprintf(stderr, "xombie-keys: home via %s\n", why);
    if (owner > 0) kill(owner, SIGTERM);
}
static long long back_taps[6];

/* Key 1 (the Call key, sends Caps Lock): one tap is OK/Enter, sent once no second tap follows
 * (DOUBLE_MS); two quick taps open the Hub's quick panel (volume, brightness, Wi-Fi, Bluetooth)
 * over the app. The HackberryPi keyboard sends this key as a short pulse however long it is
 * pressed, so a hold cannot be told from a tap; if a keyboard does report a hold, that opens the panel too.
 * While that panel is open the Hub keeps QUICK_FLAG in place: the bridge lets go of the real
 * keyboard and passes nothing on, so the panel gets the keys and the app underneath gets none. */
#define QUICK_FLAG "/run/user/1000/xombie-quick.open"
#define CAPS_HOLD_MS 600
#define DOUBLE_MS 400
static long long caps_down_ms, caps_tap_ms;          /* tap_ms: a first tap waiting for its verdict */
static int caps_fired, paused;
static long long now_ms(void);
static void quick_panel(void)
{
    klog("key 1: quick panel");
#ifdef UNIT_TEST
    printf("QUICK PANEL\n");
#else
    pid_t p = fork();
    if (p == 0) {
        setsid();
        execl("/usr/lib/xombie/xombie-hub-cmd", "xombie-hub-cmd", "quick", (char *)NULL);
        _exit(127);
    }
#endif
}
static void tap(int code);
static int paused;
/* A key the app window (xombie-run) asks us to type for it: the Store's "U = update"
 * helper uses this. The request file is in a folder any local program can write, so only Enter and
 * U are ever accepted from it. */
#define INJECT_FILE "/run/xombie/keys-inject"
static void inject_tick(void)
{
    FILE *f = fopen(INJECT_FILE, "r");
    if (!f) return;
    int codes[4], n = 0, c;
    while (n < 4 && fscanf(f, "%d", &c) == 1) codes[n++] = c;
    fclose(f);
    unlink(INJECT_FILE);
    if (paused) return;
    for (int i = 0; i < n; i++)
        if (codes[i] == KEY_ENTER || codes[i] == KEY_U) { tap(codes[i]); klog("typed key %d for the app", codes[i]); }
}
/* How this app wants its keys. xombie-run writes it when the app starts and the quick panel's
 * "App keys" line changes it. Words: "move" (W A S D are arrows) or "type" (letters stay letters),
 * and what Back sends: "back=asis" (Backspace), "back=esc" (always Esc), "back=smart" (Backspace
 * while there is typed text to delete, otherwise Esc). */
#define SET_FILE "/run/xombie/keys-set"
enum { BACK_ASIS, BACK_ESC, BACK_SMART };
static int back_mode = BACK_ASIS, back_sent, typed;
static void set_tick(void)
{
    FILE *f = fopen(SET_FILE, "r");
    if (!f) return;
    char b[64] = "";
    if (!fgets(b, sizeof(b), f)) b[0] = 0;
    fclose(f);
    unlink(SET_FILE);
    if (strstr(b, "back=esc")) back_mode = BACK_ESC;
    else if (strstr(b, "back=smart")) back_mode = BACK_SMART;
    else if (strstr(b, "back=asis")) back_mode = BACK_ASIS;
    int want = strstr(b, "type") ? 1 : strstr(b, "move") ? 0 : type_mode;
    if (want != type_mode) { type_mode = want; typed = 0; write_mode(); }
    klog("app keys: %s, back mode %d", type_mode ? "letters" : "WASD arrows", back_mode);
}
/* Which key Back becomes. Decided on the press; repeats and the release follow it. */
static int back_code(int value)
{
    if (value == 1 || !back_sent)
        back_sent = back_mode == BACK_ESC ? KEY_ESC :
                    back_mode == BACK_SMART && typed <= 0 ? KEY_ESC : KEY_BACKSPACE;
    int code = back_sent;
    if (value == 0) back_sent = 0;
    if (value >= 1) { if (code == KEY_BACKSPACE && typed > 0) typed--; else typed = 0; }
    return code;
}
static int is_text_key(int c)
{
    return (c >= KEY_1 && c <= KEY_EQUAL) || (c >= KEY_Q && c <= KEY_RIGHTBRACE) ||
           (c >= KEY_A && c <= KEY_GRAVE) || (c >= KEY_BACKSLASH && c <= KEY_SLASH) || c == KEY_SPACE;
}
static void caps_tick(void)
{
    if (caps_down_ms && !caps_fired && now_ms() - caps_down_ms >= CAPS_HOLD_MS) {
        caps_fired = 1;
        quick_panel();
    }
    if (caps_tap_ms && now_ms() - caps_tap_ms >= DOUBLE_MS) {    /* no second tap came: it was an OK */
        caps_tap_ms = 0;
        tap(KEY_ENTER);
    }
}

#ifdef UNIT_TEST
static void emit(int type, int code, int val) { if (type == EV_KEY) printf("key %d=%d\n", code, val); }
#else
static void emit(int type, int code, int val)
{
    struct input_event ev;
    memset(&ev, 0, sizeof(ev));
    ev.type = type; ev.code = code; ev.value = val;
    if (write(ufd, &ev, sizeof(ev)) < 0) { /* ignore */ }
}
#endif
static void syn(void) { emit(EV_SYN, SYN_REPORT, 0); }
static void tap(int code) { emit(EV_KEY, code, 1); syn(); emit(EV_KEY, code, 0); syn(); }
static long long now_ms(void)
{
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000LL + t.tv_nsec / 1000000;
}
/* one calm step at a time: swallow arrows that come faster than 110 ms apart */
static void arrow(int code)
{
    long long t = now_ms();
    if (t - last_arrow_ms < 110) return;
    last_arrow_ms = t;
    tap(code);
}

static int setup_uinput(void)
{
    int fd = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
    if (fd < 0) { perror("xombie-keys: /dev/uinput"); return -1; }
    ioctl(fd, UI_SET_EVBIT, EV_KEY);
    ioctl(fd, UI_SET_EVBIT, EV_REP);
    for (int k = 1; k < 256; k++) ioctl(fd, UI_SET_KEYBIT, k);
    struct uinput_setup us;
    memset(&us, 0, sizeof(us));
    us.id.bustype = BUS_VIRTUAL; us.id.vendor = 0x58b0; us.id.product = 0x0001; us.id.version = 1;
    strncpy(us.name, NAME, UINPUT_MAX_NAME_SIZE - 1);
    if (ioctl(fd, UI_DEV_SETUP, &us) < 0 || ioctl(fd, UI_DEV_CREATE) < 0) {
        perror("xombie-keys: create"); close(fd); return -1;
    }
    return fd;
}

static int known(const char *path)
{
    for (int i = 0; i < ndev; i++) if (strcmp(devs[i].path, path) == 0) return 1;
    return 0;
}

static void scan(void)
{
    DIR *d = opendir("/dev/input");
    if (!d) return;
    struct dirent *e;
    while ((e = readdir(d)) && ndev < MAXDEV) {
        if (strncmp(e->d_name, "event", 5) != 0) continue;
        char path[300];
        snprintf(path, sizeof(path), "/dev/input/%s", e->d_name);
        if (known(path)) continue;
        int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) continue;
        char name[128] = "";
        ioctl(fd, EVIOCGNAME(sizeof(name)), name);
        unsigned char keys[KEY_MAX / 8 + 1] = {0}, rel[REL_MAX / 8 + 1] = {0};
        ioctl(fd, EVIOCGBIT(EV_KEY, sizeof(keys)), keys);
        ioctl(fd, EVIOCGBIT(EV_REL, sizeof(rel)), rel);
        int is_kbd = BIT(keys, KEY_A) || BIT(keys, KEY_TAB) || BIT(keys, KEY_ENTER) || BIT(keys, KEY_ESC);
        int is_ptr = BIT(rel, REL_X) && BIT(keys, BTN_LEFT);
        if (strcmp(name, NAME) == 0 || strstr(name, "vc4") || strstr(name, "HDMI") || (!is_kbd && !is_ptr)) {
            close(fd);
            continue;
        }
        if (grab && !paused) ioctl(fd, EVIOCGRAB, 1);   /* the desktop sees only "Xombie Keys" while an app runs */
        devs[ndev].fd = fd; devs[ndev].rx = devs[ndev].ry = 0;
        strncpy(devs[ndev].path, path, sizeof(devs[ndev].path) - 1);
        ndev++;
        printf("xombie-keys: using %s (%s)%s%s\n", path, name, is_kbd ? " keys" : "", is_ptr ? " trackpad" : "");
        klog("using %s (%s)%s%s%s", path, name, is_kbd ? " keys" : "", is_ptr ? " trackpad" : "", grab ? " [grabbed]" : "");
        fflush(stdout);
    }
    closedir(d);
}

static void drop(int i)
{
    close(devs[i].fd);
    devs[i] = devs[--ndev];
}

static void handle(struct src *s, struct input_event *ev)
{
    if (ev->type == EV_KEY) {
        int code = ev->code;
        /* log only unusual keys (not letters/digits/Enter/Back/arrows/modifiers) to keep SD writes rare */
        if (ev->value == 1 && code > KEY_CAPSLOCK && !(code >= KEY_UP && code <= KEY_DOWN))
            klog("unusual key code=%d (0x%x) from %s", code, code, s->path);
        if (code == BTN_LEFT) code = KEY_ENTER;
        else if (code == BTN_RIGHT) code = KEY_TAB;
        else if (code == BTN_MIDDLE) code = KEY_ESC;
        else if (code >= BTN_MISC) return;          /* other buttons: ignore */
        /* HOME, handled here at the hardware level so no app or desktop shortcut can swallow it:
         * close the app window that owns this bridge (xombie-run), which returns to the Hub.
         *   - the Menu key (any of the codes a Menu/Windows key can send)
         *   - Back (Esc) tapped 3 times within 1.2 seconds */
        if (code == KEY_LEFTMETA || code == KEY_RIGHTMETA || code == KEY_COMPOSE ||
            code == KEY_MENU || code == KEY_HOMEPAGE) {
            if (ev->value == 1) go_home("menu key");
            if (owner > 0) return;                   /* never pass it to the app */
        }
        /* The HackberryPi Back key sends Backspace (code 14); some keyboards send Esc. Either one:
         *   Move mode: tapped 3 times within 1.2 s (holding it does the same: the keyboard repeats)
         *   Type mode: held down (6 repeats within 1.5 s), so fast deleting while typing is safe */
        if ((code == KEY_BACKSPACE || code == KEY_ESC) && ev->value >= 1) {
            for (int i = 0; i < 5; i++) back_taps[i] = back_taps[i + 1];
            back_taps[5] = now_ms();
            int need = type_mode ? 6 : 3;
            long long first = back_taps[6 - need], win = type_mode ? 1500 : 1200;
            if (first && back_taps[5] - first < win) {
                memset(back_taps, 0, sizeof(back_taps));
                go_home(type_mode ? "Back held" : "Back x3");
                return;
            }
        }
        if (code == KEY_LEFTALT || code == KEY_RIGHTALT) alt_down = ev->value != 0;
        if (alt_down && code == KEY_SPACE) {         /* Alt+Space: Move mode <-> Type mode */
            if (ev->value == 1) { type_mode = !type_mode; write_mode(); }
            return;
        }
        if (!type_mode && !alt_down) {               /* Move mode: W A S D are the arrows */
            if (code == KEY_W) code = KEY_UP;
            else if (code == KEY_A) code = KEY_LEFT;
            else if (code == KEY_S) code = KEY_DOWN;
            else if (code == KEY_D) code = KEY_RIGHT;
        }
        if (code == KEY_CAPSLOCK) {                  /* Call key: tap = OK (on release), hold = quick panel */
            if (ev->value == 1) {
                if (caps_tap_ms) {                   /* second tap in time: the quick panel */
                    caps_tap_ms = 0; caps_down_ms = 0; caps_fired = 1;
                    quick_panel();
                } else { caps_down_ms = now_ms(); caps_fired = 0; }
            } else if (ev->value == 0) {
                if (caps_down_ms && !caps_fired) {
                    klog("key 1 was down %lld ms", now_ms() - caps_down_ms);
                    caps_tap_ms = now_ms();
                }
                caps_down_ms = 0;
            }
            return;
        }
        if (code == KEY_BACKSPACE) code = back_code(ev->value);
        else if (code == KEY_LEFTSHIFT || code == KEY_RIGHTSHIFT || code == KEY_LEFTCTRL || code == KEY_RIGHTCTRL ||
                 code == KEY_LEFTALT || code == KEY_RIGHTALT) ;               /* part of typing: keep the count */
        else if (ev->value >= 1) typed = is_text_key(code) ? typed + 1 : 0;   /* Enter/arrows: a new field or page */
        emit(EV_KEY, code, ev->value);
        syn();
    } else if (ev->type == EV_REL) {
        if (ev->code == REL_X) s->rx += ev->value;
        else if (ev->code == REL_Y) s->ry += ev->value;
        else if (ev->code == REL_WHEEL) { arrow(ev->value > 0 ? KEY_UP : KEY_DOWN); return; }
        else return;
        /* one arrow per `thresh` units of travel, dominant axis only */
        while (abs(s->rx) >= thresh || abs(s->ry) >= thresh) {
            if (abs(s->rx) >= abs(s->ry)) {
                arrow(s->rx > 0 ? KEY_RIGHT : KEY_LEFT);
                s->rx += s->rx > 0 ? -thresh : thresh;
                s->ry = 0;
            } else {
                arrow(s->ry > 0 ? KEY_DOWN : KEY_UP);
                s->ry += s->ry > 0 ? -thresh : thresh;
                s->rx = 0;
            }
        }
    }
}

#ifndef UNIT_TEST
int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--grab") == 0) grab = 1;
        else if (strcmp(argv[i], "--owner") == 0 && i + 1 < argc) owner = (pid_t)atoi(argv[++i]);
    }
    signal(SIGTERM, on_sig); signal(SIGINT, on_sig);
    signal(SIGCHLD, SIG_IGN);                        /* the quick-panel helper: no zombies */
    const char *t = getenv("XOMBIE_TRACKPAD_STEP");
    if (t && atoi(t) > 0) thresh = atoi(t);
    for (int i = 0; i < 50 && ufd < 0; i++) { ufd = setup_uinput(); if (ufd < 0) usleep(200000); }
    if (ufd < 0) return 1;
    write_mode();
    klog("---- xombie-keys started, app window pid %d ----", (int)owner);
    time_t last_scan = 0;
    while (running) {
        if (time(NULL) - last_scan >= 2) {
            scan(); last_scan = time(NULL);
            if (owner > 0 && kill(owner, 0) != 0 && errno == ESRCH) break;   /* app window is gone: let go */
        }
        int want = access(QUICK_FLAG, F_OK) == 0;    /* quick panel open: hand the keyboard to the desktop */
        if (want != paused) {
            paused = want;
            caps_down_ms = caps_tap_ms = 0;
            if (grab) for (int i = 0; i < ndev; i++) ioctl(devs[i].fd, EVIOCGRAB, paused ? 0 : 1);
            klog(paused ? "quick panel open: keys go to the panel" : "quick panel closed: keys go to the app");
        }
        caps_tick();
        inject_tick();
        set_tick();
        struct pollfd p[MAXDEV];
        for (int i = 0; i < ndev; i++) { p[i].fd = devs[i].fd; p[i].events = POLLIN; p[i].revents = 0; }
        int r = poll(p, ndev, caps_tap_ms ? 40 : 100);
        if (r > 0) caps_tick();
        if (r <= 0) continue;
        for (int i = ndev - 1; i >= 0; i--) {
            if (p[i].revents & (POLLERR | POLLHUP | POLLNVAL)) { drop(i); continue; }
            if (!(p[i].revents & POLLIN)) continue;
            struct input_event ev[64];
            ssize_t n = read(devs[i].fd, ev, sizeof(ev));
            if (n < 0 && errno != EAGAIN) { drop(i); continue; }
            if (paused) continue;                    /* read and dropped: the app must not see these */
            for (int k = 0; k < n / (ssize_t)sizeof(ev[0]); k++) handle(&devs[i], &ev[k]);
        }
    }
    ioctl(ufd, UI_DEV_DESTROY);
    return 0;
}
#endif
