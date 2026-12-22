"""The real L1 layer with a fake libgf: no old picture in a new session, a refused take is tried again."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
code = r"""
#include <assert.h>
#include <stdarg.h>
#include <string.h>
#include "l1_layer.h"
#include "rgb_mailbox.h"
void aal1_logf(char lvl, const char *tag, const char *fmt, ...) { (void)lvl; (void)tag; (void)fmt; }
void cpr_bar2(struct cpr_bar *b) { b->cpu = 0x40000000ull; b->pci = 0x80000000ull; b->size = 64u << 20; b->valid = 1; }
void cpr_bar3(struct cpr_bar *b) { b->cpu = 0x50000000ull; b->pci = 0x90000000ull; b->size = 2u << 20; b->valid = 1; }
int cpr_vram_bus(uint64_t paddr, uint64_t len, uint32_t *bus) { (void)len; *bus = (uint32_t)(paddr + 0x40000000ull); return 0; }

static volatile uint32_t page[L1_REG_SPAN / 4];
static int dev, disp, layer, vcap, surf[8], made, refuse, on, bound = 1;
static void *binding;
static int f_dev(gf_handle *d, const char *n, void *i) { (void)n; (void)i; *d = &dev; return 0; }
static int f_disp(gf_handle *d, gf_handle v, int x, void *i) { (void)v; (void)x; (void)i; *d = &disp; return 0; }
static int f_layer(gf_handle *l, gf_handle d, int x, unsigned f) { (void)d; (void)x; (void)f; *l = &layer; return 0; }
static void f_vp(gf_handle l, int a, int b, int c, int d) { (void)l; (void)a; (void)b; (void)c; (void)d; }
static void f_on(gf_handle l) { (void)l; on = 1; }
static void f_off(gf_handle l) { (void)l; on = 0; }
static void f_int(gf_handle l, int v) { (void)l; (void)v; }
static void f_blend(gf_handle l, const void *a) { (void)l; (void)a; }
static int f_update(gf_handle l, unsigned f)
{
    (void)l; (void)f;
    if (on) page[L1R_DCM1] |= L1_DCM1_L1E; else page[L1R_DCM1] &= ~L1_DCM1_L1E;
    return 0;
}
static int f_create(gf_handle *s, gf_handle *l, int nl, int si, int w, int h, unsigned fmt, void *pal, unsigned f)
{ (void)l; (void)nl; (void)si; (void)w; (void)h; (void)fmt; (void)pal; (void)f; *s = &surf[made++ % 8]; return 0; }
static void f_info(gf_handle s, void *info)
{
    lp_surface_info *i = info; int k = (int)((int *)s - surf);
    memset(i, 0, sizeof *i);
    i->sid = 100 + k; i->w = L1_W; i->h = L1_H; i->format = L1_GF_FORMAT; i->stride = L1_STRIDE;
    i->paddr_lo = 0x40100000u + (unsigned)k * 0x12c000u;
}
static void f_free(gf_handle s) { (void)s; }
static int f_zone(gf_handle d, int z) { (void)d; (void)z; return 0; }
static int f_mem(gf_handle d, void *i) { (void)d; (void)i; return 0; }
static int f_cap(gf_handle *v, gf_handle d, int u, unsigned f) { (void)d; (void)u; (void)f; *v = &vcap; return 0; }
static void f_bind(gf_handle v, gf_handle l) { (void)v; binding = l; }
static int f_capup(gf_handle v, unsigned f) { (void)v; (void)f; if (refuse) return refuse; bound = binding == (void *)&layer; return 0; }
static int f_show(int *c, int n, int d) { (void)c; (void)n; (void)d; return 0; }
static void vsync(void) { page[L1R_DCM2] &= ~2u; }

/* a module importing lmgrShowDisplayables, for the hook (l1_layer.c's 64-bit host layouts) */
struct l1_link { uintptr_t addr; char *name; void *ld; struct l1_link *next; };
static const char strtab[] = "\0lmgrShowDisplayables";
static struct { uint32_t name; unsigned char info, other; uint16_t shndx; uint64_t value, size; } symtab[2] = {{0}, {1}};
static void *slot = (void *)f_show;
static struct { uint64_t off, info; int64_t addend; } rela[1];
static struct { int64_t tag; uint64_t val; } dyn[7];
static struct l1_link mod = {0, (char *)"HmiMain", dyn, 0};
static int shown(void) { return l1_state() == L1ST_TAKEN && (page[L1R_DCM1] & L1_DCM1_L1E) && !bound; }

int main(void)
{
    struct l1_surface s[L1_NSURF];
    const char *why = 0;
    g_l1api.dev_attach = f_dev; g_l1api.display_attach = f_disp; g_l1api.layer_attach = f_layer;
    g_l1api.src_vp = g_l1api.dst_vp = f_vp; g_l1api.enable = f_on; g_l1api.disable = f_off;
    g_l1api.brightness = g_l1api.contrast = g_l1api.saturation = g_l1api.hue = f_int;
    g_l1api.blending = f_blend; g_l1api.update = f_update; g_l1api.create = f_create; g_l1api.info = f_info;
    g_l1api.free = f_free; g_l1api.zone = f_zone; g_l1api.meminfo = f_mem; g_l1api.vcap_attach = f_cap;
    g_l1api.vcap_bind = f_bind; g_l1api.vcap_update = f_capup; g_l1api.show = f_show;
    rela[0].off = (uint64_t)(uintptr_t)&slot; rela[0].info = ((uint64_t)1 << 32) | 7u;
    dyn[0].tag = 5; dyn[0].val = (uint64_t)(uintptr_t)strtab;
    dyn[1].tag = 6; dyn[1].val = (uint64_t)(uintptr_t)symtab;
    dyn[2].tag = 23; dyn[2].val = (uint64_t)(uintptr_t)rela;
    dyn[3].tag = 2; dyn[3].val = sizeof rela;
    dyn[4].tag = 20; dyn[4].val = 7;
    dyn[5].tag = 9; dyn[5].val = sizeof rela[0];
    l1_test_links(&mod); page[L1R_HDP] = L1_W - 1; l1_test_regs(page); l1_test_ruf_hook = vsync;

    assert(!l1_setup(s, &why));
    assert(l1_take() == 1 && !shown());                                   /* waits for the first picture */
    assert(!l1_flip(1, CPR_YCC_VALID) && shown());
    l1_handback("menu"); assert(!shown() && bound);
    assert(!l1_take() && shown());                                        /* same session, shown again: at once */
    l1_handback("session end");
    l1_new_session();
    assert(l1_take() == 1 && !shown() && bound);                          /* not the last session's picture */
    refuse = 22;
    assert(l1_flip(0, CPR_YCC_VALID) == L1_FLIP_TAKE_FAILED && !shown());
    refuse = 0;
    assert(!l1_flip(1, CPR_YCC_VALID) && shown());                        /* tried again at the next picture */
    l1_handback("end"); refuse = 22;
    assert(l1_take() < 0 && !shown());
    refuse = 0;
    assert(!l1_flip(2, CPR_YCC_VALID) && shown());
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "l1.exe"
    subprocess.run(["gcc", "-std=gnu99", "-w", "-I", root / "src/plugin/l1", "-I", root / "src/plugin", "-I", root / "src/common", "-x", "c", "-",
                    root / "src/plugin/l1/l1_layer.c", "-o", exe, "-lpthread"], input=code, text=True, check=True)
    subprocess.run([exe], check=True, timeout=20)
print("PASS L1: first picture of each session, shown again, refused take tried again")
