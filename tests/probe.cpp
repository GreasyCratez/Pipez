// Plays every program on a held chord and a release: peak, rms, finite, CPU. "probe levels" writes build/levels.json;
// "probe wav" writes build/demo/*.wav.
#include "../src/Pipez.cpp"
#include <chrono>
#include <cstdio>
#include <string>
#include <vector>

static void wav(const std::string& path, const std::vector<float>& x, int rate) {
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) return;
    const uint32_t data = uint32_t(x.size() * 2);
    auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); };
    auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 1, 4, f); u32(36 + data); std::fwrite("WAVEfmt ", 1, 8, f); u32(16); u16(1); u16(2); u32(rate); u32(rate * 4); u16(4); u16(16);
    std::fwrite("data", 1, 4, f); u32(data);
    for (float s : x) u16(uint16_t(int16_t(std::max(-1.0f, std::min(1.0f, s)) * 32767)));
    std::fclose(f);
}

int main(int argc, char** argv) {
    const std::string mode = argc > 1 ? argv[1] : "";
    Pipez plug;
    const int rate = 44100, block = 128;
    plug.prepare(rate, 512);
    std::string levels = "{\n";
    int bad = 0;
    double worstCpu = 0;
    for (int prog = 0; prog < plug.numPrograms(); prog++) {
        plug.setProgram(prog);
        plug.reset();
        std::vector<float> l(block), r(block), all;
        float* out[2] = {l.data(), r.data()};
        double peak = 0, sum = 0, tail = 0; long count = 0;
        const auto t0 = std::chrono::steady_clock::now();
        const int blocks = rate * 6 / block;
        for (int b = 0; b < blocks; b++) {
            std::vector<mpc::MidiEvent> ev;
            static const int chord[5] = {48, 55, 60, 64, 67};
            if (b == 4) for (int n : chord) ev.push_back(mpc::MidiEvent::noteOn(0, n, 100));
            if (b == blocks / 2) for (int n : chord) ev.push_back(mpc::MidiEvent::noteOff(0, n));
            mpc::ProcessContext ctx;
            ctx.outputs = out; ctx.numOutputs = 2; ctx.numFrames = block; ctx.sampleRate = rate;
            ctx.midi = ev.data(); ctx.numMidiEvents = int(ev.size());
            plug.process(ctx);
            for (int i = 0; i < block; i++) {
                if (!std::isfinite(l[i]) || !std::isfinite(r[i])) bad++;
                const double a = std::max(std::fabs(l[i]), std::fabs(r[i]));
                peak = std::max(peak, a);
                if (b > blocks / 8 && b < blocks / 2) { sum += 0.5 * (l[i] * l[i] + r[i] * r[i]); count++; }
                if (b == blocks - 1) tail = std::max(tail, a);
                all.push_back(l[i]); all.push_back(r[i]);
            }
        }
        const double cpu = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() / 6.0 * 100.0;
        worstCpu = std::max(worstCpu, cpu);
        const double rms = 10 * std::log10(sum / std::max(1L, count) + 1e-20);
        std::printf("%-20s rms %6.1f dB  peak %5.2f  tail %.5f  cpu %.1f %%\n", plug.programName(prog), rms, peak, tail, cpu);
        const float vol = plug.get(kvolume);
        const float next = std::max(-30.0f, std::min(6.0f, vol + float(-19.0 - rms)));
        char line[128];
        std::snprintf(line, sizeof line, " \"%s\": %.1f%s\n", plug.programName(prog), next, prog + 1 < plug.numPrograms() ? "," : "");
        levels += line;
        if (mode == "wav") wav("build/demo/" + std::to_string(prog) + ".wav", all, rate);
    }
    if (mode == "levels") { FILE* f = std::fopen("build/levels.json", "w"); if (f) { levels += "}\n"; std::fputs(levels.c_str(), f); std::fclose(f); } }
    std::printf("%d programs, %d bad samples, worst CPU %.1f %% of one PC core\n", plug.numPrograms(), bad, worstCpu);
    return bad ? 1 : 0;
}
