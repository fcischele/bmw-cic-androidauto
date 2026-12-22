"""io-usb not started after a hang: the next connection tries again."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1] / "src"

def cut(text, start, end):
    at = text.index(start)
    return text[at:text.index(end, at)]

usb = (root / "libcicaa/aa_usb_qnx.c").read_text()
code = r"""
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#define MAXDEV 32
#define GOOGLE_VID 0x18d1
#define AOA_PID_ACC 0x2d00
#define AOA_PID_ACC_ADB 0x2d01
#define APPLE_VID 0x05ac
#define _USBDI_NFUNCS 4
#define USBD_CONNECT_WILDCARD 0xffffffff
#define USBD_CONNECT_WAIT 0
#define USB_VERSION 1
#define USBD_VERSION 1
typedef struct { int path, devno, config, iface; struct { unsigned vendor, device, dclass; } ident; } usbd_device_instance_t;
typedef struct { int n; void *i, *r, *e; } usbd_funcs_t;
typedef struct { unsigned v, d, c, s, p; } usbd_device_ident_t;
typedef struct { int vusb, vusbd; usbd_device_ident_t *ident; usbd_funcs_t *funcs; int connect_wait; } usbd_connect_parm_t;
typedef struct { char controller[8]; int capabilities, ndev; } usbd_hcd_info_t;
typedef void (*aa_log_fn)(const char *, ...);
typedef void (*aa_status_fn)(const char *);
typedef struct { void *ctx, *send, *recv; } aa_transport_t;
static usbd_device_instance_t g_inst[MAXDEV], g_dead_inst;
static int g_ninst, g_dead;
static void *t_send, *t_recv;
static pthread_mutex_t g_mx = PTHREAD_MUTEX_INITIALIZER;
static aa_log_fn LG;
static void *g_conn;
static int up = 1, start_ok, starts, connects, phone_at, asked[8];
static void ins(void) {} static void rem(void) {}
static void take_bus(void) {}
static void lg(const char *f, ...) {}
static void st(const char *s) {}
static void sleep(int s) {}
static int usleep(int u) { return 0; }
static void usbd_disconnect(void *h) {}
static int usbd_hcd_info(void *h, usbd_hcd_info_t *i) { return -1; }
static int usbd_connect(usbd_connect_parm_t *cp, void **h) {
    ++connects;
    assert(up || cp->connect_wait > 0);          /* waiting without a limit for a missing io-usb never returns */
    if (!up) return 5;
    *h = &up; return 0;
}
static void aa_ehci_log(aa_log_fn l, const char *w) {}
static int aa_iousb_stop(aa_log_fn l) { up = 0; return 0; }
static int aa_iousb_start(aa_log_fn l) { ++starts; if (start_ok) up = 1; return start_ok ? 0 : -1; }
static int aoa_switch(usbd_device_instance_t *in) {
    ++asked[in->devno];
    if (in->devno != phone_at) return -2;
    in->ident.vendor = GOOGLE_VID; in->ident.device = AOA_PID_ACC;
    g_inst[in->devno] = *in;
    return 2;
}
static int open_accessory(usbd_device_instance_t *in) { return 0; }
""" +     cut(usb, "static unsigned g_try;" if "static unsigned g_try;" in usb else "static int find_inst", '#include "aa_watch.inc"') + cut(usb, "static int still_dead(void)", "/* V61: USB reset") + r"""
int main(void) {
    aa_transport_t t;
    g_conn = &up; g_dead = 1; g_ninst = 1;       /* link hung, phone still listed */
    assert(aa_usb_open(lg, st, 1, &t) == -1 && starts == 1 && !g_conn);
    assert(aa_usb_open(lg, st, 1, &t) == -1 && starts == 2);
    start_ok = 1;
    assert(aa_usb_open(lg, st, 1, &t) == -2 && starts == 3 && g_conn);   /* up again (no phone here) */
    g_conn = 0; connects = 0;
    assert(aa_usb_open(lg, st, 1, &t) == -2 && starts == 3 && connects == 1);
    /* came up by itself after the 8 s: used, not started twice */
    g_conn = &up; g_dead = 1; g_ninst = 1; start_ok = 0;
    assert(aa_usb_open(lg, st, 1, &t) == -1 && starts == 4);
    up = 1;
    assert(aa_usb_open(lg, st, 1, &t) == -2 && starts == 4);
    return 0;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "test.exe"
    subprocess.run(["gcc", "-std=gnu99", "-I", root / "libcicaa", "-x", "c", "-", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS io-usb start retried, late start used")
