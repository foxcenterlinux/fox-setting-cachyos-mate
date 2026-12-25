/* Mate-Fox — времето вляво от календара на часовника (mate-panel).
 * Данните: ~/.cache/fox-vreme.json (от fox-vreme). Иконите се рисуват и анимират тук. */
#include "ezik.h"
#include <json-glib/json-glib.h>
#include <math.h>
#include <sys/stat.h>

#define VW 300
#define PI2 (2 * G_PI)

typedef struct { int code, day; double t, feel, wind, hum; char place[128];
                 struct { int code; double mx, mn; int wd; } d[5]; int nd; gboolean ok, autop; } Vreme;
static Vreme V;
static time_t vmtime;
static gint64 t0;

static void v_load(void)
{
    gchar *p = g_build_filename(g_get_user_cache_dir(), "fox-vreme.json", NULL);
    struct stat st;
    if (stat(p, &st) == 0 && st.st_mtime != vmtime) {
        JsonParser *jp = json_parser_new();
        if (json_parser_load_from_file(jp, p, NULL)) {
            JsonObject *o = json_node_get_object(json_parser_get_root(jp));
            JsonObject *s = json_object_get_object_member(o, "сега");
            g_strlcpy(V.place, json_object_get_string_member(o, "място"), sizeof V.place);
            V.autop = json_object_get_boolean_member(o, "автоматично");
            V.t = json_object_get_double_member(s, "t");
            V.feel = json_object_get_double_member(s, "усеща");
            V.hum = json_object_get_double_member(s, "влага");
            V.wind = json_object_get_double_member(s, "вятър");
            V.code = json_object_get_int_member(s, "код");
            V.day = json_object_get_int_member(s, "ден");
            JsonArray *a = json_object_get_array_member(o, "дни");
            V.nd = MIN(5, (int) json_array_get_length(a));
            for (int i = 0; i < V.nd; i++) {
                JsonObject *d = json_array_get_object_element(a, i);
                V.d[i].code = json_object_get_int_member(d, "код");
                V.d[i].mx = json_object_get_double_member(d, "макс");
                V.d[i].mn = json_object_get_double_member(d, "мин");
                int yy, mm, dd;
                if (sscanf(json_object_get_string_member(d, "дата"), "%d-%d-%d", &yy, &mm, &dd) == 3) {
                    GDateTime *g = g_date_time_new_local(yy, mm, dd, 12, 0, 0);
                    V.d[i].wd = g_date_time_get_day_of_week(g);   /* 1 = понеделник */
                    g_date_time_unref(g);
                }
            }
            V.ok = TRUE;
            vmtime = st.st_mtime;
        }
        g_object_unref(jp);
    }
    /* остарели данни (над 20 мин) или няма файл — тихо обновяване */
    static gint64 last_spawn;
    gint64 now = g_get_monotonic_time();
    if ((stat(p, &st) != 0 || time(NULL) - st.st_mtime > 1200) && now - last_spawn > 60 * G_USEC_PER_SEC) {
        last_spawn = now;
        gchar *cmd = g_strdup("/usr/lib/fox/fox-vreme");
        if (!g_file_test(cmd, G_FILE_TEST_IS_EXECUTABLE)) { g_free(cmd); cmd = g_strdup("/usr/lib/fox/fox-vreme"); }
        gchar *argv[] = { cmd, NULL };
        g_spawn_async(NULL, argv, NULL, G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, NULL, NULL);
        g_free(cmd);
    }
    g_free(p);
}

static const char *v_desc(int c)
{
    switch (c) {
    case 0: return FX("Ясно", "Clear"); case 1: return FX("Предимно ясно", "Mostly clear"); case 2: return FX("Разкъсана облачност", "Partly cloudy");
    case 3: return FX("Облачно", "Overcast"); case 45: case 48: return FX("Мъгла", "Fog");
    case 51: case 53: case 55: return FX("Ръмеж", "Drizzle"); case 56: case 57: return FX("Леден ръмеж", "Freezing drizzle");
    case 61: return FX("Слаб дъжд", "Light rain"); case 63: return FX("Дъжд", "Rain"); case 65: return FX("Силен дъжд", "Heavy rain");
    case 66: case 67: return FX("Леден дъжд", "Freezing rain"); case 71: return FX("Слаб сняг", "Light snow"); case 73: return FX("Сняг", "Snow");
    case 75: return FX("Силен снеговалеж", "Heavy snow"); case 77: return FX("Снежни зърна", "Snow grains");
    case 80: return FX("Превалявания", "Showers"); case 81: return FX("Дъждовни превалявания", "Rain showers"); case 82: return FX("Проливен дъжд", "Downpour");
    case 85: case 86: return FX("Снеговалеж", "Snow showers"); case 95: return FX("Гръмотевици", "Thunderstorm");
    case 96: case 99: return FX("Гръмотевици с градушка", "Thunderstorm with hail");
    }
    return "";
}

/* ---------- анимирани иконки ---------- */
enum { K_CLEAR, K_PART, K_CLOUD, K_FOG, K_DRIZZLE, K_RAIN, K_SNOW, K_THUNDER };
static int v_kind(int c)
{
    if (c == 0) return K_CLEAR;
    if (c <= 2) return K_PART;
    if (c == 3) return K_CLOUD;
    if (c == 45 || c == 48) return K_FOG;
    if (c >= 51 && c <= 57) return K_DRIZZLE;
    if ((c >= 61 && c <= 67) || (c >= 80 && c <= 82)) return K_RAIN;
    if ((c >= 71 && c <= 77) || c == 85 || c == 86) return K_SNOW;
    if (c >= 95) return K_THUNDER;
    return K_CLOUD;
}

static void sun(cairo_t *cr, double cx, double cy, double r, double t)
{
    cairo_save(cr);
    cairo_translate(cr, cx, cy);
    cairo_rotate(cr, t * 0.35);
    cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    cairo_set_line_width(cr, r * 0.16);
    cairo_set_source_rgba(cr, 1.0, 0.72, 0.15, 0.95);
    for (int i = 0; i < 8; i++) {
        double a = i * PI2 / 8, k = 1.0 + 0.06 * sin(t * 2.2 + i);
        cairo_move_to(cr, cos(a) * r * 1.35, sin(a) * r * 1.35);
        cairo_line_to(cr, cos(a) * r * 1.75 * k, sin(a) * r * 1.75 * k);
    }
    cairo_stroke(cr);
    cairo_pattern_t *g = cairo_pattern_create_radial(-r * 0.3, -r * 0.3, r * 0.1, 0, 0, r);
    cairo_pattern_add_color_stop_rgb(g, 0, 1.0, 0.93, 0.45);
    cairo_pattern_add_color_stop_rgb(g, 1, 1.0, 0.60, 0.10);
    cairo_set_source(cr, g);
    cairo_arc(cr, 0, 0, r, 0, PI2);
    cairo_fill(cr);
    cairo_pattern_destroy(g);
    cairo_restore(cr);
}

static void moon(cairo_t *cr, double cx, double cy, double r, double t)
{
    cairo_save(cr);
    for (int i = 0; i < 3; i++) {              /* звездички, които трептят */
        double sx = cx - r * 1.6 + i * r * 1.2, sy = cy - r * (1.1 - 0.5 * (i % 2));
        double a = 0.35 + 0.65 * fabs(sin(t * 1.3 + i * 2.1));
        cairo_set_source_rgba(cr, 1, 1, 0.9, a);
        cairo_arc(cr, sx, sy, r * 0.07, 0, PI2);
        cairo_fill(cr);
    }
    cairo_set_fill_rule(cr, CAIRO_FILL_RULE_EVEN_ODD);
    cairo_arc(cr, cx, cy, r, 0, PI2);
    cairo_new_sub_path(cr);
    cairo_arc(cr, cx + r * 0.45, cy - r * 0.30, r * 0.85, 0, PI2);
    cairo_clip(cr);
    cairo_arc(cr, cx, cy, r, 0, PI2);
    cairo_set_source_rgb(cr, 0.98, 0.93, 0.70);
    cairo_fill(cr);
    cairo_restore(cr);
}

static void cloud(cairo_t *cr, double cx, double cy, double w, double t, double shade)
{
    double dx = sin(t * 0.7) * w * 0.035;
    cairo_save(cr);
    cairo_translate(cr, cx + dx, cy);
    cairo_new_path(cr);
    cairo_arc(cr, -w * 0.22, w * 0.02, w * 0.20, 0, PI2);
    cairo_new_sub_path(cr);
    cairo_arc(cr, w * 0.02, -w * 0.10, w * 0.27, 0, PI2);
    cairo_new_sub_path(cr);
    cairo_arc(cr, w * 0.26, w * 0.04, w * 0.19, 0, PI2);
    cairo_new_sub_path(cr);
    cairo_rectangle(cr, -w * 0.22, w * 0.02, w * 0.48, w * 0.21);
    cairo_set_fill_rule(cr, CAIRO_FILL_RULE_WINDING);
    cairo_pattern_t *g = cairo_pattern_create_linear(0, -w * 0.37, 0, w * 0.23);
    cairo_pattern_add_color_stop_rgb(g, 0, 1.0 * shade, 1.0 * shade, 1.0 * shade);
    cairo_pattern_add_color_stop_rgb(g, 1, 0.74 * shade, 0.80 * shade, 0.88 * shade);
    cairo_set_source(cr, g);
    cairo_fill(cr);
    cairo_pattern_destroy(g);
    cairo_restore(cr);
}

static void drops(cairo_t *cr, double cx, double cy, double w, double t, int n, double len, double speed)
{
    cairo_save(cr);
    cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    cairo_set_line_width(cr, w * 0.045);
    for (int i = 0; i < n; i++) {
        double ph = fmod(t * speed + i * 0.37, 1.0);
        double x = cx - w * 0.25 + i * (w * 0.5 / MAX(1, n - 1)) - ph * w * 0.06;
        double y = cy + ph * w * 0.38;
        cairo_set_source_rgba(cr, 0.45, 0.75, 1.0, 1.0 - ph);
        cairo_move_to(cr, x, y);
        cairo_line_to(cr, x - w * 0.03, y + w * len);
        cairo_stroke(cr);
    }
    cairo_restore(cr);
}

static void flakes(cairo_t *cr, double cx, double cy, double w, double t)
{
    cairo_save(cr);
    for (int i = 0; i < 5; i++) {
        double ph = fmod(t * 0.45 + i * 0.29, 1.0);
        double x = cx - w * 0.26 + i * w * 0.13 + sin(t * 2 + i) * w * 0.03;
        double y = cy + ph * w * 0.40;
        cairo_set_source_rgba(cr, 1, 1, 1, 1.0 - ph * 0.8);
        cairo_arc(cr, x, y, w * 0.035, 0, PI2);
        cairo_fill(cr);
    }
    cairo_restore(cr);
}

static void bolt(cairo_t *cr, double cx, double cy, double w, double t)
{
    double f = fmod(t, 2.6);
    double a = (f < 0.12 || (f > 0.22 && f < 0.32)) ? 1.0 : 0.25;
    cairo_save(cr);
    cairo_move_to(cr, cx + w * 0.02, cy);
    cairo_line_to(cr, cx - w * 0.10, cy + w * 0.20);
    cairo_line_to(cr, cx + w * 0.00, cy + w * 0.20);
    cairo_line_to(cr, cx - w * 0.06, cy + w * 0.38);
    cairo_line_to(cr, cx + w * 0.12, cy + w * 0.13);
    cairo_line_to(cr, cx + w * 0.02, cy + w * 0.13);
    cairo_line_to(cr, cx + w * 0.10, cy);
    cairo_close_path(cr);
    cairo_set_source_rgba(cr, 1.0, 0.84, 0.20, a);
    cairo_fill(cr);
    cairo_restore(cr);
}

static void fog(cairo_t *cr, double cx, double cy, double w, double t)
{
    cairo_save(cr);
    cairo_set_line_cap(cr, CAIRO_LINE_CAP_ROUND);
    cairo_set_line_width(cr, w * 0.06);
    for (int i = 0; i < 3; i++) {
        double dx = sin(t * 0.8 + i * 1.7) * w * 0.07;
        cairo_set_source_rgba(cr, 0.85, 0.90, 0.96, 0.85 - i * 0.15);
        cairo_move_to(cr, cx - w * 0.32 + dx, cy + w * 0.18 + i * w * 0.12);
        cairo_line_to(cr, cx + w * 0.32 + dx, cy + w * 0.18 + i * w * 0.12);
        cairo_stroke(cr);
    }
    cairo_restore(cr);
}

/* иконка в квадрат s×s с център (cx, cy) */
static void v_icon(cairo_t *cr, double cx, double cy, double s, int code, int day, double t)
{
    int k = v_kind(code);
    double up = cy - s * 0.10;
    switch (k) {
    case K_CLEAR:
        if (day) sun(cr, cx, cy, s * 0.22, t); else moon(cr, cx, cy, s * 0.26, t);
        break;
    case K_PART:
        if (day) sun(cr, cx - s * 0.14, cy - s * 0.12, s * 0.17, t);
        else moon(cr, cx - s * 0.14, cy - s * 0.12, s * 0.18, t);
        cloud(cr, cx + s * 0.06, cy + s * 0.08, s * 0.72, t, 1.0);
        break;
    case K_CLOUD:
        cloud(cr, cx - s * 0.12, cy - s * 0.08, s * 0.55, t * 0.8 + 1, 0.82);
        cloud(cr, cx + s * 0.04, cy + s * 0.06, s * 0.78, t, 1.0);
        break;
    case K_FOG:
        cloud(cr, cx, up - s * 0.05, s * 0.70, t, 0.92);
        fog(cr, cx, up, s, t);
        break;
    case K_DRIZZLE:
        cloud(cr, cx, up, s * 0.80, t, 0.95);
        drops(cr, cx, up + s * 0.18, s, t, 3, 0.07, 0.9);
        break;
    case K_RAIN:
        cloud(cr, cx, up, s * 0.80, t, 0.88);
        drops(cr, cx, up + s * 0.18, s, t, 4, 0.13, 1.3);
        break;
    case K_SNOW:
        cloud(cr, cx, up, s * 0.80, t, 0.97);
        flakes(cr, cx, up + s * 0.18, s, t);
        break;
    case K_THUNDER:
        cloud(cr, cx, up, s * 0.80, t, 0.70);
        bolt(cr, cx, up + s * 0.12, s, t);
        drops(cr, cx + s * 0.10, up + s * 0.18, s * 0.7, t, 2, 0.12, 1.3);
        break;
    }
}

/* ---------- текст: буквите C059, числата URW Gothic ---------- */
static void v_text(GtkWidget *w, cairo_t *cr, double x, double y, const char *txt, double px,
                   gboolean bold, double r, double g, double b, int align /* 0 ляво, 1 център, 2 дясно */)
{
    GString *m = g_string_new(NULL);
    gboolean num = FALSE, open = FALSE;
    for (const char *p = txt; *p; p = g_utf8_next_char(p)) {
        gunichar c = g_utf8_get_char(p);
        gboolean isnum = g_unichar_isdigit(c) || c == '-' || c == '.' || c == ',' || c == 0xB0 || c == '%' || c == 0x2212;
        if (!open || isnum != num) {
            if (open) g_string_append(m, "</span>");
            g_string_append_printf(m, "<span font_family=\"%s\"%s>", isnum ? "URW Gothic" : "C059",
                                   bold ? (isnum ? " weight=\"600\"" : " weight=\"bold\"") : "");
            open = TRUE; num = isnum;
        }
        gchar buf[8]; int n = g_unichar_to_utf8(c, buf); buf[n] = 0;
        gchar *e = g_markup_escape_text(buf, -1); g_string_append(m, e); g_free(e);
    }
    if (open) g_string_append(m, "</span>");
    PangoLayout *L = gtk_widget_create_pango_layout(w, NULL);
    PangoFontDescription *fd = pango_font_description_from_string("C059");
    pango_font_description_set_absolute_size(fd, px * PANGO_SCALE);
    pango_layout_set_font_description(L, fd);
    pango_font_description_free(fd);
    pango_layout_set_markup(L, m->str, -1);
    PangoRectangle ink, lg;
    pango_layout_get_pixel_extents(L, &ink, &lg);
    double xx = align == 1 ? x - lg.width / 2.0 : align == 2 ? x - lg.width : x;
    cairo_set_source_rgba(cr, 0, 0, 0, 0.85);          /* сянка — без фон зад времето */
    cairo_move_to(cr, xx + 1, y + 1.5);
    pango_cairo_show_layout(cr, L);
    cairo_set_source_rgb(cr, r, g, b);
    cairo_move_to(cr, xx, y);
    pango_cairo_show_layout(cr, L);
    g_object_unref(L);
    g_string_free(m, TRUE);
}


/* ефектите на плота (fox-sezon): „vreme“ — според времето, „izkl“ — изключени */
static gboolean fx_vkl(void)
{
    gchar *p = g_build_filename(g_get_user_config_dir(), "fox-sezon", NULL), *c = NULL;
    gboolean r = TRUE;
    if (g_file_get_contents(p, &c, NULL, NULL)) { r = !g_str_has_prefix(c, "izkl"); g_free(c); }
    g_free(p);
    return r;
}
static const char *fx_proba[] = { "slance", "oblaci", "magla", "dazhd", "burya", "snyag" };
static const char *fx_imeb[] = { "слънце", "облаци", "мъгла", "дъжд", "буря", "сняг" }, *fx_imee[] = { "sun", "clouds", "fog", "rain", "storm", "snow" };
#define fx_ime (fox_bg() ? fx_imeb : fx_imee)
static int fx_i = -1;
static gint64 fx_koga;

static gboolean v_draw(GtkWidget *w, cairo_t *cr, gpointer u)
{
    v_load();
    int H = gtk_widget_get_allocated_height(w);
    double t = (g_get_monotonic_time() - t0) / 1e6;
    const double tx = 0.74, ty = 0.85, tz = 0.98;        /* светлосин текст като в календара */

    if (!V.ok) {
        v_text(w, cr, VW / 2.0, H / 2.0 - 10, FX("Времето се зарежда…", "Loading the weather…"), 14, FALSE, tx, ty, tz, 1);
        return FALSE;
    }
    /* място */
    gchar *pl = g_strdup_printf("%s", V.place);
    v_text(w, cr, 18, 12, pl, 17, TRUE, 1.0, 0.53, 0.13, 0);
    g_free(pl);

    /* сега */
    v_icon(cr, 70, 92, 96, V.code, V.day, t);
    gchar *s = g_strdup_printf("%.0f°", V.t);
    v_text(w, cr, 134, 46, s, 40, FALSE, 1, 1, 1, 0);
    g_free(s);
    v_text(w, cr, 134, 96, v_desc(V.code), 14, FALSE, tx, ty, tz, 0);
    s = g_strdup_printf(FX("Усеща се %.0f°", "Feels like %.0f°"), V.feel);
    v_text(w, cr, 134, 117, s, 13, FALSE, tx, ty, tz, 0);
    g_free(s);
    s = g_strdup_printf(FX("Вятър %.0f км/ч · Влага %.0f%%", "Wind %.0f km/h · Humidity %.0f%%"), V.wind, V.hum);
    v_text(w, cr, 18, 146, s, 13, FALSE, tx, ty, tz, 0);
    g_free(s);

    /* 5 дни */
    static const char *dn[] = { "", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд" };
    double cw = (VW - 20) / 5.0;
    for (int i = 0; i < V.nd; i++) {
        double cx = 10 + cw * i + cw / 2;
        gboolean we = V.d[i].wd >= 6;
        v_text(w, cr, cx, 172, fox_bg() ? dn[CLAMP(V.d[i].wd, 0, 7)] : nl_langinfo(ABDAY_1 + V.d[i].wd % 7), 13, FALSE, we ? 0.55 : tx, we ? 0.65 : ty, we ? 0.78 : tz, 1);
        v_icon(cr, cx, 210, 36, V.d[i].code, 1, t + i * 0.7);
        s = g_strdup_printf("%.0f°", V.d[i].mx);
        v_text(w, cr, cx, 228, s, 13, FALSE, 1, 1, 1, 1);
        g_free(s);
    }

    /* ефектите на плота */
    {
        gboolean on = fx_vkl();
        v_text(w, cr, 18, 246, FX("Ефекти:", "Effects:"), 13, FALSE, tx, ty, tz, 0);
        v_text(w, cr, 76, 246, on ? FX("по времето", "live weather") : FX("изключени", "off"), 13, TRUE,
               on ? 1.0 : 0.55, on ? 0.53 : 0.65, on ? 0.13 : 0.78, 0);
        gboolean nov = fx_i >= 0 && (g_get_monotonic_time() - fx_koga) < 60 * G_USEC_PER_SEC;
        gchar *pr = nov ? g_strdup_printf(FX("Проба: %s ›", "Preview: %s ›"), fx_ime[fx_i]) : g_strdup(FX("Проба ›", "Preview ›"));
        v_text(w, cr, VW - 16, 246, pr, 13, FALSE, 1, 1, 1, 2);
        g_free(pr);
    }
    return FALSE;
}

static gboolean v_tick(gpointer w)
{
    /* прозорчето е затворено — спираме анимацията */
    if (!gtk_widget_get_mapped(GTK_WIDGET(w))) {
        g_object_set_data(G_OBJECT(w), "fox-tick", NULL);
        return G_SOURCE_REMOVE;
    }
    gtk_widget_queue_draw(GTK_WIDGET(w));
    return G_SOURCE_CONTINUE;
}

static void v_map(GtkWidget *w, gpointer u)
{
    if (g_object_get_data(G_OBJECT(w), "fox-tick")) return;          /* вече цъка */
    g_object_set_data(G_OBJECT(w), "fox-tick", GINT_TO_POINTER(1));
    /* държим платното живо, докато анимацията върви — иначе при затваряне остава „висящо“ */
    g_timeout_add_full(G_PRIORITY_DEFAULT, 50, v_tick, g_object_ref(w), g_object_unref);
}

static gboolean v_click(GtkWidget *w, GdkEventButton *e, gpointer u)
{
    if (e->y > 238) {
        if (e->x < VW * 0.6) {                      /* по времето ⇄ изключени */
            gchar *p = g_build_filename(g_get_user_config_dir(), "fox-sezon", NULL);
            g_file_set_contents(p, fx_vkl() ? "izkl\n" : "vreme\n", -1, NULL);
            g_free(p);
        } else {                                    /* проба — следващият вид за минута */
            fx_i = (fx_i + 1) % 6; fx_koga = g_get_monotonic_time();
            gchar *cmd = g_strdup("/usr/lib/fox/fox-sezon-proba");
            gchar *argv[] = { cmd, (gchar *) fx_proba[fx_i], NULL };
            g_spawn_async(NULL, argv, NULL, G_SPAWN_STDOUT_TO_DEV_NULL | G_SPAWN_STDERR_TO_DEV_NULL, NULL, NULL, NULL, NULL);
            g_free(cmd);
        }
        gtk_widget_queue_draw(w);
        return TRUE;
    }
    if (e->y < 40) {                        /* цъкане върху мястото — избор на място */
        gchar *cmd = g_strdup("/usr/lib/fox/fox-vreme");
        if (!g_file_test(cmd, G_FILE_TEST_IS_EXECUTABLE)) { g_free(cmd); cmd = g_strdup("/usr/lib/fox/fox-vreme"); }
        gchar *argv[] = { cmd, "--място", NULL };
        g_spawn_async(NULL, argv, NULL, 0, NULL, NULL, NULL, NULL);
        g_free(cmd);
    }
    return FALSE;
}

/* прозорецът е бил наместен за календара сам — отместваме го наляво с ширината на времето,
   за да остане календарът точно където си е бил */
static gboolean v_shift(gpointer top)
{
    gint x, y;
    gtk_window_get_position(GTK_WINDOW(top), &x, &y);
    gtk_window_move(GTK_WINDOW(top), MAX(0, x - VW), y);
    return G_SOURCE_REMOVE;
}

/* кой вид е избран в „Вид на темата“: без фон или с фон */
static gboolean fox_bez_fon(void)
{
    gchar *p = g_build_filename(g_get_user_config_dir(), "fox-vid", "vid", NULL), *c = NULL;
    gboolean r = FALSE;
    if (g_file_get_contents(p, &c, NULL, NULL)) { r = g_str_has_prefix(c, "bez-fon"); g_free(c); }
    g_free(p);
    return r;
}

/* прозорецът на календара — без фон: изчистваме го до прозрачно, после се рисуват само цифри и надписи */
static gboolean v_bez_fon(GtkWidget *w, cairo_t *cr, gpointer u)
{
    cairo_save(cr);
    cairo_set_operator(cr, CAIRO_OPERATOR_CLEAR);
    cairo_paint(cr);
    cairo_restore(cr);
    return FALSE;
}

/* при показване на календара: слагаме времето вляво в същия прозорец */
static void fox_vreme_attach(GtkWidget *cal, gpointer u)
{
    GtkWidget *top = gtk_widget_get_toplevel(cal);
    if (!GTK_IS_WINDOW(top) || g_object_get_data(G_OBJECT(top), "fox-vreme")) return;
    GtkWidget *child = gtk_bin_get_child(GTK_BIN(top));
    if (!child) return;
    g_object_set_data(G_OBJECT(top), "fox-vreme", GINT_TO_POINTER(1));
    GdkVisual *vis = gdk_screen_get_rgba_visual(gtk_widget_get_screen(top));
    if (fox_bez_fon() && vis && gtk_widget_get_visual(top) == vis) {
        gtk_widget_set_app_paintable(top, TRUE);
        g_signal_connect(top, "draw", G_CALLBACK(v_bez_fon), NULL);
        gtk_widget_queue_draw(top);
    }
    if (!t0) t0 = g_get_monotonic_time();

    GtkWidget *da = gtk_drawing_area_new();
    gtk_widget_set_size_request(da, VW, 268);
    gtk_widget_add_events(da, GDK_BUTTON_PRESS_MASK);
    gtk_widget_set_tooltip_text(da, FX("Горе: смяна на мястото · Долу: ефектите на плота", "Top: change location · Bottom: desktop effects"));
    g_signal_connect(da, "draw", G_CALLBACK(v_draw), NULL);
    g_signal_connect(da, "map", G_CALLBACK(v_map), NULL);
    g_signal_connect(da, "button-press-event", G_CALLBACK(v_click), NULL);

    /* времето влиза вътре в рамката на календара — една обща рамка за двете */
    GtkWidget *holder = GTK_IS_BIN(child) && gtk_bin_get_child(GTK_BIN(child)) ? child : top;
    GtkWidget *inner = gtk_bin_get_child(GTK_BIN(holder));
    GtkWidget *hb = gtk_box_new(GTK_ORIENTATION_HORIZONTAL, 0);
    g_object_ref(inner);
    gtk_container_remove(GTK_CONTAINER(holder), inner);
    gtk_box_pack_start(GTK_BOX(hb), da, FALSE, FALSE, 0);
    gtk_box_pack_start(GTK_BOX(hb), inner, TRUE, TRUE, 0);
    g_object_unref(inner);
    gtk_container_add(GTK_CONTAINER(holder), hb);
    gtk_widget_show(da);
    gtk_widget_show(hb);
    g_idle_add(v_shift, top);
}

/* стъклото под част от календара (размитият тапет + тъмносиният оттенък) — FALSE, ако няма */
static gboolean fox_glass_under(GtkWidget *w, cairo_t *cr)
{
    static cairo_surface_t *m;
    static time_t mt;
    gchar *p = g_build_filename(g_get_user_cache_dir(), "fox-mica.png", NULL);
    struct stat st;
    if (stat(p, &st) == 0 && st.st_mtime != mt) {
        cairo_surface_t *s = cairo_image_surface_create_from_png(p);
        if (cairo_surface_status(s) == CAIRO_STATUS_SUCCESS) { if (m) cairo_surface_destroy(m); m = s; mt = st.st_mtime; }
        else cairo_surface_destroy(s);
    }
    g_free(p);
    GtkWidget *top = gtk_widget_get_toplevel(w);
    GdkWindow *gw = gtk_widget_get_window(top);
    if (!m || !gw) return FALSE;
    gint ox, oy, tx = 0, ty = 0;
    gdk_window_get_origin(gw, &ox, &oy);
    gtk_widget_translate_coordinates(w, top, 0, 0, &tx, &ty);
    cairo_set_operator(cr, CAIRO_OPERATOR_SOURCE);
    cairo_set_source_surface(cr, m, -(ox + tx), -(oy + ty));
    cairo_paint(cr);
    cairo_set_operator(cr, CAIRO_OPERATOR_OVER);
    cairo_set_source_rgba(cr, 13 / 255.0, 24 / 255.0, 37 / 255.0, 0.62);
    cairo_paint(cr);
    return TRUE;
}
