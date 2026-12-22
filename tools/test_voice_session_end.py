"""The voice thread ends with the AA session, also with unplayed speech in the ring, and survives a busy device."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

mic = (root / "src/libcicaa/aa_mic.h").read_text()
code = r"""
#include <assert.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include "aa_aring.h"
typedef int snd_pcm_t;
typedef struct { int channel, mode, start_mode, stop_mode;
    struct { int interleave, format, rate, voices; } format;
    struct { struct { int frag_size, frags_min, frags_max; } block; } buf; } snd_pcm_channel_params_t;
typedef struct { int channel; struct { struct { int frag_size; } block; } buf; } snd_pcm_channel_setup_t;
enum { SND_PCM_CHANNEL_PLAYBACK, SND_PCM_OPEN_PLAYBACK, PLUGIN_DISABLE_MMAP, SND_PCM_MODE_BLOCK,
       SND_PCM_SFMT_S16_LE, SND_PCM_START_DATA, SND_PCM_STOP_STOP };
static int device, busy;
#define snd_pcm_open(h, card, dev, mode) (busy ? (--busy, -16) : (*(h) = &device, 0))
#define snd_pcm_plugin_set_disable(h, m) ((void)0)
#define snd_pcm_plugin_params(h, p) 0
#define snd_pcm_plugin_prepare(h, c) 0
#define snd_pcm_plugin_setup(h, s) ((s)->buf.block.frag_size = 1024)
#define snd_pcm_nonblock_mode(h, m) ((void)0)
#define snd_pcm_file_descriptor(h, c) 0
#define snd_pcm_plugin_flush(h, c) ((void)0)
#define snd_pcm_close(h) ((void)0)
#define pcm_status(h, c) 0
#define VOICE_DEV 0
#define VOICE_PREFILL 11200u
typedef void (*aa_log_fn)(const char *fmt, ...);
static aa_log_fn g_mic_lg;
static aring_hdr *g_aring;
static volatile int writes, closed;
static int g_mic_on, g_mic_unacked;
static volatile int g_speech_want, g_play_run, g_play_alive, g_play_prefill;
static volatile unsigned g_play_rpos, g_last_play_ms, g_mic_hold_until, g_play_prefill_ms;
static unsigned mic_ms(void) { static unsigned t = 100000; return __sync_add_and_fetch(&t, 10); }
static int pcm_write_all(snd_pcm_t *h, int fd, const unsigned char *b, int n, int *x, int *r)
{ ++writes; usleep(5000); return 0; }
static void pcm_drain_close(snd_pcm_t *h) { ++closed; }
""" + cut(mic, "#define VOICE_ROUTE_MS", "/* ---------- voice output") \
    + cut(mic, "static void *voice_thread", "/* Speech mode, evaluated") \
    + cut(mic, "static void mic_session_end(void)\n{", "static unsigned g_mic_try_ms") + r"""
static aring_hdr *ring;
int main(void) {
    int i;
    static unsigned long long mem[(sizeof(aring_hdr) + 4 * ARING_CH) / 8 + 1024];
    ring = g_aring = (aring_hdr *)mem;
    ring->active[1] = 1; ring->wpos[1] = 200 * 1024;                 /* long prompt */
    g_speech_want = 2; busy = 2; voice_start();
    for (i = 0; i < 500 && !writes; i++) { usleep(10000); if (!g_play_run) voice_start(); }   /* as speech_tick() */
    assert(writes && !busy);
    mic_session_end();                                                /* phone gone in the middle */
    for (i = 0; i < 100 && g_play_alive; i++) usleep(10000);
    assert(!g_play_alive && closed == 1);
    assert(g_play_rpos == ring->wpos[1]);                             /* the rest is not played later */
    return 0;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", root / "src/libcicaa", "-x", "c", "-", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS voice thread ends with the session, unplayed speech dropped")
