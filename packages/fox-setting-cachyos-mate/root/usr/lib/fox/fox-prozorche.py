#!/usr/bin/python3
import os as _o, sys as _s
_l = _o.environ.get("LC_ALL") or _o.environ.get("LC_MESSAGES") or _o.environ.get("LANG") or ""
if __name__ == "__main__" and not _l.startswith("bg"): _o.execv(_s.executable, [_s.executable, "/usr/lib/fox/en/" + _o.path.basename(__file__)] + _s.argv[1:])
# Красиво прозорче в стила на Mate-Fox. Изход 0 = „Сега“, 1 = „По-нататък“.
# Употреба: fox-prozorche.py "Заглавие" "Текст" [--greshka]
import sys, os, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk
Gtk.Window.set_default_icon_name("preferences-desktop-theme")

zaglavie = sys.argv[1] if len(sys.argv) > 1 else "Обновления"
tekst = sys.argv[2] if len(sys.argv) > 2 else "Има нови обновления."
greshka = "--greshka" in sys.argv
samo_dobre = greshka or "--dobre" in sys.argv
# --butoni "Ляв|Десен" --ikona име: свои надписи; ляв = 1, десен = 0, Esc = 2
butoni = sys.argv[sys.argv.index("--butoni") + 1].split("|") if "--butoni" in sys.argv else None
ikona_ime = sys.argv[sys.argv.index("--ikona") + 1] if "--ikona" in sys.argv else None

CSS = b"""
window.background, window decoration { background-color: transparent; border: none; box-shadow: none; margin: 0; }
#kutia { background-color: transparent; border: none; }
#zaglavie { font-weight: bold; font-size: 15pt; }
#kutia button, #kutia button:hover, #kutia button:active, #kutia button:backdrop {
  min-height: 0; padding: 8px 0; min-width: 165px;
  background-color: transparent; background-image: none; border: none; box-shadow: none; }
#kutia label, #kutia label:backdrop { color: #ffffff;
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.95), 0 0 2px rgba(0, 0, 0, 0.9); }
#kutia button label { font-weight: bold; font-size: 12pt; }
#kutia button:hover label { color: #8dbff8; }
"""

try:
    _vid = open(os.path.expanduser("~/.config/fox-vid/vid")).read().strip()
except Exception:
    _vid = "bez-fon"
if _vid != "bez-fon":   # вид „с фон“: стъклото на темата, без синия кант
    CSS = b"""
window.background, window decoration { background-color: transparent; border: none; box-shadow: none; margin: 0; }
#kutia { background-color: rgba(19, 34, 52, 0.70); border: none; border-radius: 12px; padding: 22px; }
#zaglavie { font-weight: bold; font-size: 15pt; }
#kutia button { min-height: 0; padding: 8px 0; min-width: 165px; border: 1px solid #1f74e0; }
#kutia label, #kutia label:backdrop { color: #ffffff; }
#kutia button:backdrop { border: 1px solid #1f74e0; color: #ffffff; background-color: #1b3048; }
"""

class Prozorche(Gtk.Window):
    def __init__(self):
        super().__init__(title=zaglavie)
        self.rezultat = 1
        self.set_decorated(False); self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER); self.set_resizable(False)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG); self.set_app_paintable(True)
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        p = Gtk.CssProvider(); p.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 800)

        kutia = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, name="kutia")
        kutia.set_border_width(0)
        ikona = Gtk.Image.new_from_icon_name(ikona_ime or ("dialog-error" if greshka else "cachy-update-blue"), Gtk.IconSize.DIALOG)
        ikona.set_pixel_size(44); ikona.set_margin_top(14)
        z = Gtk.Label(label=zaglavie, name="zaglavie")
        t = Gtk.Label(name="tekst"); t.set_markup(tekst); t.set_justify(Gtk.Justification.CENTER)
        for w in (ikona, z, t): kutia.pack_start(w, False, False, 0)

        red = Gtk.Box(spacing=18, homogeneous=True); red.set_halign(Gtk.Align.CENTER); red.set_margin_top(38)
        if samo_dobre:
            b = Gtk.Button(label="Добре"); b.connect("clicked", self.krai, 1); red.pack_start(b, False, False, 0)
        else:
            b1 = Gtk.Button(label=butoni[0] if butoni else "По-нататък"); b1.connect("clicked", self.krai, 1)
            b2 = Gtk.Button(label=butoni[1] if butoni else "Сега"); b2.connect("clicked", self.krai, 0)
            red.pack_start(b1, False, False, 0); red.pack_start(b2, False, False, 0)
        kutia.pack_start(red, False, False, 0)
        self.add(kutia)

        self.connect("key-press-event", lambda w, e: e.keyval == Gdk.KEY_Escape and self.krai(None, 2 if butoni else 1))
        self.connect("destroy", Gtk.main_quit)
        self.set_default_size(480, 270); self.set_size_request(480, 270)  # 16:9

    def krai(self, _b, kod):
        self.rezultat = kod; self.destroy()

w = Prozorche(); w.show_all(); w.present(); Gtk.main()
sys.exit(w.rezultat)
