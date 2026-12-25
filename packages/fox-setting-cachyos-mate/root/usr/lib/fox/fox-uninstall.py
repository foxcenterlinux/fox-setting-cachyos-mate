#!/usr/bin/env python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Fox — деинсталиране на програма. „fox-uninstall файл.desktop“ = една програма; без аргумент = списък с инсталираните.
import os, sys, subprocess, configparser, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf, Pango


class _Dlg(Gtk.MessageDialog):
    def __init__(self, *a, **k):
        k.setdefault("title", "Деинсталиране")
        super().__init__(*a, **k)
Gtk.MessageDialog = _Dlg

ROOT = "/usr/lib/fox/fox-uninstall-root"
CSS = b"""window, label, button { font-family: "C059"; }
.t { font-size: 17px; } .m { color: #8fb3d6; font-size: 13px; }
#go { background: #ff8720; color: #10192a; border: none; border-radius: 8px; padding: 6px 18px; }"""
HOME = os.path.expanduser("~")


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True).stdout
    except Exception:
        return ""


def protected():
    """MATE и основата на Fox не се махат — само се подобряват."""
    s = set(sh("pacman", "-Qgq", "mate", "mate-extra").split())
    s |= {"fox-desktop", "fox-center", "mate-panel", "caja", "marco", "pacman", "linux-cachyos", "linux-cachyos-lts",
          "base", "systemd", "glibc", "lightdm", "networkmanager", "compiz", "emerald-gtk3", "cairo-dock", "conky"}
    return s


BOOT = {"grub", "limine", "efibootmgr", "mkinitcpio", "dracut", "os-prober", "linux-cachyos", "linux-cachyos-lts",
        "linux-cachyos-headers", "linux-cachyos-lts-headers"}

OWN = {}
def owners():
    """кой пакет притежава всяка иконка — с една заявка към pacman (бързо)"""
    if not OWN:
        for l in sh("pacman", "-Ql").splitlines():
            if "/applications/" in l and l.endswith(".desktop"):
                k, _, f = l.partition(" "); OWN[f] = k
        OWN[""] = ""
    return OWN


def info(path):
    """→ (име, иконка, вид, ид) — вид: pac / flat / file"""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(path, encoding="utf-8")
        e = cp["Desktop Entry"]
        name = e.get("Name[bg]") or e.get("Name") or os.path.basename(path)
        icon = e.get("Icon", "application-x-executable")
        execl = e.get("Exec", "")
    except Exception:
        name, icon, execl = os.path.basename(path), "application-x-executable", ""
    real = os.path.realpath(path)
    if "/flatpak/" in real or "flatpak run" in execl:
        fid = os.path.basename(real)[:-8] if real.endswith(".desktop") else ""
        if "flatpak run" in execl:
            fid = [w for w in execl.split() if "." in w and not w.startswith("-")][0]
        return name, icon, "flat", fid
    own = owners().get(real) or (sh("pacman", "-Qoq", real).strip().split() or [None])[0] if not OWN else owners().get(real)
    if own:
        return name, icon, "pac", own
    return name, icon, "file", path      # иконка без пакет (уеб приложение, ръчно направена)


def ask(parent, name, kind, ident):
    if kind == "pac" and ident in protected():
        d = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK,
                              text=f"„{name}“ е част от системата")
        d.format_secondary_text("Оригиналните части на MATE и Mate-Fox не се махат.")
        d.run(); d.destroy(); return False
    extra = ""
    if kind == "pac":
        out = sh("pacman", "-Rsp", "--print-format", "%n", ident).split()
        dep = [x for x in out if x != ident and x not in BOOT]
        if not out:
            why = subprocess.run(["pacman", "-Qi", ident], capture_output=True, text=True, env=dict(os.environ, LC_ALL="C")).stdout
            req = [l.split(":", 1)[1].strip() for l in why.splitlines() if l.startswith("Required By") and "None" not in l]
            d = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.INFO, buttons=Gtk.ButtonsType.OK,
                                  text=f"„{name}“ не може да се махне сама")
            d.format_secondary_text("Нужна е на: " + (req[0] if req else "друга програма"))
            d.run(); d.destroy(); return False
        if dep:
            extra = "\nЗаедно с нея отиват и помощните пакети, които никой друг не ползва: " + ", ".join(dep[:12]) + (" …" if len(dep) > 12 else "")
    what = {"pac": f"пакет {ident}", "flat": f"Flathub · {ident}", "file": "само иконката (няма пакет)"}[kind]
    d = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.NONE,
                          text=f"Да махна ли „{name}“?")
    d.format_secondary_text(what + extra + "\nНастройките ти в личната папка остават.")
    d.add_button("Отказ", Gtk.ResponseType.CANCEL)
    b = d.add_button("Деинсталирай", Gtk.ResponseType.OK); b.set_name("go")
    r = d.run(); d.destroy()
    if r != Gtk.ResponseType.OK:
        return False
    if kind == "file":
        try:
            os.remove(ident); return True
        except OSError:
            pass
    p = subprocess.run(["pkexec", ROOT, kind, ident], capture_output=True, text=True)
    ok = p.returncode == 0
    m = Gtk.MessageDialog(transient_for=parent, modal=True, message_type=Gtk.MessageType.INFO if ok else Gtk.MessageType.ERROR,
                          buttons=Gtk.ButtonsType.OK, text=f"„{name}“ е махната" if ok else "Не стана")
    if not ok:
        m.format_secondary_text((p.stdout + p.stderr).strip()[-600:] or "Паролата не беше въведена.")
    m.run(); m.destroy()
    return ok


def desktops():
    seen, out = set(), []
    dirs = [os.path.join(HOME, ".local/share/applications"), "/usr/local/share/applications", "/usr/share/applications",
            os.path.join(HOME, ".local/share/flatpak/exports/share/applications"), "/var/lib/flatpak/exports/share/applications"]
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".desktop") or f in seen:
                continue
            p = os.path.join(d, f)
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(p, encoding="utf-8"); e = cp["Desktop Entry"]
            except Exception:
                continue
            if e.get("NoDisplay", "").lower() == "true" or e.get("Hidden", "").lower() == "true" or e.get("Type") != "Application":
                continue
            seen.add(f); out.append(p)
    return out


class ListWin(Gtk.Window):
    def __init__(self):
        super().__init__(title="Инсталирани програми")
        self.set_default_size(620, 720); self.set_icon_name("fox-center")
        self.connect("destroy", Gtk.main_quit)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=14); self.add(box)
        self.q = Gtk.SearchEntry(placeholder_text="Търси"); box.pack_start(self.q, False, False, 0)
        sw = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); box.pack_start(sw, True, True, 0)
        self.lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE); sw.add(self.lb)
        self.q.connect("search-changed", lambda *_: self.lb.invalidate_filter())
        self.lb.set_filter_func(lambda row: self.q.get_text().lower() in row.key)
        self.fill()

    def fill(self):
        for c in self.lb.get_children():
            self.lb.remove(c)
        prot = protected()
        for name, icon, kind, ident in sorted((info(p) for p in desktops()), key=lambda x: x[0].lower()):
            if kind == "pac" and ident in prot:
                continue
            row = Gtk.ListBoxRow(); row.key = (name + " " + ident).lower()
            h = Gtk.Box(spacing=10, margin=4)
            if icon.startswith("/"):
                try:
                    im = Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(icon, 32, 32, True))
                except Exception:
                    im = Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.DND)
            else:
                im = Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.DND)
            im.set_pixel_size(32); h.pack_start(im, False, False, 0)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            a = Gtk.Label(label=name, xalign=0, ellipsize=Pango.EllipsizeMode.END); a.get_style_context().add_class("t")
            b = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, label={"pac": ident, "flat": "Flathub", "file": "иконка без пакет"}[kind], xalign=0); b.get_style_context().add_class("m")
            v.pack_start(a, False, False, 0); v.pack_start(b, False, False, 0); h.pack_start(v, True, True, 0)
            bt = Gtk.Button(label="Махни", valign=Gtk.Align.CENTER); bt.set_name("go"); bt.connect("clicked", self.rm, name, kind, ident)
            h.pack_end(bt, False, False, 6)
            row.add(h); self.lb.add(row)
        self.lb.show_all()

    def rm(self, _b, name, kind, ident):
        if ask(self, name, kind, ident):
            self.fill()


if __name__ == "__main__":
    pr = Gtk.CssProvider(); pr.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), pr, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if len(sys.argv) > 1:
        n, i, k, idt = info(sys.argv[1])
        ask(None, n, k, idt)
    else:
        owners(); ListWin().show_all(); Gtk.main()
