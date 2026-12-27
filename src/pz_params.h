// Written by tools/panel.py: do not edit. The order and the ids are permanent.
#pragma once
#include "mpc_plugin.h"
namespace pz {
enum Param { kvolume, kswell, kcresc, kchurch, ktremsw, ktremgt, kzimbel, kswgt, kgbourdon, kgprincipal, kgrohr, kgoctave, kgquint, kgfifteenth, kgmixture, kgtrumpet, ksgedeckt, ksgamba, ksceleste, ksflute, ksnazard, ksflageolet, kstierce, ksoboe, kpunter, kpsubbass, kpoctave, kpgedackt, kpquint, kpchoral, kptrombone, kpschalmei, kgtped, kswped, ksw16, ksw4, kchiff, khiss, ksag, kdrift, ktrate, ktdepth, kceleste, kvelo, kmanual, kpedmode, ksplit, ktrans, ktemper, ktune, kbright, kpedlvl, ksize, kdecay, kdamp, kpredelay, kwidth, kdist, kzimlvl, kboxdepth, kboxtone, krelease, kbass, ktreble, kwarm, klamp00, klamp01, klamp02, klamp03, klamp04, klamp05, klamp06, klamp07, klamp08, klamp09, klamp10, klamp11, klamp12, Count };
constexpr int kSound = klamp00, kLevels = 4, kLamps = 13, kStops = 24;
// the stops' parameters in the engine's order: Great 0-7, Swell 8-15, Pedal 16-23
constexpr int stopParam[kStops] = {kgbourdon, kgprincipal, kgrohr, kgoctave, kgquint, kgfifteenth, kgmixture, kgtrumpet, ksgedeckt, ksgamba, ksceleste, ksflute, ksnazard, ksflageolet, kstierce, ksoboe, kpunter, kpsubbass, kpoctave, kpgedackt, kpquint, kpchoral, kptrombone, kpschalmei};
inline mpc::Param descriptor(int i) {
    switch (i) {
    case 0: return mpc::floatParam("volume","Volume",-40,6,-6,"",1);
    case 1: return mpc::floatParam("swell","Swell Pedal",0,100,80,"",0);
    case 2: return mpc::floatParam("cresc","Crescendo",0,100,0,"",0);
    case 3: return mpc::floatParam("church","Church",0,100,34,"",0);
    case 4: return mpc::boolParam("tremsw","Trem Swell",false);
    case 5: return mpc::boolParam("tremgt","Trem Great",false);
    case 6: return mpc::boolParam("zimbel","Zimbelstern",false);
    case 7: return mpc::boolParam("swgt","Swell-Great",true);
    case 8: return mpc::boolParam("gbourdon","Bourdon",false);
    case 9: return mpc::boolParam("gprincipal","Principal",true);
    case 10: return mpc::boolParam("grohr","Rohr Flute",true);
    case 11: return mpc::boolParam("goctave","Octave",true);
    case 12: return mpc::boolParam("gquint","Quint",false);
    case 13: return mpc::boolParam("gfifteenth","Fifteenth",false);
    case 14: return mpc::boolParam("gmixture","Mixture",false);
    case 15: return mpc::boolParam("gtrumpet","Trumpet",false);
    case 16: return mpc::boolParam("sgedeckt","Gedeckt",true);
    case 17: return mpc::boolParam("sgamba","Gamba",false);
    case 18: return mpc::boolParam("sceleste","Celeste",false);
    case 19: return mpc::boolParam("sflute","Flute",false);
    case 20: return mpc::boolParam("snazard","Nazard",false);
    case 21: return mpc::boolParam("sflageolet","Flageolet",false);
    case 22: return mpc::boolParam("stierce","Tierce",false);
    case 23: return mpc::boolParam("soboe","Oboe",false);
    case 24: return mpc::boolParam("punter","Untersatz",false);
    case 25: return mpc::boolParam("psubbass","Subbass",true);
    case 26: return mpc::boolParam("poctave","Octave",true);
    case 27: return mpc::boolParam("pgedackt","Gedackt",false);
    case 28: return mpc::boolParam("pquint","Quint",false);
    case 29: return mpc::boolParam("pchoral","Choral Bass",false);
    case 30: return mpc::boolParam("ptrombone","Trombone",false);
    case 31: return mpc::boolParam("pschalmei","Schalmey",false);
    case 32: return mpc::boolParam("gtped","Great-Pedal",false);
    case 33: return mpc::boolParam("swped","Swell-Pedal",false);
    case 34: return mpc::boolParam("sw16","Swell Sub 16",false);
    case 35: return mpc::boolParam("sw4","Swell Super 4",false);
    case 36: return mpc::floatParam("chiff","Chiff",0,100,40,"",0);
    case 37: return mpc::floatParam("hiss","Wind Noise",0,100,20,"",0);
    case 38: return mpc::floatParam("sag","Wind Sag",0,100,30,"",0);
    case 39: return mpc::floatParam("drift","Out of Tune",0,100,25,"",0);
    case 40: return mpc::floatParam("trate","Trem Rate",3,8,5.6,"",1);
    case 41: return mpc::floatParam("tdepth","Trem Depth",0,100,50,"",0);
    case 42: return mpc::floatParam("celeste","Celeste Beat",0,100,40,"",0);
    case 43: return mpc::floatParam("velo","Velocity",0,100,0,"",0);
    case 44: return mpc::choiceParam("manual","Keys Play",{"Great","Swell"},0);
    case 45: return mpc::choiceParam("pedmode","Pedal Keys",{"Off","Split","Bass Note"},2);
    case 46: return mpc::intParam("split","Split Point",36,72,48,"");
    case 47: return mpc::intParam("trans","Transpose",-24,24,0,"");
    case 48: return mpc::choiceParam("temper","Temperament",{"Equal","Werckmeister","Meantone","Kirnberger"},0);
    case 49: return mpc::floatParam("tune","Fine Tune",-100,100,0,"",0);
    case 50: return mpc::floatParam("bright","Brightness",-100,100,0,"",0);
    case 51: return mpc::floatParam("pedlvl","Pedal Level",-18,9,0,"",1);
    case 52: return mpc::floatParam("size","Size",0,100,70,"",0);
    case 53: return mpc::logParam("decay","Decay",0.6,10,4.5,"",1);
    case 54: return mpc::floatParam("damp","Damping",0,100,45,"",0);
    case 55: return mpc::floatParam("predelay","Pre-delay",0,120,30,"",0);
    case 56: return mpc::floatParam("width","Width",0,100,80,"",0);
    case 57: return mpc::floatParam("dist","Distance",0,100,35,"",0);
    case 58: return mpc::floatParam("zimlvl","Bell Level",0,100,55,"",0);
    case 59: return mpc::floatParam("boxdepth","Box Depth",0,100,75,"",0);
    case 60: return mpc::floatParam("boxtone","Box Tone",0,100,50,"",0);
    case 61: return mpc::logParam("release","Release",40,600,140,"",0);
    case 62: return mpc::floatParam("bass","Bass",-12,12,0,"",1);
    case 63: return mpc::floatParam("treble","Treble",-12,12,0,"",1);
    case 64: return mpc::floatParam("warm","Warmth",0,100,15,"",0);
    case 65: return mpc::floatParam("lamp00","Pipe 1",0,1,0,"",0);
    case 66: return mpc::floatParam("lamp01","Pipe 2",0,1,0,"",0);
    case 67: return mpc::floatParam("lamp02","Pipe 3",0,1,0,"",0);
    case 68: return mpc::floatParam("lamp03","Pipe 4",0,1,0,"",0);
    case 69: return mpc::floatParam("lamp04","Pipe 5",0,1,0,"",0);
    case 70: return mpc::floatParam("lamp05","Pipe 6",0,1,0,"",0);
    case 71: return mpc::floatParam("lamp06","Pipe 7",0,1,0,"",0);
    case 72: return mpc::floatParam("lamp07","Pipe 8",0,1,0,"",0);
    case 73: return mpc::floatParam("lamp08","Pipe 9",0,1,0,"",0);
    case 74: return mpc::floatParam("lamp09","Pipe 10",0,1,0,"",0);
    case 75: return mpc::floatParam("lamp10","Pipe 11",0,1,0,"",0);
    case 76: return mpc::floatParam("lamp11","Pipe 12",0,1,0,"",0);
    case 77: return mpc::floatParam("lamp12","Pipe 13",0,1,0,"",0);
    default: return {};
    }
}
constexpr const char* unitOf[] = {"dB","%","%","%","","","","","","","","","","","","","","","","","","","","","","","","","","","","","","","","","%","%","%","%","Hz","%","%","%","","","","st","","ct","","dB","%","s","%","ms","%","%","%","%","%","ms","dB","dB","%","","","","","","","","","","","","",""};
}
