"""cicaalive killed or crashed: the ring must not go on showing a reader."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / "src"

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

src = (root / "cicaalive/cicaalive.c").read_text()
code = r"""
#include <assert.h>
#include <signal.h>
#include <string.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include "aa_ring.h"
static ring_hdr *g_ring;
static int g_logfd = -1;
static void alog_crash(int fd) {}
static void hexw(char *p, unsigned v) {}
""" + cut(src, "static void cm_emergency(void);", "/* 128-byte command block") + r"""
static void cm_emergency(void) {}
static int run(int sig, int attached) {
    int st;
    if (!fork()) {
        struct sigaction sa; memset(&sa, 0, sizeof sa);
        sa.sa_sigaction = on_fault; sa.sa_flags = SA_SIGINFO;
        sigaction(SIGSEGV, &sa, 0); signal(SIGTERM, on_term);
        if (!attached) g_ring = 0;
        raise(sig); _exit(1);
    }
    wait(&st);
    return WIFEXITED(st) ? WEXITSTATUS(st) : -1;
}
int main(void) {
    g_ring = mmap(0, sizeof *g_ring, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    g_ring->reader_pid = 7; assert(run(SIGSEGV, 1) == 139 && !g_ring->reader_pid);
    g_ring->reader_pid = 7; assert(run(SIGTERM, 1) == 128 + SIGTERM && !g_ring->reader_pid);
    assert(run(SIGSEGV, 0) == 139);                 /* before the ring is mapped */
    return 0;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", root / "libcicaa", "-x", "c", "-", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS reader cleared on crash and SIGTERM")
