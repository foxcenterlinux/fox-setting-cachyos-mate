#!/usr/bin/python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Mate-Fox: процесор и памет — живи линии. Отваря се от иконката в дока; второ щракване, Esc или клик встрани го затварят.
import os, sys, signal, math, gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo

LOCK = os.path.join(GLib.get_user_runtime_dir(), "fox-monitor.pid")
try:                                   # второ щракване — затваря отвореното
    pid = int(open(LOCK).read())
    os.kill(pid, signal.SIGTERM); sys.exit(0)
except Exception:
    pass
open(LOCK, "w").write(str(os.getpid()))

W, H = 560, 315                        # 16:9
N = 120                                # точки история (60 секунди по 0,5 с)
BUKVI, CIFRI = "C059", "URW Gothic"
ORANZH = (1.0, 0.53, 0.13)
SIN = (0.24, 0.67, 1.0)

def cpu_proby():
    a = open("/proc/stat").readline().split()[1:]
    a = list(map(int, a)); idle = a[3] + a[4]
    return sum(a), idle

def pamet():
    d = {}
    for l in open("/proc/meminfo"):
        k, v = l.split(":"); d[k] = int(v.split()[0])
    total = d["MemTotal"]; used = total - d["MemAvailable"]
    return used / 1048576, total / 1048576

def jadra():
    return os.cpu_count() or 1

def tekst(cr, x, y, markup, px, rgb=(1, 1, 1), align=0):
    L = PangoCairo.create_layout(cr)
    fd = Pango.FontDescription.from_string(BUKVI); fd.set_absolute_size(px * Pango.SCALE)
    L.set_font_description(fd); L.set_markup(markup, -1)
    _, lg = L.get_pixel_extents()
    xx = x - lg.width if align == 2 else x - lg.width / 2 if align == 1 else x
    cr.set_source_rgba(0, 0, 0, 0.6); cr.move_to(xx + 1, y + 1.5); PangoCairo.show_layout(cr, L)
    cr.set_source_rgb(*rgb); cr.move_to(xx, y); PangoCairo.show_layout(cr, L)

def ch(s, bold=False):                 # числата URW Gothic
    return '<span font_family="%s"%s>%s</span>' % (CIFRI, ' weight="600"' if bold else "", s)

def b(s, bold=True):                   # буквите C059
    return '<span font_family="%s"%s>%s</span>' % (BUKVI, ' weight="bold"' if bold else "", s)

class Monitor(Gtk.Window):
    def __init__(self):
        super().__init__(title="Процесор и памет")
        self.set_decorated(False); self.set_keep_above(True); self.set_skip_taskbar_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG); self.set_app_paintable(True)
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        self.set_default_size(W, H); self.set_size_request(W, H); self.set_resizable(False)
        # над иконката в дока
        disp = Gdk.Display.get_default(); mon = disp.get_primary_monitor() or disp.get_monitor(0)
        g = mon.get_geometry()
        try:
            _, px, _py = disp.get_default_seat().get_pointer().get_position()[0:3]
        except Exception:
            px = g.x + g.width // 2
        x = max(g.x + 12, min(px - W // 2, g.x + g.width - W - 12))
        self.move(x, g.y + g.height - 125 - H)

        self.prev = cpu_proby(); self.used, self.total = pamet()
        self.cpu = [0.0] * N; self.ram = [100.0 * self.used / self.total] * N
        self.da = Gtk.DrawingArea(); self.da.connect("draw", self.risuvai); self.add(self.da)
        self.connect("key-press-event", lambda w, e: e.keyval == Gdk.KEY_Escape and self.zatvori())
        self.connect("focus-out-event", lambda *a: self.zatvori())
        self.connect("destroy", lambda *a: self.zatvori())
        GLib.timeout_add(500, self.tik); self.tik()

    def zatvori(self):
        try: os.remove(LOCK)
        except Exception: pass
        Gtk.main_quit(); return False

    def tik(self):
        t, i = cpu_proby(); dt, di = t - self.prev[0], i - self.prev[1]; self.prev = (t, i)
        c = 0.0 if dt <= 0 else max(0.0, min(100.0, 100.0 * (dt - di) / dt))
        self.used, self.total = pamet()
        self.cpu = self.cpu[1:] + [c]; self.ram = self.ram[1:] + [100.0 * self.used / self.total]
        self.da.queue_draw(); return True

    def okrugl(self, cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.close_path()

    def grafika(self, cr, x, y, w, h, dannii, rgb):
        # фина мрежа
        cr.set_line_width(1); cr.set_source_rgba(1, 1, 1, 0.07)
        for k in range(1, 4):
            yy = y + h * k / 4 + 0.5; cr.move_to(x, yy); cr.line_to(x + w, yy)
        cr.stroke()
        st = w / (N - 1)
        pts = [(x + k * st, y + h - h * v / 100.0) for k, v in enumerate(dannii)]
        # плавна линия
        def put():
            cr.move_to(*pts[0])
            for k in range(1, len(pts)):
                x0, y0 = pts[k - 1]; x1, y1 = pts[k]; mx = (x0 + x1) / 2
                cr.curve_to(mx, y0, mx, y1, x1, y1)
        # запълване с преливка
        put(); cr.line_to(x + w, y + h); cr.line_to(x, y + h); cr.close_path()
        import cairo
        gr = cairo.LinearGradient(0, y, 0, y + h)
        gr.add_color_stop_rgba(0, *rgb, 0.45); gr.add_color_stop_rgba(1, *rgb, 0.02)
        cr.set_source(gr); cr.fill()
        # светеща линия
        put(); cr.set_source_rgba(*rgb, 0.25); cr.set_line_width(6); cr.stroke()
        put(); cr.set_source_rgba(*rgb, 1); cr.set_line_width(2); cr.stroke()
        # точка в края
        ex, ey = pts[-1]; cr.arc(ex, ey, 3.5, 0, 2 * math.pi); cr.set_source_rgb(*rgb); cr.fill()

    def risuvai(self, w, cr):
        cr.set_operator(1)  # SOURCE
        cr.set_source_rgba(0, 0, 0, 0); cr.paint(); cr.set_operator(2)  # OVER
        self.okrugl(cr, 0.5, 0.5, W - 1, H - 1, 12)
        cr.set_source_rgba(19 / 255, 34 / 255, 52 / 255, 0.70); cr.fill()

        m, gw = 20, W - 40
        gh = 88
        # процесор
        c = self.cpu[-1]
        tekst(cr, m, 14, b("Процесор"), 14)
        tekst(cr, W - m, 10, ch("%.0f" % c, True) + ch(" %"), 21, ORANZH, 2)
        tekst(cr, m, 35, b("ядра ", False) + ch(str(jadra())), 10.5, (0.74, 0.85, 0.98))
        self.grafika(cr, m, 56, gw, gh, self.cpu, ORANZH)
        # памет
        y2 = 56 + gh + 16
        tekst(cr, m, y2, b("Памет"), 14)
        tekst(cr, W - m, y2 - 4, ch("%.1f" % self.used, True) + ch(" / %.1f " % self.total) + b("GB", False), 18, SIN, 2)
        tekst(cr, m, y2 + 21, b("заета ", False) + ch("%.0f %%" % self.ram[-1]), 10.5, (0.74, 0.85, 0.98))
        self.grafika(cr, m, y2 + 42, gw, gh - 16, self.ram, SIN)
        return False

Monitor().show_all()
Gtk.main()
