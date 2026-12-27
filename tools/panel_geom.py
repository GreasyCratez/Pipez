"""Where everything sits on Pipez's five pages, in final screen pixels (1280 x 628). The print painter, the Blender bakes
and the skin all read this one file, so art, hardware and touch areas cannot drift apart.

The bake's camera is orthographic and tilted TILT degrees, so a rectangle on the panel stays a rectangle on the screen.
Only things that stand up shift upwards, by height * sin(TILT) * PPU pixels.

The instrument: an oak console. Cream print on straight-grained oak, carved jambs at both sides, ebony knobs with pewter
collars, drawknobs with ivory faces that pull out to sound, and on PLAY a case of pewter pipes that glow as they speak.
"""
import math
import os

import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))
PANEL_Z = 0.42
CHEEK = 36
KNOB = (0.33, 0.37)
CAP = 0.56
SWEEP = 270.0

HEADER_Y = 32
RULE_Y = 57
COL_TOP, COL_BOT = 64, 620
TAB_H = 26
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42

INK = (246, 234, 208)             # cream print on the oak
SOFT = (214, 194, 156)
RULE = (178, 144, 100)
TAB = (30, 18, 10)
TAB_TEXT = (244, 228, 196)
ACCENT = (255, 214, 140)          # focus outline, candle light
WARM = (255, 236, 200)            # live text on dark glass
OAK = (104, 66, 36)
IVORY = (236, 226, 202)
ENGRAVE = (30, 22, 14)
REED_RED = (150, 30, 22)

PAGES = [t[0] for t in panel.TABS]
SUBTITLE = {
    "PLAY": "one console, a whole church",
    "STOPS": "great and swell",
    "PEDAL": "pedal stops and couplers",
    "VOICE": "pipes, wind, keys and tuning",
    "CHURCH": "stone, swell box and output",
}


def columns_x(page):
    """(x of the first column, column width, gap)."""
    return (724, 254, 8) if page == "PLAY" else (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    """A knob cell: knob centre on the panel, the name's left-middle point, the read-out's glass."""
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + 101, y0 + 36), window=(x0 + 93, y0 + 56, x1 - 6, y0 + 56 + WIN_H))


def stop_parts(cell):
    """A drawknob cell: the knob's centre on the panel, the name, the little glass under it."""
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 54, y0 + 64), name=(x0 + 108, y0 + 40), window=(x0 + 106, y0 + 62, x1 - 8, y0 + 62 + 36))


STOP_R = 46.0                     # drawknob radius on the screen, with its collar
PULL = 0.34                       # how far a drawn knob stands out, in scene units

FOOT = {s[0]: s[2] for s in panel.STOPS}
FACE = {"swgt": "S-G", "gtped": "G-P", "swped": "S-P", "sw16": "SW16", "sw4": "SW4",
        "tremsw": "TR.S", "tremgt": "TR.G", "zimbel": "*"}
REEDS = {"gtrumpet", "soboe", "ptrombone", "pschalmei"}
NAMES = {"gbourdon": "BOURDON", "gprincipal": "PRINCIPAL", "grohr": "ROHR FLUTE", "goctave": "OCTAVE", "gquint": "QUINT",
         "gfifteenth": "FIFTEENTH", "gmixture": "MIXTURE", "gtrumpet": "TRUMPET", "pschalmei": "SCHALMEY", "pchoral": "CHORAL BASS",
         "tremsw": "TREM SWELL", "tremgt": "TREM GREAT", "zimbel": "ZIMBELSTERN", "swgt": "SWELL-GREAT", "gtped": "GREAT-PEDAL",
         "swped": "SWELL-PEDAL", "sw16": "SWELL SUB", "sw4": "SWELL SUPER",
         "swell": "SWELL", "cresc": "CRESCENDO", "hiss": "WIND NOISE", "drift": "OUT OF TUNE", "trate": "TREM RATE",
         "tdepth": "TREM DEPTH", "celeste": "CELESTE", "manual": "KEYS PLAY", "pedmode": "PEDAL", "split": "SPLIT",
         "trans": "TRANSPOSE", "temper": "TEMPER", "tune": "FINE TUNE", "bright": "BRIGHT", "pedlvl": "PEDAL LEVEL",
         "zimlvl": "BELLS", "boxdepth": "BOX DEPTH", "boxtone": "BOX TONE", "predelay": "PRE-DELAY", "dist": "DISTANCE",
         "warm": "WARMTH", "velo": "VELOCITY", "sag": "WIND SAG"}


def is_stop(i):
    return panel.params[i][6] == "bool"


def short(i):
    pid, name = panel.params[i][:2]
    return NAMES.get(pid, name.upper())


def columns(page):
    """[(caption, frame rectangle, [(parameter index, cell rectangle)])] for a page's Q-Link columns."""
    x0, w, gap = columns_x(page)
    out = []
    for c, (caption, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * c
        out.append((caption, (x, COL_TOP, x + w, COL_BOT), [(i, cell_rect(page, c, r)) for r, i in enumerate(ids)]))
    return out


def cells(page):
    return [(i, q) for _, _, col in columns(page) for i, q in col]


def stop_cells(page):
    return [(i, q) for i, q in cells(page) if is_stop(i)]


# ---- PLAY's left side: the organ case ----------------------------------------------------------------------------------
LIVE_FRAME = (44, COL_TOP, 716, COL_BOT)


def pipes():
    """The thirteen facade pipes: (lamp number, centre x, foot y, height, width), screen pixels on the panel.
    Bass pipes stand in the outer towers (C on the left, C sharp on the right), the middle tower is the treble."""
    out = []
    # outer towers
    for k, (x, h) in enumerate([(88, 372), (126, 396), (164, 372)]):
        out.append(([4, 0, 2][k], x, 556, h, 34))
    for k, (x, h) in enumerate([(596, 372), (634, 396), (672, 372)]):
        out.append(([3, 1, 5][k], x, 556, h, 34))
    # flats
    for k, x in enumerate([222, 256]):
        out.append(([6, 8][k], x, 532, 250 - 18 * k, 28))
    for k, x in enumerate([504, 538]):
        out.append(([9, 7][k], x, 532, 232 + 18 * k, 28))
    # middle tower
    for k, (x, h) in enumerate([(338, 300), (380, 336), (422, 300)]):
        out.append(([11, 10, 12][k], x, 544, h, 36))
    return out


def pipe_box(p):
    """The screen rectangle that changes when a pipe lights."""
    lamp, x, foot, h, w = p
    return (x - w // 2 - 2, foot - h - 14, w + 4, h + 20)


def plate(page, kind="plate"):
    return "%s_%s.png" % (kind, page.lower())


CHASSIS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chassis")


def stop_box(cell):
    """The square round a drawknob that is cut from the two bakes, and that takes the finger."""
    cx, cy = stop_parts(cell)["knob"]
    return (cx - 54, cy - 60, 108, 116)
