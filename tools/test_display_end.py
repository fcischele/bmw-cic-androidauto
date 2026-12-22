"""The display always ends: with the reversing camera on screen, and when cicaalive needs more than 20 s to close."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "src/plugin/AAPlugin.cpp").read_text()

def part(start, end):
    at = source.index(start)
    return source[at:source.index(end, at)]

code = r"""
#include <cassert>
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include "iba_state.h"
#include "auto_player.h"
namespace bmw { struct PluginApp { void triggerEvent(int) {} }; }
#define AAP_STOP "stop"
#define AAP_PARK_FLAG "park"
#define WNOHANG 1
enum { EVENT_MAIN, EVENT_OPEN_AA };
static IbaState g_iba;
static AutoPlayer g_auto_player;
static int g_iba_tid, g_iba_suspended, g_cam_view, g_l1_shown, g_dsp_pid, g_live_disp, g_live_user = 1, g_main_pending, g_opt_page;
static int g_parked, g_park_want, g_park_drop, g_hmi_show_tries = -1, alive, pages, dead_at;
static long now;
static int pthread_self() { return 0; }
static long mono_ms() { return now; }
static void alog(const char*) {}
static void alog_val(const char*, int) {}
static void live_exit_seen(int) {}
static void menu_restore() {}
static void iba_check(bmw::PluginApp*) {}
static void iba_ui(bmw::PluginApp*, const char*) {}
static int no_open(const char*, int, ...) { return -1; }
static int no_unlink(const char*) { return 0; }
static int close(int) { return 0; }
static int gone(int pid, int*, int) { return now >= dead_at ? pid : 0; }
#define open no_open
#define unlink no_unlink
#define waitpid gone
static int live_late_reap();
""" + part("static int live_reap() {", "/* The HMI menu (cid 256) sits above") \
    + part("static void iba_do(bmw::PluginApp* app, int stopping) {", "    if (op >= IBA_WAIT) return;") + "}\n" \
    + "static void page_tick(bmw::PluginApp* app) {\n" + (part("    if (g_main_pending) {\n", "    if (g_opt_page && g_parked") + "}\n").replace("app->triggerEvent(EVENT_MAIN);", "++pages;") \
    + part("static int live_late_reap() {", "static void auto_tick(") + r"""
struct Backend {
    bmw::PluginApp app;
    IbaState& state() { return g_iba; }
    bool held() { return g_dsp_pid || g_l1_shown; }
    bool busy() { return held(); }
    bool preflight(int) { return true; }
    bool restart() { return true; }
    void select(int) {}
    void prepare() {}
    void step(int stopping, long) { iba_do(&app, stopping); }
    const char* last_message() { return ""; }
    void message(const char*) {}
    int helper_status() { return 0; }
    bool unlimited() { return true; }
};
static Backend b;
static void end_session(long ms) {              /* playing, then the session ends; ms of HMI ticks */
    g_iba = IbaState(); g_iba.ready = 1; g_auto_player.reset(); g_auto_player.phase = AUTO_PLAYING;
    g_dsp_pid = 7; g_l1_shown = 1; g_main_pending = 1; pages = 0;
    g_auto_player.stop(b, now);
    for (long end = now + ms; now < end; now += 250) { g_auto_player.tick(b, now); page_tick(&b.app); }
}
int main() {
    g_cam_view = 1; dead_at = 2000;
    end_session(30000);                                            /* in reverse for 30 s */
    assert(g_auto_player.phase == AUTO_IDLE && !g_l1_shown && !g_dsp_pid);
    g_cam_view = 0; page_tick(&b.app); assert(pages == 1 && !g_main_pending);

    dead_at = now + 25000;
    end_session(22000);
    assert(g_auto_player.phase == AUTO_BLOCKED && g_dsp_pid && !g_auto_player.begin(b, 0, now));
    for (int i = 0; i < 20; i++, now += 250) page_tick(&b.app);
    assert(!g_dsp_pid && pages == 1 && !g_main_pending);           /* gone: the worker's last reason to run is over */
    assert(g_auto_player.begin(b, 0, now) && g_auto_player.phase == AUTO_STARTING);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "end.exe"
    subprocess.run(["g++", "-std=c++11", "-w", "-I", root / "src/plugin", "-x", "c++", "-", "-o", exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS display end during a camera view and after a slow cicaalive close")
