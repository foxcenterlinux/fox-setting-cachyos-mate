#define _GNU_SOURCE
/* Официални празници в България — зелени кръгове в календара на часовника (mate-panel) */
#include "ezik.h"
#include <gtk/gtk.h>
#include <dlfcn.h>
#include <stdio.h>
#include "vreme.c"
static GHashTable *H;
static void load(void){
  if(H)return;
  H=g_hash_table_new(g_str_hash,g_str_equal);
  gchar *p=g_build_filename(g_get_home_dir(),".config","bg-praznitsi.txt",NULL),*c=NULL;
  if(g_file_get_contents(p,&c,NULL,NULL)){
    gchar **l=g_strsplit(c,"\n",-1);
    for(int i=0;l[i];i++){g_strstrip(l[i]);if(*l[i])g_hash_table_add(H,g_strdup(l[i]));}
    g_strfreev(l);g_free(c);
  }
  g_free(p);
}
static void (*real_clear)(GtkCalendar*);
static void mark(GtkCalendar *c){
  guint y,m,d;gtk_calendar_get_date(c,&y,&m,&d);load();
  if(!real_clear)real_clear=dlsym(RTLD_NEXT,"gtk_calendar_clear_marks");
  real_clear(c);
  for(int i=1;i<=31;i++){char k[16];snprintf(k,sizeof k,"%04u-%02u-%02d",y,m+1,i);
    if(fox_bg()&&g_hash_table_contains(H,k))gtk_calendar_mark_day(c,i);}
}
static void on_ch(GtkCalendar *c,gpointer u){mark(c);}
/* отстъп на последната колона от десния край, y на първия ред, стъпка x, стъпка y, радиус */
static double G[5]={1000,1000,30,28,11};
static gboolean on_draw(GtkWidget *w,cairo_t *cr,gpointer u){
  GtkCalendar *c=GTK_CALENDAR(w);load();
  int W=gtk_widget_get_allocated_width(w);
  gchar *p=g_build_filename(g_get_home_dir(),".config","bg-praznitsi-geo.txt",NULL),*t=NULL;
  if(g_file_get_contents(p,&t,NULL,NULL)){sscanf(t,"%lf %lf %lf %lf %lf",&G[0],&G[1],&G[2],&G[3],&G[4]);g_free(t);}
  g_free(p);
  guint y,m,d;gtk_calendar_get_date(c,&y,&m,&d);
  GDateTime *f1=g_date_time_new_local(y,m+1,1,0,0,0);int fd=(g_date_time_get_day_of_week(f1)%7+7-fox_week_start())%7;g_date_time_unref(f1);
  if(fd==0)fd=7;
  for(int i=1;i<=31;i++){char k[16];snprintf(k,sizeof k,"%04u-%02u-%02d",y,m+1,i);
  }
  return FALSE;
}
/* след като GTK нарисува числата: събота и неделя леко сиви;
   днешният ден — оранжеви цифри, празниците — ярко зелени цифри (без кръгчета) */
static void digit(cairo_t *cr,GtkWidget *w,double cx,double cy,int n,double r,double g,double b,gboolean bold){
  /* изтрива бялото число със същия фон като прозореца и рисува цветното */
  cairo_save(cr);cairo_rectangle(cr,cx-12,cy-10,24,20);cairo_clip(cr);
  if(fox_bez_fon()){cairo_set_operator(cr,CAIRO_OPERATOR_CLEAR);cairo_paint(cr);cairo_set_operator(cr,CAIRO_OPERATOR_OVER);}  /* без фон */
  else if(!fox_glass_under(w,cr)){cairo_set_operator(cr,CAIRO_OPERATOR_SOURCE);cairo_set_source_rgba(cr,13/255.0,24/255.0,37/255.0,0.94);cairo_paint(cr);}
  cairo_restore(cr);
  char t[4];snprintf(t,sizeof t,"%d",n);
  PangoLayout *L=gtk_widget_create_pango_layout(w,t);
  PangoFontDescription *fd=pango_font_description_from_string(bold?"URW Gothic Demi 11.25":"URW Gothic 11.25");
  pango_font_description_set_absolute_size(fd,15*PANGO_SCALE);
  pango_layout_set_font_description(L,fd);pango_font_description_free(fd);
  PangoRectangle ink,lg;pango_layout_get_pixel_extents(L,&ink,&lg);
  cairo_set_source_rgba(cr,0,0,0,0.85);cairo_move_to(cr,cx-lg.width/2.0+1,cy-lg.height/2.0+1.5);pango_cairo_show_layout(cr,L);
  cairo_set_source_rgba(cr,r,g,b,1);
  cairo_move_to(cr,cx-lg.width/2.0,cy-lg.height/2.0);pango_cairo_show_layout(cr,L);
  g_object_unref(L);
}

/* FOX: надписите в календара (месец, дни от седмицата) — буквите C059 */
static void bukvi(cairo_t *cr,GtkWidget *w,double cx,double cy,const char *t,double cw,double ch){
  cairo_save(cr);cairo_rectangle(cr,cx-cw/2,cy-ch/2,cw,ch);cairo_clip(cr);
  if(fox_bez_fon()){cairo_set_operator(cr,CAIRO_OPERATOR_CLEAR);cairo_paint(cr);cairo_set_operator(cr,CAIRO_OPERATOR_OVER);}
  else if(!fox_glass_under(w,cr)){cairo_set_operator(cr,CAIRO_OPERATOR_SOURCE);cairo_set_source_rgba(cr,13/255.0,24/255.0,37/255.0,0.94);cairo_paint(cr);}
  cairo_restore(cr);
  PangoLayout *L=gtk_widget_create_pango_layout(w,t);
  PangoFontDescription *fd=pango_font_description_from_string("C059");
  pango_font_description_set_absolute_size(fd,15*PANGO_SCALE);
  pango_layout_set_font_description(L,fd);pango_font_description_free(fd);
  PangoRectangle ink,lg;pango_layout_get_pixel_extents(L,&ink,&lg);
  cairo_set_source_rgba(cr,1,1,1,1);
  cairo_move_to(cr,cx-lg.width/2.0,cy-lg.height/2.0);pango_cairo_show_layout(cr,L);
  g_object_unref(L);
}
static double fox_dni=21;   /* колко над първия ред са дните от седмицата */
static void fox_meri(GtkWidget *w,int W){
  GdkWindow *gw=gtk_widget_get_window(w),*mw=NULL;if(!gw)return;
  GtkAllocation a;gtk_widget_get_allocation(w,&a);int best=0;
  for(GList *l=gdk_window_peek_children(gw);l;l=l->next){gpointer ud=NULL;gdk_window_get_user_data(l->data,&ud);
    int p=gdk_window_get_width(l->data)*gdk_window_get_height(l->data);
    if(ud==(gpointer)w&&p>best){best=p;mw=l->data;}}
  if(!mw||best<10000)return;
  int x,y,xs=0,ys=0,th=0;gdk_window_get_position(mw,&x,&y);x-=a.x;y-=a.y;
  gtk_widget_style_get(w,"horizontal-separation",&xs,"vertical-separation",&ys,NULL);
  PangoLayout *L=gtk_widget_create_pango_layout(w,"25");pango_layout_get_pixel_size(L,NULL,&th);g_object_unref(L);
  double dw=(gdk_window_get_width(mw)-xs)/7.0,rh=(gdk_window_get_height(mw)-ys)/6;
  G[2]=dw;G[0]=W-(x+xs+6.5*dw);G[1]=y+th/2.0;G[3]=rh;fox_dni=th+ys;
}
static gboolean on_draw_after(GtkWidget *w,cairo_t *cr,gpointer u){
  GtkCalendar *c=GTK_CALENDAR(w);load();
  int W=gtk_widget_get_allocated_width(w);
  guint y,m,d;gtk_calendar_get_date(c,&y,&m,&d);
  if(!fox_bg())fox_meri(w,W);
  GDateTime *now=g_date_time_new_now_local();
  gboolean thismonth=(g_date_time_get_year(now)==(int)y&&g_date_time_get_month(now)==(int)m+1);
  int td=g_date_time_get_day_of_month(now);g_date_time_unref(now);
  GDateTime *f1=g_date_time_new_local(y,m+1,1,0,0,0);int fd=(g_date_time_get_day_of_week(f1)%7+7-fox_week_start())%7;g_date_time_unref(f1);
  if(fd==0)fd=7;
  int nd=g_date_get_days_in_month(m+1,y);
  { static const char *DN[7]={"нд","пн","вт","ср","чт","пт","сб"};
    for(int col=0;col<7;col++){int dw=(fox_week_start()+col)%7;
      bukvi(cr,w,(W-G[0])-(6-col)*G[2],G[1]-fox_dni,fox_bg()?DN[dw]:nl_langinfo(ABDAY_1+dw),G[2]-2,20);}
    GDateTime *md=g_date_time_new_local(y,m+1,1,0,0,0);gchar *mn=g_date_time_format(md,"%B");g_date_time_unref(md);
    if(fox_bg())bukvi(cr,w,60,18,mn,74,22);g_free(mn); }
  for(int i=1;i<=nd;i++){char k[16];snprintf(k,sizeof k,"%04u-%02u-%02d",y,m+1,i);
    int idx=fd+i-1,row=idx/7,col=idx%7,dw=(fox_week_start()+col)%7;gboolean pochivka=(dw==0||dw==6);
    double cx=(W-G[0])-(6-col)*G[2],cy=G[1]+row*G[3];
    gboolean today=(thismonth&&i==td),hol=fox_bg()&&g_hash_table_contains(H,k);
    if(today) digit(cr,w,cx,cy,i,255/255.0,135/255.0,32/255.0,FALSE);
    else if(hol) digit(cr,w,cx,cy,i,120/255.0,245/255.0,60/255.0,TRUE);
    else if(pochivka && fox_bez_fon()) digit(cr,w,cx,cy,i,150/255.0,165/255.0,185/255.0,FALSE);   /* събота и неделя — сиви цифри */
    else if(pochivka){cairo_rectangle(cr,cx-9,cy-9,18,18);
      cairo_set_source_rgba(cr,9/255.0,17/255.0,23/255.0,0.5);cairo_fill(cr);}
  }
  return FALSE;
}
GtkWidget *gtk_calendar_new(void){
  static GtkWidget*(*real)(void);
  if(!real)real=dlsym(RTLD_NEXT,"gtk_calendar_new");
  GtkWidget *w=real();
  g_signal_connect_after(w,"month-changed",G_CALLBACK(on_ch),NULL);
  g_signal_connect_after(w,"map",G_CALLBACK(on_ch),NULL);
  g_signal_connect_after(w,"map",G_CALLBACK(fox_vreme_attach),NULL);
  g_signal_connect(w,"draw",G_CALLBACK(on_draw),NULL);
  g_signal_connect_after(w,"draw",G_CALLBACK(on_draw_after),NULL);
  mark(GTK_CALENDAR(w));
  return w;
}
void gtk_calendar_clear_marks(GtkCalendar *c){mark(c);}

// ---------- Mate-Fox: „Деинсталирай“ в менюто „Приложения“ (десен бутон върху програма) ----------
#include <string.h>
static void fox_uninst(GtkMenuItem *mi, gpointer path){
  gchar *exe = g_file_test("/usr/lib/fox/fox-uninstall.py", G_FILE_TEST_EXISTS) ? g_strdup("/usr/lib/fox/fox-uninstall.py")
             : g_strdup("/usr/lib/fox/fox-uninstall.py");
  gchar *argv[] = { "python3", exe, (gchar*)path, NULL };
  g_spawn_async(NULL, argv, NULL, G_SPAWN_SEARCH_PATH, NULL, NULL, NULL, NULL);
  g_free(exe);
}
static void fox_menu_show(GtkWidget *menu, gpointer item){
  if (g_object_get_data(G_OBJECT(menu), "fox-un")) return;
  gpointer entry = g_object_get_data(G_OBJECT(item), "panel-menu-tree-entry"); if (!entry) return;
  static const char *(*getp)(gpointer);
  if (!getp) getp = dlsym(RTLD_DEFAULT, "matemenu_tree_entry_get_desktop_file_path");
  if (!getp) return;
  const char *p = getp(entry); if (!p) return;
  GtkWidget *sep = gtk_separator_menu_item_new(); gtk_widget_show(sep); gtk_menu_shell_append(GTK_MENU_SHELL(menu), sep);
  GtkWidget *mi = gtk_menu_item_new_with_label(FX("Деинсталирай", "Uninstall")); gtk_widget_show(mi);
  g_signal_connect_data(mi, "activate", G_CALLBACK(fox_uninst), g_strdup(p), (GClosureNotify)g_free, 0);
  gtk_menu_shell_append(GTK_MENU_SHELL(menu), mi);
  g_object_set_data(G_OBJECT(menu), "fox-un", GINT_TO_POINTER(1));
}
void g_object_set_data(GObject *o, const gchar *k, gpointer d){
  static void (*real)(GObject*, const gchar*, gpointer);
  if (!real) real = dlsym(RTLD_NEXT, "g_object_set_data");
  real(o, k, d);
  if (d && k && k[0] == 'p' && !strcmp(k, "panel-item-context-menu") && GTK_IS_MENU(d))
    g_signal_connect(d, "show", G_CALLBACK(fox_menu_show), o);
}

/* добавката важи само за тази програма: програмите, които тя пуска, не я наследяват (GTK 4 отказва да тръгне с GTK 3 вътре) */
#include <stdlib.h>
#include <string.h>
__attribute__((constructor)) static void fox_samo_tuk(void) {
  const char *p = getenv("LD_PRELOAD"); if (!p || !strstr(p, "libbg-praznitsi.so")) return;
  char *s = strdup(p), *n = calloc(1, strlen(p) + 2), *st = NULL;
  if (s && n) {
    for (char *t = strtok_r(s, ": ", &st); t; t = strtok_r(NULL, ": ", &st))
      if (!strstr(t, "libbg-praznitsi.so")) { if (*n) strcat(n, ":"); strcat(n, t); }
    if (*n) setenv("LD_PRELOAD", n, 1); else unsetenv("LD_PRELOAD");
  }
  free(s); free(n);
}
