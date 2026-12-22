"""AA music writer gone while its connection is up: recovered, with a limit."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / "src"

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

src = (root / "plugin/AAPlugin.cpp").read_text()
code = r"""
#include <cassert>
#include <cerrno>
#define WNOHANG 64
#define RENEW_QUIET_MS 6000
enum { MEDIA_IDLE, MEDIA_ACK };
static int result, removes, g_iba_cm = 1, g_aa_polling = 1, g_dra_mode = 1, g_speech_have;
static int g_dsess_pid, g_dsess_conn, g_dsess_old, g_dspaux_pid, g_dspaux_set, g_media_status, g_renew_seen;
static long now = 10000, g_renew_at;
static unsigned short g_dsess_h;
static long mono_ms() { return now; }
static bool media_check_due() { return false; }
static int file_exists(const char*) { return 0; }
static void alog(const char*) {}
static void alog_val(const char*, int) {}
static int remove_conn(void*, unsigned short, unsigned short) { ++removes; return 1; }
static void* iba_a(unsigned long) { return (void*)remove_conn; }
static void* iba_cm(int) { return 0; }
static int waitpid(int pid, int*, int) {
    if (result < 0) { errno = -result; return -1; }
    return result ? pid : 0;
}
""" + cut(src, "#define DRA_STALL_FLAG", "static unsigned short dsess_conn_id") \
    + cut(src, "static void dsess_writer_check()", "/* HMI thread: retain ownership") + r"""
int main() {
    /* alive: one look a second, nothing removed */
    g_dsess_pid = 50; g_dsess_conn = 0x80;
    assert(dsess_dirty() && !dsess_dirty());
    now += 1000; assert(dsess_dirty());
    dsess_writer_check(); assert(g_dsess_pid == 50 && !removes);
    result = -EINTR; dsess_writer_check(); assert(g_dsess_pid == 50 && !removes);
    /* lost during a prompt: the connection goes only after it */
    result = 1; g_speech_have = 1;
    dsess_writer_check(); assert(!g_dsess_pid && g_dsess_conn && !removes);
    g_speech_have = 0;
    dsess_writer_check(); assert(!g_dsess_conn && removes == 1 && dsess_dirty() && !dsess_gave_up());
    /* lost before the connection was built: the normal retry, not counted */
    g_dsess_pid = 50; dsess_writer_check(); assert(!g_dsess_pid && removes == 1 && g_dsess_lost == 1);
    /* keeps failing: five restarts, then quiet */
    for (int i = 1; i <= DSESS_MAX_LOST; ++i) {
        assert(!dsess_gave_up());
        g_dsess_pid = 50; g_dsess_conn = 0x80; dsess_writer_check();
    }
    assert(removes == 6 && dsess_gave_up());
    now += 5000; assert(!dsess_dirty());
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["g++", "-std=c++11", "-x", "c++", "-", "-o", exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True)
print("PASS lost music writer: recovery, prompt kept, limit")
