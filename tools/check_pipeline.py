"""Compile the production pure-C paths in isolation. No hardware and no firmware writes."""
from pathlib import Path
import subprocess as sp
import tempfile
import sys

root = Path(__file__).resolve().parents[1]
def section(file, start, end):
    s = (root / "src" / file).read_text()
    i = s.index(start)
    return s[i:s.index(end,i)]

code = """
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include "aa_ring.h"
#include "aa_baseline.h"
static struct { int ready; unsigned session; } cm;
static int dec_ok; static uint32_t dec_n;
static int cpr_decoded(uint32_t *p) { if (!dec_ok) return -1; *p=dec_n; return 0; }
static struct { uint32_t sent; uint64_t sent_us[64]; } cpr; static uint64_t t_us;
static uint64_t now_us(void) { return t_us; }
"""
code += section("cicaalive/cpr.inc","static unsigned cpr_recent","/* pictures decoded by the DSP")
code += section("cicaalive/carmine.inc","static struct { uint32_t session, base_pics","static void *cm_thread")
code += section("cicaalive/live.inc","static uint32_t ring_newest_idr","static uint32_t g_rec_taken")
code += """
#define lg(...) ((void)0)
static int data(const unsigned char *,uint32_t);
"""
code += section("cicaalive/cicaalive.c","#define VBUF_RING","static int send_header")
code += """
static int data(const unsigned char *p,uint32_t n)
{
    if (p == g_filler) {
        assert(n <= sizeof g_filler && n >= 6 && p[4]==12 && p[n-1]==128);
        assert((((unsigned)p[2]<<8)|p[3])+4==n);
    } else assert((g_vpos & (VBUF_RING-1))+n <= VBUF_RING);
    return 0;
}
"""
code += """
int main(void)
{
    setbuf(stdout,NULL);
#ifdef _WIN32
    _set_fmode(_O_BINARY);
#endif
    /* Progressive Baseline, 1280x720, 3 refs. Check the same gate as AA. */
    unsigned char sps[]={0x67,0x42,0xc0,0x1f,0xd9,0x00,0x50,0x05,0xba,0x6a,2,2,2,0x80,0,0,3,0,0x80,0,0,0x1e,7,0x8c,0x19,0x24};
    unsigned char pps[]={0x68,0xcb,0x8c,0xb2};
    aa_sps v={0};
    assert(aa_baseline(sps,sizeof sps,pps,sizeof pps,&v));
    assert(v.w==1280 && v.h==720 && v.refs==3);
    assert(!aa_baseline(sps,7,pps,sizeof pps,&v));
    sps[5]=0x40; /* num_ref_frames = 4 */
    assert(aa_baseline(sps,sizeof sps,pps,sizeof pps,&v) && v.refs==4);
    sps[5]=0x80; /* 5 references exceed the DPB */
    assert(!aa_baseline(sps,sizeof sps,pps,sizeof pps,&v));
    sps[5]=0;
    pps[1]|=0x20; /* CABAC */
    assert(!aa_baseline(sps,sizeof sps,pps,sizeof pps,&v));
    uint32_t skip;
    unsigned char b[128]={0};
    ring_rec rec={REC_FRAME,4,0,0,1};
    (void)fc_first;
    cm.ready=1; cm.session=7;
    assert(cm_inflight(0)==-1);            /* no mailbox */
    dec_ok=1; dec_n=150; cpr.sent=5;       /* 5 pictures sent just now */
    assert(cm_inflight(3)==0);             /* base */
    assert(cm_inflight(5)==2);             /* 2 sent, none decoded */
    dec_n++; assert(cm_inflight(5)==1);
    dec_n+=5; assert(cm_inflight(5)==0);   /* more decoded than sent: rebased */
    cm.session=8; assert(cm_inflight(9)==0);
    dec_n++; assert(cm_inflight(12)==2);
    t_us=600000; assert(cm_inflight(12)==0);   /* 2 never came back: lost, not on the way for ever */
    cpr.sent_us[5]=t_us; cpr.sent=6; assert(cm_inflight(13)==1);
    { const unsigned char two[]={0,0,0,2,0x41,1, 0,0,0,2,0x41,2}, idr[]={0,0,0,2,0x67,1, 0,0,0,2,0x65,2}, bad[]={0,0,0,9,0x41,1};
      assert(rec_slices(two,sizeof two)==2 && rec_slices(idr,sizeof idr)==1 && !rec_slices(bad,sizeof bad)); }
    memcpy(b+84,&rec,sizeof rec); rec.idr=1;
    memcpy(b,&rec,sizeof rec); memcpy(b+28,&rec,sizeof rec);
    assert(ring_newest_idr(b,128,84,56,&skip)==28 && skip==2);
    for (unsigned rem=1;rem<=262144;rem+=401) {
        g_vpos=VBUF_RING-rem;
        assert(video_data(b,262144)==0);
        assert(g_vpos>=VBUF_RING);
    }
    for (unsigned i=0;i<2048;++i)
        assert(video_data(b,1+(i*7927u)%262144)==0);
    puts("PASS: flow control (c64avc count), wrap, IDR jump, HD ring boundaries and Baseline parameters");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as work:
    src=Path(work)/"test.c"
    src.write_text(code)
    exe=src.with_suffix(".exe")
    sp.run(["gcc","-O2","-Isrc/libcicaa",src,"-o",exe],cwd=root,check=True)
    sp.run([exe],check=True)
