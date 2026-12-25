#!/usr/bin/python3
# Mate-Fox — екранът при влизане: тапетът с лисицата и бяла линия под „MATE FOX“,
# която се пълни, докато се заредят всички автоматични програми. После плавно изчезва.
# Отгоре е над всичко (без рамка, без фокус), затова прескачанията отдолу не се виждат.
import os, time, subprocess, glob, gi
gi.require_version("Gtk", "3.0"); gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf, Wnck, Gio

TAPET = "/usr/share/backgrounds/mate-fox/mate-fox.png"
NAI_MNOGO = 25          # секунди — след толкова изчезва, каквото и да става
# линията — под надписа „MATE FOX“ на тапета (тапетът е 1920×1080)
LX, LY, LW = 958, 866, 240

START = time.time()


def ima_proces(ime, celo=False):
    a = ["pgrep", "-f" if celo else "-x", ime]
    return subprocess.run(a, stdout=subprocess.DEVNULL).returncode == 0


def panel_gotov():
    for p in glob.glob("/proc/[0-9]*/comm"):
        try:
            if open(p).read().strip() == "mate-panel":
                env = open(p.replace("comm", "environ"), "rb").read()
                if b"libbg-praznitsi" in env:
                    return True
        except OSError:
            pass
    return False


def dbus_ime(ime):
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        r = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                          "NameHasOwner", GLib.Variant("(s)", (ime,)), None, 0, 500, None)
        return r.unpack()[0]
    except Exception:
        return False


def prozorci():
    s = Wnck.Screen.get_default(); s.force_update()
    return [(w.get_name() or "", (w.get_class_group_name() or ""), w.is_minimized()) for w in s.get_windows()]


def svito(ime, skript):
    """Прозорецът на програмата вече е свит (плюс 2 с, ако се покаже още веднъж при зареждане)."""
    if any(ime.lower() in (n + c).lower() and m for n, c, m in prozorci()):
        t = SVITI.setdefault(ime, time.time())
        return time.time() - t > 2
    SVITI.pop(ime, None)
    return False


SVITI = {}


def avtomatichni():
    """Какво трябва да е готово — само програмите, които наистина се пускат при влизане."""
    A = os.path.expanduser("~/.config/autostart")
    vkl = lambda f: os.path.exists(f"{A}/{f}") and "Hidden=true" not in open(f"{A}/{f}").read() \
        and "X-MATE-Autostart-enabled=false" not in open(f"{A}/{f}").read()
    p = [("Ефекти", lambda: ima_proces("compiz")),
         ("Панел", panel_gotov),
         ("Док", lambda: any("cairo-dock" in (n + c).lower() for n, c, m in prozorci())),
         ("Часовник", lambda: ima_proces("conky"))]
    return p


def pazach_efekti():
    """Ако при влизане са тръгнали и picom, и Compiz, Compiz спира да рисува и екранът замръзва.
    Махаме picom и рестартираме Compiz — само в този случай."""
    try:
        sp = lambda n: subprocess.run(["pgrep", "-x", n], capture_output=True).returncode == 0
        greshka = False
        try:
            with open(os.path.expanduser("~/.xsession-errors"), errors="ignore") as f:
                greshka = "Another composite manager" in f.read()
        except Exception:
            pass
        if sp("compiz") and (sp("picom") or greshka):
            subprocess.run(["pkill", "-x", "picom"])
            subprocess.Popen(["setsid", "compiz", "--replace", "ccp"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    except Exception:
        pass


def fokus_na_plota():
    try:
        s = Wnck.Screen.get_default(); s.force_update()
        akt = s.get_active_window()
        if akt is None or akt.is_minimized():
            for w in s.get_windows():
                if w.get_window_type() == Wnck.WindowType.DESKTOP:
                    w.activate(int(time.time())); break
    except Exception:
        pass


class Ekran(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)
        scr = self.get_screen()
        self.set_app_paintable(True)      # плътен прозорец (без прозрачност) — не мига, когато Compiz тръгва
        self.W, self.H = scr.get_width(), scr.get_height()
        self.move(0, 0); self.set_default_size(self.W, self.H)
        try:
            self.pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(TAPET, self.W, self.H, False)
        except Exception:
            self.pb = None
        self.k = self.W / 1920
        self.provereni = avtomatichni()
        self.gotovi = set()
        self.cel = 0.0        # докъде трябва да стигне линията
        self.vidima = 0.0     # докъде е стигнала (догонва плавно)
        self.krai = None
        self.connect("draw", self.risuvai)
        GLib.timeout_add(400, self.proveri)
        GLib.timeout_add(16, self.animacia)
        self.show_all()

    def proveri(self):
        for ime, f in self.provereni:
            if ime not in self.gotovi:
                try:
                    if f():
                        self.gotovi.add(ime)
                        with open(os.path.expanduser("~/.cache/fox-zarezhdane.log"), "a") as lg:
                            lg.write(f"{time.strftime('%T')} +{time.time() - START:5.1f}s {ime}\n")
                except Exception:
                    pass
        # програмите след VPN-а: ако някоя не тръгне до 40 с след него, не я чакаме
        if "VPN" in self.gotovi:
            if not hasattr(self, "vpn_t"): self.vpn_t = time.time()
            if time.time() - self.vpn_t > 40:
                self.gotovi.update(i for i, _ in self.provereni)
        n = len(self.provereni) or 1
        izminalo = time.time() - START
        self.cel = max(self.cel, len(self.gotovi) / n * 0.97)
        if len(self.gotovi) == n or izminalo > NAI_MNOGO:
            self.cel = 1.0
            return False
        return True

    def animacia(self):
        self.vidima += (self.cel - self.vidima) * 0.06 + (0.0008 if self.vidima < self.cel else 0)
        self.vidima = min(self.vidima, self.cel)
        if self.cel >= 1.0 and self.vidima > 0.995:
            if self.krai is None:
                self.krai = time.time()
            t = time.time() - self.krai
            if t > 0.4:                                   # кратко задържане на пълната линия, после изчезва плавно
                op = max(0.0, 1 - (t - 0.4) / 0.7)
                self.set_opacity(op)
                if op <= 0:
                    fokus_na_plota()
                    pazach_efekti()
                    Gtk.main_quit(); return False
        self.queue_draw()
        return True

    def risuvai(self, w, cr):
        if self.pb:
            Gdk.cairo_set_source_pixbuf(cr, self.pb, 0, 0); cr.paint()
        else:
            cr.set_source_rgb(0.04, 0.09, 0.14); cr.paint()
        k = self.k
        x0, y, w_ = (LX - LW / 2) * k, LY * k, LW * k
        cr.set_line_cap(1)                                # заоблени краища
        cr.set_line_width(2.5 * k)
        cr.set_source_rgba(1, 1, 1, 0.16); cr.move_to(x0, y); cr.line_to(x0 + w_, y); cr.stroke()
        if self.vidima > 0.002:
            for sh, a in ((7, 0.10), (4, 0.18)):          # мек ореол
                cr.set_line_width(sh * k); cr.set_source_rgba(1, 1, 1, a)
                cr.move_to(x0, y); cr.line_to(x0 + w_ * self.vidima, y); cr.stroke()
            cr.set_line_width(2.5 * k); cr.set_source_rgba(1, 1, 1, 0.95)
            cr.move_to(x0, y); cr.line_to(x0 + w_ * self.vidima, y); cr.stroke()


if __name__ == "__main__":
    Ekran()
    Gtk.main()
