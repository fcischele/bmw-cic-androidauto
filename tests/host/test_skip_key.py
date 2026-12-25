"""Skip key held while the AA session ends: the next session gets the first press."""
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
enum { CICAA_IN_KEY = 1 };
static int busy = 1, g_dra_mode = 1, sent, last, down;
static int is_busy() { return busy; }
static int input(int, int code, int v) { ++sent; last = code; down = v; return 0; }
static int (*g_aa_busy)() = is_busy;
static int (*g_aa_input)(int, int, int) = input;
static int g_key_held = 0;
""" + cut(src, "static void key_forward(int v) {", "static int key_hook(") + r"""
int main() {
    key_forward(1); assert(sent == 1 && last == 87 && down);
    key_forward(1); assert(sent == 1);              /* repeated state */
    key_forward(0); assert(sent == 2 && !down);
    key_forward(1); assert(sent == 3);
    busy = 0; key_forward(0); assert(sent == 3);    /* session gone, then released */
    busy = 1; key_forward(1); assert(sent == 4 && last == 87 && down);
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["g++", "-std=c++11", "-x", "c++", "-", "-o", exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS skip key after a session change")
