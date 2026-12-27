// Pipez: the stone church. Pre-delay, two diffusers a side, then eight delay lines mixed by a Hadamard matrix, each with
// a low-pass so the far walls sound darker the longer they ring.
// SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
#pragma once
#include <algorithm>
#include <cmath>
#include <cstring>

namespace pz {

class Church {
    static constexpr int LINE = 32768, PRE = 32768, AP = 1024;
    float line[8][LINE] = {}, pre[2][PRE] = {}, ap[4][AP] = {};
    float len[8] = {}, gain[8] = {}, lp[8] = {};
    int w = 0, apw = 0;
    float sr = 44100, damp = 0.4f, preN = 1000, mix = 0;

public:
    void reset(float rate) {
        sr = rate;
        std::memset(line, 0, sizeof line); std::memset(pre, 0, sizeof pre); std::memset(ap, 0, sizeof ap);
        std::memset(lp, 0, sizeof lp);
        w = apw = 0;
    }
    // size 0..1, decay in seconds, damping 0..1, predelay in seconds
    void set(float size, float decay, float damping, float predelay) {
        static const float ms[8] = {43.7f, 53.1f, 61.3f, 71.9f, 79.3f, 89.7f, 101.3f, 113.9f};
        const float scale = 0.45f + 0.95f * size;
        for (int i = 0; i < 8; i++) {
            len[i] = std::floor(std::min(float(LINE - 4), ms[i] * scale * 0.001f * sr));
            gain[i] = std::pow(10.0f, -3.0f * len[i] / (std::max(0.3f, decay) * sr));
        }
        damp = 1.0f - std::exp(-2 * 3.14159265f * (12000.0f * std::pow(2.0f, -3.2f * damping)) / sr);
        preN = std::min(float(PRE - 4), predelay * sr);
    }
    // adds the church to l/r; amount 0..1
    void process(float* l, float* r, int n, float amount) {
        const int pd = int(preN);
        static const int apl[4] = {142, 379, 201, 463};
        for (int i = 0; i < n; i++) {
            mix += (amount - mix) * 0.001f;
            pre[0][w & (PRE - 1)] = l[i]; pre[1][w & (PRE - 1)] = r[i];
            float in[2] = {pre[0][(w - pd) & (PRE - 1)], pre[1][(w - pd) & (PRE - 1)]};
            for (int c = 0; c < 2; c++)
                for (int k = 0; k < 2; k++) {
                    const int a = c * 2 + k;
                    const float d = ap[a][(apw - apl[a]) & (AP - 1)];
                    const float v = in[c] + d * -0.6f;
                    ap[a][apw & (AP - 1)] = v;
                    in[c] = d + v * 0.6f;
                }
            float x[8];
            for (int k = 0; k < 8; k++) {
                const float y = line[k][(w - int(len[k])) & (LINE - 1)];
                lp[k] += damp * (y - lp[k]);
                x[k] = lp[k] * gain[k] + 1e-18f;
            }
            const float outL = x[0] - x[2] + x[4] - x[6], outR = x[1] - x[3] + x[5] - x[7];
            for (int s = 1; s < 8; s <<= 1)
                for (int k = 0; k < 8; k++)
                    if (!(k & s)) { const float a = x[k], b = x[k + s]; x[k] = a + b; x[k + s] = a - b; }
            for (int k = 0; k < 8; k++) line[k][w & (LINE - 1)] = x[k] * 0.353553f + in[k & 1] * 0.45f;
            w++; apw++;
            l[i] = l[i] * (1.0f - 0.35f * mix) + outL * mix * 0.55f;
            r[i] = r[i] * (1.0f - 0.35f * mix) + outR * mix * 0.55f;
        }
    }
};

} // namespace pz
