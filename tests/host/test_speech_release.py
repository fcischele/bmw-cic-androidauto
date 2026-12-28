"""Check that the voice route is released promptly after a prompt, not 1 s later."""
from pathlib import Path
import subprocess
import tempfile

src = (Path(__file__).resolve().parents[2] / "src/libcicaa/aa_mic.h").read_text()
start = src.index("/* Speech mode, evaluated")
end = src.index("\n}", src.index("static void speech_tick(void)")) + 2
tick = src[start:end]

code = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct { unsigned wpos[3], active[3], gen[3]; } Ring;
static Ring ring, *g_aring = &ring;
static int g_speech_want, g_play_run, g_mic_on, g_mic_cap_run;
static unsigned g_play_rpos, g_last_play_ms, g_mic_hold_until;
static unsigned g_voice_route_ms, g_mic_sent, g_mic_acks;
static void (*g_mic_lg)(const char *, ...);
static void voice_start(void) {}
static unsigned now;
static unsigned mic_ms(void) { return now; }
""" + tick + r"""
int main(void) {
    now = 10000;
    ring.active[1] = 1; ring.wpos[1] = 1000;
    speech_tick();
    assert(g_speech_want == 2 && g_voice_route_ms == now);
    /* Prompt stream stops: short gap still held, gone after ~0.2 s (was 1 s). */
    ring.active[1] = 0; g_play_rpos = ring.wpos[1];
    now += 100; speech_tick(); assert(g_speech_want == 2);
    now += 100; speech_tick(); assert(g_speech_want == 0);
    /* Tail stays up while the device may still hold audio, then ends ~0.3 s after last write. */
    g_last_voice_ms = now - 1000; g_last_play_ms = now; ring.wpos[1] += 4; ring.active[1] = 1;
    now += 10; speech_tick(); assert(g_speech_want == 2);
    ring.active[1] = 0; g_play_rpos = ring.wpos[1]; g_last_voice_ms = now - 1000;
    now += 289; speech_tick(); assert(g_speech_want == 2);
    now += 2; speech_tick(); assert(g_speech_want == 0);
    /* Continuous PCM keeps the route while the stream is active. */
    ring.active[1] = 1;
    for (int i = 0; i < 10; ++i) { ring.wpos[1] += 320; now += 130; speech_tick(); assert(g_speech_want == 2); }
    puts("PASS voice route released ~0.3 s after a prompt instead of ~1 s");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "speech_release.exe"
    subprocess.run(["gcc", "-std=gnu99", "-x", "c", "-", "-o", exe],
                   input=code.encode(), check=True)
    subprocess.run([exe], check=True)
