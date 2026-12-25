#!/usr/bin/python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Fox — „Приложения“, вариант 2: всяка група е отделна страница; колелцето прелиства страниците.
import os, sys, fcntl, subprocess, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Pango

LOCK = "/tmp/fox-prilozhenia.lock"
lf = open(LOCK, "a+")
try:
    fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)

IK = 80                   # иконките на програмите
SHIR = 136                # ширина на една плочка

try:
    VID = open(os.path.expanduser("~/.config/fox-vid/vid")).read().strip()
except Exception:
    VID = "s-fon"
FON = "transparent" if VID == "bez-fon" else "rgba(19, 34, 52, 0.70)"

CSS = ("""
window.background, window decoration { background-color: transparent; border: none; box-shadow: none; margin: 0; }
#kutia { background-color: %s; border: none; border-radius: 14px; padding: 18px; }
#kutia label { color: #ffffff; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.9); }
#zaglavie { font-weight: bold; font-size: 18pt; }
#glava image { -gtk-icon-shadow: 0 1px 3px rgba(0, 0, 0, 0.9); }
#tarsi { background-color: rgba(8, 16, 28, 0.55); color: #ffffff; border: none; border-radius: 16px;
         padding: 6px 14px; min-height: 0; box-shadow: none; font-size: 12pt; }
#kutia button { background: transparent; background-image: none; border: none; box-shadow: none;
                padding: 6px; min-height: 0; border-radius: 10px; }
#kutia button:hover label { color: #8dbff8; }
#tochki button { padding: 2px 5px; }
#tochki button label { font-size: 13pt; color: rgba(255, 255, 255, 0.35); }
#tochki button.tekushta label { color: #8dbff8; }
flowbox, flowboxchild, scrolledwindow, viewport, stack { background: transparent; border: none; padding: 0; }
flowboxchild:focus, flowboxchild:selected { background: transparent; }
""" % FON).encode()

# белите иконки на групите — от същия тип като иконката за обновления в дока
KAT = [("Звук и видео", "AudioVideo", "applications-multimedia-symbolic"), ("Разработка", "Development", "applications-engineering-symbolic"),
       ("Обучение", "Education", "applications-science-symbolic"), ("Игри", "Game", "applications-games-symbolic"),
       ("Графика", "Graphics", "applications-graphics-symbolic"), ("Интернет", "Network", "web-browser-symbolic"),
       ("Офис", "Office", "x-office-document-symbolic"), ("Настройки", "Settings", "preferences-system-symbolic"),
       ("Системни", "System", "computer-symbolic"), ("Помощни", "Utility", "applications-utilities-symbolic"),
       ("Други", "_", "view-more-symbolic")]
OSNOVNI = [k for _, k, _ in KAT if k != "_"]

def bela_ikona(ime, golemina):
    # символна иконка, оцветена в бяло
    tema = Gtk.IconTheme.get_default()
    info = tema.lookup_icon(ime, golemina, Gtk.IconLookupFlags.FORCE_SYMBOLIC | Gtk.IconLookupFlags.FORCE_SIZE)
    if info:
        try:
            bialo = Gdk.RGBA(); bialo.parse("#ffffff")
            pb, _ = info.load_symbolic(bialo, None, None, None)
            return Gtk.Image.new_from_pixbuf(pb)
        except Exception:
            pass
    im = Gtk.Image.new_from_icon_name(ime, Gtk.IconSize.DIALOG); im.set_pixel_size(golemina)
    return im

def grupa(a):
    cats = (a.get_categories() or "").split(";") if hasattr(a, "get_categories") else []
    for k in OSNOVNI:
        if k in cats: return k
    return "_"

class Prilozhenia(Gtk.Window):
    def __init__(self):
        super().__init__(title="Приложения")
        self.set_decorated(False); self.set_keep_above(True); self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True); self.set_type_hint(Gdk.WindowTypeHint.NORMAL)
        self.set_resizable(False); self.set_app_paintable(True)
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        p = Gtk.CssProvider(); p.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 800)

        # по целия екран (без панела), спира над дока
        disp = Gdk.Display.get_default()
        mon = disp.get_monitor_at_point(*self.get_screen().get_root_window().get_pointer()[1:3]) or disp.get_primary_monitor()
        ra = mon.get_workarea()
        # свободното място: от долния край на панела до горния край на иконките в дока
        # (прозорецът на дока мени големината си, затова се мери от дъното на екрана)
        gr = mon.get_geometry()
        dolu = ra.y + ra.height
        if subprocess.run(["pgrep", "-x", "cairo-dock"], capture_output=True).returncode == 0:
            dolu = min(dolu, gr.y + gr.height - 140)     # целият док, заедно с мястото за увеличаване на иконките
        svobodno = dolu - ra.y
        # 75% от ширината, 16:9; еднакво място отгоре и отдолу
        shir = int(ra.width * 0.75); vis = min(shir * 9 // 16, svobodno - 20)
        shir = vis * 16 // 9
        self.set_size_request(shir, vis)
        self.move(ra.x + (ra.width - shir) // 2, ra.y + (svobodno - vis) // 2)
        self.na_red = max(4, (shir - 60) // (SHIR + 22))   # колко иконки се събират на ред
        self.set_opacity(0.0)

        vse = sorted([a for a in Gio.AppInfo.get_all() if a.should_show()], key=lambda a: a.get_display_name().lower())
        po_grupi = {}
        for a in vse: po_grupi.setdefault(grupa(a), []).append(a)
        kat = [k for k in KAT if po_grupi.get(k[1])]

        obsht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, name="kutia"); self.add(obsht)
        self.tarsi = Gtk.Entry(name="tarsi"); self.tarsi.set_placeholder_text("Търси програми")
        self.tarsi.set_size_request(520, -1); self.tarsi.set_halign(Gtk.Align.CENTER)
        self.tarsi.connect("changed", lambda *_: self.tarsene())
        self.tarsi.connect("activate", self.pusni_parvia)
        obsht.pack_start(self.tarsi, False, False, 0)

        self.st = Gtk.Stack(); self.st.set_transition_type(Gtk.StackTransitionType.SLIDE_UP_DOWN)
        self.st.set_transition_duration(380)
        obsht.pack_start(self.st, True, True, 0)

        self.stranici = []        # (име, flowbox)
        for ime, k, ik in kat:
            self.stranici.append((ime, self.stranica(ime, ik, po_grupi[k])))
        # страница с резултатите от търсенето
        self.rez = self.stranica("Търсене", "system-search-symbolic", vse, ime_str="_tarsene")
        self.rez.set_filter_func(self.vidima)

        # точките долу — по една за всяка група
        self.tochki = Gtk.Box(spacing=0, name="tochki"); self.tochki.set_halign(Gtk.Align.CENTER)
        self.tb = []
        for i, (ime, _) in enumerate(self.stranici):
            b = Gtk.Button(label="●"); b.set_tooltip_text(ime)
            b.connect("clicked", lambda _b, i=i: self.kam(i))
            self.tochki.pack_start(b, False, False, 0); self.tb.append(b)
        obsht.pack_start(self.tochki, False, False, 0)
        self.i = 0

        self.connect("scroll-event", self.kolelce)
        self.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.connect("key-press-event", self.klavish)
        self.connect("focus-out-event", lambda *a: self.zatvori())
        self.connect("destroy", Gtk.main_quit)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, lambda: (self.zatvori(), False)[1])
        self.zakasnenie = 0

    def stranica(self, ime, ik, prilozhenia, ime_str=None):
        s = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        # заглавието — бяла иконка (голяма колкото на програмите), името отстрани
        glava = Gtk.Box(spacing=18, name="glava"); glava.set_halign(Gtk.Align.CENTER); glava.set_margin_top(6)
        glava.pack_start(bela_ikona(ik, IK), False, False, 0)
        z = Gtk.Label(label=ime, name="zaglavie"); glava.pack_start(z, False, False, 0)
        s.pack_start(glava, False, False, 0)
        fb = Gtk.FlowBox(); fb.set_valign(Gtk.Align.START); fb.set_halign(Gtk.Align.CENTER)
        fb.set_selection_mode(Gtk.SelectionMode.NONE); fb.set_homogeneous(True)
        fb.set_min_children_per_line(4); fb.set_max_children_per_line(self.na_red)
        fb.set_row_spacing(14); fb.set_column_spacing(10); fb.set_margin_top(24)
        for a in prilozhenia: fb.add(self.plochka(a))
        if ime_str == "_tarsene":
            # резултатите от търсенето може да са много — превъртат се, а не разпъват прозореца
            sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.EXTERNAL)
            sw.set_propagate_natural_height(False); sw.add(fb)
            s.pack_start(sw, True, True, 0)
        else:
            s.pack_start(fb, True, True, 0)
        s.show_all()
        self.st.add_named(s, ime_str or ime)
        return fb

    def plochka(self, a):
        b = Gtk.Button(); b.set_tooltip_text(a.get_display_name()); b.set_size_request(SHIR, -1)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        g = a.get_icon()
        im = Gtk.Image.new_from_gicon(g, Gtk.IconSize.DIALOG) if g else Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        im.set_pixel_size(IK); v.pack_start(im, False, False, 0)
        l = Gtk.Label(label=a.get_display_name()); l.set_ellipsize(Pango.EllipsizeMode.END)
        l.set_max_width_chars(15); l.set_justify(Gtk.Justification.CENTER)
        v.pack_start(l, False, False, 0)
        b.add(v); b.connect("clicked", lambda *_: self.pusni(a)); b.prilozhenie = a
        return b

    # ---- прелистване ----
    def kam(self, i):
        if self.tarsi.get_text(): self.tarsi.set_text("")
        i = max(0, min(len(self.stranici) - 1, i))
        # странично плъзгане, без изгасване на иконките (за да няма премигване)
        nazad = i < self.i
        self.st.set_transition_type(Gtk.StackTransitionType.SLIDE_RIGHT if nazad else Gtk.StackTransitionType.SLIDE_LEFT)
        self.i = i
        self.st.set_visible_child_name(self.stranici[i][0])
        for j, b in enumerate(self.tb):
            (b.get_style_context().add_class if j == i else b.get_style_context().remove_class)("tekushta")

    def kolelce(self, w, e):
        if self.tarsi.get_text(): return False
        if self.st.get_transition_running(): return True     # докато се плъзга — не прескачай
        ok, dx, dy = e.get_scroll_deltas()
        if ok:
            self.zakasnenie += dy or dx
            if abs(self.zakasnenie) < 1: return True
            d = 1 if self.zakasnenie > 0 else -1; self.zakasnenie = 0
        elif e.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT): d = 1
        elif e.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT): d = -1
        else: return False
        if 0 <= self.i + d < len(self.stranici): self.kam(self.i + d)
        return True

    # ---- търсене ----
    def vidima(self, ch):
        t = self.tarsi.get_text().strip().lower()
        a = ch.get_child().prilozhenie
        return bool(t) and (t in a.get_display_name().lower() or t in (a.get_description() or "").lower()
                            or t in (a.get_executable() or "").lower())

    def tarsene(self):
        if self.tarsi.get_text().strip():
            self.st.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
            self.st.set_visible_child_name("_tarsene"); self.rez.invalidate_filter()
            self.tochki.set_opacity(0.0); self.vulna(self.rez)
        else:
            self.tochki.set_opacity(1.0); self.kam(self.i)

    # ---- анимация: иконките изплуват една след друга ----
    def vulna(self, fb):
        deca = [c for c in fb.get_children() if c.get_child_visible()]
        for c in deca: c.set_opacity(0.0)
        for i, c in enumerate(deca[:60]):
            GLib.timeout_add(120 + 14 * i, self.izplavai, c, 0.0)
        for c in deca[60:]: GLib.timeout_add(120 + 14 * 60, self.izplavai, c, 0.0)

    def izplavai(self, c, o):
        o = min(1.0, o + 0.2); c.set_opacity(o)
        if o < 1.0: GLib.timeout_add(16, self.izplavai, c, o)
        return False

    def poyavi(self, o=0.0):
        o = min(1.0, o + 0.12); self.set_opacity(o)
        if o < 1.0: GLib.timeout_add(14, self.poyavi, o)
        return False

    # ---- действия ----
    def pusni_parvia(self, *_):
        for c in self.rez.get_children():
            if c.get_child_visible(): self.pusni(c.get_child().prilozhenie); return

    def pusni(self, a):
        try: a.launch([], None)
        except Exception: pass
        self.zatvori()

    def klavish(self, w, e):
        k = e.keyval
        if k == Gdk.KEY_Escape: self.zatvori(); return True
        if not self.tarsi.get_text():
            if k in (Gdk.KEY_Page_Down, Gdk.KEY_Down, Gdk.KEY_Right): self.kam(self.i + 1); return True
            if k in (Gdk.KEY_Page_Up, Gdk.KEY_Up, Gdk.KEY_Left): self.kam(self.i - 1); return True
        return False

    def zatvori(self):
        Gtk.main_quit()

w = Prilozhenia(); w.show_all(); w.present()
w.kam(0); w.vulna(w.stranici[0][1])     # иконките изплуват само при отваряне
GLib.timeout_add(10, w.poyavi)
GLib.timeout_add(150, lambda: (w.tarsi.grab_focus(), False)[1])
Gtk.main()
