// GreasyCratez Pipez: a church organ.
// SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// Signal flow (pipes, wind and keys in src/pz_engine.h, the room in src/pz_church.h):
//   keys -> pedal mode + couplers -> the wanted pipes on Great, Swell and Pedal -> one table read per bank of drawn stops
//   -> chiff; the Swell goes through its box -> wind noise, Zimbelstern -> church -> bass / treble -> warmth -> volume
//
// Parameters (list, order and ids live in tools/panel.py, which writes src/pz_params.h; never reorder them):
//   0 Volume, then PLAY (swell pedal, crescendo, church, tremulants, bells, Swell to Great), the 16 manual stops, the 8
//   pedal stops and couplers, VOICE (pipes, tremulant, keys, tuning), CHURCH (room, place, box, output), and after the
//   sound thirteen display-only lamps that light the facade.
//
// Keys: MIDI channel 1 plays the manual chosen by "Keys Play" (and the pedal, by "Pedal Keys"), channel 2 the Swell,
// channel 3 the Pedal. Mod wheel and CC 11 move the swell pedal, CC 64 holds.
//
// Realtime: no allocation, locks, files or logging in process(). Tables are built in the constructor and prepare(); a
// change of stops adds them up a few tables a block and cross-fades.
#include "pz_engine.h"
#include "pz_church.h"
#include "pz_bank.h"
#include "gc_preset_report.h"

#include <atomic>
#include <memory>

using namespace pz;

class Pipez : public mpc::Plugin {
    std::unique_ptr<Organ> organ;
    std::unique_ptr<Church> church;
    std::atomic<bool> clear{true};
    float sr = 44100, bend = 0, expr = -1, exprSeen = -1;
    float vol = 0, lowL = 0, lowR = 0, highL = 0, highR = 0;
    int shown[kLamps] = {}, liveClock = 0, liveQuiet = 0;

    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Pipez";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('P', 'p', 'e', 'z');     // == "uid" in plugin.json
        i.version = 1000;                               // 0.1.0
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 44100 * 10;
        return i;
    }
    static int pick(float x, int n) { return std::min(n - 1, std::max(0, int(x + 0.5f))); }

    // The crescendo pedal of a real organ: one control that keeps adding stops, soft ones first.
    static constexpr int kCresc[kStops] = {8, 2, 17, 1, 11, 18, 9, 3, 19, 0, 13, 5, 16, 15, 4, 21, 12, 14, 6, 20, 10, 7, 22, 23};

    void derive(const float* p) {
        Ctl& c = organ->ctl;
        c.sr = sr;
        auto pc = [&](int k) { return p[k] * 0.01f; };
        auto on = [&](int k) { return p[k] > 0.5f; };
        for (int s = 0; s < kStops; s++) c.drawn[s] = on(stopParam[s]);
        const int extra = int(pc(kcresc) * kStops + 0.5f);
        for (int i = 0; i < extra && i < kStops; i++) c.drawn[kCresc[i]] = true;
        c.tremSw = on(ktremsw); c.tremGt = on(ktremgt); c.zimbel = on(kzimbel);
        c.swgt = on(kswgt) || (extra >= 6); c.gtped = on(kgtped); c.swped = on(kswped); c.sw16 = on(ksw16); c.sw4 = on(ksw4);
        c.manual = pick(p[kmanual], 2); c.pedmode = pick(p[kpedmode], 3);
        c.split = int(p[ksplit] + 0.5f); c.trans = int(std::floor(p[ktrans] + 0.5f)); c.temper = pick(p[ktemper], 4);
        c.chiff = pc(kchiff); c.hiss = pc(khiss); c.sag = pc(ksag); c.drift = pc(kdrift);
        c.trate = p[ktrate]; c.tdepth = pc(ktdepth); c.celeste = pc(kceleste); c.velo = pc(kvelo);
        c.tune = p[ktune]; c.bright = pc(kbright); c.pedlvl = dB(p[kpedlvl]);
        c.swell = expr >= 0 ? expr : pc(kswell);
        c.boxdepth = pc(kboxdepth); c.boxtone = pc(kboxtone); c.release = p[krelease] * 0.001f;
        c.dist = pc(kdist); c.zimlvl = pc(kzimlvl); c.width = pc(kwidth); c.bend = 2.0f * bend;
        church->set(pc(ksize), p[kdecay], pc(kdamp), (p[kpredelay] + 40.0f * c.dist) * 0.001f);
    }

    void midi(const mpc::MidiEvent& e) {
        const int ch = e.channel();
        if (e.isNoteOn()) { organ->noteOn(ch, e.note() & 127, e.velocity()); return; }
        if (e.isNoteOff()) { organ->noteOff(ch, e.note() & 127); return; }
        if (e.isPitchBend()) { bend = float(e.pitchBend()) / 8192.0f; return; }
        if (!e.isController()) return;
        const int cc = e.controller(), v = e.controllerValue();
        if (cc == 1 || cc == 11) expr = float(v) / 127.0f;
        else if (cc == 64) organ->sustain(v >= 64);
        else if (cc == 121) { bend = 0; expr = -1; organ->sustain(false); }
        else if (cc == 120 || cc == 123) organ->allOff(cc == 120);
    }

    // bass and treble shelves, a touch of soft saturation, the volume
    void finishOut(const float* p, float* l, float* r, int n) {
        const float kl = onePole(220, sr), kh = onePole(3200, sr);
        const float bg = dB(p[kbass]) - 1.0f, tg = dB(p[ktreble] + p[kbright] * 0.08f) - 1.0f;
        const float warm = p[kwarm] * 0.01f, drive = 1.0f + 2.5f * warm, make = 1.0f / (1.0f + 1.1f * warm);
        const float target = dB(p[kvolume]);
        for (int i = 0; i < n; i++) {
            vol += (target - vol) * 0.002f;
            float* ch[2] = {&l[i], &r[i]};
            float* lo[2] = {&lowL, &lowR};
            float* hi[2] = {&highL, &highR};
            for (int c = 0; c < 2; c++) {
                float x = *ch[c];
                *lo[c] += kl * (x - *lo[c]);
                *hi[c] += kh * (x - *hi[c]);
                x += bg * *lo[c] + tg * (x - *hi[c]);
                x *= drive;
                x = x > 3 ? 1.0f : x < -3 ? -1.0f : x * (27 + x * x) / (27 + 9 * x * x);
                *ch[c] = x * make * vol;
            }
        }
    }

    void show(int frames) {
        if (liveQuiet > 0) { liveQuiet -= frames; return; }
        if ((liveClock -= frames) > 0) return;
        liveClock = int(sr / 15);
        int sent = 0;
        for (int i = 0; i < kLamps && sent < 6; i++) {
            const float x = organ->lamp[i];
            const int lv = x > 0.6f ? 3 : x > 0.3f ? 2 : x > 0.08f ? 1 : 0;
            if (lv == shown[i]) continue;
            shown[i] = lv;
            const float value = float(lv) / float(kLevels - 1);
            set(klamp00 + i, value);
            notifyHostParameterChanged(klamp00 + i);
            sent++;
        }
    }

public:
    Pipez() : mpc::Plugin(infoForHost()), organ(std::make_unique<Organ>()), church(std::make_unique<Church>()) {
        std::vector<float> seed(Count);
        for (int j = 0; j < Count; j++) {
            auto d = descriptor(j);
            if (j >= kSound) d.automatable = false;
            addParam(d);
            seed[j] = d.def;
        }
        for (const auto& program : factoryBank) {
            std::vector<float> v = seed;
            for (int j = 0; j < program.count; j++) v[program.values[j].id] = program.values[j].value;
            addProgram(program.name, v);
        }
        organ->tab.build(sr);
        organ->reset(sr);
        church->reset(sr);
    }

    bool formatValue(int index, float value, std::string& out) override {
        if (index >= Count) return false;
        if (index >= kSound) { out.clear(); return true; }
        const Param pm = Param(index);
        char b[32];
        const int n = int(std::floor(value + 0.5f));
        auto say = [&](const char* s) { out = s; return true; };
        if (param(index).kind == mpc::Param::Kind::Bool) return say(value > 0.5f ? "Drawn" : "In");
        if (pm == kbright) { if (!n) return say("Stock"); std::snprintf(b, sizeof b, "%+d", n); return say(b); }
        if (pm == ksplit) {
            static const char* nm[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
            std::snprintf(b, sizeof b, "%s%d", nm[((n % 12) + 12) % 12], n / 12 - 1); return say(b);
        }
        if (pm == ktrans) { std::snprintf(b, sizeof b, "%+d st", n); return say(n ? b : "0 st"); }
        const char* u = unitOf[index];
        if (!*u) return false;
        out = param(index).display(value) + " " + u;
        return true;
    }

    void prepare(double rate, int) override {
        const float next = rate >= 16000 && rate <= 192000 ? float(rate) : 44100.0f;
        if (next != sr) { sr = next; organ->tab.build(sr); }
        reset();
    }
    void reset() override { clear.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override {
        if (ctx.numOutputs < 1) return;
        float p[Count];
        for (int j = 0; j < Count; j++) {
            const float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }
        if (p[kswell] != exprSeen) { exprSeen = p[kswell]; expr = -1; }      // the knob takes the swell back from the wheel
        if (clear.exchange(false, std::memory_order_acq_rel)) {
            bend = 0; expr = -1;
            organ->reset(sr); church->reset(sr);
            vol = dB(p[kvolume]); lowL = lowR = highL = highR = 0;
            liveQuiet = int(2 * sr); std::memset(shown, 0, sizeof shown);
            derive(p);
            organ->settle();
        }
        derive(p);
        int event = 0, done = 0;
        while (done < ctx.numFrames) {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= done) midi(ctx.midi[event++]);
            organ->ctl.bend = 2.0f * bend;
            if (expr >= 0) organ->ctl.swell = expr;
            int n = std::min(TICK, ctx.numFrames - done);
            if (event < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[event].sampleOffset - done));
            organ->update();
            float l[TICK], r[TICK];
            organ->render(l, r, n);
            church->process(l, r, n, p[kchurch] * 0.01f);
            finishOut(p, l, r, n);
            for (int i = 0; i < n; i++) {
                ctx.outputs[0][done + i] = l[i];
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = r[i];
            }
            done += n;
        }
        while (event < ctx.numMidiEvents) midi(ctx.midi[event++]);
        show(ctx.numFrames);
    }

    Organ& engine() { return *organ; }       // for the probe
};
constexpr int Pipez::kCresc[kStops];
GC_PLUGIN_ENTRY(Pipez)
