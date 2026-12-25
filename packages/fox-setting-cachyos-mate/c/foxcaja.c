/* Fox — бутонче „Места“ в лентата на Caja: скрива/показва страничната лента.
 * Зарежда се като GTK модул (GTK_MODULES); във всички други програми не прави нищо. */
#include "ezik.h"
#include <gtk/gtk.h>
#include <gdk/gdkkeysyms.h>
#include <string.h>

static void on_click(GtkToolButton *b, gpointer u)
{
    GtkWidget *w = gtk_widget_get_toplevel(GTK_WIDGET(b));
    /* същото като Изглед → Странична лента */
    gtk_accel_groups_activate(G_OBJECT(w), GDK_KEY_F9, 0);
}

static void on_snimka(GtkMenuItem *mi, gpointer u)
{
    gchar *p = g_strdup("/usr/lib/fox/fox-snimka");
    if (!g_file_test(p, G_FILE_TEST_IS_EXECUTABLE)) { g_free(p); p = g_strdup("/usr/lib/fox/fox-snimka"); }
    gchar *argv[] = { p, NULL };
    g_spawn_async(NULL, argv, NULL, 0, NULL, NULL, NULL, NULL);
    g_free(p);
}

static void on_prilozhenia(GtkMenuItem *mi, gpointer u)
{
    gchar *p = g_strdup("/usr/lib/fox/fox-prilozhenia.py");
    if (!g_file_test(p, G_FILE_TEST_IS_EXECUTABLE)) { g_free(p); p = g_strdup("/usr/lib/fox/fox-prilozhenia.py"); }
    gchar *argv[] = { p, NULL };
    g_spawn_async(NULL, argv, NULL, 0, NULL, NULL, NULL, NULL);
    g_free(p);
}

/* FOX: менюто вече е измерено, когато добавяме редовете — мерим го наново,
 * за да се покаже цялото, без скролиране */
static gboolean premeri(gpointer d)
{
    GtkWidget *menu = d;
    if (gtk_widget_get_visible(menu)) {
        gtk_widget_queue_resize(menu);
        gtk_menu_reposition(GTK_MENU(menu));
    }
    g_object_unref(menu);
    return G_SOURCE_REMOVE;
}

/* „Промяна на фона“ на езика на системата, без подчертаващия знак */
static const char *fox_fon(void) {
    static char b[256]; if (b[0]) return b;
    const char *s = g_dgettext("caja", "Change Desktop _Background"); int n = 0;
    for (; *s && n < 255; s++) if (*s != '_') b[n++] = *s;
    b[n] = 0; return b;
}
static gboolean hook(GSignalInvocationHint *h, guint n, const GValue *v, gpointer d)
{
    GObject *o = g_value_get_object(&v[0]);
    /* непреведен надпис в менюто на работния плот */
    if (GTK_IS_LABEL(o)) {
        const char *t = gtk_label_get_text(GTK_LABEL(o));
        if (fox_bg() && t && strcmp(t, "Lock Icons Position") == 0) gtk_label_set_text(GTK_LABEL(o), FX("Заключи иконите", "Lock Icons Position"));
        /* менюто на работния плот (в него е „Промяна на фона“) — добавяме „Снимка на екрана“ */
        if (t && strcmp(t, fox_fon()) == 0) {
            GtkWidget *mi = gtk_widget_get_parent(GTK_WIDGET(o));
            GtkWidget *menu = mi ? gtk_widget_get_parent(mi) : NULL;
            if (GTK_IS_MENU(menu) && !g_object_get_data(G_OBJECT(menu), "fox-snimka")) {
                g_object_set_data(G_OBJECT(menu), "fox-snimka", GINT_TO_POINTER(1));
                GtkWidget *s = gtk_menu_item_new_with_label(FX("Снимка на екрана", "Screenshot"));
                g_signal_connect(s, "activate", G_CALLBACK(on_snimka), NULL);
                gtk_widget_show(s);
                gtk_menu_shell_append(GTK_MENU_SHELL(menu), s);
                /* „Приложения“ — най-горе в менюто, с разделител под него */
                GtkWidget *pr = gtk_menu_item_new_with_label(FX("Приложения", "Applications"));
                g_signal_connect(pr, "activate", G_CALLBACK(on_prilozhenia), NULL);
                GtkWidget *sep = gtk_separator_menu_item_new();
                gtk_widget_show(pr); gtk_widget_show(sep);
                gtk_menu_shell_prepend(GTK_MENU_SHELL(menu), sep);
                gtk_menu_shell_prepend(GTK_MENU_SHELL(menu), pr);
                g_idle_add(premeri, g_object_ref(menu));
            }
        }
        return TRUE;
    }
    if (!GTK_IS_TOOLBAR(o)) return TRUE;
    GtkWidget *top = gtk_widget_get_toplevel(GTK_WIDGET(o));
    if (!top || strcmp(G_OBJECT_TYPE_NAME(top), "CajaNavigationWindow") != 0) return TRUE;
    if (g_object_get_data(G_OBJECT(top), "fox-mesta")) return TRUE;
    /* само главната лента — тази с бутоните Назад/Напред */
    if (gtk_toolbar_get_n_items(GTK_TOOLBAR(o)) < 4) return TRUE;
    g_object_set_data(G_OBJECT(top), "fox-mesta", GINT_TO_POINTER(1));

    GtkToolItem *b = gtk_tool_button_new(
        gtk_image_new_from_icon_name("sidebar-show-symbolic", GTK_ICON_SIZE_LARGE_TOOLBAR), FX("Места", "Places"));
    gtk_widget_set_tooltip_text(GTK_WIDGET(b), FX("Скрий / покажи страничната лента", "Show / hide the side pane"));
    g_signal_connect(b, "clicked", G_CALLBACK(on_click), NULL);
    gtk_toolbar_insert(GTK_TOOLBAR(o), b, 0);
    gtk_widget_show_all(GTK_WIDGET(b));
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv)
{
    const char *p = g_get_prgname();
    if (!p || strcmp(p, "caja") != 0) return;
    g_type_class_ref(GTK_TYPE_WIDGET);
    g_signal_add_emission_hook(g_signal_lookup("map", GTK_TYPE_WIDGET), 0, hook, NULL, NULL);
}

G_MODULE_EXPORT const gchar *g_module_check_init(GModule *m)
{
    g_module_make_resident(m);
    return NULL;
}
