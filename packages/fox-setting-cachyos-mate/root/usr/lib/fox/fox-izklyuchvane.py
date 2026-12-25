#!/usr/bin/env python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Mate-Fox: падащо меню „Изключване“ под бутона горе вдясно в панела.
import subprocess, gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib

SM = ['dbus-send', '--session', '--type=method_call', '--dest=org.gnome.SessionManager',
      '/org/gnome/SessionManager']
DEISTVIYA = [
    ('Приспиване',   'system-suspend-symbolic',  ['systemctl', 'suspend']),
    ('Рестартиране', 'system-reboot-symbolic',   SM + ['org.gnome.SessionManager.RequestReboot']),
    ('Изход',        'system-log-out-symbolic',  ['mate-session-save', '--logout']),
    ('Изключване',   'system-shutdown-symbolic', SM + ['org.gnome.SessionManager.RequestShutdown']),
]

def pusni(_mi, kom):
    subprocess.Popen(kom)
    Gtk.main_quit()

def main():
    # Само едно копие: второ щракане затваря менюто.
    css = Gtk.CssProvider()
    css.load_from_data(b"""
    .fox-izkl menuitem { padding: 10px 12px 10px 16px; }
    .fox-izkl label { font-size: 10pt; }
    .fox-izkl, .fox-izkl menuitem { min-width: 0; }
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    menu = Gtk.Menu()
    menu.get_style_context().add_class("fox-izkl")
    menu.set_reserve_toggle_size(False)
    for ime, ikona, kom in DEISTVIYA:
        mi = Gtk.MenuItem()
        box = Gtk.Box(spacing=14)
        img = Gtk.Image.new_from_icon_name(ikona, Gtk.IconSize.LARGE_TOOLBAR)
        img.set_pixel_size(20)
        box.pack_start(img, False, False, 0)
        box.pack_start(Gtk.Label(label=ime, xalign=0), False, False, 0)
        mi.add(box)
        mi.connect('activate', pusni, kom)
        menu.append(mi)
    menu.show_all()
    menu.connect('deactivate', lambda *_: GLib.idle_add(Gtk.main_quit))

    # невидим прозорец-котва под бутона
    ekran = Gdk.Screen.get_default()
    shir = ekran.get_width()
    kotva = Gtk.Window(type=Gtk.WindowType.POPUP)
    kotva.set_default_size(1, 1)
    kotva.move(shir - 1, 0)
    kotva.set_opacity(0)
    kotva.show()

    def pokazhi():
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = 0, 26, 1, 1
        menu.popup_at_rect(kotva.get_window(), rect,
                           Gdk.Gravity.NORTH_EAST, Gdk.Gravity.NORTH_EAST, None)
        return False
    GLib.timeout_add(50, pokazhi)
    Gtk.main()

if __name__ == '__main__':
    main()
