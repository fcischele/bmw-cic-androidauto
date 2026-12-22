"""Video session ids of 128 and more (multi-byte varint) are kept whole for the ACKs."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

core = (root / "src/libcicaa/aa_core.c").read_text()
audio = (root / "src/libcicaa/aa_audio.h").read_text()
code = r"""
#include <assert.h>
#include <stddef.h>
typedef struct { int vsession; } aa_t;
""" + cut(audio, "static int audio_var(", "\n}\n") + "\n}\n" + cut(audio, "static int audio_uint(", "\n}\n") + r"""
}
static int start(const unsigned char *b, size_t n) {
    aa_t aa = {5}, *a = &aa;
""" + cut(core, "            /* field 1 = session id */", "            if (av_open(") + r"""
    return a->vsession;
}
int main(void) {
    assert(start((const unsigned char *)"\x08\x01\x10\x00", 4) == 1);
    assert(start((const unsigned char *)"\x08\x7f", 2) == 127);
    assert(start((const unsigned char *)"\x08\x80\x01", 3) == 128);
    assert(start((const unsigned char *)"\x08\xac\x02\x10\x00", 5) == 300);
    assert(start((const unsigned char *)"\x10\x00", 2) == 5);        /* no id: unchanged */
    assert(start((const unsigned char *)"\x08\x80", 2) == 5);        /* cut short */
    return 0;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", root / "src/libcicaa", "-x", "c", "-", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS video session ids")
