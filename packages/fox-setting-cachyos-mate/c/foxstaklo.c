/* Fox — „матово стъкло“ на менютата (частта, която се прави от самото меню, без Compiz).
 * В момента на отваряне менюто снима парчето екран под себе си, размива го по начина на picom
 * (смаляване на стъпки + размиване + уголемяване) и го слага за свой фон. Отгоре темата
 * рисува своя полупрозрачен цвят и надписите. Зарежда се като GTK модул (GTK_MODULES). */
#include "ezik.h"
#include <gtk/gtk.h>
#include <string.h>

#define STUPKA 4          /* смаляване: 1/4 — колкото по-голямо, толкова по-меко */
#define PASA   3          /* минавания на размиването */
#define RADIUS 3          /* радиус на размиването в смаления размер */

static GQuark Q;

/* размиване в кутия, хоризонтално и вертикално — 3 минавания ≈ гаусово (като kawase) */
static void box(guchar *p, int w, int h, int rs, int r)
{
    int n = MAX(w, h);
    guint *acc = g_new(guint, 4 * (n + 1));
    guchar *line = g_new(guchar, 4 * n);
    for (int dir = 0; dir < 2; dir++) {
        int L = dir ? h : w, M = dir ? w : h;
        for (int m = 0; m < M; m++) {
            for (int i = 0; i < L; i++) {
                guchar *px = dir ? p + i * rs + m * 4 : p + m * rs + i * 4;
                memcpy(line + 4 * i, px, 4);
            }
            for (int c = 0; c < 4; c++) acc[c] = 0;
            for (int i = 0; i < L; i++)
                for (int c = 0; c < 4; c++) acc[4 * (i + 1) + c] = acc[4 * i + c] + line[4 * i + c];
            for (int i = 0; i < L; i++) {
                int a = MAX(0, i - r), b = MIN(L - 1, i + r);
                guchar *px = dir ? p + i * rs + m * 4 : p + m * rs + i * 4;
                for (int c = 0; c < 4; c++)
                    px[c] = (acc[4 * (b + 1) + c] - acc[4 * a + c]) / (b - a + 1);
            }
        }
    }
    g_free(acc); g_free(line);
}

/* снимка на целия екран в момента на отваряне, смалена и размита — после всяко прозорче си взема
 * своето парче от нея според мястото си, дори ако порасне или се премести (календарът расте, като дойде времето) */
static cairo_surface_t *snimka(GtkWidget *top)
{
    GdkWindow *root = gdk_get_default_root_window();
    int W = gdk_window_get_width(root), H = gdk_window_get_height(root);
    GdkPixbuf *pb = gdk_pixbuf_get_from_window(root, 0, 0, W, H);
    if (!pb) return NULL;
    int sw = MAX(1, W / STUPKA), sh = MAX(1, H / STUPKA);
    GdkPixbuf *mal = gdk_pixbuf_scale_simple(pb, sw, sh, GDK_INTERP_BILINEAR);
    g_object_unref(pb);
    GdkPixbuf *m4 = gdk_pixbuf_add_alpha(mal, FALSE, 0, 0, 0);
    g_object_unref(mal);
    for (int i = 0; i < PASA; i++)
        box(gdk_pixbuf_get_pixels(m4), sw, sh, gdk_pixbuf_get_rowstride(m4), RADIUS);
    cairo_surface_t *s = cairo_image_surface_create(CAIRO_FORMAT_RGB24, sw, sh);
    cairo_t *cr = cairo_create(s);
    gdk_cairo_set_source_pixbuf(cr, m4, 0, 0);
    cairo_paint(cr);
    cairo_destroy(cr);
    g_object_unref(m4);
    return s;
}

/* стъклото — само в кутията на менюто (без полето около него и със заоблените ъгли), да не стърчи извън рамката */
static void klip(cairo_t *cr, GtkWidget *kade, GtkWidget *kutia)
{
    if (!kutia) return;
    int bx = 0, by = 0;
    if (kutia != kade) gtk_widget_translate_coordinates(kutia, kade, 0, 0, &bx, &by);
    GtkStyleContext *c = gtk_widget_get_style_context(kutia);
    GtkStateFlags st = gtk_style_context_get_state(c);
    GtkBorder m; gtk_style_context_get_margin(c, st, &m);
    int r = 0; gtk_style_context_get(c, st, GTK_STYLE_PROPERTY_BORDER_RADIUS, &r, NULL);
    double x = bx + m.left, y = by + m.top;
    double w = gtk_widget_get_allocated_width(kutia) - m.left - m.right;
    double h = gtk_widget_get_allocated_height(kutia) - m.top - m.bottom;
    if (w <= 0 || h <= 0) return;
    r = MIN(r, (int) MIN(w, h) / 2);
    cairo_new_path(cr);
    cairo_arc(cr, x + w - r, y + r, r, -G_PI / 2, 0);
    cairo_arc(cr, x + w - r, y + h - r, r, 0, G_PI / 2);
    cairo_arc(cr, x + r, y + h - r, r, G_PI / 2, G_PI);
    cairo_arc(cr, x + r, y + r, r, G_PI, 3 * G_PI / 2);
    cairo_close_path(cr);
    cairo_clip(cr);
}

static void postavi(GtkWidget *top, GtkWidget *kade, cairo_t *cr, cairo_surface_t *s, GtkWidget *kutia)
{
    GdkWindow *gw = gtk_widget_get_window(top);
    if (!gw) return;
    int x = 0, y = 0, dx = 0, dy = 0;
    gdk_window_get_origin(gw, &x, &y);
    if (kade != top) gtk_widget_translate_coordinates(kade, top, 0, 0, &dx, &dy);
    cairo_save(cr);
    klip(cr, kade, kutia);
    cairo_set_operator(cr, CAIRO_OPERATOR_DEST_OVER);
    cairo_translate(cr, -(x + dx), -(y + dy));
    cairo_scale(cr, STUPKA, STUPKA);
    cairo_set_source_surface(cr, s, 0, 0);
    cairo_pattern_set_filter(cairo_get_source(cr), CAIRO_FILTER_BILINEAR);
    cairo_pattern_set_extend(cairo_get_source(cr), CAIRO_EXTEND_PAD);
    cairo_paint(cr);
    cairo_restore(cr);
}

static cairo_surface_t *vzemi(GtkWidget *top)
{
    cairo_surface_t *s = g_object_get_qdata(G_OBJECT(top), Q);
    if (!s) {
        s = snimka(top);
        if (s) g_object_set_qdata_full(G_OBJECT(top), Q, s, (GDestroyNotify)cairo_surface_destroy);
    }
    return s;
}

static gboolean risuvai(GtkWidget *top, cairo_t *cr, gpointer d)
{
    cairo_surface_t *s = vzemi(top);
    GtkWidget *ch = GTK_IS_BIN(top) ? gtk_bin_get_child(GTK_BIN(top)) : NULL;
    if (s) postavi(top, top, cr, s, (ch && GTK_IS_MENU(ch)) ? ch : NULL);
    return FALSE;
}

/* самото меню рисува в свой вътрешен прозорец — и там слагаме стъклото, за да не прозира нищо остро */
static gboolean risuvai_menu(GtkWidget *menu, cairo_t *cr, gpointer top)
{
    cairo_surface_t *s = vzemi(GTK_WIDGET(top));
    if (s) postavi(GTK_WIDGET(top), menu, cr, s, menu);
    return FALSE;
}

static void skrit(GtkWidget *top, gpointer d)
{
    g_object_set_qdata(G_OBJECT(top), Q, NULL);   /* при следващо отваряне — нова снимка */
}

static gboolean e_menu(GtkWidget *top)
{
    if (!GTK_IS_WINDOW(top)) return FALSE;
    if (gtk_window_get_window_type(GTK_WINDOW(top)) != GTK_WINDOW_POPUP) return FALSE;
    GtkWidget *ch = gtk_bin_get_child(GTK_BIN(top));
    return ch && GTK_IS_MENU(ch);
}

/* и другите изскачащи прозорчета: календарът, Fox Menu, „Изключване“, мониторът, подсказките… */
static gboolean e_izskachasht(GtkWidget *top)
{
    if (!GTK_IS_WINDOW(top) || e_menu(top)) return FALSE;
    if (!g_strcmp0(g_get_prgname(), "cairo-dock")) return FALSE;   /* докът си рисува сам */
    if (g_str_equal(G_OBJECT_TYPE_NAME(top), "CalendarWindow")) return TRUE;  /* календарът на часовника */
    GtkWindow *w = GTK_WINDOW(top);
    GdkWindowTypeHint h = gtk_window_get_type_hint(w);
    if (gtk_window_get_window_type(w) == GTK_WINDOW_POPUP) return TRUE;
    if (h == GDK_WINDOW_TYPE_HINT_POPUP_MENU || h == GDK_WINDOW_TYPE_HINT_DROPDOWN_MENU ||
        h == GDK_WINDOW_TYPE_HINT_MENU || h == GDK_WINDOW_TYPE_HINT_COMBO ||
        h == GDK_WINDOW_TYPE_HINT_TOOLTIP || h == GDK_WINDOW_TYPE_HINT_NOTIFICATION) return TRUE;
    /* нашите прозорчета без рамка, извън лентата със задачите (календар, Fox Menu, монитор) */
    if (!gtk_window_get_decorated(w) && gtk_window_get_skip_taskbar_hint(w) &&
        h != GDK_WINDOW_TYPE_HINT_DESKTOP &&
        !g_str_equal(G_OBJECT_TYPE_NAME(top), "PanelToplevel") &&      /* самият панел — не */
        !g_str_equal(G_OBJECT_TYPE_NAME(top), "CajaDesktopWindow")) return TRUE;
    return FALSE;
}

static gboolean pri_map(GSignalInvocationHint *ih, guint n, const GValue *v, gpointer d)
{
    GtkWidget *w = g_value_get_object(v);
    gboolean m = e_menu(w);
    if (!m && !e_izskachasht(w)) return TRUE;
    /* снимката — веднага при отваряне, преди Compiz да е нарисувал самото прозорче */
    vzemi(w);
    if (g_object_get_data(G_OBJECT(w), "fox-staklo")) return TRUE;
    g_object_set_data(G_OBJECT(w), "fox-staklo", GINT_TO_POINTER(1));
    g_signal_connect_after(w, "draw", G_CALLBACK(risuvai), NULL);
    g_signal_connect(w, "unmap", G_CALLBACK(skrit), NULL);
    if (m) g_signal_connect_after(gtk_bin_get_child(GTK_BIN(w)), "draw", G_CALLBACK(risuvai_menu), w);
    return TRUE;
}

/* менюто става плътен прозорец (без прозрачност към екрана): отдолу е нашата размита снимка,
 * така Compiz не смесва нищо остро отдолу. Трябва да стане преди менюто да се създаде. */
static gboolean pri_realize(GSignalInvocationHint *ih, guint n, const GValue *v, gpointer d)
{
    GtkWidget *w = g_value_get_object(v);
    if (GTK_IS_MENU(w)) {
        GtkWidget *top = gtk_widget_get_toplevel(w);
        if (GTK_IS_WINDOW(top) && !gtk_widget_get_realized(top))
            gtk_widget_set_visual(top, gdk_screen_get_system_visual(gtk_widget_get_screen(top)));
    }
    return TRUE;
}

static gboolean pri_parent(GSignalInvocationHint *ih, guint n, const GValue *v, gpointer d)
{
    GtkWidget *w = g_value_get_object(v);
    if (GTK_IS_MENU(w)) {
        GtkWidget *top = gtk_widget_get_parent(w);
        if (top && GTK_IS_WINDOW(top) && !gtk_widget_get_realized(top))
            gtk_widget_set_visual(top, gdk_screen_get_system_visual(gtk_widget_get_screen(top)));
    }
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv)
{
    Q = g_quark_from_static_string("fox-staklo-snimka");
    g_type_class_ref(GTK_TYPE_WINDOW);
    g_type_class_ref(GTK_TYPE_MENU);
    g_signal_add_emission_hook(g_signal_lookup("map", GTK_TYPE_WIDGET), 0, pri_map, NULL, NULL);
}
