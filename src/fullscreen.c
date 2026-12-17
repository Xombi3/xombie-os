/* Xombie OS: LD_PRELOAD helper that makes a GTK3 app open full screen.
 * Used for the Zombie app (lxterminal): the first time a top-level window is
 * shown we ask for full screen, exactly like the Hub does for itself. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>

typedef unsigned long GType;
typedef void GtkWidget;
typedef void GtkWindow;

static void *done[16];
static int ndone;

static void maybe_fullscreen(GtkWidget *w)
{
    static GType (*win_type)(void);
    static int (*is_a)(void *, GType);
    static GtkWidget *(*toplevel)(GtkWidget *);
    static void (*fs)(GtkWindow *);
    static int (*wtype)(GtkWindow *);
    if (!w) return;
    if (!win_type) {
        win_type = (GType (*)(void))dlsym(RTLD_DEFAULT, "gtk_window_get_type");
        is_a = (int (*)(void *, GType))dlsym(RTLD_DEFAULT, "g_type_check_instance_is_a");
        toplevel = (GtkWidget *(*)(GtkWidget *))dlsym(RTLD_DEFAULT, "gtk_widget_get_toplevel");
        fs = (void (*)(GtkWindow *))dlsym(RTLD_DEFAULT, "gtk_window_fullscreen");
        wtype = (int (*)(GtkWindow *))dlsym(RTLD_DEFAULT, "gtk_window_get_window_type");
    }
    if (!win_type || !is_a || !toplevel || !fs) return;
    GtkWidget *top = toplevel(w);
    if (!top || !is_a(top, win_type())) return;
    if (wtype && wtype(top) != 0) return;          /* GTK_WINDOW_TOPLEVEL only */
    for (int i = 0; i < ndone; i++) if (done[i] == top) return;
    if (ndone < 16) done[ndone++] = top;
    if (getenv("XOMBIE_FS_DEBUG")) fprintf(stderr, "xombie-fullscreen: %p\n", top);
    fs(top);
}

void gtk_widget_show_all(GtkWidget *w)
{
    static void (*real)(GtkWidget *);
    if (!real) real = (void (*)(GtkWidget *))dlsym(RTLD_NEXT, "gtk_widget_show_all");
    maybe_fullscreen(w);
    if (real) real(w);
}

void gtk_window_present(GtkWindow *w)
{
    static void (*real)(GtkWindow *);
    if (!real) real = (void (*)(GtkWindow *))dlsym(RTLD_NEXT, "gtk_window_present");
    maybe_fullscreen(w);
    if (real) real(w);
}
