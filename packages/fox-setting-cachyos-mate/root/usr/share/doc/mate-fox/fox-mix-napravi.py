#!/usr/bin/env python3
# Fox Mix — един шрифт: буквите от C059, цифрите (и знаците край тях) от URW Gothic.
# За програми, които не могат да ползват два шрифта (MT5 под wine).
import os
from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

F = os.path.expanduser("~/.fonts/")
ZNACI = "0123456789.,:%+-−/"

def visochina(f, ch):
    gs = f.getGlyphSet(); p = BoundsPen(gs); gs[f.getBestCmap()[ord(ch)]].draw(p); return p.bounds[3]

def napravi(bukvi, cifri, ime, stil):
    b = TTFont(F + bukvi); c = TTFont(F + cifri)
    cmb, cmc = b.getBestCmap(), c.getBestCmap()
    cffb = b["CFF "].cff; topb = cffb.topDictIndex[0]; csb = topb.CharStrings
    gsc = c.getGlyphSet()
    s = visochina(b, "H") / visochina(c, "0")      # цифрите — на височината на главните букви
    for ch in ZNACI:
        u = ord(ch)
        if u not in cmc or u not in cmb: continue
        gc, gb = cmc[u], cmb[u]
        w = round(c["hmtx"][gc][0] * s)
        pen = T2CharStringPen(w, None)
        gsc[gc].draw(TransformPen(pen, (s, 0, 0, s, 0, 0)))
        csb[gb] = pen.getCharString(private=topb.Private, globalSubrs=cffb.GlobalSubrs)
        b["hmtx"][gb] = (w, b["hmtx"][gb][1])
    for r in b["name"].names:
        if r.nameID in (1, 16): r.string = ime
        elif r.nameID in (2, 17): r.string = stil
        elif r.nameID in (3, 4): r.string = f"{ime} {stil}"
        elif r.nameID == 6: r.string = f"{ime.replace(' ', '')}-{stil}"
    b.save(F + f"{ime.replace(' ', '')}-{stil}.otf")

napravi("C059-Roman.otf", "URWGothic-Demi.otf", "Fox Mix", "Regular")
napravi("C059-Bold.otf", "URWGothic-Demi.otf", "Fox Mix", "Bold")
print("ok")
