/* The car's side for the emulator: loads the release's libcicaa.so as HmiMain's plugin does, takes the pictures off the
 * ring as cicaalive does (into an Annex-B file), presses some keys and disconnects.
 * Usage: hu <libcicaa.so> <out.h264> <pictures before Disconnect> */
#include <dlfcn.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include "aa_ring.h"
#include "aap_paths.h"

static ring_hdr *r;
static FILE *out;
static const unsigned char SC[4] = {0, 0, 0, 1};

static void nals(const unsigned char *p, unsigned n)            /* 4-byte lengths -> start codes */
{
    while (n > 4) {
        unsigned k = (unsigned)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3];
        if (k > n - 4) { printf("[hu] BAD NAL length %u of %u\n", k, n); exit(3); }
        fwrite(SC, 1, 4, out); fwrite(p + 4, 1, k, out);
        p += 4 + k; n -= 4 + k;
    }
}
static void config(void)                                        /* avcC -> SPS, PPS */
{
    const unsigned char *c = (const unsigned char *)r->cfg;
    unsigned s = c[6] << 8 | c[7], p = c[9 + s] << 8 | c[10 + s];
    fwrite(SC, 1, 4, out); fwrite(c + 8, 1, s, out);
    fwrite(SC, 1, 4, out); fwrite(c + 11 + s, 1, p, out);
    printf("[hu] video %ux%u, SPS %u PPS %u bytes\n", (unsigned)r->width, (unsigned)r->height, s, p);
}

int main(int argc, char **argv)
{
    int (*start)(void), (*busy)(void), (*input)(int, int, int), fd, want = argc > 3 ? atoi(argv[3]) : 0, n = 0;
    const char *(*status)(void), *(*result)(void);
    char last[128] = "";
    unsigned gen = 0;
    void *l;
    if (argc != 4) { printf("usage: hu lib out pictures\n"); return 2; }
    setvbuf(stdout, 0, _IONBF, 0);
    fd = shm_open(RING_NAME, O_RDWR | O_CREAT, 0666);
    if (fd < 0 || ftruncate(fd, RING_BYTES)) { printf("[hu] no ring\n"); return 2; }
    r = mmap(0, RING_BYTES, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (r == MAP_FAILED) { printf("[hu] ring not mapped\n"); return 2; }
    r->size = RING_DATA; r->magic = RING_MAGIC; r->reader_pid = getpid();
    out = fopen(argv[2], "w");
    l = dlopen(argv[1], RTLD_NOW);
    if (!l || !out) { printf("[hu] %s\n", l ? "no output file" : "libcicaa.so does not load"); return 2; }
    start = dlsym(l, "cicaa_start"); busy = dlsym(l, "cicaa_busy"); input = dlsym(l, "cicaa_input");
    status = dlsym(l, "cicaa_status"); result = dlsym(l, "cicaa_result");
    if (start()) return 2;
    while (busy()) {
        if (strcmp(last, status())) { snprintf(last, sizeof last, "%s", status()); printf("[hu] %s\n", last); }
        while (r->rpos != r->wpos) {
            const unsigned char *d = (const unsigned char *)(r + 1);
            ring_rec h;
            unsigned o = r->rpos, next;
            memcpy(&h, d + o, 4);
            if (h.kind == REC_WRAP) { r->rpos = 0; continue; }
            memcpy(&h, d + o, sizeof h);
            if (h.kind != REC_FRAME) { printf("[hu] BAD ring record %x\n", (unsigned)h.kind); return 3; }
            if (r->cfg_gen != gen) { gen = r->cfg_gen; config(); }
            nals(d + o + sizeof h, h.len);
            next = o + ((sizeof h + h.len + 3) & ~3u);
            r->rpos = next == r->size ? 0 : next;
            r->frames_done++;
            if (++n == want / 2) {
                input(CICAA_IN_REL, 65536, -1);                                        /* knob one step left */
                input(CICAA_IN_KEY, 23, 1); input(CICAA_IN_KEY, 23, 0);                /* press */
                input(CICAA_IN_LOCATION, 542000000, 138000000);                        /* 45.43 N, 11.57 E */
            }
            if (n == want) { printf("[hu] Disconnect\n"); input(CICAA_IN_BYEBYE, 0, 0); }
        }
        usleep(5000);
    }
    fclose(out);
    printf("[hu] %d pictures, %u dropped. Result: %s\n", n, (unsigned)r->frames_drop, result());
    return 0;
}
