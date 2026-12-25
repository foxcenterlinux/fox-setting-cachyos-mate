#!/usr/bin/python3
# Лисича папка: тъмносин гръб с „уши“ вместо банално езиче, листове, които надничат,
# и отпред матово стъкло със светъл ръб. Знакът на папката е гравиран в стъклото.
import os, io, sys, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

D = os.path.dirname(os.path.abspath(__file__))
S = 1024                         # рисуваме едро, после смаляваме — гладки ръбове
th = Gtk.IconTheme.new(); th.set_custom_theme("Adwaita")   # знаците — чистите символни от Adwaita

def grad(w, h, c1, c2):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(c1, float) * (1 - t) + np.array(c2, float) * t
    return Image.fromarray(np.repeat(a, w, axis=1).astype(np.uint8), "RGBA")

def maska(shape_fn):
    m = Image.new("L", (S, S), 0); shape_fn(ImageDraw.Draw(m)); return m

def sloi(base, img, m):
    l = Image.new("RGBA", (S, S)); l.paste(img, (0, 0), m); base.alpha_composite(l)

def papka(akcent=(255, 140, 40), znak=None, grab_c=((40, 95, 170), (10, 30, 70)), staklo=((130, 190, 255), (25, 85, 190)), prozr=1.0):
    im = Image.new("RGBA", (S, S))
    L, R, T, B = 110, 914, 250, 850                 # тяло на папката
    # --- гръб с лисичи уши ---
    def grab(d):
        d.rounded_rectangle([L, T, R, B], 70, fill=255)
    mg = maska(grab).filter(ImageFilter.GaussianBlur(3))
    sl = Image.new("RGBA", (S, S)); sl.paste((0, 0, 0, 170), (0, 28), mg)            # сянка
    im.alpha_composite(sl.filter(ImageFilter.GaussianBlur(34)))
    sloi(im, grad(S, S, grab_c[0] + (255,), grab_c[1] + (255,)), mg)
    # вътрешност на ушите — с цвета на акцента
    def vatre(d):
        d.polygon([(L + 85, T + 30), (L + 132, T - 110), (L + 200, T + 30)], fill=255)
        d.polygon([(L + 290, T + 30), (L + 350, T - 92), (L + 410, T + 30)], fill=255)
    # --- листове, които надничат ---
    for i, (x0, ug, cv) in enumerate([(L + 330, -4, (245, 247, 250)), (L + 380, 4, (255, 236, 214)), (L + 250, -7, (230, 240, 255))]):
        lst = Image.new("RGBA", (S, S))
        d = ImageDraw.Draw(lst)
        d.rounded_rectangle([x0, T + 40 + i * 18, x0 + 400, T + 330], 18, fill=cv + (255,))
        for k in range(4):
            y = T + 80 + i * 18 + k * 34
            d.rounded_rectangle([x0 + 40, y, x0 + 300 - k * 40, y + 10], 5, fill=(170, 185, 205, 255))
        lst = lst.rotate(ug, center=(x0 + 215, T + 150), resample=Image.BICUBIC)
        sh = Image.new("RGBA", (S, S)); sh.paste((0, 0, 0, 90), (0, 8), lst.split()[3])
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); im.alpha_composite(lst)
    # --- отпред: матово стъкло ---
    FT = T + 150
    def predna(d): d.rounded_rectangle([L, FT, R, B], 64, fill=255)
    mf = maska(predna)
    zad = im.filter(ImageFilter.GaussianBlur(26))                                     # замъгленото зад стъклото
    if prozr < 1: zad.putalpha(zad.split()[3].point(lambda q: int(q * (0.5 + 0.5 * prozr))))
    st = Image.alpha_composite(zad, grad(S, S, staklo[0] + (int(110 * prozr),), staklo[1] + (int(200 * prozr),)))
    sloi(im, st, mf)
    # релеф на стъклото: светъл горен ръб, тъмен долен, блясък
    ram = Image.new("RGBA", (S, S)); d = ImageDraw.Draw(ram)
    d.rounded_rectangle([L, FT, R, B], 64, outline=(255, 255, 255, 80), width=6)
    gm = Image.new("L", (S, S), 0); ImageDraw.Draw(gm).rectangle([0, 0, S, FT + 90], fill=255)
    gm = gm.filter(ImageFilter.GaussianBlur(40))
    ram.putalpha(ImageChops.multiply(ram.split()[3], gm)); im.alpha_composite(ram)
    dn = Image.new("RGBA", (S, S)); ImageDraw.Draw(dn).rounded_rectangle([L + 4, FT + 4, R - 4, B - 4], 60, outline=(0, 15, 45, 150), width=10)
    dm = Image.new("L", (S, S), 0); ImageDraw.Draw(dm).rectangle([0, B - 120, S, S], fill=255)
    dn.putalpha(ImageChops.multiply(dn.split()[3], dm.filter(ImageFilter.GaussianBlur(40)))); im.alpha_composite(dn)
    bl = Image.new("L", (S, S), 0); ImageDraw.Draw(bl).ellipse([L - 60, FT - 230, R - 140, FT + 170], fill=32)
    bl = ImageChops.multiply(bl.filter(ImageFilter.GaussianBlur(30)), mf)
    w = Image.new("RGBA", (S, S), (255, 255, 255, 0)); w.putalpha(bl); im.alpha_composite(w)
    # тънка оранжева линия долу — подписът на лисицата
    ln = Image.new("RGBA", (S, S)); ImageDraw.Draw(ln).rounded_rectangle([L + 140, B - 52, R - 140, B - 42], 5, fill=akcent + (230,))
    im.alpha_composite(ln.filter(ImageFilter.GaussianBlur(1.5)))
    # гравиран знак
    if znak:
        try:
            pb = th.load_icon(znak, 300, Gtk.IconLookupFlags.FORCE_SIZE | Gtk.IconLookupFlags.FORCE_SYMBOLIC)
            ok, buf = pb.save_to_bufferv("png", [], [])
            z = Image.open(io.BytesIO(buf)).convert("RGBA").split()[3]
            cx, cy = (L + R) // 2 - 150, (FT + B) // 2 - 165
            for off, cv in (((0, 5), (0, 20, 60, 120)), ((0, 0), (255, 255, 255, 200))):
                l = Image.new("RGBA", (S, S)); l.paste(cv, (cx + off[0], cy + off[1]), z); im.alpha_composite(l)
        except Exception as e:
            print("знак", znak, e)
    return im.resize((256, 256), Image.LANCZOS)

if __name__ == "__main__":
    os.makedirs(f"{D}/out", exist_ok=True)
    vid = [("folder", None, (255, 140, 40)), ("folder-documents", "x-office-document-symbolic", (255, 140, 40)),
           ("folder-download", "folder-download-symbolic", (255, 140, 40)), ("folder-music", "folder-music-symbolic", (255, 140, 40)),
           ("folder-pictures", "folder-pictures-symbolic", (255, 140, 40)), ("folder-zelena", None, (60, 200, 120))]
    out = [(n, papka(a, z)) for n, z, a in vid]
    for n, p in out: p.save(f"{D}/out/{n}.png")
    G = 30; W = len(out) * (256 + G) + G
    lst = Image.new("RGB", (W, 256 + 2 * G), (19, 34, 52))
    for i, (n, p) in enumerate(out): lst.paste(p, (G + i * (256 + G), G), p)
    lst.save(f"{D}/out/papki.png"); print("ok")
