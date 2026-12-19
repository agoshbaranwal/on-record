#!/usr/bin/env python3
"""Step 5 — link-preview pictures (960x504), one per city plus the home page, into og/.
Run once a year after bake.py.   pip install pillow fonttools brotli ; python tools/og.py"""
import io, json, pathlib, shutil, sys
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build
C = build.C; OUT = ROOT / "og"
def face(f):
    t = TTFont(ROOT / "site" / f); t.flavor = None; b = io.BytesIO(); t.save(b); return b.getvalue(), set(t.getBestCmap())
(LAT, LATC), (EXT, EXTC) = face("figtree-latin.woff2"), face("figtree-latin-ext.woff2")
_c = {}
def font(size, w, ext=False):
    k = (size, w, ext)
    if k not in _c: _c[k] = ImageFont.truetype(io.BytesIO(EXT if ext else LAT), size); _c[k].set_variation_by_axes([w])
    return _c[k]
def width(s, z, w, tr=0): return sum(font(z, w, ord(ch) not in LATC and ord(ch) in EXTC).getlength(ch) + tr for ch in s)
def text(d, x, y, s, z, w, fill, tr=0):
    for ch in s:
        f = font(z, w, ord(ch) not in LATC and ord(ch) in EXTC); d.text((x, y), ch, font=f, fill=fill, anchor="ls"); x += f.getlength(ch) + tr
    return x
INK, SKY = "#14273B", "#E6F3FF"
def mix(a, b, t): t = max(0, min(1, t)); return tuple(round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (1, 3, 5))
def bars(d, v, x0, y0, x1, y1, base, k):
    w = (x1 - x0) / len(v)
    for i, t in enumerate(v):
        a = x0 + i * w + w * .12; b = a + w * .76; h = max(2, abs(t) * k)
        col = mix("#FFA06F", "#E23B17", t / 1.5) if t > 0 else mix("#8FC3F5", "#2477CF", -t / 1.2)
        d.rectangle([a, base - h, b, base] if t > 0 else [a, base, b, base + h], fill=col)
    d.rectangle([x0, base - 1, x1, base + 1], fill=INK)
def card(c, home=False):
    S = 2; im = Image.new("RGB", (1200 * S, 630 * S), SKY); d = ImageDraw.Draw(im); P = lambda *a: [round(x * S) for x in a]
    v = c["year"]; hi, lo = max(1.5, max(v)), max(.7, -min(v)); top, bot = 330, 590; k = (bot - top) / (hi + lo)
    bars(d, v, 70 * S, top * S, 1130 * S, bot * S, (top + hi * k) * S, k * S)
    for i, (h, col) in enumerate(((13, "#2F86DE"), (18, "#7FB6EE"), (25, "#FF9E6E"), (33, "#F0562E"))): d.rounded_rectangle(P(70 + i * 10, 88 - h, 77 + i * 10, 88), 2 * S, fill=col)
    text(d, 122 * S, 87 * S, "On Record", 30 * S, 800, INK, -.6 * S)
    q = "Is your city getting hotter?" if home else "Is %s getting hotter?" % c["n"]
    z = 84
    while width(q, z * S, 800, -.035 * z * S) > 1060 * S: z -= 2
    text(d, 67 * S, 196 * S, q, z * S, 800, INK, -.035 * z * S)
    if home: text(d, 70 * S, 262 * S, "See how the weather has changed since the 1970s.", 36 * S, 500, INK, -.4 * S)
    else:
        say, cls, w = build.verdict(c["d"]); x = text(d, 70 * S, 262 * S, say + " ", 40 * S, 800, {"cool": "#1C69B8", "flat": INK}.get(cls, "#D2401A"), -.6 * S)
        text(d, x, 262 * S, build.line(c, False).replace("It is now ", "Now ").replace("it was in ", "in ") if w else "About the same as in the 1970s.", 40 * S, 500, INK, -.6 * S)
    return im.resize((960, 504), Image.LANCZOS).quantize(32, dither=Image.Dither.NONE)
if __name__ == "__main__":
    only = sys.argv[1:]
    if not only: shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(exist_ok=True)
    for c in C:
        if not only or c["s"] in only: card(c).save(OUT / (c["s"] + ".png"), optimize=True)
    card(build.BY["madrid"], True).save(OUT / "home.png", optimize=True)
    ic = Image.new("RGB", (720, 720), SKY); d = ImageDraw.Draw(ic)
    for i, (h, col) in enumerate(((200, "#2F86DE"), (270, "#7FB6EE"), (360, "#FF9E6E"), (470, "#F0562E"))): d.rounded_rectangle([110 + i * 135, 590 - h, 205 + i * 135, 590], 30, fill=col)
    ic.resize((180, 180), Image.LANCZOS).save(ROOT / "site" / "icon-180.png", optimize=True)
