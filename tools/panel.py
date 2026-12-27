"""One ordered contract for Pipez: the parameter list (order and ids are permanent once released), the page and Q-Link
column of each parameter, and src/pz_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/pz_params.h and refreshes plugin.json
"""
import json
import pathlib

VERSION = "0.1.0"
UID = "Ppez"
DESCRIPTION = ("A church organ built pipe family by pipe family: twenty-four stops on Great, Swell and Pedal, couplers, two "
               "tremulants, a swell box, a crescendo knob, wind that sags and breathes, pipes that chiff as they speak, four "
               "historic temperaments, a spinning bell star and a stone church to play it in.")
root = pathlib.Path(__file__).resolve().parents[1]

# The stops, in the engine's order (src/pz_engine.h has the pipes of each): id, short name, footage as engraved
GREAT = [("gbourdon", "Bourdon", "16"), ("gprincipal", "Principal", "8"), ("grohr", "Rohr Flute", "8"),
         ("goctave", "Octave", "4"), ("gquint", "Quint", "2 2/3"), ("gfifteenth", "Fifteenth", "2"),
         ("gmixture", "Mixture", "IV"), ("gtrumpet", "Trumpet", "8")]
SWELL = [("sgedeckt", "Gedeckt", "8"), ("sgamba", "Gamba", "8"), ("sceleste", "Celeste", "8"), ("sflute", "Flute", "4"),
         ("snazard", "Nazard", "2 2/3"), ("sflageolet", "Flageolet", "2"), ("stierce", "Tierce", "1 3/5"), ("soboe", "Oboe", "8")]
PEDAL = [("punter", "Untersatz", "32"), ("psubbass", "Subbass", "16"), ("poctave", "Octave", "8"), ("pgedackt", "Gedackt", "8"),
         ("pquint", "Quint", "5 1/3"), ("pchoral", "Choral Bass", "4"), ("ptrombone", "Trombone", "16"), ("pschalmei", "Schalmey", "4")]
STOPS = GREAT + SWELL + PEDAL
OFFON = ["Off", "On"]
MANUALS = ["Great", "Swell"]
PEDMODES = ["Off", "Split", "Bass Note"]
TEMPERS = ["Equal", "Werckmeister", "Meantone", "Kirnberger"]
NLAMPS = 13

pages = {}      # page -> list of columns, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, decimals)
slots = []
cols = []


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def add(id, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=0):
    slots.append(len(params))
    params.append((id, name, val, lo, hi, unit, kind, choices, dec))


def again(*ids):
    """parameters shown in a second place"""
    for id in ids:
        slots.append(("ref", id))


def both(id, name, val=0):
    add(id, name, val, -100, 100, "")


def choice(id, name, opts, index=0):
    add(id, name, index, 0, len(opts) - 1, "", "choice", opts)


def whole(id, name, val, lo, hi, unit=""):
    add(id, name, val, lo, hi, unit, "int")


def stop(id, name, on=0):
    add(id, name, on, 0, 1, "", "bool")


# Parameter 0 is the master volume: the MPC nudges parameter 0 on every load.
page("PLAY")
col("CONSOLE")
add("volume", "Volume", -6, -40, 6, "dB", dec=1)
add("swell", "Swell Pedal", 80)
add("cresc", "Crescendo", 0)
add("church", "Church", 34)
col("TOUCH")
stop("tremsw", "Trem Swell")
stop("tremgt", "Trem Great")
stop("zimbel", "Zimbelstern")
stop("swgt", "Swell-Great", 1)

DRAWN = {"gprincipal", "grohr", "goctave", "sgedeckt", "psubbass", "poctave"}
page("STOPS")
for k, group in enumerate((GREAT[:4], GREAT[4:], SWELL[:4], SWELL[4:])):
    col(("GREAT", "GREAT", "SWELL", "SWELL")[k] + (" I", " II")[k % 2])
    for id, name, foot in group:
        stop(id, name, int(id in DRAWN))

page("PEDAL")
for k, group in enumerate((PEDAL[:4], PEDAL[4:])):
    col("PEDAL" + (" I", " II")[k])
    for id, name, foot in group:
        stop(id, name, int(id in DRAWN))
col("COUPLERS")
again("swgt")
stop("gtped", "Great-Pedal")
stop("swped", "Swell-Pedal")
stop("sw16", "Swell Sub 16")
col("EXTRAS")
stop("sw4", "Swell Super 4")
again("tremsw", "tremgt", "zimbel")

page("VOICE")
col("PIPES")
add("chiff", "Chiff", 40)                            # the little cough as a pipe starts to speak
add("hiss", "Wind Noise", 20)
add("sag", "Wind Sag", 30)                           # big chords draw the wind down
add("drift", "Out of Tune", 25)                      # pipes never quite agree
col("SPEECH")
add("trate", "Trem Rate", 5.6, 3, 8, "Hz", dec=1)
add("tdepth", "Trem Depth", 50)
add("celeste", "Celeste Beat", 40)
add("velo", "Velocity", 0)                           # organs have none; turn up to let the pads lean on the chiff
col("KEYS")
choice("manual", "Keys Play", MANUALS, 0)
choice("pedmode", "Pedal Keys", PEDMODES, 2)
whole("split", "Split Point", 48, 36, 72)
whole("trans", "Transpose", 0, -24, 24, "st")
col("TUNING")
choice("temper", "Temperament", TEMPERS, 0)
add("tune", "Fine Tune", 0, -100, 100, "ct")
both("bright", "Brightness")
add("pedlvl", "Pedal Level", 0, -18, 9, "dB", dec=1)

page("CHURCH")
col("STONE")
again("church")
add("size", "Size", 70)
add("decay", "Decay", 4.5, 0.6, 10, "s", "log", dec=1)
add("damp", "Damping", 45)
col("PLACE")
add("predelay", "Pre-delay", 30, 0, 120, "ms")
add("width", "Width", 80, 0, 100)
add("dist", "Distance", 35)                          # further back: less attack, more stone
add("zimlvl", "Bell Level", 55)
col("SWELL BOX")
again("swell")
add("boxdepth", "Box Depth", 75)
add("boxtone", "Box Tone", 50)
add("release", "Release", 140, 40, 600, "ms", "log")
col("OUTPUT")
again("volume")
add("bass", "Bass", 0, -12, 12, "dB", dec=1)
add("treble", "Treble", 0, -12, 12, "dB", dec=1)
add("warm", "Warmth", 15)

# Screen parameters, after the sound. Not on a Q-Link, not automatable, no text: the engine lights the facade's pipes.
LEVELS = 4                                           # pictures of a pipe: dark, and three brightnesses
page("LIVE")
col("LIVE")
for _k in range(NLAMPS):
    add("lamp%02d" % _k, "Pipe %d" % (_k + 1), 0, 0, 1, "")

ID = {p[0]: i for i, p in enumerate(params)}
assert len(ID) == len(params), "duplicate id"
assert params[0][0] == "volume"
for _cols in pages.values():
    for _, s in _cols:
        s[:] = [ID[x[1]] if isinstance(x, tuple) else x for x in s]
SOUND = ID["lamp00"]
TABS = [("PLAY", 0, 0), ("STOPS", 1, 0), ("PEDAL", 2, 0), ("VOICE", 3, 0), ("CHURCH", 4, 0)]


def generate():
    p = {"name": "Pipez", "manufacturer": "GreasyCratez", "author": "GreasyCratez", "version": VERSION, "sdk-version": "1.2",
         "format": "vst2", "kind": "instrument", "uid": UID, "numInputs": 0, "numOutputs": 2, "category": "Organ",
         "file32": "VST/pipez-arm32.so", "file64": "VST/pipez-arm64.so", "description": DESCRIPTION,
         "url": "https://greasy.wtf/cratez", "license": "MIT"}
    (root / "plugin.json").write_text(json.dumps(p, indent=2) + "\n", newline="\n")
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once",
           '#include "mpc_plugin.h"', "namespace pz {",
           "enum Param { " + ", ".join("k" + a[0] for a in params) + ", Count };",
           "constexpr int kSound = k%s, kLevels = %d, kLamps = %d, kStops = %d;" % (params[SOUND][0], LEVELS, NLAMPS, len(STOPS)),
           "// the stops' parameters in the engine's order: Great 0-7, Swell 8-15, Pedal 16-23",
           "constexpr int stopParam[kStops] = {" + ", ".join("k" + s[0] for s in STOPS) + "};",
           "inline mpc::Param descriptor(int i) {", "    switch (i) {"]
    for i, (id, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        if k == "bool":
            src.append('    case %d: return mpc::boolParam("%s","%s",%s);' % (i, id, name, "true" if v else "false"))
            continue
        a = '%s,%s,%s,""' % (lo, hi, v)                  # the unit is part of the value's text
        if k in ("float", "log"):
            a += ",%d" % dec
        if k == "choice":
            a = "{" + ",".join(json.dumps(t) for t in c) + "}," + str(v)
        src.append('    case %d: return mpc::%sParam("%s","%s",%s);' % (i, k, id, name, a))
    (root / "src").mkdir(exist_ok=True)
    (root / "src/pz_params.h").write_text("\n".join(src + [
        "    default: return {};", "    }", "}",
        "constexpr const char* unitOf[] = {" + ",".join('"%s"' % p[5] for p in params) + "};", "}"]) + "\n", newline="\n")
    print("panel: %d parameters (%d sound), %d pages" % (len(params), SOUND, len(TABS)))


if __name__ == "__main__":
    generate()
