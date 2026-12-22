"""Input queue: nothing left over for the next session, GPS cannot fill it."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / "src"

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

core = (root / "libcicaa/aa_core.c").read_text()
lib = (root / "libcicaa/cicaa.c").read_text()
code = r"""
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include "aap_paths.h"
#define CICAA_HOST_TEST
static unsigned long long mono_us(void) { return 0; }
""" + cut(core, "static pthread_mutex_t g_inmu", "static volatile int g_proj ") \
    + cut(core, "int cicaa_input(", "int cicaa_projection(void)") + r"""
static volatile int g_busy;
static char g_result[192], g_status[128];
static void *worker(void *u) { return u; }
""" + cut(lib, "int cicaa_start(void)", "const char *cicaa_status") + r"""
int main(void) {
    int i;
    for (i = 0; i < 100; i++) cicaa_input(CICAA_IN_LOCATION, i, i);
    assert(!cicaa_input(CICAA_IN_BYEBYE, 0, 0));
    assert(g_inw - g_inr == 17);
    g_busy = 1; assert(cicaa_start() == 1 && g_inw - g_inr == 17);   /* running session: kept */
    g_busy = 0; assert(cicaa_start() == 0 && g_inw == g_inr);
    for (i = 0; i < 32; i++) assert(!cicaa_input(CICAA_IN_KEY, 1, 1));
    assert(cicaa_input(CICAA_IN_KEY, 1, 1) == -1);
    return 0;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", root / "common", "-x", "c", "-", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True)
print("PASS input queue emptied per session, room kept for Disconnect")
