#!/usr/bin/python3
# Mate-Fox — времето на плота: вали сняг, когато навън вали сняг, дъжд при дъжд, мъгла при мъгла.
# Данните са същите като в календара (~/.cache/fox-vreme.json, Open-Meteo), проверява на 5 мин.
#   fox-sezon.py               — според времето (по подразбиране)
#   fox-sezon.py snyag|dazhd|magla|lista|cvetcheta   — винаги това (за проба)
# Пада зад прозорците, върху тапета; щракванията минават през него.
import shlex, time
import os, sys, json, math, random, cairo, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkX11

FPS = 25
VREME = os.path.expanduser("~/.cache/fox-vreme.json")
IZBOR = os.path.expanduser("~/.config/fox-sezon")      # vreme | izkl | snyag | ...
NALOZHENO = sys.argv[1] if len(sys.argv) > 1 else None


def ot_vremeto():
    """(вид, сила 0..1) според кода на времето в момента."""
    try:
        kod = int(json.load(open(VREME))["сега"]["код"])
    except Exception:
        return "", 0
    if kod in (71, 85, 77): return "snyag", 0.45
    if kod == 73: return "snyag", 0.75
    if kod in (75, 86): return "snyag", 1.0
    if kod in (51, 53, 55, 56, 57): return "dazhd", 0.35
    if kod in (61, 66, 80): return "dazhd", 0.6
    if kod in (95, 96, 99): return "burya", 1.0
    if kod in (63, 65, 67, 81, 82): return "dazhd", 1.0
    if kod in (45, 48): return "magla", 1.0
    if kod == 3: return "oblaci", 1.0
    if kod == 2: return "oblaci", 0.6
    if kod in (0, 1):
        try: den = int(json.load(open(VREME))["сега"].get("ден", 1))
        except Exception: den = 1
        return ("slance", 1.0) if den else ("", 0)
    return "", 0


def izbor():
    if NALOZHENO: return NALOZHENO, 0.8
    try: r = open(IZBOR).read().strip()
    except OSError: r = "vreme"
    if r == "izkl": return "", 0
    if r == "vreme": return ot_vremeto()
    return r, 0.8


class Chastica:
    def __init__(s, vid, W, H, nachalo=False):
        s.vid, s.W, s.H = vid, W, H
        s.d = random.uniform(0.4, 1.0)
        s.faza = random.uniform(0, 6.28); s.ug = random.uniform(0, 6.28); s.vug = random.uniform(-0.05, 0.05)
        s.x = random.uniform(0, W)
        s.y = random.uniform(-H, H) if nachalo else random.uniform(-80, -10)
        if vid == "snyag":
            s.r = 1.2 + 2.6 * s.d; s.vy = 0.5 + 1.3 * s.d
        elif vid == "dazhd":
            s.r = 0.8 + 0.8 * s.d; s.vy = 9 + 9 * s.d
        elif vid == "magla":
            s.r = random.uniform(180, 330); s.vy = 0
            s.y = random.uniform(H * 0.25, H * 1.0); s.x = random.uniform(-s.r, W + s.r)
            s.vx = random.uniform(0.15, 0.45)
        else:
            s.r = 7 + 9 * s.d; s.vy = 0.6 + 1.0 * s.d
        s.cvyat = random.choice({"lista": [(0.86, 0.42, 0.10), (0.78, 0.25, 0.08), (0.90, 0.64, 0.15), (0.55, 0.30, 0.10)],
                                 "cvetcheta": [(1.0, 0.80, 0.86), (1.0, 0.92, 0.95), (0.98, 0.72, 0.80)]}.get(vid, [(1, 1, 1)]))

    def stapka(s, t):
        if s.vid == "magla":
            s.x += s.vx * 5
            s.y += math.sin(t * 0.25 + s.faza) * 1.2
            if s.x - s.r > s.W: s.x = -s.r
            return
        s.y += s.vy
        if s.vid == "dazhd":
            s.x += 1.2
        else:
            s.x += math.sin(t * 0.8 + s.faza) * (0.4 if s.vid == "snyag" else 1.2) * s.d
            s.ug += s.vug
        if s.y > s.H + 40 or s.x < -60 or s.x > s.W + 60:
            s.__init__(s.vid, s.W, s.H)

    def risuvai(s, cr):
        if s.vid == "snyag":
            cr.set_source_rgba(1, 1, 1, 0.35 + 0.5 * s.d); cr.arc(s.x, s.y, s.r, 0, 6.283); cr.fill()
        elif s.vid == "dazhd":
            cr.set_source_rgba(0.75, 0.85, 1, 0.25 + 0.3 * s.d); cr.set_line_width(s.r)
            cr.move_to(s.x, s.y); cr.line_to(s.x - 2, s.y - 14 * s.d - 6); cr.stroke()
        elif s.vid == "magla":
            # без изсветляване: на петна се показва същият тапет, само размит
            if RAZMIT is None: return
            x, y, r = s.x / 4, s.y / 4, s.r / 4
            g = cairo.RadialGradient(x, y, 0, x, y, r)
            g.add_color_stop_rgba(0, 0, 0, 0, 0.9); g.add_color_stop_rgba(0.6, 0, 0, 0, 0.5); g.add_color_stop_rgba(1, 0, 0, 0, 0)
            cr.save(); cr.rectangle(x - r, y - r, 2 * r, 2 * r); cr.clip()
            cr.set_source_surface(RAZMIT, 0, 0); cr.mask(g); cr.restore()
        else:
            cr.save(); cr.translate(s.x, s.y); cr.rotate(s.ug)
            cr.scale(s.r * (1.0 if s.vid == "lista" else 0.55), s.r)
            r, g, b = s.cvyat; cr.set_source_rgba(r, g, b, 0.55 + 0.35 * s.d)
            if s.vid == "lista":
                cr.move_to(0, -1); cr.curve_to(0.9, -0.5, 0.7, 0.6, 0, 1); cr.curve_to(-0.7, 0.6, -0.9, -0.5, 0, -1); cr.fill()
                cr.set_source_rgba(r * 0.6, g * 0.6, b * 0.6, 0.7); cr.set_line_width(0.08)
                cr.move_to(0, -0.9); cr.line_to(0, 1.25); cr.stroke()
            else:
                cr.arc(0, 0, 1, 0, 6.283); cr.fill()
            cr.restore()


def _oblak(w, h, tamen):
    """Едно облаче, нарисувано веднъж в малка картинка — после само се движи."""
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(sf)
    n = random.randint(7, 11)
    for i in range(n):
        x = w * (0.15 + 0.7 * i / (n - 1)) + random.uniform(-w * 0.05, w * 0.05)
        y = h * random.uniform(0.45, 0.62) - (math.sin(i / (n - 1) * math.pi) * h * 0.18)
        r = h * random.uniform(0.22, 0.36) * (0.7 + 0.5 * math.sin(i / (n - 1) * math.pi))
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        if tamen:
            g.add_color_stop_rgba(0, 0.20, 0.22, 0.27, 0.92); g.add_color_stop_rgba(0.7, 0.12, 0.14, 0.18, 0.65); g.add_color_stop_rgba(1, 0.08, 0.09, 0.12, 0)
        else:
            g.add_color_stop_rgba(0, 1, 1, 1, 0.30); g.add_color_stop_rgba(0.7, 0.92, 0.95, 1, 0.16); g.add_color_stop_rgba(1, 0.9, 0.93, 1, 0)
        c.set_source(g); c.arc(x, y, r, 0, 6.283); c.fill()
    return sf


class Oblak:
    def __init__(s, W, H, tamen=False, nachalo=False):
        s.W, s.H, s.tamen = W, H, tamen
        s.w = int(random.uniform(380, 720) * (1.3 if tamen else 1)); s.h = int(s.w * 0.42)
        s.sf = _oblak(s.w, s.h, tamen)
        s.y = random.uniform(-s.h * 0.35, H * (0.30 if tamen else 0.42))
        s.x = random.uniform(-s.w, W) if nachalo else -s.w - random.uniform(0, 300)
        s.vx = random.uniform(0.15, 0.45) * (1.6 if tamen else 1)

    def stapka(s, t):
        s.x += s.vx
        if s.x > s.W + 20: s.__init__(s.W, s.H, s.tamen)

    def risuvai(s, cr):
        cr.set_source_surface(s.sf, s.x, s.y); cr.paint()


class Slance:
    """Меко слънце в горния десен ъгъл, лъчите се въртят едва-едва."""
    def __init__(s, W, H):
        s.cx, s.cy, s.R = W - 150, 130, 70
        s.ugal = 0.0; s.puls = 1.0
        sz = 900
        s.sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sz, sz)
        c = cairo.Context(s.sf); m = sz / 2
        g = cairo.RadialGradient(m, m, 0, m, m, m)
        g.add_color_stop_rgba(0, 1, 0.92, 0.6, 0.55); g.add_color_stop_rgba(0.12, 1, 0.85, 0.45, 0.30)
        g.add_color_stop_rgba(0.35, 1, 0.75, 0.35, 0.08); g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
        c.set_source(g); c.paint()
        s.luchi = cairo.ImageSurface(cairo.FORMAT_ARGB32, sz, sz)
        c = cairo.Context(s.luchi); c.translate(m, m)
        for i in range(14):
            c.save(); c.rotate(i * 6.283 / 14)
            gl = cairo.LinearGradient(0, 0, m, 0)
            gl.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.10); gl.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
            c.set_source(gl); c.move_to(0, 0); c.line_to(m, -m * 0.06); c.line_to(m, m * 0.06); c.close_path(); c.fill()
            c.restore()
        s.m = m

    def stapka(s, t):
        s.ugal += 0.0015
        s.puls = 1 + 0.04 * math.sin(t * 0.6)

    def risuvai(s, cr):
        cr.save(); cr.translate(s.cx, s.cy); cr.rotate(s.ugal)
        cr.set_source_surface(s.luchi, -s.m, -s.m); cr.paint(); cr.restore()
        cr.save(); cr.translate(s.cx, s.cy); cr.scale(s.puls, s.puls)
        cr.set_source_surface(s.sf, -s.m, -s.m); cr.paint(); cr.restore()
        g = cairo.RadialGradient(s.cx, s.cy, 0, s.cx, s.cy, s.R * 0.5)
        g.add_color_stop_rgba(0, 1, 0.98, 0.88, 0.85); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        cr.set_source(g); cr.arc(s.cx, s.cy, s.R * 0.5, 0, 6.283); cr.fill()


class Svetkavica:
    """Рядко: светкавица от облаците и леко просветване (без рязко мигане)."""
    def __init__(s, W, H):
        s.W, s.H = W, H; s.chaka = random.uniform(4, 10); s.zhivot = 0; s.pat = []

    def stapka(s, t):
        dt = 1 / FPS
        if s.zhivot > 0:
            s.zhivot -= dt
        else:
            s.chaka -= dt
            if s.chaka <= 0:
                s.zhivot = 0.55; s.chaka = random.uniform(5, 14)
                x = random.uniform(s.W * 0.15, s.W * 0.85); y = random.uniform(40, 160)
                s.pat = [(x, y)]
                while y < s.H * random.uniform(0.45, 0.75):
                    x += random.uniform(-45, 45); y += random.uniform(25, 60); s.pat.append((x, y))

    def risuvai(s, cr):
        if s.zhivot <= 0: return
        f = s.zhivot / 0.55
        a = f * (1 if f > 0.8 or 0.45 < f < 0.6 else 0.35)       # двойно проблясване
        cr.set_source_rgba(0.85, 0.9, 1, 0.10 * a); cr.paint()
        for lw, al in ((9, 0.12), (3.5, 0.45), (1.4, 0.95)):
            cr.set_line_width(lw); cr.set_source_rgba(0.9, 0.95, 1, al * a)
            cr.move_to(*s.pat[0])
            for p in s.pat[1:]: cr.line_to(*p)
            cr.stroke()


RAZMIT = None


def razmit_tapet(W, H):
    """Тапетът на плота, размит — за мъглата."""
    global RAZMIT
    try:
        import subprocess, io
        from PIL import Image, ImageFilter
        f = subprocess.run(["gsettings", "get", "org.mate.background", "picture-filename"],
                           capture_output=True, text=True).stdout.strip().strip("'")
        im = Image.open(f).convert("RGB").resize((W // 4, H // 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(4))
        b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
        RAZMIT = cairo.ImageSurface.create_from_png(b)
    except Exception:
        RAZMIT = None


TAPET = None


def ostar_tapet(W, H):
    """Тапетът на плота в пълен размер — капките го пречупват като лещи."""
    global TAPET
    try:
        import subprocess, io
        from PIL import Image
        f = subprocess.run(["gsettings", "get", "org.mate.background", "picture-filename"],
                           capture_output=True, text=True).stdout.strip().strip("'")
        im = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
        TAPET = cairo.ImageSurface.create_from_png(b)
    except Exception:
        TAPET = None


class Kapka:
    """Капка по стъклото: седи, понякога наедрява и се стича надолу, оставя следа."""
    def __init__(s, W, H, nachalo=False):
        s.W, s.H = W, H
        s.x = random.uniform(0, W)
        s.y = random.uniform(0, H) if nachalo else random.uniform(-20, H * 0.6)
        s.r = random.choice([3, 3.5, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16])
        s.vy = 0.0
        s.chaka = random.uniform(0.5, 10.0)
        s.shtе = s.r >= 6 and random.random() < 0.75
        s.cel_x = s.x
        s.sleda = []
        s.vazrast = 0.0

    def stapka(s, dt):
        s.vazrast += dt
        if s.shtе:
            s.chaka -= dt
            if s.chaka <= 0:
                s.vy = min(s.vy + 0.05 * s.r, 0.6 + 0.35 * s.r)
                if random.random() < 0.04: s.cel_x = s.x + random.uniform(-6, 6)
                s.x += (s.cel_x - s.x) * 0.08
                s.y += s.vy
                if random.random() < 0.35:
                    s.sleda.append([s.x + random.uniform(-0.8, 0.8), s.y - s.r * 0.6, max(0.9, s.r * random.uniform(0.25, 0.45)), 1.0])
                if random.random() < 0.02: s.vy *= 0.2       # спира за миг, после пак
        for t in s.sleda: t[3] -= dt / 6.0
        s.sleda = [t for t in s.sleda if t[3] > 0]
        if s.y - s.r > s.H and not s.sleda:
            s.__init__(s.W, s.H)

    @staticmethod
    def zrano(cr, x, y, r, a=1.0):
        if TAPET is not None:
            cr.save(); cr.arc(x, y, r, 0, 6.283); cr.clip()
            cr.set_source_surface(TAPET, 0, 0)
            k = 1.6   # пречупване: обърнат и смален образ от по-широко място
            cr.get_source().set_matrix(cairo.Matrix(-k, 0, 0, -k, (1 + k) * x, (1 + k) * y))
            cr.paint_with_alpha(a); cr.restore()
        # тъмен ръб отдолу, светъл отгоре — обем
        g = cairo.RadialGradient(x, y - r * 0.25, r * 0.4, x, y, r)
        g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.8, 0, 0, 0, 0.18 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0.6 * a)
        cr.set_source(g); cr.arc(x, y, r, 0, 6.283); cr.fill()
        cr.set_line_width(max(0.6, r * 0.08)); cr.set_source_rgba(1, 1, 1, 0.22 * a)
        cr.arc(x, y, r * 0.92, 3.6, 5.8); cr.stroke()
        h = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, 0, x - r * 0.35, y - r * 0.4, r * 0.35)
        h.add_color_stop_rgba(0, 1, 1, 1, 0.85 * a); h.add_color_stop_rgba(1, 1, 1, 1, 0)
        cr.set_source(h); cr.arc(x - r * 0.35, y - r * 0.4, r * 0.35, 0, 6.283); cr.fill()

    def risuvai(s, cr):
        for x, y, r, a in s.sleda:
            Kapka.zrano(cr, x, y, r, a * 0.8)
        rx, ry = s.r, s.r * (1 + min(0.5, s.vy * 0.08))
        Kapka.zrano(cr, s.x, s.y, rx)
        if ry > rx * 1.05: Kapka.zrano(cr, s.x, s.y - (ry - rx), rx * 0.8)


class Podredba:
    """подредбата на прозорците направо от X (съобщенията на Wnck чакат, докато ефектът рисува)"""
    def __init__(s):
        import ctypes as c
        s.c, X = c, c.CDLL("libX11.so.6"); s.X = X
        X.XOpenDisplay.restype = c.c_void_p; X.XOpenDisplay.argtypes = [c.c_char_p]
        X.XDefaultRootWindow.restype = c.c_ulong; X.XDefaultRootWindow.argtypes = [c.c_void_p]
        X.XInternAtom.restype = c.c_ulong; X.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
        X.XFree.argtypes = [c.c_void_p]
        P = c.POINTER
        X.XGetWindowProperty.argtypes = [c.c_void_p, c.c_ulong, c.c_ulong, c.c_long, c.c_long, c.c_int, c.c_ulong,
                                         P(c.c_ulong), P(c.c_int), P(c.c_ulong), P(c.c_ulong), P(P(c.c_ulong))]
        s.d = X.XOpenDisplay(None); s.koren = X.XDefaultRootWindow(s.d); s.atom = X.XInternAtom(s.d, b"_NET_CLIENT_LIST_STACKING", 0)

    def cheti(s):
        c = s.c; vid, form, n, ost, danni = c.c_ulong(), c.c_int(), c.c_ulong(), c.c_ulong(), c.POINTER(c.c_ulong)()
        if s.X.XGetWindowProperty(s.d, s.koren, s.atom, 0, 4096, 0, 33, vid, form, n, ost, danni) or not danni: return []
        r = [danni[i] for i in range(n.value)]; s.X.XFree(danni)
        return r


class Plot(Gtk.Window):
    def __init__(s):
        super().__init__(title="fox-sezon")
        s.set_wmclass("fox-sezon", "Fox-sezon")
        scr = s.get_screen(); vis = scr.get_rgba_visual()
        if vis: s.set_visual(vis)
        s.set_app_paintable(True); s.set_decorated(False)
        s.set_keep_below(True); s.set_skip_taskbar_hint(True); s.set_skip_pager_hint(True)
        s.set_accept_focus(False); s.stick()
        s.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        s.W, s.H = scr.get_width(), scr.get_height()
        s.move(0, 0); s.set_default_size(s.W, s.H)
        s.vid, s.chastici, s.t, s.tajmer, s.kapki, s.gore = "", [], 0, None, [], []
        s.connect("draw", s.risuvai)
        s.connect("realize", s.prozrachen)
        s.connect("map-event", s.prozrachen)
        s.obnovi()
        GLib.timeout_add_seconds(300, s.obnovi)
        GLib.timeout_add_seconds(2, s.sledi)
        try:
            gi.require_version("Wnck", "3.0"); from gi.repository import Wnck
            s.Wnck, s.ekran, s.red = Wnck, Wnck.Screen.get_default(), Podredba()
            GLib.timeout_add(250, s.nad_plota)
        except Exception as e: print("fox-sezon:", e, file=sys.stderr)

    def prozrachen(s, *_):
        """щракванията (и десният бутон) минават през него към плота"""
        w = s.get_window()
        if w:
            w.input_shape_combine_region(cairo.Region(), 0, 0)
            w.set_pass_through(True) if hasattr(w, "set_pass_through") else None
        return False

    def nad_plota(s):
        """щракване върху плота го вдига над ефекта — сваляме плота обратно (Compiz не дава на ефекта да се качи)"""
        w = s.get_window()
        if not w or not s.get_visible(): return True
        red, moy = s.red.cheti(), w.get_xid()
        for x in red[red.index(moy) + 1:] if moy in red else []:
            p = s.Wnck.Window.get(x)
            if p is None: s.ekran.force_update(); p = s.Wnck.Window.get(x)
            if p is None or p.get_window_type() != s.Wnck.WindowType.DESKTOP: continue
            Gdk.error_trap_push()
            plot = GdkX11.X11Window.foreign_new_for_display(w.get_display(), x)
            if plot: plot.lower()
            w.get_display().flush(); Gdk.error_trap_pop_ignored()
        return True

    def sledi(s):
        """от календара: по времето ⇄ изключени — веднага"""
        try: m = os.path.getmtime(IZBOR)
        except OSError: m = 0
        if m != getattr(s, "_m", m): s.vid = None; s.obnovi()
        s._m = m
        return True

    def svezho(s):
        """стара прогноза (над 15 мин) — тихо обновяване, после ефектът се сменя по нея"""
        try: star = time.time() - os.path.getmtime(VREME) > 900
        except OSError: star = True
        if star and not NALOZHENO:
            GLib.spawn_command_line_async(shlex.quote(os.path.dirname(os.path.abspath(__file__)) + "/fox-vreme"))
            GLib.timeout_add_seconds(25, lambda: s.obnovi(False) and False)

    def obnovi(s, proveri=True):
        if proveri: s.svezho()
        vid, sila = izbor()
        if vid == s.vid:
            return True
        s.vid = vid
        if not vid:                                     # ясно — нищо не вали, прозорецът се скрива, не товари
            s.hide()
            if s.tajmer: GLib.source_remove(s.tajmer); s.tajmer = None
            return True
        broi = {"snyag": 160, "dazhd": 180, "magla": 14, "lista": 34, "cvetcheta": 40}.get(vid, 60)
        broi = max(6, int(broi * (sila if vid in ("snyag", "dazhd") else 1)))
        if vid == "magla": razmit_tapet(s.W, s.H)
        s.chastici = [Chastica(vid, s.W, s.H, True) for _ in range(broi)]
        s.kapki, s.gore = [], []
        if vid == "oblaci":
            s.chastici = []
            s.gore = [Oblak(s.W, s.H, False, True) for _ in range(int(7 * max(0.5, sila)))]
        elif vid == "slance":
            s.chastici = []
            s.gore = [Slance(s.W, s.H), Oblak(s.W, s.H, False, True), Oblak(s.W, s.H, False, True)]
        elif vid == "burya":
            s.chastici = [Chastica("dazhd", s.W, s.H, True) for _ in range(200)]
            s.gore = [Oblak(s.W, s.H, True, True) for _ in range(9)] + [Svetkavica(s.W, s.H)]
        if vid in ("dazhd", "burya"):
            ostar_tapet(s.W, s.H)
            s.kapki = [Kapka(s.W, s.H, True) for _ in range(int((110 if vid == "burya" else 170) * max(0.5, sila)))]
        s.show_all(); s.prozrachen()
        if s.tajmer: GLib.source_remove(s.tajmer)
        s.tajmer = GLib.timeout_add(200 if vid == "magla" else int(1000 / FPS), s.kadar)
        return True

    def kadar(s):
        s.t += 1 / FPS
        for c in s.chastici: c.stapka(s.t)
        for k in s.kapki: k.stapka(1 / FPS)
        for g in s.gore: g.stapka(s.t)
        s.queue_draw()
        return True

    def risuvai(s, w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        if s.vid == "magla":
            mal = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.W // 4, s.H // 4)
            mc = cairo.Context(mal)
            for c in s.chastici: c.risuvai(mc)
            cr.scale(4, 4); cr.set_source_surface(mal, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_BILINEAR); cr.paint()
            return
        for c in s.chastici: c.risuvai(cr)
        for g in s.gore: g.risuvai(cr)
        for k in s.kapki: k.risuvai(cr)


Plot()
Gtk.main()
