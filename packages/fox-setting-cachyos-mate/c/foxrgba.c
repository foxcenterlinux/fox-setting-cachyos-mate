/* Fox — прозорците на програмата стават прозрачни (32-битов цвят), за да мине през тях
 * матовото стъкло на Compiz (FoxBlur). Само за изброените програми на MATE, които сами не го правят.
 * Зарежда се като GTK модул (GTK_MODULES). */
#include "ezik.h"
#include <gtk/gtk.h>
#include <string.h>

static void (*star_realize)(GtkWidget *);

static gboolean v_spisaka(void)
{
    static const char *p[] = { "caja", "mate-calc", "pluma", "engrampa", "eom", "atril",
                               "mate-system-monitor", "mate-screenshot", "mozo",
                               "mate-control-center", "mate-appearance-properties",
                               "mate-power-preferences", "mate-volume-control", NULL };
    const char *n = g_get_prgname();
    if (!n) return FALSE;
    for (int i = 0; p[i]; i++) if (!strcmp(n, p[i])) return TRUE;
    return FALSE;
}

static void nov_realize(GtkWidget *w)
{
    if (GTK_IS_WINDOW(w) && gtk_window_get_window_type(GTK_WINDOW(w)) == GTK_WINDOW_TOPLEVEL &&
        strcmp(G_OBJECT_TYPE_NAME(w), "CajaDesktopWindow") != 0 && v_spisaka()) {
        GdkScreen *s = gtk_widget_get_screen(w);
        GdkVisual *v = gdk_screen_get_rgba_visual(s);
        if (v && gdk_screen_is_composited(s))
            gtk_widget_set_visual(w, v);
    }
    star_realize(w);
}


/* полето с иконите в Caja (EelCanvas) си рисува плътен фон — тук го правим полупрозрачен,
   за да мине стъклото на Compiz */
static void platno_fon(GtkWidget *w, cairo_t *cr, gpointer u)
{
    GtkWidget *top = gtk_widget_get_toplevel(w);
    if (!GTK_IS_WINDOW(top) || !strcmp(G_OBJECT_TYPE_NAME(top), "CajaDesktopWindow")) return;
    cairo_save(cr);
    cairo_set_operator(cr, CAIRO_OPERATOR_SOURCE);
    cairo_set_source_rgba(cr, 13 / 255.0, 24 / 255.0, 37 / 255.0, 0.45);
    cairo_paint(cr);
    cairo_restore(cr);
}

static gboolean pri_realize(GSignalInvocationHint *h, guint n, const GValue *v, gpointer d)
{
    GtkWidget *w = GTK_WIDGET(g_value_get_object(&v[0]));
    if (GTK_IS_LAYOUT(w) && !g_object_get_data(G_OBJECT(w), "fox-rgba") &&
        g_signal_lookup("draw-background", G_OBJECT_TYPE(w))) {
        g_object_set_data(G_OBJECT(w), "fox-rgba", GINT_TO_POINTER(1));
        g_signal_connect(w, "draw-background", G_CALLBACK(platno_fon), NULL);
    }
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv)
{
    GtkWidgetClass *k = GTK_WIDGET_CLASS(g_type_class_ref(GTK_TYPE_WINDOW));
    star_realize = k->realize;
    k->realize = nov_realize;
    if (v_spisaka() && !strcmp(g_get_prgname(), "caja"))
        g_signal_add_emission_hook(g_signal_lookup("realize", GTK_TYPE_WIDGET), 0, pri_realize, NULL, NULL);
}
