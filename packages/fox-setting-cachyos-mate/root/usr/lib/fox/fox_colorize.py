#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fox Center — оцветител на папкови икони (Kora стил).

Всяка Kora "folder-<нещо>.svg" се състои от:
  - "черупка": първите 2 <path> — задният капак (плътен цвят) и предният
    капак (градиент, 2 стопа: тъмно -> светло).
  - "символ" (по избор): останалите <path> отгоре — самата картинка
    (документ, облак, нотка...), обикновено оцветена в много по-тъмен
    нюанс на същия цвят като черупката.

Скриптът взима произволна SVG икона + произволен HEX цвят и:
  1. Пребоядисва черупката в новия цвят (плътен + градиент).
  2. Пребоядисва символа в много по-тъмен нюанс на СЪЩИЯ цвят (запазва
     геометрията му непокътната).

Така цвят и икона стават напълно независими — за разлика от фиксираните
11 цвята на Kora, тук може да се използва всеки HEX.

Употреба:
  fox_colorize.py <вход.svg> <#хекс-цвят> <изход.svg>
"""

import re
import sys
import colorsys

RGB_STYLE_RE = re.compile(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)")
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})")


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*[max(0, min(255, round(c))) for c in rgb])


def darken(hex_color, amount):
    """amount 0..1 — колко да се затъмни (0 = без промяна, 1 = черно)."""
    r, g, b = [c / 255.0 for c in hex_to_rgb(hex_color)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)[0], colorsys.rgb_to_hls(r, g, b)[1], colorsys.rgb_to_hls(r, g, b)[2]
    l = max(0.0, l * (1 - amount))
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


def lighten(hex_color, amount):
    r, g, b = [c / 255.0 for c in hex_to_rgb(hex_color)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1.0, l + (1 - l) * amount)
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex((r2 * 255, g2 * 255, b2 * 255))


def shell_palette(base_hex):
    """Плътен цвят + градиент (тъмно->светло) за черупката на папката."""
    solid = darken(base_hex, 0.35)
    stop0 = darken(base_hex, 0.45)
    stop1 = lighten(base_hex, 0.05)
    return solid, stop0, stop1


def glyph_palette(base_hex):
    """Много по-тъмен, нискоконтрастен градиент за символа отгоре."""
    stop0 = darken(base_hex, 0.72)
    stop1 = darken(base_hex, 0.62)
    return stop0, stop1


def _set_color_token(text, old_token_pattern, new_value_fn):
    """Замества rgb(...)/#hex токъни в даден фрагмент текст, като извиква
    new_value_fn(match) -> нов низ за замяна на цялото съвпадение."""
    return old_token_pattern.sub(new_value_fn, text)


def colorize(svg_text, target_hex):
    solid, s0, s1 = shell_palette(target_hex)
    g0, g1 = glyph_palette(target_hex)

    # --- 1. намери <path ...> елементите в реда, в който се появяват ---
    path_re = re.compile(r"<path\b[^>]*/>", re.DOTALL)
    paths = list(path_re.finditer(svg_text))
    if len(paths) < 2:
        raise ValueError("SVG-то няма поне 2 <path> елемента (очаквана черупка).")

    shell_paths = paths[:2]
    glyph_paths = paths[2:]

    # gradient id-та, реферирани от черупката срещу тези от символа
    url_re = re.compile(r"url\(#([^)]+)\)")

    def grad_ids_in(match_list):
        ids = []
        for m in match_list:
            frag = m.group(0)
            for gm in url_re.finditer(frag):
                if gm.group(1) not in ids:
                    ids.append(gm.group(1))
        return ids

    shell_grad_ids = grad_ids_in(shell_paths)
    glyph_grad_ids = grad_ids_in(glyph_paths)

    out = svg_text

    # --- 2. плътният цвят на path[0] (черупка, заден капак) ---
    p0 = shell_paths[0].group(0)
    if "style=" in p0 and "fill:" in p0:
        new_p0 = re.sub(r"fill:\s*rgb\([^)]*\)", f"fill:{solid}", p0)
        new_p0 = re.sub(r"fill:\s*#[0-9a-fA-F]{6}", f"fill:{solid}", new_p0)
    else:
        new_p0 = re.sub(r'fill="#[0-9a-fA-F]{6}"', f'fill="{solid}"', p0)
        new_p0 = re.sub(r'fill="rgb\([^)]*\)"', f'fill="{solid}"', new_p0)
    out = out.replace(p0, new_p0, 1)

    # --- 3. градиентите на черупката (2 стопа: тъмно, светло) ---
    for gid in shell_grad_ids:
        out = _recolor_gradient(out, gid, s0, s1)

    # --- 4. градиентите/плътните цветове на символа (по-тъмен нюанс) ---
    for gid in glyph_grad_ids:
        out = _recolor_gradient(out, gid, g0, g1)

    # символни path-ове с директен fill (без градиент) -> тъмния тон
    for m in glyph_paths:
        frag = m.group(0)
        if "url(#" in frag:
            continue  # вече обработено чрез градиента
        if "style=" in frag and "fill:" in frag:
            new_frag = re.sub(r"fill:\s*rgb\([^)]*\)", f"fill:{g1}", frag)
            new_frag = re.sub(r"fill:\s*#[0-9a-fA-F]{6}", f"fill:{g1}", new_frag)
        else:
            new_frag = re.sub(r'fill="#[0-9a-fA-F]{6}"', f'fill="{g1}"', frag)
            new_frag = re.sub(r'fill="rgb\([^)]*\)"', f'fill="{g1}"', new_frag)
        out = out.replace(frag, new_frag, 1)

    return out


def _recolor_gradient(svg_text, grad_id, stop0_hex, stop1_hex):
    """Намира <linearGradient id="grad_id">...</linearGradient> и
    пребоядисва двата му <stop> елемента (offset 0 и 1) в новите цветове."""
    grad_re = re.compile(
        r'(<linearGradient\b[^>]*\bid="' + re.escape(grad_id) + r'"[^>]*>)(.*?)(</linearGradient>)',
        re.DOTALL,
    )
    m = grad_re.search(svg_text)
    if not m:
        return svg_text
    head, body, tail = m.group(1), m.group(2), m.group(3)

    stop_re = re.compile(r"<stop\b[^>]*/>")
    stops = list(stop_re.finditer(body))
    new_body = body
    for i, sm in enumerate(stops):
        frag = sm.group(0)
        new_color = stop0_hex if i == 0 else stop1_hex
        if "style=" in frag and "stop-color" in frag:
            new_frag = re.sub(r"stop-color:\s*rgb\([^)]*\)", f"stop-color:{new_color}", frag)
            new_frag = re.sub(r"stop-color:\s*#[0-9a-fA-F]{6}", f"stop-color:{new_color}", new_frag)
        else:
            new_frag = re.sub(r'stop-color="#[0-9a-fA-F]{6}"', f'stop-color="{new_color}"', frag)
            new_frag = re.sub(r'stop-color="rgb\([^)]*\)"', f'stop-color="{new_color}"', new_frag)
        new_body = new_body.replace(frag, new_frag, 1)

    new_fragment = head + new_body + tail
    return svg_text[:m.start()] + new_fragment + svg_text[m.end():]


def main():
    if len(sys.argv) != 4:
        print("Употреба: fox_colorize.py <вход.svg> <#хекс-цвят> <изход.svg>", file=sys.stderr)
        sys.exit(1)
    in_path, hex_color, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    if not hex_color.startswith("#"):
        hex_color = "#" + hex_color
    with open(in_path, encoding="utf-8") as f:
        svg = f.read()
    result = colorize(svg, hex_color)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(result)


if __name__ == "__main__":
    main()
