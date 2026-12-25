"""cicaalive exit 3 (DSP left stuck) must be noticed wherever the child is reaped."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2] / "src"

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

src = (root / "plugin/AAPlugin.cpp").read_text()
code = r"""
#include <cassert>
#include <cerrno>
#include <fcntl.h>
#include <unistd.h>
#define WNOHANG 64
#define AAP_STOP "/dev/null"
static int result, status;
static void alog(const char*) {}
static void alog_val(const char*, int) {}
static int mock_wait(int pid, int* st, int) {
    if (result < 0) { errno = -result; return -1; }
    if (result) *st = status;
    return result ? pid : 0;
}
#define waitpid mock_wait
""" + cut(src, "static int g_dsp_pid = 0;", "static int g_dsp_attempted") \
    + cut(src, "static int live_reap()", "/* The HMI menu") \
    + "struct Backend {\n" + cut(src, "    int helper_status() {", "\n};") + "\n};\n" + r"""
int main() {
    Backend b;
    g_dsp_pid = 42; assert(!live_reap() && b.helper_status() == 0 && g_dsp_pid);   /* running */
    result = 1; status = 3 << 8;
    assert(live_reap() && g_dsp_stale && !g_dsp_pid);
    g_dsp_stale = 0; g_dsp_pid = 42; assert(b.helper_status() == 2 && g_dsp_stale);
    g_dsp_stale = 0; status = 0;
    g_dsp_pid = 42; assert(live_reap() && !g_dsp_stale);
    g_dsp_pid = 42; assert(b.helper_status() == 1 && !g_dsp_stale);
    result = -ECHILD;   /* status unknown */
    g_dsp_pid = 42; assert(live_reap() && !g_dsp_stale);
    g_dsp_pid = 42; assert(b.helper_status() == 2 && !g_dsp_stale);
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["g++", "-std=c++11", "-x", "c++", "-", "-o", exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True)
print("PASS stuck DSP noticed during playback and at stop")
