"""Check that media fades in after silence instead of starting abruptly."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2] / "src"
dsp = (root / "aadsp/aadsp.c").read_text()
start = dsp.index("static struct {\n    unsigned target")
end = dsp.index("/* Car test:", start)
media = dsp[start:end]
macros = "\n".join(line for line in dsp.splitlines()
                   if line.startswith(("#define TRIM_SETTLE_MS", "#define EMA_SHIFT", "#define FADE_FRAMES")))

code = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "aa_aring.h"
#define RATE 48000u
#define PF 504u
#define RING_FRAMES (ARING_CH / 4u)
#define lg(...) ((void)0)
""" + macros + r"""
static unsigned nowms;
static unsigned now_ms(void) { return nowms; }
static unsigned char store[ARING_BYTES];
static aring_hdr *g_ring = (aring_hdr *)store;
static unsigned g_rpos, g_gen;
static void ring_attach(void) {
    g_rpos = g_ring->wpos[0]; g_gen = g_ring->gen[0];
}
""" + media + r"""
int main(void) {
    short out[PF * 2];
    uint8_t *d = aring_data(g_ring, 0);
    unsigned frames = 5000;
    for (unsigned i = 0; i < frames * 4u; i += 4) {
        d[i] = 0x10; d[i + 1] = 0x27; d[i + 2] = 0x10; d[i + 3] = 0x27;   /* 10000 */
    }
    F.target = ms_fr(60); F.burst = F.band = F.over = 0;
    g_ring->active[0] = 1; g_ring->codec0 = 1; g_ring->gen[0] = g_gen = 1;
    g_ring->wpos[0] = frames * 4u; g_rpos = 0; F.primed = 0;
    media_take(out);
    assert(out[0] > 0 && out[0] < 100);                 /* faded in, not full level */
    assert(out[2 * (PF - 1)] > out[0] && out[2 * (PF - 1)] < 10000);
    media_take(out);
    assert(out[0] > 5000 && out[0] < 10000);
    media_take(out);
    assert(out[0] == 10000 && out[1] == 10000 && !F.fade);
    puts("PASS media fades in after silence");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "fade.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", str(root / "libcicaa"), "-x", "c", "-", "-o", exe],
                   input=code.encode(), check=True)
    subprocess.run([exe], check=True)
