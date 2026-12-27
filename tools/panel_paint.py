"""The print on Pipez's oak, one picture per page (3 x screen pixels), and the drawknobs' engraved faces.

    python tools/panel_paint.py          writes tools/chassis/print_<page>.png and face_<param>.png

Straight-grained oak with cream lettering: the Greasy.wtf mark (gc_mark.stamp, never the name in a font), the PIPEZ
wordmark, a groove with a title tab round every Q-Link column, a ring of scale marks round every knob, a brass-ringed
seat under every drawknob. Original art and lettering; no maker's marks but our own.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
OUT = G.CHASSIS


def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf", "italic": "Barlow-BlackItalic.ttf"}[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * S)))


def width(s, size, track=0.0, kind="semi"):
    f = font(size, kind)
    return sum(f.getlength(c) for c in s) / S + track * (len(s) - 1) if track else f.getlength(s) / S


def text(d, x, y, s, size, fill=G.INK, anchor="lm", track=0.0, kind="semi"):
    f = font(size, kind)
    if not track:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return f.getlength(s) / S
    w = width(s, size, track, kind)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def engraved(d, x, y, s, size, anchor="mm", track=0.0, kind="bold", fill=G.INK):
    """Cream letters cut into the wood: a dark shadow just above and left."""
    text(d, x - 0.9, y - 0.9, s, size, (34, 18, 8), anchor, track, kind)
    return text(d, x, y, s, size, fill, anchor, track, kind)


def oak():
    """Straight grain running up the console, no rings and no blotches."""
    rng = np.random.default_rng(7)
    h, w = G.H * S, G.W * S

    def streaks(cells_x, cells_y, blur):
        a = (rng.random((cells_y, cells_x)) * 255).astype(np.uint8)
        return np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur)), np.float32) - 127

    v = streaks(w // 24, 4, 1.0) * 0.14 + streaks(w // 7, 10, 0.7) * 0.11 + streaks(w // 3, h // 30, 0.6) * 0.07
    im = np.array(G.OAK, np.float32)[None, None] + v[..., None] * np.array([1.0, 0.78, 0.55], np.float32)
    # darker towards the corners, as old furniture is
    yy, xx = np.mgrid[0:h, 0:w]
    r = ((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2
    im *= (1.06 - 0.16 * r)[..., None]
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


def frame(d, box, title):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([(x0 + 1.3) * S, (y0 + 1.3) * S, (x1 + 1.3) * S, (y1 + 1.3) * S], radius=9 * S, outline=(150, 108, 68), width=int(1.4 * S))
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=9 * S, outline=(44, 26, 12), width=int(1.8 * S))
    w = width(title, 19, 2.0)
    assert x0 + w + 30 < x1, "tab too wide: " + title
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + w + 30) * S, (y0 + G.TAB_H) * S], radius=9 * S, fill=G.TAB)
    d.rectangle([x0 * S, (y0 + 12) * S, (x0 + 12) * S, (y0 + G.TAB_H) * S], fill=G.TAB)
    d.rectangle([(x0 + w + 18) * S, y0 * S, (x0 + w + 30) * S, (y0 + 12) * S], fill=G.TAB)
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 - 0.5, title, 19, G.TAB_TEXT, "lm", 2.0)


def scale(d, x, y, bipolar, steps=0):
    r = G.KNOB[0] * G.PPU
    n = steps if 2 <= steps <= 12 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or 2 <= steps <= 12
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r + 5, r + (13.5 if centre else 12 if major else 9.5))]
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=G.ACCENT if centre else G.INK if major else G.SOFT,
               width=int((3.4 if centre else 2.2 if major else 1.5) * S))


def header(im, d, page):
    y = G.HEADER_Y - 1
    gc_mark.stamp(im, 60 * S, int((y - 92 / gc_mark.ASPECT / 2) * S), 92 * S, G.INK)
    x = 172 + engraved(d, 172, y - 0.5, "PIPEZ", 34, "lm", 7.0, "black") + 22
    d.line([x * S, (y - 14) * S, x * S, (y + 14) * S], fill=G.RULE, width=int(1.4 * S))
    end = x + 18 + text(d, x + 18, y + 0.5, G.SUBTITLE[page], 23, G.SOFT, "lm", 0.4, "medium")
    right = G.W - 60
    w = text(d, right, y, page, 23, G.INK, "rm", 3.2)
    # a little rank of pipes beside the page's name
    x0 = right - w - 26 - 5 * 9
    assert end < x0 - 30, "header text collides on " + page
    for k, hh in enumerate((13, 19, 24, 19, 13)):
        d.rounded_rectangle([(x0 + k * 9) * S, (y + 12 - hh) * S, (x0 + k * 9 + 6) * S, (y + 12) * S], radius=2 * S, fill=(196, 200, 204))
    d.line([44 * S, G.RULE_Y * S, (G.W - 44) * S, G.RULE_Y * S], fill=G.RULE, width=int(1.2 * S))


def paint(page, ground):
    im = ground.copy()
    d = ImageDraw.Draw(im)
    header(im, d, page)
    for caption, box, _ in G.columns(page):
        frame(d, box, caption)
    if page == "PLAY":
        frame(d, G.LIVE_FRAME, "THE CASE")
    for i, cell in G.cells(page):
        name = G.short(i)
        par = panel.params[i]
        if G.is_stop(i):
            p = G.stop_parts(cell)
            cx, cy = p["knob"]
            r = G.STOP_R + 4
            d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=(56, 32, 14), outline=(150, 152, 156), width=int(1.8 * S))
            size = 22
            while p["name"][0] + width(name, size, 0.6) > cell[2] - 2:
                size -= 1
            assert size >= 19, "stop name too wide: " + name
            engraved(d, p["name"][0], p["name"][1], name, size, "lm", 0.6, "semi")
        else:
            p = G.parts(cell)
            steps = len(par[7]) if par[6] == "choice" else par[4] - par[3] + 1 if par[6] == "int" else 0
            scale(d, p["knob"][0], p["knob"][1], par[3] == -par[4], steps)
            assert p["name"][0] + width(name, 22, 0.9) <= cell[2] - 1, "name too wide: " + name
            engraved(d, p["name"][0], p["name"][1], name, 22, "lm", 0.9, "semi")
    im.save(os.path.join(OUT, G.plate(page, "print")))


# ---- the drawknobs' faces ---------------------------------------------------------------------------------------------
def star(d, cx, cy, r, fill):
    pts = []
    for k in range(12):
        a = math.tau * k / 12 - math.pi / 2
        q = r if k % 2 == 0 else r * 0.45
        pts.append((cx + q * math.cos(a), cy + q * math.sin(a)))
    d.polygon(pts, fill=fill)


def face(pid):
    """A 300 px square: the ivory disc with its engraving (footage, or a coupler's letters)."""
    im = Image.new("RGB", (300, 300), G.IVORY)
    d = ImageDraw.Draw(im)
    d.ellipse([12, 12, 288, 288], outline=(170, 148, 112), width=5)
    ink = G.REED_RED if pid in G.REEDS else G.ENGRAVE
    f = lambda n: ImageFont.truetype(os.path.join(HERE, "fonts", "TitilliumWeb-Black.ttf"), n)
    foot = G.FOOT.get(pid)
    if foot is None:
        label = G.FACE[pid]
        if label == "*":
            star(d, 150, 150, 96, ink)
        else:
            size = 108 if len(label) <= 3 else 92
            d.text((150, 150), label, font=f(size), fill=ink, anchor="mm")
    elif " " in foot:                                  # "2 2/3": the whole number, then a small stacked fraction
        whole, frac = foot.split()
        num, den = frac.split("/")
        d.text((108, 150), whole, font=f(160), fill=ink, anchor="mm")
        d.text((196, 106), num, font=f(78), fill=ink, anchor="mm")
        d.line([164, 152, 232, 152], fill=ink, width=10)
        d.text((198, 194), den, font=f(78), fill=ink, anchor="mm")
    else:
        d.text((150, 148), foot, font=f(150 if len(foot) < 3 else 124), fill=ink, anchor="mm")
    im.save(os.path.join(OUT, "face_%s.png" % pid))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ground = oak().resize((G.W * S, G.H * S))
    for page in G.PAGES:
        paint(page, ground)
    for i, p in enumerate(panel.params):
        if G.is_stop(i):
            face(p[0])
    print("print: %d pages" % len(G.PAGES))
