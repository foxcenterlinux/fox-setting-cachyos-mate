// Mate-Fox — „Деинсталирай“ в менюто на Cairo-Dock (десен бутон върху иконка). Зарежда се с LD_PRELOAD.
#include "ezik.h"
#include <gtk/gtk.h>
#include <dlfcn.h>
#include <string.h>
#include <cairo-dock.h>

static void un(GtkMenuItem *mi, gpointer path) {
  gchar *exe = g_file_test("/usr/lib/fox/fox-uninstall.py", G_FILE_TEST_EXISTS) ? g_strdup("/usr/lib/fox/fox-uninstall.py")
             : g_strdup("/usr/lib/fox/fox-uninstall.py");
  gchar *argv[] = { "python3", exe, (gchar *)path, NULL };
  g_spawn_async(NULL, argv, NULL, G_SPAWN_SEARCH_PATH, NULL, NULL, NULL, NULL);
  g_free(exe);
}

static gboolean is_launcher(Icon *icon) {
  gboolean (*f)(GldiObject *, GldiObjectManager *) = dlsym(RTLD_DEFAULT, "gldi_object_is_manager_child");
  gpointer m = dlsym(RTLD_DEFAULT, "myLauncherObjectMgr");
  return f && m && f((GldiObject *)icon, m);
}
static gboolean on_menu(gpointer data, Icon *icon, GldiContainer *c, GtkWidget *menu) {
  if (!icon || !menu || !icon->cDesktopFileName || !is_launcher(icon)) return GLDI_NOTIFICATION_LET_PASS;
  gchar **lp = dlsym(RTLD_DEFAULT, "g_cCurrentLaunchersPath"); if (!lp || !*lp) return GLDI_NOTIFICATION_LET_PASS;
  gchar *lf = g_build_filename(*lp, icon->cDesktopFileName, NULL), *orig = NULL;
  GKeyFile *k = g_key_file_new();
  if (g_key_file_load_from_file(k, lf, G_KEY_FILE_NONE, NULL)) orig = g_key_file_get_string(k, "Desktop Entry", "Origin", NULL);
  g_key_file_free(k);
  gchar *p = orig && *orig ? orig : g_strdup(lf);
  if (orig && p != orig) g_free(orig);
  g_free(lf);
  GtkWidget *sep = gtk_separator_menu_item_new(); gtk_widget_show(sep); gtk_menu_shell_append(GTK_MENU_SHELL(menu), sep);
  GtkWidget *mi = gtk_menu_item_new_with_label(FX("Деинсталирай", "Uninstall")); gtk_widget_show(mi);
  g_signal_connect_data(mi, "activate", G_CALLBACK(un), p, (GClosureNotify)g_free, 0);
  gtk_menu_shell_append(GTK_MENU_SHELL(menu), mi);
  return GLDI_NOTIFICATION_LET_PASS;
}

GtkWidget *gldi_menu_new(Icon *icon) {
  static GtkWidget *(*real)(Icon *); static gboolean reg;
  if (!real) real = dlsym(RTLD_NEXT, "gldi_menu_new");
  if (!reg) { reg = TRUE;
    void (*regf)(gpointer, GldiNotificationType, GldiNotificationFunc, gboolean, gpointer) = dlsym(RTLD_DEFAULT, "gldi_object_register_notification");
    gpointer mgr = dlsym(RTLD_DEFAULT, "myContainerObjectMgr");
    if (regf && mgr) regf(mgr, NOTIFICATION_BUILD_ICON_MENU, (GldiNotificationFunc)on_menu, GLDI_RUN_AFTER, NULL); }
  return real(icon);
}

// ---------- Mate-Fox: щракване върху „Процесор и памет“ — нашето прозорче с живите линии ----------
static gboolean on_click(gpointer data, Icon *icon, GldiContainer *c, guint state) {
  if (!icon || !icon->pModuleInstance || !icon->pModuleInstance->pModule || !icon->pModuleInstance->pModule->pVisitCard)
    return GLDI_NOTIFICATION_LET_PASS;
  const gchar *mn = icon->pModuleInstance->pModule->pVisitCard->cModuleName;
  if (!mn || strcmp(mn, "System Monitor") != 0 && strcmp(mn, "System-Monitor") != 0) return GLDI_NOTIFICATION_LET_PASS;
  gchar *exe = g_file_test("/usr/lib/fox/fox-monitor.py", G_FILE_TEST_EXISTS) ? g_strdup("/usr/lib/fox/fox-monitor.py")
             : g_strdup("/usr/lib/fox/fox-monitor.py");
  gchar *argv[] = { "python3", exe, NULL };
  g_spawn_async(NULL, argv, NULL, G_SPAWN_SEARCH_PATH, NULL, NULL, NULL, NULL);
  g_free(exe);
  return GLDI_NOTIFICATION_INTERCEPT;
}
static gboolean reg_click(gpointer u) {
  void (*regf)(gpointer, GldiNotificationType, GldiNotificationFunc, gboolean, gpointer) = dlsym(RTLD_DEFAULT, "gldi_object_register_notification");
  gpointer mgr = dlsym(RTLD_DEFAULT, "myContainerObjectMgr");
  if (!regf || !mgr) return G_SOURCE_CONTINUE;
  regf(mgr, NOTIFICATION_CLICK_ICON, (GldiNotificationFunc)on_click, GLDI_RUN_FIRST, NULL);
  return G_SOURCE_REMOVE;
}
__attribute__((constructor)) static void fox_dock_init(void) {
  const char *p = g_get_prgname();
  /* само в самия cairo-dock (LD_PRELOAD важи и за програмите, които той пуска) */
  gchar *exe = g_file_read_link("/proc/self/exe", NULL);
  if (exe && g_str_has_suffix(exe, "/cairo-dock")) g_timeout_add_seconds(3, reg_click, NULL);
  g_free(exe); (void)p;
}

/* добавката важи само за тази програма: програмите, които тя пуска, не я наследяват (GTK 4 отказва да тръгне с GTK 3 вътре) */
#include <stdlib.h>
#include <string.h>
__attribute__((constructor)) static void fox_samo_tuk(void) {
  const char *p = getenv("LD_PRELOAD"); if (!p || !strstr(p, "libfoxdock.so")) return;
  char *s = strdup(p), *n = calloc(1, strlen(p) + 2), *st = NULL;
  if (s && n) {
    for (char *t = strtok_r(s, ": ", &st); t; t = strtok_r(NULL, ": ", &st))
      if (!strstr(t, "libfoxdock.so")) { if (*n) strcat(n, ":"); strcat(n, t); }
    if (*n) setenv("LD_PRELOAD", n, 1); else unsetenv("LD_PRELOAD");
  }
  free(s); free(n);
}
