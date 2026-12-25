#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fox Folders — оцветяване на папки в стила на Mate-Fox.

  fox-folders.py [папки...]   прозорец: икона + цвят + емблеми, на живо
  fox-folders.py --restore    веднъж: връща изчезнали икони/емблеми
  fox-folders.py --daemon     при вход: връща ги и проверява на всеки 10 мин

Всичко избрано се пази в ~/.local/share/fox-center/folder-colors.json,
а готовите икони — в ~/.local/share/fox-center/folder-icons (не в кеша,
който почистващите програми трият). Затова цветовете вече не изчезват,
а ако нещо ги изтрие — пазачът ги връща сам.
"""
import os, sys, json, time, subprocess, re

HOME = os.path.expanduser("~")
KORA = "/usr/share/icons/kora/places/scalable"
EMBL = "/usr/share/icons/kora/emblems/scalable"
STORE = os.path.join(HOME, ".local/share/fox-center/folder-icons")
REG = os.path.join(HOME, ".local/share/fox-center/folder-colors.json")
os.makedirs(STORE, exist_ok=True)

sys.path.insert(0, "/usr/lib/fox")
from fox_colorize import colorize  # noqa: E402

ICONS = [
    ("", "Colour only"),
    ("folder-documents", "Documents"), ("folder-text", "Texts"), ("folder-txt", "Notes"),
    ("folder-books", "Books"), ("folder-pictures", "Photos"), ("folder-image-people", "People and family"),
    ("folder-images", "Pictures"), ("folder-music", "Music"), ("folder-sound", "Sound"),
    ("folder-videos", "Video"), ("folder-video-alt", "Films"), ("folder-download", "Downloads"),
    ("folder-projects", "Projects"), ("folder-development", "Development"), ("folder-script", "Scripts"),
    ("folder-html", "Web"), ("folder-java", "Java"), ("folder-go", "Go"),
    ("folder-templates", "Templates"), ("folder-public", "Public"), ("folder-publicshare", "Shared"),
    ("folder-home", "Home"), ("folder-favorites", "Favourites"), ("folder-bookmark", "Bookmark"),
    ("folder-important", "Important"), ("folder-recent", "Recent"), ("folder-temp", "Temporary"),
    ("folder-backup", "Backups"), ("folder-locked", "Locked"), ("folder-unlocked", "Unlocked"),
    ("folder-private", "Private"), ("folder-encrypted", "Encrypted"), ("folder-tar", "Archives"),
    ("folder-cd", "Discs and ISO"), ("folder-print", "Printing"), ("folder-3dprint", "3D printing"),
    ("folder-games", "Games"), ("folder-steam", "Steam"), ("folder-wine", "Wine and Windows"),
    ("folder-vbox", "Virtual machines"), ("folder-android", "Android"), ("folder-linux", "Linux"),
    ("folder-system", "System"), ("folder-root", "Root"), ("folder-applications", "Programs"),
    ("folder-arduino", "Electronics"), ("folder-mail", "Mail"), ("folder-mail-cloud", "Cloud mail"),
    ("folder-cloud", "Cloud"), ("folder-onedrive", "OneDrive"), ("folder-dropbox", "Dropbox"),
    ("folder-google-drive", "Google Drive"), ("folder-mega", "MEGA"), ("folder-nextcloud", "Nextcloud"),
    ("folder-owncloud", "ownCloud"), ("folder-pcloud", "pCloud"), ("folder-yandex-disk", "Yandex Disk"),
    ("folder-sync", "Sync"), ("folder-syncthing", "Syncthing"), ("folder-network", "Network"),
    ("folder-remote", "Remote"), ("folder-remote-smb", "Network drive"), ("folder-remote-ssh", "SSH server"),
    ("folder-remote-ftp", "FTP"), ("folder-git", "Git"), ("folder-github", "GitHub"),
    ("folder-gitlab", "GitLab"), ("folder-torrent", "Torrents"), ("folder-saved-search", "Search"),
    ("folder-activities", "Activities"), ("folder-visiting", "Guests"),
]

COLORS = [
    ("", "Original colours"),
    ("#ff8720", "Fox orange"), ("#ef6c00", "Pumpkin"), ("#f4511e", "Dark orange"),
    ("#ff7043", "Coral"), ("#ffab91", "Peach"), ("#ffb300", "Amber"),
    ("#fdd835", "Yellow"), ("#fff176", "Lemon"), ("#c9a227", "Gold"),
    ("#c0ca33", "Lime"), ("#78f53c", "Frog green"), ("#8bc34a", "Apple"),
    ("#7cb342", "Light green"), ("#43a047", "Green"), ("#2e7d32", "Forest"),
    ("#827717", "Olive"), ("#00bfa5", "Turquoise"), ("#26a69a", "Mint"),
    ("#00897b", "Teal"), ("#00695c", "Petrol"), ("#00acc1", "Cyan"),
    ("#4fc3f7", "Sky"), ("#039be5", "Light blue"), ("#1e88e5", "Blue"),
    ("#0277bd", "Sea"), ("#0d47a1", "Midnight blue"), ("#1a237e", "Navy"),
    ("#3949ab", "Indigo"), ("#5e35b1", "Dark violet"), ("#9575cd", "Lavender"),
    ("#8e24aa", "Violet"), ("#6a1b9a", "Plum"), ("#d81b60", "Magenta"),
    ("#ec407a", "Pink"), ("#ad1457", "Cherry"), ("#e53935", "Red"),
    ("#7b1a1a", "Burgundy"), ("#6d4c41", "Brown"), ("#4e342e", "Chocolate"),
    ("#d7b98e", "Sand"), ("#b0bec5", "Silver"), ("#757575", "Grey"),
    ("#546e7a", "Blue grey"), ("#37474f", "Graphite"), ("#212121", "Black"),
    ("CUSTOM", "Other colour…"),
]

EMBLEMS = [
    ("favorite", "Favourite"), ("important", "Important"), ("default", "Done"), ("checked", "Checked"),
    ("new", "New"), ("added", "Added"), ("question", "Question"), ("information", "Information"),
    ("error", "Error"), ("pause", "Paused"), ("locked", "Locked"), ("encrypted-locked", "Encrypted"),
    ("readonly", "Read only"), ("personal", "Private"), ("people", "People"), ("mail", "Mail"),
    ("photos", "Photos"), ("documents", "Documents"), ("downloads", "Downloads"), ("package", "Package"),
    ("link", "Link"), ("mounted", "Device"),
]


def load_reg():
    try:
        with open(REG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_reg(reg):
    tmp = REG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
    os.replace(tmp, REG)


def fox_stil():
    """Темата с иконите е нашата (FoxRelef…) — папките се рисуват в нашия стъклен стил."""
    try:
        t = subprocess.run(["gsettings", "get", "org.mate.interface", "icon-theme"],
                           capture_output=True, text=True, timeout=5).stdout
        return False   # папките — старите (Kora); стъклените не са включени
    except Exception:
        return False


def fox_png(icon, color):
    out = os.path.join(STORE, "fox-%s-%s.png" % (icon or "folder", (color or "#nosht").lstrip("#").lower()))
    if not os.path.exists(out):
        from fox_papka import papka
        from fox_znaci import ZNACI, RODNI, cvetove
        g1, g2, s1, s2 = cvetove(color or RODNI.get(icon or "folder", ""))
        papka(znak=ZNACI.get(icon or "folder"), grab_c=(g1, g2), staklo=(s1, s2), prozr=0.8).save(out)
    return out


def icon_svg(icon, color):
    """Път до готовата икона за (икона, цвят) — създава я, ако липсва."""
    if fox_stil():
        return fox_png(icon, color) if (icon or color) else None
    base = os.path.join(KORA, (icon or "folder-blue") + ".svg")
    if not color:
        return base if icon else None
    out = os.path.join(STORE, f"{icon or 'folder'}-{color.lstrip('#').lower()}.svg")
    if not os.path.exists(out):
        with open(base, encoding="utf-8") as f:
            svg = f.read()
        with open(out, "w", encoding="utf-8") as f:
            f.write(colorize(svg, color))
    return out


def gio_get(path):
    try:
        t = subprocess.run(["gio", "info", "-a", "metadata::custom-icon,metadata::emblems", path],
                           capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return None, []
    ic = re.search(r"metadata::custom-icon: (.*)", t)
    em = re.search(r"metadata::emblems: \[(.*)\]", t)
    return (ic.group(1).strip() if ic else None,
            [e.strip() for e in em.group(1).split(",") if e.strip()] if em else [])


def apply(path, entry):
    """Записва иконата и емблемите на папката (само ако се различават)."""
    want = icon_svg(entry.get("icon", ""), entry.get("color", ""))
    want_uri = ("file://" + want) if want else None
    cur_ic, cur_em = gio_get(path)
    if want_uri != cur_ic:
        if want_uri:
            subprocess.run(["gio", "set", path, "metadata::custom-icon", want_uri])
        else:
            subprocess.run(["gio", "set", "-t", "unset", path, "metadata::custom-icon"])
    em = entry.get("emblems", [])
    if sorted(em) != sorted(cur_em):
        if em:
            subprocess.run(["gio", "set", "-t", "stringv", path, "metadata::emblems"] + em)
        else:
            subprocess.run(["gio", "set", "-t", "unset", path, "metadata::emblems"])
        try:
            os.utime(path)  # Caja опреснява емблемите при промяна на времето
        except Exception:
            pass


def parse_uri(uri):
    """Превръща стара custom-icon (вкл. от кеша) в (икона, цвят)."""
    p = uri.replace("file://", "")
    name = os.path.basename(p)[:-4] if p.endswith(".svg") else ""
    m = re.match(r"(.+)-([0-9a-fA-F]{6})$", name)
    if m:
        icon = m.group(1)
        return ("" if icon in ("folder", "folder-blue") else icon), "#" + m.group(2).lower()
    if os.path.dirname(p) == KORA:
        return name, ""
    return None, None


def migrate():
    """Първо пускане: прибира вече оцветените папки в регистъра."""
    reg = load_reg()
    for root, dirs, _ in os.walk(HOME):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if root.count(os.sep) - HOME.count(os.sep) >= 3:
            dirs[:] = []
        for d in dirs:
            p = os.path.join(root, d)
            if p in reg:
                continue
            ic, em = gio_get(p)
            if not ic and not em:
                continue
            icon, color = parse_uri(ic) if ic else ("", "")
            if icon is None:
                continue
            reg[p] = {"icon": icon, "color": color, "emblems": em}
    save_reg(reg)
    return reg


def restore():
    for p, e in load_reg().items():
        if os.path.isdir(p):
            try:
                apply(p, e)
            except Exception:
                pass


def run_gui(targets):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk, Gdk, GdkPixbuf
    Gtk.Window.set_default_icon_name("folder")

    CSS = b"""
    window.fox { background-color: rgba(13,24,37,0.94); border: 1px solid rgba(60,170,255,0.65); border-radius: 10px; }
    .fox * { font-family: "C059", serif; }
    .fox-title { color: #ff8720; font-size: 22px; font-weight: 600; }
    .fox-sub { color: #8ba0b3; font-size: 14px; }
    .fox-sec { color: #8ba0b3; font-size: 13px; font-weight: bold; letter-spacing: 1px; }
    .fox-name { color: #e8eef4; font-size: 15px; }
    flowbox, flowboxchild, scrolledwindow, viewport { background: transparent; }
    flowboxchild { padding: 0; border-radius: 10px; }
    .fox-cell { background: rgba(22,40,59,0.55); border: 1px solid rgba(60,84,107,0.5); border-radius: 10px; padding: 4px; }
    .fox-cell:hover { border-color: rgba(255,135,32,0.7); }
    .fox-cell.on { border: 2px solid #ff8720; background: rgba(255,135,32,0.12); }
    .fox-sw { border-radius: 16px; min-width: 30px; min-height: 30px; border: 2px solid rgba(255,255,255,0.15); }
    .fox-sw.on { border: 3px solid #ff8720; }
    .fox-sw:hover { border-color: rgba(255,135,32,0.8); }
    button.fox-btn { background: rgba(22,40,59,0.7); color: #e8eef4; border: 1px solid rgba(60,170,255,0.45); border-radius: 8px; padding: 6px 18px; font-size: 15px; }
    button.fox-btn:hover { border-color: #ff8720; }
    button.fox-ok { background-color: #ff8720; background-image: linear-gradient(to bottom, rgba(255,255,255,0.45), rgba(255,255,255,0.08) 45%, rgba(0,0,0,0.15)); color: #0e1b29; font-weight: bold; border: none; }
    button.fox-ok label { color: #0e1b29; }
    .fox-preview { background: rgba(22,40,59,0.45); border: 1px solid rgba(60,84,107,0.5); border-radius: 12px; padding: 12px; }
    """
    prov = Gtk.CssProvider()
    prov.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                             Gtk.STYLE_PROVIDER_PRIORITY_USER + 10)

    reg = load_reg()
    first = reg.get(targets[0], {})
    if not first:
        ic, em = gio_get(targets[0])
        icon, color = parse_uri(ic) if ic else ("", "")
        first = {"icon": icon or "", "color": color or "", "emblems": em}
    state = {"icon": first.get("icon", ""), "color": first.get("color", ""),
             "emblems": list(first.get("emblems", []))}
    if state["color"] and state["color"] not in {c for c, _ in COLORS}:
        COLORS.insert(-1, (state["color"], "Your colour"))

    def pix_from_svg(svg_text, size):
        loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
        loader.set_size(size, size)
        loader.write(svg_text.encode("utf-8"))
        loader.close()
        return loader.get_pixbuf()

    svg_cache = {}

    def base_svg(icon):
        if icon not in svg_cache:
            with open(os.path.join(KORA, (icon or "folder-blue") + ".svg"), encoding="utf-8") as f:
                svg_cache[icon] = f.read()
        return svg_cache[icon]

    def folder_pix(icon, color, size):
        s = base_svg(icon)
        if color:
            s = colorize(s, color)
        return pix_from_svg(s, size)

    def emblem_pix(name, size):
        p = os.path.join(EMBL, f"emblem-{name}.svg")
        if os.path.exists(p):
            return GdkPixbuf.Pixbuf.new_from_file_at_size(p, size, size)
        try:
            return Gtk.IconTheme.get_default().load_icon(f"emblem-{name}", size, 0)
        except Exception:
            return None

    win = Gtk.Window(title="Colour folder")
    win.get_style_context().add_class("fox")
    win.set_default_size(1040, 680)
    win.set_position(Gtk.WindowPosition.CENTER)
    win.set_decorated(False)
    scr = win.get_screen()
    if scr.get_rgba_visual() and scr.is_composited():
        win.set_visual(scr.get_rgba_visual())
    win.connect("destroy", Gtk.main_quit)
    win.connect("key-press-event", lambda w, e: (Gtk.main_quit() if e.keyval == Gdk.KEY_Escape else None))

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=18)
    win.add(outer)

    head = Gtk.EventBox()
    head.connect("button-press-event", lambda w, e: win.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time))
    hb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    t = Gtk.Label(label="Colour folder", xalign=0)
    t.get_style_context().add_class("fox-title")
    names = os.path.basename(targets[0]) + (f" and more {len(targets) - 1}" if len(targets) > 1 else "")
    st = Gtk.Label(label=names, xalign=0)
    st.get_style_context().add_class("fox-sub")
    hb.pack_start(t, False, False, 0)
    hb.pack_start(st, False, False, 0)
    head.add(hb)
    outer.pack_start(head, False, False, 0)

    body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
    outer.pack_start(body, True, True, 0)

    left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    left.get_style_context().add_class("fox-preview")
    left.set_size_request(230, -1)
    prev = Gtk.Image()
    prev_lbl = Gtk.Label()
    prev_lbl.get_style_context().add_class("fox-name")
    prev_lbl.set_line_wrap(True)
    prev_lbl.set_justify(Gtk.Justification.CENTER)
    left.pack_start(prev, False, False, 12)
    left.pack_start(prev_lbl, False, False, 0)
    body.pack_start(left, False, False, 0)

    def label_of(lst, key):
        return next((n for k, n in lst if k == key), key)

    def update_preview():
        pb = folder_pix(state["icon"], state["color"], 160).copy()
        spots = [(110, 110), (110, 4), (4, 110)]
        for (x, y), em in zip(spots, state["emblems"][:3]):
            ep = emblem_pix(em, 46)
            if ep:
                ep.composite(pb, x, y, 46, 46, x, y, 1, 1, GdkPixbuf.InterpType.BILINEAR, 255)
        prev.set_from_pixbuf(pb)
        bits = [label_of(ICONS, state["icon"]), label_of(COLORS, state["color"])]
        if state["emblems"]:
            bits.append(", ".join(label_of(EMBLEMS, e) for e in state["emblems"]))
        prev_lbl.set_text("\n".join(bits))

    right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    body.pack_start(right, True, True, 0)

    def section(title):
        lab = Gtk.Label(label=title, xalign=0)
        lab.get_style_context().add_class("fox-sec")
        right.pack_start(lab, False, False, 2)

    section("ICON")
    icon_cells = {}
    fb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=13, min_children_per_line=13,
                     column_spacing=6, row_spacing=6, homogeneous=True)
    for key, name in ICONS:
        if key and not os.path.exists(os.path.join(KORA, key + ".svg")):
            continue
        ev = Gtk.EventBox()
        ev.set_tooltip_text(name)
        ev.get_style_context().add_class("fox-cell")
        img = Gtk.Image()
        ev.add(img)
        ev.connect("button-press-event", lambda w, e, k=key: pick_icon(k))
        fb.add(ev)
        icon_cells[key] = (ev, img)
    for _f in (fb,):
        _f.set_valign(Gtk.Align.START)
    sw1 = Gtk.ScrolledWindow()
    sw1.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    sw1.set_min_content_height(300)
    sw1.set_max_content_height(300)
    sw1.add(fb)
    right.pack_start(sw1, True, True, 0)

    section("COLOUR")
    color_cells = {}
    cb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=24, min_children_per_line=24,
                     column_spacing=6, row_spacing=6, homogeneous=True)

    def add_swatch(key, name):
        b = Gtk.EventBox()
        b.set_tooltip_text(name)
        b.get_style_context().add_class("fox-sw")
        if key and key != "CUSTOM":
            p = Gtk.CssProvider()
            p.load_from_data(f".fox-sw {{ background-color: {key}; }}".encode())
            b.get_style_context().add_provider(p, Gtk.STYLE_PROVIDER_PRIORITY_USER + 20)
        else:
            lab = Gtk.Label(label="↺" if not key else "+")
            lab.get_style_context().add_class("fox-name")
            b.add(lab)
        b.set_size_request(32, 32)
        b.connect("button-press-event", lambda w, e, k=key: pick_color(k))
        cb.add(b)
        color_cells[key] = b

    for key, name in COLORS:
        add_swatch(key, name)
    cb.set_valign(Gtk.Align.START)
    right.pack_start(cb, False, False, 0)

    section("EMBLEMS  ·  up to 3")
    em_cells = {}
    eb = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=22, min_children_per_line=22,
                     column_spacing=6, row_spacing=6, homogeneous=True)
    for key, name in EMBLEMS:
        ep = emblem_pix(key, 30)
        if not ep:
            continue
        ev = Gtk.EventBox()
        ev.set_tooltip_text(name)
        ev.get_style_context().add_class("fox-cell")
        ev.add(Gtk.Image.new_from_pixbuf(ep))
        ev.connect("button-press-event", lambda w, e, k=key: toggle_emblem(k))
        eb.add(ev)
        em_cells[key] = ev
    eb.set_valign(Gtk.Align.START)
    right.pack_start(eb, False, False, 0)

    def mark():
        for k, (ev, _) in icon_cells.items():
            c = ev.get_style_context()
            (c.add_class if k == state["icon"] else c.remove_class)("on")
        for k, b in color_cells.items():
            c = b.get_style_context()
            (c.add_class if k == state["color"] else c.remove_class)("on")
        for k, ev in em_cells.items():
            c = ev.get_style_context()
            (c.add_class if k in state["emblems"] else c.remove_class)("on")
        update_preview()

    def recolor_icons():
        for k, (ev, img) in icon_cells.items():
            img.set_from_pixbuf(folder_pix(k, state["color"] or ("#546e7a" if not k else ""), 44))

    def pick_icon(k):
        state["icon"] = k
        mark()

    def pick_color(k):
        if k == "CUSTOM":
            d = Gtk.ColorChooserDialog(title="Other colour", transient_for=win)
            rgba = Gdk.RGBA()
            rgba.parse(state["color"] or "#ff8720")
            d.set_rgba(rgba)
            if d.run() == Gtk.ResponseType.OK:
                c = d.get_rgba()
                k = "#{:02x}{:02x}{:02x}".format(int(c.red * 255), int(c.green * 255), int(c.blue * 255))
                if k not in color_cells:
                    add_swatch(k, "Your colour")
                    cb.show_all()
            else:
                k = None
            d.destroy()
            if not k:
                return
        state["color"] = k
        recolor_icons()
        mark()

    def toggle_emblem(k):
        if k in state["emblems"]:
            state["emblems"].remove(k)
        elif len(state["emblems"]) < 3:
            state["emblems"].append(k)
        mark()

    btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    outer.pack_start(btns, False, False, 0)

    def do_apply(_b):
        reg2 = load_reg()
        for p in targets:
            e = {"icon": state["icon"], "color": state["color"], "emblems": state["emblems"]}
            if not e["icon"] and not e["color"] and not e["emblems"]:
                reg2.pop(p, None)
            else:
                reg2[p] = e
            apply(p, e)
        save_reg(reg2)
        Gtk.main_quit()

    def do_clear(_b):
        state.update(icon="", color="", emblems=[])
        recolor_icons()
        mark()

    for text, ok, fn in [("Clear all", False, do_clear), (None, None, None),
                         ("Cancel", False, lambda b: Gtk.main_quit()), ("Apply", True, do_apply)]:
        if text is None:
            btns.pack_start(Gtk.Label(), True, True, 0)
            continue
        b = Gtk.Button(label=text)
        b.get_style_context().add_class("fox-btn")
        if ok:
            b.get_style_context().add_class("fox-ok")
        b.connect("clicked", fn)
        btns.pack_start(b, False, False, 0)

    recolor_icons()
    mark()
    win.show_all()
    Gtk.main()


def main():
    args = sys.argv[1:]
    if args[:1] == ["--restore"]:
        if not os.path.exists(REG):
            migrate()
        restore()
        return
    if args[:1] == ["--daemon"]:
        time.sleep(20)
        if not os.path.exists(REG):
            migrate()
        while True:
            restore()
            time.sleep(600)
    sel = os.environ.get("CAJA_SCRIPT_SELECTED_FILE_PATHS", "")
    targets = [p for p in sel.splitlines() if p and os.path.isdir(p)] or [a for a in args if os.path.isdir(a)]
    if not targets:
        subprocess.run(["zenity", "--error", "--title=Colour folder", "--text=Select at least one folder."])
        return
    if not os.path.exists(REG):
        migrate()
    run_gui([os.path.abspath(t) for t in targets])


if __name__ == "__main__":
    main()
