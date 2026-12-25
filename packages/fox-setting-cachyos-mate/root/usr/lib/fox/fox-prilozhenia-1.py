#!/usr/bin/python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Fox — „Приложения“: всяка група е ред — иконката на групата вляво, нейните програми вдясно на същия ред.
import os, sys, fcntl, subprocess, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, Pango

LOCK = "/tmp/fox-prilozhenia.lock"
lf = open(LOCK, "a+")
try:
    fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError:
    sys.exit(0)

try:
    VID = open(os.path.expanduser("~/.config/fox-vid/vid")).read().strip()
except Exception:
    VID = "s-fon"
FON = "transparent" if VID == "bez-fon" else "rgba(19, 34, 52, 0.70)"

CSS = ("""
window.background, window decoration { background-color: transparent; border: none; box-shadow: none; margin: 0; }
#kutia { background-color: %s; border: none; border-radius: 14px; padding: 18px; }
#kutia label { color: #ffffff; text-shadow: 0 1px 3px rgba(0, 0, 0, 0.9); }
#tarsi { background-color: rgba(8, 16, 28, 0.55); color: #ffffff; border: none; border-radius: 16px;
         padding: 6px 14px; min-height: 0; box-shadow: none; font-size: 12pt; }
#kutia button { background: transparent; background-image: none; border: none; box-shadow: none;
                padding: 4px; min-height: 0; border-radius: 10px; }
#kutia button:hover label { color: #8dbff8; }
#grupa label { color: #8dbff8; font-weight: bold; }
scrolledwindow, viewport { background: transparent; border: none; padding: 0; }
scrollbar, scrollbar trough, scrollbar slider { opacity: 0.35; }
""" % FON).encode()

KAT = [("Звук и видео", "AudioVideo", "applications-multimedia"), ("Разработка", "Development", "applications-development"),
       ("Обучение", "Education", "applications-science"), ("Игри", "Game", "applications-games"),
       ("Графика", "Graphics", "applications-graphics"), ("Интернет", "Network", "applications-internet"),
       ("Офис", "Office", "applications-office"), ("Настройки", "Settings", "preferences-desktop"),
       ("Системни", "System", "applications-system"), ("Помощни", "Utility", "applications-utilities"),
       ("Други", "_", "applications-other")]
OSNOVNI = [k for _, k, _ in KAT if k != "_"]
SHIR = 112                # ширина на една плочка (икона + надпис)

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
        visochina = ra.height
        try:
            for wid in subprocess.run(["xdotool", "search", "--class", "cairo-dock"], capture_output=True, text=True).stdout.split():
                g = subprocess.run(["xdotool", "getwindowgeometry", wid], capture_output=True, text=True).stdout
                poz = g.split("Position: ")[1].split()[0].split(","); raz = g.split("Geometry: ")[1].split()[0].split("x")
                if int(raz[0]) >= ra.width // 2 and int(poz[1]) > ra.y + ra.height // 2:
                    visochina = min(visochina, int(poz[1]) + 40 - ra.y)
        except Exception:
            pass
        self.set_size_request(ra.width, visochina); self.move(ra.x, ra.y)
        self.set_opacity(0.0)

        vse = sorted([a for a in Gio.AppInfo.get_all() if a.should_show()], key=lambda a: a.get_display_name().lower())
        po_grupi = {}
        for a in vse: po_grupi.setdefault(grupa(a), []).append(a)
        kat = [k for k in KAT if po_grupi.get(k[1])]

        # колко висок е един ред, за да се съберат всички групи без вертикално превъртане
        svobodno = visochina - 36 - 40 - 12          # отстъпи, търсачка, разстояние
        red = svobodno // max(1, len(kat))
        self.ik = max(28, min(64, red - 34))          # иконката + надпис + отстъп = един ред

        obsht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, name="kutia"); self.add(obsht)
        self.tarsi = Gtk.Entry(name="tarsi"); self.tarsi.set_placeholder_text("Търси програми")
        self.tarsi.set_size_request(520, -1); self.tarsi.set_halign(Gtk.Align.CENTER)
        self.tarsi.connect("changed", lambda *_: self.filtar())
        self.tarsi.connect("activate", self.pusni_parvia)
        obsht.pack_start(self.tarsi, False, False, 0)

        redove = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        vsw = Gtk.ScrolledWindow(); vsw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); vsw.add(redove)
        obsht.pack_start(vsw, True, True, 0)

        self.redove = []          # (ред, [плочки])
        for ime, k, ik in kat:
            r = Gtk.Box(spacing=60)   # място между групата и програмите ѝ
            # групата — със същата големина като програмите
            g = self.plitka(ime, Gio.ThemedIcon.new(ik), None); g.set_name("grupa")
            r.pack_start(g, False, False, 0)
            h = Gtk.Box(spacing=4)
            ploch = []
            for a in po_grupi[k]:
                b = self.plitka(a.get_display_name(), a.get_icon(), a)
                h.pack_start(b, False, False, 0); ploch.append(b)
            hsw = Gtk.ScrolledWindow(); hsw.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.NEVER); hsw.add(h)   # превърта се с колелцето, без чертичка
            hsw.connect("scroll-event", self.kolelce)
            r.pack_start(hsw, True, True, 0)
            redove.pack_start(r, False, False, 0)
            self.redove.append((r, ploch))

        self.connect("key-press-event", self.klavish)
        self.connect("focus-out-event", lambda *a: self.zatvori())
        self.connect("destroy", Gtk.main_quit)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, lambda: (self.zatvori(), False)[1])

    def plitka(self, ime, gikona, a):
        b = Gtk.Button(); b.set_tooltip_text(ime); b.set_size_request(SHIR, -1)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        im = Gtk.Image.new_from_gicon(gikona, Gtk.IconSize.DIALOG) if gikona else \
             Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        im.set_pixel_size(self.ik); v.pack_start(im, False, False, 0)
        l = Gtk.Label(label=ime); l.set_ellipsize(Pango.EllipsizeMode.END)
        l.set_max_width_chars(13); l.set_justify(Gtk.Justification.CENTER)
        v.pack_start(l, False, False, 0)
        b.add(v)
        if a is not None:
            b.connect("clicked", lambda *_: self.pusni(a)); b.prilozhenie = a
        return b

    # колелцето на мишката над ред — превърта реда надясно/наляво
    def kolelce(self, sw, e):
        adj = sw.get_hadjustment()
        if adj.get_upper() - adj.get_page_size() <= 0: return False
        ok, dx, dy = e.get_scroll_deltas()
        if ok: d = dy or dx
        elif e.direction in (Gdk.ScrollDirection.DOWN, Gdk.ScrollDirection.RIGHT): d = 1
        elif e.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT): d = -1
        else: return False
        adj.set_value(adj.get_value() + d * SHIR * 2)
        return True

    # ---- търсене ----
    def filtar(self):
        t = self.tarsi.get_text().strip().lower()
        for r, ploch in self.redove:
            ima = False
            for b in ploch:
                a = b.prilozhenie
                v = not t or t in a.get_display_name().lower() or t in (a.get_description() or "").lower() \
                    or t in (a.get_executable() or "").lower()
                b.set_visible(v); ima = ima or v
            r.set_visible(ima)
        self.vulna()

    # ---- анимация: иконките изплуват една след друга, ред по ред ----
    def vulna(self):
        i = 0
        for r, ploch in self.redove:
            if not r.get_visible(): continue
            for j, b in enumerate(b for b in ploch if b.get_visible()):
                b.set_opacity(0.0)
                GLib.timeout_add(min(j, 20) * 18 + i * 40, self.izplavai, b, 0.0)
            i += 1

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
        for r, ploch in self.redove:
            if not r.get_visible(): continue
            for b in ploch:
                if b.get_visible(): self.pusni(b.prilozhenie); return

    def pusni(self, a):
        try: a.launch([], None)
        except Exception: pass
        self.zatvori()

    def klavish(self, w, e):
        if e.keyval == Gdk.KEY_Escape: self.zatvori(); return True
        return False

    def zatvori(self):
        Gtk.main_quit()

w = Prilozhenia(); w.show_all(); w.present()
w.vulna()
GLib.timeout_add(10, w.poyavi)
GLib.timeout_add(150, lambda: (w.tarsi.grab_focus(), False)[1])
Gtk.main()
