"""The registrations: writes src/pz_bank.h (the programs). `python tools/bank.py` after tools/panel.py.
With build/levels.json from the probe, each program's Volume is set so they are all about as loud."""
import json
import pathlib
import sys

import panel

root = pathlib.Path(__file__).resolve().parents[1]
ID = panel.ID
STOPS = [s[0] for s in panel.STOPS]
ALIAS = {
    "g16": "gbourdon", "g8": "gprincipal", "gf8": "grohr", "g4": "goctave", "gq": "gquint", "g2": "gfifteenth", "gm": "gmixture", "gt": "gtrumpet",
    "sg8": "sgedeckt", "ss8": "sgamba", "sc8": "sceleste", "s4": "sflute", "snz": "snazard", "s2": "sflageolet", "stz": "stierce", "so": "soboe",
    "p32": "punter", "p16": "psubbass", "p8": "poctave", "pf8": "pgedackt", "pq": "pquint", "p4": "pchoral", "pt": "ptrombone", "ps": "pschalmei",
}

# name, stops drawn (aliases), other settings (panel ids: value; choices by index)
P = []


def reg(name, stops, **kw):
    P.append((name, stops.split(), kw))


reg("Sunday Morning", "g8 gf8 g4 sg8 p16 p8")
reg("Full Organ", "g16 g8 gf8 g4 gq g2 gm gt sg8 ss8 s4 s2 so p16 p8 p4 pt", swgt=1, church=38, sag=45)
reg("Plenum", "g8 g4 gq g2 gm sg8 s4 p16 p8 p4", church=36)
reg("Toccata", "g16 g8 g4 g2 gm s4 s2 p16 p8 p4 pt", chiff=55, decay=3.4, dist=20)
reg("Great Chorus", "g8 g4 g2 gm p16 p8", swgt=0)
reg("Diapason 8", "g8 p16", swgt=0, pedmode=2)
reg("Two Diapasons", "g8 g4 p16 p8", swgt=0)
reg("Trumpet Voluntary", "gt g8 g4 p16 p8 pf8", swgt=0, dist=25)
reg("Bright Trumpet", "gt g4 g2 sg8 p16 p8", treble=3)
reg("Royal Entrance", "g8 g4 gq g2 gt so p16 p8 pt p4", cresc=0, sag=50)
reg("Soft Celeste", "ss8 sc8 p16", manual=1, swgt=0, swell=62, church=48, pedlvl=-4)
reg("Heaven Strings", "ss8 sc8 sg8 p32 p16", manual=1, swgt=0, swell=75, decay=7.5, church=55, celeste=55)
reg("Evening Prayer", "sg8 ss8 p16", manual=1, swgt=0, swell=45, boxtone=35, chiff=25)
reg("Flute 8 and 4", "sg8 s4 pf8", manual=1, swgt=0, church=30, chiff=60)
reg("Little Chiffs", "sg8 s2 pf8", manual=1, swgt=0, chiff=85, dist=10, church=20, decay=2.2)
reg("Cornet Solo", "sg8 s4 snz s2 stz p16 pf8", manual=1, swgt=0, pedlvl=-3)
reg("Nazard Song", "sg8 snz p16", manual=1, swgt=0, tremsw=1)
reg("Tierce Bells", "sg8 s4 stz p16", manual=1, swgt=0, church=45)
reg("Oboe Solo", "so sg8 p16 pf8", manual=1, swgt=0, tremsw=1, swell=78)
reg("Vox Tremula", "so sg8 sc8 p16", manual=1, swgt=0, tremsw=1, tdepth=70, trate=6.2)
reg("Gamba Choir", "ss8 sg8 s4 p16 p8", manual=1, swgt=0, swell=70)
reg("Rohr Flute", "gf8 p16 pf8", swgt=0, chiff=55)
reg("Bourdon Deep", "g16 gf8 p32 p16", swgt=0, church=40, pedlvl=2)
reg("Gemshorn Warmth", "g8 gf8 sg8 ss8 p16 pf8", warm=30)
reg("Celestial Full", "g8 gf8 g4 sg8 ss8 sc8 s4 p32 p16 p8", sw4=1, decay=6.5, church=52)
reg("Sub and Super", "g8 sg8 s4 p16", sw16=1, sw4=1, church=40)
reg("Pedal Thunder", "g8 g4 p32 p16 p8 pq p4 pt", pedlvl=4, gtped=0, sag=55)
reg("Bass Line Solo", "p16 p8 p4 ps", pedmode=2, gtped=0, swgt=0, manual=0, pedlvl=4)
reg("Pedal Keys Split", "g8 g4 sg8 p32 p16 p8 p4", pedmode=1, split=55, pedlvl=2)
reg("Schalmei Reed", "ps sg8 so p16", manual=1, swgt=0)
reg("Mighty Reeds", "gt so g8 g4 pt ps p16 p8", swped=1, church=36)
reg("Zimbel Star", "g8 g4 s4 p16 p8", zimbel=1, decay=5.5)
reg("Christmas Eve", "ss8 sc8 sg8 s4 p16 pf8", zimbel=1, manual=1, swgt=0, swell=68, zimlvl=45, church=50)
reg("Processional", "g8 g4 g2 gt sg8 so p16 p8 p4 pt", church=44, decay=6.0, sag=40)
reg("Wedding March", "g16 g8 g4 g2 gm so p16 p8 p4", church=42, chiff=45)
reg("Gospel Church", "g16 g8 gf8 g4 sg8 s4 snz p16 p8", tremsw=1, tremgt=1, tdepth=55, trate=6.6, church=26, decay=2.4, dist=15, celeste=60)
reg("Funeral Hush", "sg8 ss8 p32 p16", manual=1, swgt=0, swell=35, decay=7.0, church=55, chiff=10, sag=15)
reg("Baroque Positiv", "sg8 s4 s2 stz pf8 p4", manual=1, swgt=0, temper=1, chiff=80, church=28, decay=2.8, drift=45)
reg("Meantone Court", "g8 g4 gf8 p16 p8", temper=2, drift=40, chiff=65, church=28, decay=2.6)
reg("Kirnberger Chorale", "g8 g4 g2 sg8 p16 p8", temper=3)
reg("Old Wheezy", "gf8 g4 sg8 so p16", sag=100, drift=85, hiss=60, chiff=70, church=30, warm=30)
reg("Broken Bellows", "g16 gt ss8 p16", sag=100, drift=100, hiss=75, tremgt=1, tdepth=80, trate=3.6)
reg("Ghost Organ", "sc8 ss8 s4 p32", manual=1, swgt=0, tremsw=1, decay=10, church=80, dist=80, swell=40, celeste=90)
reg("Space Cathedral", "g8 g4 sg8 sc8 s4 p32", decay=10, church=75, size=100, predelay=80, sw4=1)
reg("Far Gallery", "g8 g4 g2 p16 p8", dist=90, church=60, decay=6.0)
reg("Close Chapel", "g8 gf8 sg8 p16", dist=0, church=14, size=25, decay=1.4, chiff=55)
reg("Dry Practice", "g8 g4 p16", church=0, dist=0, sag=0, drift=8)
reg("Crescendo Ride", "g8 p16", cresc=0, swell=80, church=40)


def main():
    levels = {}
    lv = root / "build/levels.json"
    if lv.exists():
        levels = json.loads(lv.read_text())
    ids = [p[0] for p in panel.params]
    default_on = {i for i, p in enumerate(panel.params) if p[6] == "bool" and p[2]}
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "pz_params.h"', "namespace pz {",
           "struct BankValue { int id; float value; };",
           "struct BankProgram { const char* name; int count; BankValue values[48]; };",
           "static const BankProgram factoryBank[] = {"]
    for name, stops, kw in P:
        want = {ID[ALIAS[s]] for s in stops}
        vals = {}
        for s in STOPS:
            i = ID[s]
            on = i in want
            if on != (i in default_on):
                vals[i] = 1 if on else 0
        for k, v in kw.items():
            if v != panel.params[ID[k]][2]:
                vals[ID[k]] = v
        vol = levels.get(name)
        if vol is not None:
            vals[ID["volume"]] = vol
        assert len(vals) <= 48, name
        body = ", ".join("{k%s, %s}" % (ids[i], ("%.3ff" % v) if isinstance(v, float) else v) for i, v in sorted(vals.items()))
        out.append('    {"%s", %d, {%s}},' % (name, len(vals), body))
    out += ["};", "}"]
    (root / "src/pz_bank.h").write_text("\n".join(out) + "\n", newline="\n")
    print("bank: %d programs" % len(P))


if __name__ == "__main__":
    main()
