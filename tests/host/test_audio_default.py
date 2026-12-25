"""AA Audio is the default: ch4 is announced unless btaudio.on exists."""
from pathlib import Path
import subprocess
import tempfile

src = Path(__file__).resolve().parents[2] / "src/libcicaa"
core = (src / "aa_core.c").read_text(encoding="utf-8")
audio = (src / "aa_audio.h").read_text(encoding="utf-8")
code = r"""
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define AAP_BTAUDIO_ON "btaudio.on"
static int bt_on;
static int access(const char *p, int m) {
    (void)m;
    assert(strcmp(p, AAP_BTAUDIO_ON) == 0);
    return bt_on ? 0 : -1;
}
""" + core[core.index("typedef struct { unsigned char b[2048]"):core.index("/* ---------------- TLS BIO")] + audio[audio.index("/* v17 BT1"):audio.index('#include "aa_mic.h"')] + r"""
static unsigned long var(const unsigned char **p, const unsigned char *e) {
    unsigned long v = 0; int s = 0;
    while (*p < e) {
        unsigned char c = *(*p)++;
        v |= (unsigned long)(c & 0x7f) << s;
        if (!(c & 0x80)) break;
        s += 7;
    }
    return v;
}
/* channels announced as field 1 messages of the service discovery response */
static int chans(const pb_t *sd, int *out) {
    const unsigned char *p = sd->b, *e = sd->b + sd->n;
    int n = 0;
    while (p < e) {
        unsigned long tag = var(&p, e), len, id;
        int f = (int)(tag >> 3);
        const unsigned char *sub, *q;
        if ((tag & 7) == 2) {
            len = var(&p, e); sub = p; p += len;
            if (f != 1) continue;
            q = sub;
            while (q < sub + len) {
                unsigned long t = var(&q, sub + len), v;
                if ((t & 7) == 0) { v = var(&q, sub + len); if ((t >> 3) == 1) id = v; }
                else if ((t & 7) == 2) v = var(&q, sub + len), q += v;
                else break;
            }
            if (n < 8) out[n++] = (int)id;
        } else if ((tag & 7) == 0) var(&p, e);
        else if ((tag & 7) == 5) p += 4;
        else if ((tag & 7) == 1) p += 8;
        else break;
    }
    return n;
}
int main(void) {
    pb_t sd; int c[8], n;
    bt_on = 0; memset(&sd, 0, sizeof sd); audio_discovery(&sd);
    n = chans(&sd, c);
    assert(g_usb_media == 1 && g_aac == 0);
    assert(n == 4 && c[0] == 4 && c[1] == 5 && c[2] == 6 && c[3] == 7);

    bt_on = 1; memset(&sd, 0, sizeof sd); audio_discovery(&sd);
    n = chans(&sd, c);
    assert(g_usb_media == 0 && g_aac == 0);
    assert(n == 3 && c[0] == 5 && c[1] == 6 && c[2] == 7);
    puts("PASS AA Audio default announces ch4; btaudio.on omits it");
}
"""
if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "check.exe"
        subprocess.run(["gcc", "-std=c99", "-Wall", "-x", "c", "-", "-o", exe],
                       input=code.encode(), check=True)
        subprocess.run([exe], cwd=tmp, check=True)
