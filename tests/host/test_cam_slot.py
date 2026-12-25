"""Camera guard arms on 0947B, whose layer manager commit is one vtable slot lower."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

src = (root / "src/plugin/AAPlugin.cpp").read_text()
code = r"""
#include <cassert>
typedef unsigned long ul;
struct IbaProfile { const char* name; int lm_slot_delta; };
static const IbaProfile* g_iba_profile;
static void* g_iba_mgr;
struct CamBuild { const char* profile; ul app_vptr, appmgr, commit, commit_sig0, commit_sig1, draw_begin, draw_end; };
static ul appvt[4], appmgr[16], mvt[32], dvt[16], commit_code[2];
static ul* draw_obj = dvt; static ul* mgr_obj = mvt;
static CamBuild kCamBuilds[2];
#define IBA_N(a) (sizeof(a) / sizeof((a)[0]))
static bool str_eq(const char* a, const char* b) { return a == b; }
static void alog(const char*) {}
static void alog_val(const char*, int) {}
static void* dlopen(int, int) { return appvt; }
static void* dlsym(void*, const char*) { return appvt; }
static void* get_draw() { return &draw_obj; }
static ul iba_a(ul) { return (ul)get_draw; }
""" + cut(src, "static unsigned lm_slot(", "static int iba_sig_ok") \
    + cut(src, "static const CamBuild* g_cam_b", "/* the active application") + r"""
static bool armed(int delta, int slot) {
    static const char* name = "build";
    static IbaProfile p; p.name = name; p.lm_slot_delta = delta; g_iba_profile = &p;
    for (int i = 0; i < 32; ++i) mvt[i] = 0;
    mvt[slot] = (ul)commit_code;
    CamBuild b = {name, (ul)appvt + 8, (ul)appmgr, (ul)commit_code, 11, 22, 33, 44};
    kCamBuilds[0] = b; appmgr[0] = b.app_vptr;
    /* the plugin reads the second instruction word at commit + 4 (32-bit longs in the car) */
    ((unsigned*)commit_code)[0] = 11; ((unsigned*)commit_code)[1] = 22;
    dvt[11] = 33; dvt[9] = 44; g_iba_mgr = &mgr_obj; g_cam_armed = 0; g_cam_b = 0;
    cam_arm();
    return g_cam_b != 0;
}
int main() {
    assert(armed(0, 18) && !armed(0, 17));
    assert(armed(-1, 17) && !armed(-1, 18));
}
"""
# commit signatures are 32-bit words
code = code.replace("*(const unsigned long*)b->commit ", "*(const unsigned*)b->commit ").replace(
    "*(const unsigned long*)(b->commit + 4)", "*(const unsigned*)(b->commit + 4)")

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["g++", "-std=c++11", "-x", "c++", "-", "-o", exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS camera guard slot for normal builds and 0947B")
