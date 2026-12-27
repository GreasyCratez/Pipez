// Pipez engine: the pipes, the wind and the keys. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// How an organ is made cheap enough for an MPC
//   A rank of pipes is one spectrum played at one multiple of a division's lowest pitch. So every stop is computed once as a
//   single-cycle table per octave (spectrum at that footage, formants at real frequencies, mixtures breaking back), and the
//   drawn stops of one "bank" (flutes, principals, reeds, celeste) are added into one table. A sounding key then costs one
//   table read per bank, however many stops are drawn. Each bank keeps its own slightly different tuning and speech time,
//   which is what keeps a registration from sounding like one synth wave.
//
// Pipes are switched, not triggered: once a block the wanted set of (division, note) is worked out from the keys, the pedal
// mode and the couplers, and voices start or stop to match. So a coupler drawn while keys are held sounds at once.
#pragma once
#include "pz_params.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace pz {

constexpr int TABLE = 2048, ZONES = 8, BANKS = 4, DIVS = 3, VOICES = 64, TICK = 32;
enum { GT, SW, PD };                                   // divisions
enum { FLUTE, PRIN, REED, CELE };                      // banks
constexpr float kPi = 3.14159265358979f;

inline float dB(float x) { return std::pow(10.0f, x / 20.0f); }
inline float onePole(float hz, float sr) { return 1.0f - std::exp(-2 * kPi * hz / sr); }

struct Rng {
    uint32_t s = 0x9E3779B9u;
    float uni() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return float(s >> 8) * (1.0f / 16777216.0f); }
    float bi() { return 2 * uni() - 1; }
};

// ---- the pipes ------------------------------------------------------------------------------------------------
enum Family { BOURDON, PRINCIPAL, ROHR, OPENFLUTE, STRING, TRUMPET, OBOE, TROMBONE, SCHALMEI, MIXTURE };
struct StopDef { int div, bank, family; float mult, level; };
// mult = times the division's lowest pitch (Great and Swell: 16 foot = 1; Pedal: 32 foot = 1)
static const StopDef kStopDef[kStops] = {
    {GT, FLUTE, BOURDON, 1, 0.80f}, {GT, PRIN, PRINCIPAL, 2, 1.00f}, {GT, FLUTE, ROHR, 2, 0.78f},
    {GT, PRIN, PRINCIPAL, 4, 0.62f}, {GT, PRIN, PRINCIPAL, 6, 0.34f}, {GT, PRIN, PRINCIPAL, 8, 0.40f},
    {GT, PRIN, MIXTURE, 2, 0.34f}, {GT, REED, TRUMPET, 2, 0.85f},

    {SW, FLUTE, BOURDON, 2, 0.85f}, {SW, PRIN, STRING, 2, 0.60f}, {SW, CELE, STRING, 2, 0.52f}, {SW, FLUTE, OPENFLUTE, 4, 0.55f},
    {SW, FLUTE, OPENFLUTE, 6, 0.34f}, {SW, FLUTE, OPENFLUTE, 8, 0.34f}, {SW, FLUTE, OPENFLUTE, 10, 0.26f}, {SW, REED, OBOE, 2, 0.70f},

    {PD, FLUTE, BOURDON, 1, 0.95f}, {PD, FLUTE, BOURDON, 2, 1.00f}, {PD, PRIN, PRINCIPAL, 4, 0.80f}, {PD, FLUTE, BOURDON, 4, 0.68f},
    {PD, PRIN, PRINCIPAL, 6, 0.30f}, {PD, PRIN, PRINCIPAL, 8, 0.46f}, {PD, REED, TROMBONE, 2, 0.95f}, {PD, REED, SCHALMEI, 8, 0.48f},
};

class Tables {
public:
    // one stop, one octave zone: a single cycle of the division's lowest pitch
    float stop[kStops][ZONES][TABLE];
    // the drawn stops added up: [which buffer][division][bank][zone]
    float mix[2][DIVS][BANKS][ZONES][TABLE];
    float sine[TABLE];

    static float zoneNote(int z) { return 30.0f + 12.0f * z; }                 // the middle of a zone's octave
    static int zoneOf(int note) { return std::min(ZONES - 1, std::max(0, (note - 24) / 12)); }
    static float fundamental(int div, float note) {                           // Hz of the division's lowest rank
        return 440.0f * std::pow(2.0f, (note - 69.0f) / 12.0f) * (div == PD ? 0.25f : 0.5f);
    }

    void build(float sr) {
        for (int i = 0; i < TABLE; i++) sine[i] = std::sin(2 * kPi * i / TABLE);
        static float amp[TABLE / 2];
        const float nyq = 0.45f * sr;
        for (int s = 0; s < kStops; s++) {
            const StopDef& d = kStopDef[s];
            for (int z = 0; z < ZONES; z++) {
                const float f0 = fundamental(d.div, zoneNote(z));
                const float top = fundamental(d.div, zoneNote(z) + 6);         // the zone's highest note must not alias
                const int maxH = std::max(1, std::min(TABLE / 2 - 1, int(nyq / top)));
                std::memset(amp, 0, sizeof amp);
                if (d.family == MIXTURE) {
                    // four principal ranks above the 8 foot: 2', 1 1/3', 1', 2/3'; a rank too high breaks back an octave
                    static const int rank[4] = {4, 6, 8, 12};
                    for (int r = 0; r < 4; r++) {
                        float m = float(rank[r]) * d.mult;
                        while (m * f0 > 5200.0f && m > 2) m *= 0.5f;
                        spectrum(amp, maxH, PRINCIPAL, int(m + 0.5f), f0, 0.55f);
                    }
                } else spectrum(amp, maxH, Family(d.family), int(d.mult + 0.5f), f0, 1.0f);
                // the same small phase for the same harmonic in every table, so octave stops add without cancelling
                float* t = stop[s][z];
                std::memset(t, 0, sizeof(float) * TABLE);
                for (int h = 1; h <= maxH; h++) {
                    if (amp[h] == 0) continue;
                    const uint32_t ph = uint32_t((h * h) % 97) * (TABLE / 97);
                    const float a = amp[h] * d.level;
                    for (int i = 0; i < TABLE; i++) t[i] += a * sine[(uint32_t(h) * uint32_t(i) + ph) & (TABLE - 1)];
                }
            }
        }
    }

private:
    static void spectrum(float* amp, int maxH, Family fam, int mult, float f0, float level) {
        const float f = f0 * mult;                                            // this rank's own fundamental
        float norm = 0, a[64] = {};
        int n = 40;
        auto bump = [](float x, float c, float w) { const float u = std::log2(x / c) / w; return std::exp(-u * u); };
        for (int k = 1; k <= n; k++) {
            const float fk = f * k;
            float v = 0;
            switch (fam) {
            case BOURDON: v = k == 1 ? 1.0f : k == 3 ? 0.14f : k == 5 ? 0.035f : k == 7 ? 0.012f : k == 2 ? 0.025f : 0; break;
            case ROHR: v = k == 1 ? 1.0f : k == 2 ? 0.05f : k == 3 ? 0.22f : k == 4 ? 0.03f : k == 5 ? 0.11f : k == 7 ? 0.03f : 0; break;
            case OPENFLUTE: v = k == 1 ? 1.0f : k == 2 ? 0.20f : k == 3 ? 0.07f : k == 4 ? 0.03f : k == 5 ? 0.012f : 0; break;
            case PRINCIPAL: v = 1.0f / std::pow(float(k), 1.55f) * (k & 1 ? 1.0f : 0.82f); if (fk > 7000) v *= 0.3f; if (k > 20) v = 0; break;
            case STRING: v = (k == 1 ? 0.45f : 1.0f / std::pow(float(k), 0.85f)) * (0.55f + bump(fk, 2200, 1.4f)); if (fk > 8000) v *= 0.35f; if (k > 30) v = 0; break;
            case TRUMPET: v = (1.0f / std::pow(float(k), 0.55f)) * (0.18f + bump(fk, 1300, 1.0f) + 0.45f * bump(fk, 3000, 0.7f)); if (fk > 6500) v *= 0.3f; break;
            case OBOE: v = (1.0f / std::pow(float(k), 0.6f)) * (0.10f + bump(fk, 1150, 0.55f) + 0.55f * bump(fk, 2900, 0.45f)); if (fk > 6000) v *= 0.3f; break;
            case TROMBONE: v = (1.0f / std::pow(float(k), 0.6f)) * (0.25f + bump(fk, 480, 1.0f) + 0.35f * bump(fk, 1500, 0.8f)); if (fk > 3500) v *= 0.3f; break;
            case SCHALMEI: v = (k & 1 ? 1.0f : 0.35f) / std::pow(float(k), 0.6f) * (0.2f + bump(fk, 1700, 0.8f)); if (fk > 6000) v *= 0.3f; break;
            default: break;
            }
            a[k] = v;
            norm += v * v;
        }
        // reeds and strings keep their loudness whatever formants sit where
        const bool norming = fam == STRING || fam == TRUMPET || fam == OBOE || fam == TROMBONE || fam == SCHALMEI;
        const float g = level * (norming && norm > 0 ? 1.05f / std::sqrt(norm) : 1.0f);
        for (int k = 1; k <= n; k++) {
            const int h = k * mult;
            if (h > maxH || h >= TABLE / 2) break;
            amp[h] += a[k] * g;
        }
    }
};

// ---- settings for a block ---------------------------------------------------------------------------------------
struct Ctl {
    float sr = 44100;
    bool drawn[kStops] = {};
    bool tremSw = false, tremGt = false, zimbel = false, swgt = false, gtped = false, swped = false, sw16 = false, sw4 = false;
    int manual = 0, pedmode = 2, split = 48, trans = 0, temper = 0;
    float chiff = 0.4f, hiss = 0.2f, sag = 0.3f, drift = 0.25f, trate = 5.6f, tdepth = 0.5f, celeste = 0.4f, velo = 0;
    float tune = 0, bright = 0, pedlvl = 1, swell = 0.8f, boxdepth = 0.75f, boxtone = 0.5f, release = 0.14f, dist = 0.35f;
    float zimlvl = 0.55f, width = 0.8f, bend = 0;
};

struct Voice {
    bool active = false, held = false;
    int div = 0, note = 0;
    float env[BANKS] = {};
    float phase[BANKS] = {}, detune[BANKS] = {1, 1, 1, 1};
    float chiffEnv = 0, chiffLp = 0, chiffBp = 0, chiffF = 0.1f, chiffLevel = 0;
    float panL = 0.7f, panR = 0.7f, age = 0;
};

class Organ {
public:
    Tables tab;
    Ctl ctl;
    Voice v[VOICES];
    float pressure = 1;                                   // the wind: 1 = full
    float lamp[kLamps] = {};                              // 0..1, how brightly each facade pipe glows
    int sounding = 0;

    // keys: which are held, on which manual (bit 0 great/played manual, bit 1 swell, bit 2 pedal channel), and the velocity
    uint8_t key[128] = {}, latch[128] = {}, vel[128] = {};
    bool pedalDown = false;

    void reset(float sr) {
        ctl.sr = sr;
        for (auto& x : v) x = Voice{};
        std::memset(key, 0, sizeof key); std::memset(latch, 0, sizeof latch);
        pedalDown = false; pressure = 1; windV = 0; lfo[0] = lfo[1] = 0; sounding = 0;
        std::memset(lamp, 0, sizeof lamp);
        std::memset(boxL, 0, sizeof boxL); std::memset(boxR, 0, sizeof boxR);
        for (auto& b : bell) b = Bell{};
        zimWait = 0; noiseLp = noiseHp = 0;
        front = 0; fade = 1; building = -1;
        for (int d = 0; d < DIVS; d++) for (int b = 0; b < BANKS; b++) for (int z = 0; z < ZONES; z++)
            std::memset(tab.mix[0][d][b][z], 0, sizeof(float) * TABLE);
        std::memset(mask, 0, sizeof mask); std::memset(bankOn, 0, sizeof bankOn); std::memset(oldBank, 0, sizeof oldBank);
    }

    // Build every table of the drawn stops at once (only for prepare() and tests).
    void settle() {
        buildStep(1 << 30);
        fade = 1;
    }

    void noteOn(int ch, int note, int velocity) {
        const uint8_t bit = ch == 1 ? 2 : ch == 2 ? 4 : 1;
        key[note] |= bit; latch[note] &= ~bit; vel[note] = uint8_t(velocity);
    }
    void noteOff(int ch, int note) {
        const uint8_t bit = ch == 1 ? 2 : ch == 2 ? 4 : 1;
        if (!(key[note] & bit)) return;
        key[note] &= ~bit;
        if (pedalDown) latch[note] |= bit;
    }
    void sustain(bool down) {
        pedalDown = down;
        if (!down) std::memset(latch, 0, sizeof latch);
    }
    void allOff(bool now) {
        std::memset(key, 0, sizeof key); std::memset(latch, 0, sizeof latch); pedalDown = false;
        if (now) for (auto& x : v) x.active = false;
    }

    // ---- once a block: registrations, wanted pipes ------------------------------------------------------------
    void update() {
        buildStep(10);
        wanted();
    }

    // Renders n <= TICK frames of the three divisions: outG (great), outS (swell, already boxed), outP (pedal), stereo.
    void render(float* L, float* R, int n) {
        const float sr = ctl.sr, dt = n / sr;
        wind(dt);
        float tremAmp[2], tremPitch[2];
        for (int k = 0; k < 2; k++) {                   // 0 swell, 1 great
            lfo[k] += ctl.trate * (k ? 0.93f : 1.0f) * dt; lfo[k] -= std::floor(lfo[k]);
            const bool on = k ? ctl.tremGt : ctl.tremSw;
            tremGain[k] += ((on ? 1.0f : 0.0f) - tremGain[k]) * std::min(1.0f, dt / 0.25f);
            const float s = tab.sine[int(lfo[k] * TABLE) & (TABLE - 1)] * tremGain[k] * ctl.tdepth;
            tremAmp[k] = 1.0f + 0.30f * s; tremPitch[k] = 1.0f + 0.0075f * s;
        }
        float dl[DIVS][TICK] = {}, dr[DIVS][TICK] = {};
        const float relK = std::exp(-1.0f / (std::max(0.02f, ctl.release) * 0.28f * sr));
        const float fadeStep = 1.0f / (0.012f * sr);
        const float fade0 = fade;
        sounding = 0;
        float want[kLamps] = {};
        for (auto& x : v) {
            if (!x.active) continue;
            sounding++;
            x.age += dt;
            const int zone = Tables::zoneOf(x.note), d = x.div;
            const int t = d == SW ? 0 : d == GT ? 1 : -1;
            const float wp = 1.0f + (pressure - 1.0f) * 0.06f;               // low wind: a little flat
            const float pitch = wp * (t >= 0 ? tremPitch[t] : 1.0f);
            const float amp = (0.35f + 0.65f * pressure) * (t >= 0 ? tremAmp[t] : 1.0f) * (d == PD ? ctl.pedlvl : 1.0f);
            const float base = Tables::fundamental(d, float(x.note) + cents(x.note) * 0.01f + ctl.tune * 0.01f + ctl.bend) / sr;
            // low pipes speak slowly, high ones at once
            const float big = std::min(3.0f, std::max(0.35f, std::pow(2.0f, (60.0f - x.note) / 24.0f)));
            float peak = 0;
            for (int b = 0; b < BANKS; b++) {
                if (!bankOn[d][b] && !oldBank[d][b]) continue;
                static const float speak[BANKS] = {0.028f, 0.022f, 0.012f, 0.070f};
                const float atk = 1.0f - std::exp(-1.0f / (speak[b] * big * (1.0f + ctl.dist) * sr));
                float inc = base * x.detune[b] * pitch * TABLE;
                if (b == CELE) inc *= 1.0f + 0.0009f + 0.0052f * ctl.celeste;
                const float* a = tab.mix[front][d][b][zone];
                const float* o = tab.mix[front ^ 1][d][b][zone];
                const float target = x.held ? 1.0f : 0.0f;
                const float k = x.held ? atk : 1.0f - relK;
                float e = x.env[b], ph = x.phase[b], f = fade0;
                const float gl = x.panL * amp * 0.095f, gr = x.panR * amp * 0.095f;
                for (int i = 0; i < n; i++) {
                    e += (target - e) * k;
                    const int p = int(ph);
                    const float fr = ph - p;
                    const int i0 = p & (TABLE - 1), i1 = (p + 1) & (TABLE - 1);
                    float s = a[i0] + (a[i1] - a[i0]) * fr;
                    if (f < 1) { const float so = o[i0] + (o[i1] - o[i0]) * fr; s = so + (s - so) * f; f = std::min(1.0f, f + fadeStep); }
                    s *= e;
                    dl[d][i] += s * gl; dr[d][i] += s * gr;
                    ph += inc; if (ph >= TABLE) ph -= TABLE * float(int(ph / TABLE));
                }
                x.env[b] = e; x.phase[b] = ph;
                peak = std::max(peak, e);
            }
            // the cough of a pipe starting: a puff of noise around a few times its pitch
            if (x.chiffEnv > 0.0005f) {
                const float dec = std::exp(-1.0f / (0.028f * big * sr));
                const float f = x.chiffF;
                for (int i = 0; i < n; i++) {
                    const float in = rng.bi();
                    x.chiffLp += f * x.chiffBp;
                    const float hp = in - x.chiffLp - 0.28f * x.chiffBp;
                    x.chiffBp += f * hp;
                    const float s = x.chiffBp * x.chiffEnv * x.chiffLevel * amp;
                    dl[d][i] += s * x.panL; dr[d][i] += s * x.panR;
                    x.chiffEnv *= dec;
                }
            }
            if (!x.held && peak < 0.0006f) { x.active = false; continue; }
            // facade: thirteen pipes across the sounding range
            const int snd = x.note - (d == PD ? 24 : 12);
            const int li = std::min(kLamps - 1, std::max(0, (snd - 12) * kLamps / 72));
            want[li] = std::max(want[li], std::min(1.0f, peak * (d == SW ? 0.45f + 0.55f * ctl.swell : 1.0f)));
        }
        for (int i = 0; i < kLamps; i++) lamp[i] = want[i] > lamp[i] ? want[i] : std::max(want[i], lamp[i] - dt * 3.0f);
        fade = std::min(1.0f, fade + fadeStep * n);
        if (fade >= 1) std::memset(oldBank, 0, sizeof oldBank);

        swellBox(dl[SW], dr[SW], n);
        // wind hiss: steady air through the open pallets
        const float hissTarget = ctl.hiss * ctl.hiss * 0.020f * std::min(1.0f, std::sqrt(float(sounding) / 8.0f));
        const float kl = onePole(3800, sr), kh = onePole(700, sr);
        for (int i = 0; i < n; i++) {
            hissGain += (hissTarget - hissGain) * 0.001f;
            noiseLp += kl * (rng.bi() - noiseLp); noiseHp += kh * (noiseLp - noiseHp);
            const float w = (noiseLp - noiseHp) * hissGain;
            L[i] = dl[GT][i] + dl[SW][i] + dl[PD][i] + w;
            R[i] = dr[GT][i] + dr[SW][i] + dr[PD][i] - w;
        }
        bells(L, R, n);
    }

    bool anyBankBuilding() const { return building >= 0; }

private:
    struct Bell { float y1 = 0, y2 = 0, c = 0, r = 0, z1 = 0, z2 = 0, d = 0, q = 0, panL = 0.7f, panR = 0.7f; };
    Bell bell[8];
    float zimWait = 0;
    Rng rng;
    float windV = 0, lfo[2] = {}, tremGain[2] = {};
    float boxL[3] = {}, boxR[3] = {};
    float noiseLp = 0, noiseHp = 0, hissGain = 0, boxGain = 1;
    int front = 0, building = -1;                   // building: next table index to make, -1 = idle
    float fade = 1;
    uint32_t mask[DIVS][BANKS] = {};                // the stops in each bank of the front tables
    uint32_t nextMask[DIVS][BANKS] = {};
    bool bankOn[DIVS][BANKS] = {}, oldBank[DIVS][BANKS] = {};

    float cents(int note) const {
        static const float t[4][12] = {
            {0},
            {0, -9.8f, -7.8f, -5.9f, -9.8f, -2.0f, -11.7f, -3.9f, -7.8f, -11.7f, -3.9f, -7.8f},          // Werckmeister III
            {0, -24.0f, -6.8f, 10.3f, -13.7f, 3.4f, -20.5f, -3.4f, -27.4f, -10.3f, 6.8f, -17.1f},        // quarter-comma meantone
            {0, -9.8f, -6.8f, -5.9f, -13.7f, -2.0f, -9.8f, -3.4f, -7.8f, -10.3f, -3.9f, -11.7f},         // Kirnberger III
        };
        static const float a4[4] = {0, -11.7f, -10.3f, -10.3f};                                          // keep A where it was
        return t[ctl.temper][((note % 12) + 12) % 12] - a4[ctl.temper];
    }

    // Add the drawn stops into the back buffer, a few tables a block; when all are made, cross-fade to them.
    void buildStep(int budget) {
        if (building < 0) {
            if (fade < 1) return;
            bool change = false;
            for (int d = 0; d < DIVS; d++) for (int b = 0; b < BANKS; b++) nextMask[d][b] = 0;
            for (int s = 0; s < kStops; s++) if (ctl.drawn[s]) nextMask[kStopDef[s].div][kStopDef[s].bank] |= 1u << s;
            for (int d = 0; d < DIVS; d++) for (int b = 0; b < BANKS; b++) change |= nextMask[d][b] != mask[d][b];
            if (!change) return;
            building = 0;
        }
        const int total = DIVS * BANKS * ZONES, back = front ^ 1;
        for (int done = 0; done < budget && building < total; building++) {
            const int d = building / (BANKS * ZONES), b = (building / ZONES) % BANKS, z = building % ZONES;
            float* out = tab.mix[back][d][b][z];
            std::memset(out, 0, sizeof(float) * TABLE);
            for (int s = 0; s < kStops; s++)
                if (nextMask[d][b] & (1u << s)) {
                    const float* in = tab.stop[s][z];
                    for (int i = 0; i < TABLE; i++) out[i] += in[i];
                }
            done += nextMask[d][b] ? 1 : 0;                  // empty tables cost next to nothing
        }
        if (building < total) return;
        building = -1;
        front = back;
        fade = 0;
        for (int d = 0; d < DIVS; d++) for (int b = 0; b < BANKS; b++) {
            oldBank[d][b] = mask[d][b] != 0;
            mask[d][b] = nextMask[d][b];
            bankOn[d][b] = mask[d][b] != 0;
        }
    }

    // The pipes that should be sounding, from keys, pedal mode and couplers.
    void wanted() {
        uint8_t want[DIVS][128] = {};
        bool great[128] = {}, swell[128] = {}, pedal[128] = {};
        int lowest = -1;
        for (int n = 0; n < 128; n++) {
            const uint8_t k = key[n] | latch[n];
            if (!k) continue;
            const int m = n + ctl.trans;
            if (m < 0 || m > 127) continue;
            if (k & 4) pedal[m] = true;
            if (k & 2) swell[m] = true;
            if (k & 1) {
                if (ctl.pedmode == 1 && n < ctl.split) pedal[m] = true;
                else {
                    (ctl.manual ? swell : great)[m] = true;
                    if (lowest < 0) lowest = m;
                }
            }
        }
        if (ctl.pedmode == 2 && lowest >= 0) pedal[lowest] = true;
        for (int n = 0; n < 128; n++) {
            if (ctl.gtped && pedal[n]) great[n] = true;
            if (ctl.swped && pedal[n]) swell[n] = true;
            if (ctl.swgt && great[n]) swell[n] = true;
        }
        for (int n = 0; n < 128; n++) {
            if (pedal[n]) want[PD][n] = 1;
            if (great[n]) want[GT][n] = 1;
            if (swell[n]) {
                want[SW][n] = 1;
                if (ctl.sw16 && n >= 12) want[SW][n - 12] = 1;
                if (ctl.sw4 && n + 12 < 128) want[SW][n + 12] = 1;
            }
        }
        for (auto& x : v) {
            if (!x.active) continue;
            if (want[x.div][x.note]) { want[x.div][x.note] = 0; if (!x.held) speak(x); x.held = true; }
            else x.held = false;
        }
        for (int d = 0; d < DIVS; d++) {
            bool any = false;
            for (int b = 0; b < BANKS; b++) any |= bankOn[d][b];
            if (!any) continue;                                       // no stop drawn: no pipe
            for (int n = 0; n < 128; n++) if (want[d][n]) start(d, n);
        }
    }

    void speak(Voice& x) {
        const float big = std::min(3.0f, std::max(0.35f, std::pow(2.0f, (60.0f - x.note) / 24.0f)));
        const float f = 440.0f * std::pow(2.0f, (x.note - 69.0f) / 12.0f) * (2.6f + rng.uni());
        x.chiffF = 2 * std::sin(kPi * std::min(0.16f, f / ctl.sr));
        x.chiffEnv = 1;
        const float touch = 1.0f + ctl.velo * (vel[x.note < 128 ? x.note : 127] / 127.0f - 0.6f) * 2.0f;
        x.chiffLevel = ctl.chiff * ctl.chiff * 0.075f * (1.0f - 0.6f * ctl.dist) * std::max(0.0f, touch) / big;
    }

    void start(int d, int n) {
        int slot = -1;
        float worst = -1;
        for (int i = 0; i < VOICES; i++) {
            if (!v[i].active) { slot = i; break; }
            const float score = (v[i].held ? 0.0f : 100.0f) + v[i].age;
            if (score > worst) { worst = score; slot = i; }
        }
        Voice& x = v[slot];
        x = Voice{};
        x.active = x.held = true; x.div = d; x.note = n;
        for (int b = 0; b < BANKS; b++) {
            x.detune[b] = 1.0f + rng.bi() * (0.0003f + 0.0035f * ctl.drift * ctl.drift);
            x.phase[b] = rng.uni() * TABLE;
        }
        // the chest: even notes stand on the C side, odd on the C sharp side, the bass furthest out
        const float side = (n & 1) ? 1.0f : -1.0f;
        const float spread = std::min(1.0f, std::max(0.12f, (84.0f - n) / 48.0f));
        const float p = 0.5f + 0.5f * side * spread * ctl.width * (d == PD ? 0.45f : 0.85f);
        x.panL = std::cos(p * kPi * 0.5f); x.panR = std::sin(p * kPi * 0.5f);
        speak(x);
    }

    // The wind reservoir: big chords and low pipes draw it down, and it answers with a little bounce.
    void wind(float dt) {
        float demand = 0;
        for (auto& x : v) if (x.active && x.held) demand += std::min(3.0f, std::pow(2.0f, (60.0f - x.note) / 24.0f));
        const float target = 1.0f - ctl.sag * 0.55f * demand / (demand + 14.0f);
        const float w = 2 * kPi * 3.2f;
        windV += (w * w * (target - pressure) - 2 * 0.45f * w * windV) * dt;
        pressure += windV * dt;
        pressure = std::min(1.15f, std::max(0.5f, pressure));
    }

    // Shutters in front of the Swell: shutting them takes the top off first, then the level.
    void swellBox(float* l, float* r, int n) {
        const float open = ctl.swell;
        const float shut = (1.0f - open) * ctl.boxdepth;
        const float hz = 16000.0f * std::pow(2.0f, -shut * (3.0f + 3.0f * (1.0f - ctl.boxtone)));
        const float k = onePole(std::min(hz, ctl.sr * 0.45f), ctl.sr);
        const float g = dB(-22.0f * shut);
        for (int i = 0; i < n; i++) {
            boxGain += (g - boxGain) * 0.002f;
            boxL[0] += k * (l[i] - boxL[0]); boxL[1] += k * (boxL[0] - boxL[1]);
            boxR[0] += k * (r[i] - boxR[0]); boxR[1] += k * (boxR[0] - boxR[1]);
            l[i] = boxL[1] * boxGain; r[i] = boxR[1] * boxGain;
        }
    }

    // Zimbelstern: a wind wheel that strikes a ring of small bells, not quite evenly.
    void bells(float* l, float* r, int n) {
        static const float hz[8] = {2093.0f, 2349.3f, 2637.0f, 3136.0f, 3520.0f, 2793.8f, 3951.1f, 4186.0f};
        const float sr = ctl.sr;
        if (ctl.zimbel) {
            zimWait -= n / sr;
            if (zimWait <= 0) {
                zimWait = 0.085f + 0.07f * rng.uni();
                const int i = int(rng.uni() * 7.99f);
                Bell& b = bell[i];
                const float w = 2 * kPi * hz[i] / sr, w2 = 2 * kPi * std::min(0.45f * sr, hz[i] * 2.76f) / sr;
                const float a = ctl.zimlvl * 0.030f * (0.6f + 0.4f * rng.uni());
                b.r = std::exp(-1.0f / (0.55f * sr)); b.c = 2 * std::cos(w) * b.r;
                b.q = std::exp(-1.0f / (0.16f * sr)); b.d = 2 * std::cos(w2) * b.q;
                b.y1 += a * std::sin(w); b.z1 += 0.5f * a * std::sin(w2);
                const float p = 0.15f + 0.7f * (i / 7.0f);
                b.panL = std::cos(p * kPi * 0.5f); b.panR = std::sin(p * kPi * 0.5f);
            }
        }
        for (auto& b : bell) {
            if (std::fabs(b.y1) + std::fabs(b.y2) < 1e-6f) continue;
            const float r2 = b.r * b.r, q2 = b.q * b.q;
            for (int i = 0; i < n; i++) {
                const float y = b.c * b.y1 - r2 * b.y2; b.y2 = b.y1; b.y1 = y;
                const float z = b.d * b.z1 - q2 * b.z2; b.z2 = b.z1; b.z1 = z;
                l[i] += (y + z) * b.panL; r[i] += (y + z) * b.panR;
            }
        }
    }
};

} // namespace pz
