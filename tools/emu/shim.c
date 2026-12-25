/* The QNX 6.3 functions AAPlugin imports, on top of Linux/SH4 glibc, for qemu-user. Built as libc.so.2: what is not
 * here (memcpy, snprintf, ...) has the same interface in glibc and comes from there. Also has libusbdi, with a phone
 * whose bulk pipes are a TCP connection to emu.py (EMU_PHONE = port). Test tool: hardware access just fails. */
#define _GNU_SOURCE
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <link.h>
#include <linux/futex.h>
#include <netinet/in.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>

typedef char time32[sizeof(time_t) == 4 && sizeof(off_t) == 4 ? 1 : -1];
#define Q(name) __asm__(#name)      /* exported under the QNX name */
#define R(name) ({ static __typeof__(&name) p_; if (!p_) p_ = (__typeof__(&name))dlsym(RTLD_NEXT, #name); p_; })
#define Q_ETIMEDOUT 260

/* ---- start, errno, stdio ---- */
int cxa_atexit(void (*)(void *), void *, void *) Q(__cxa_atexit);
int q_atexit(void (*f)(void)) Q(atexit);
int q_atexit(void (*f)(void)) { return cxa_atexit((void (*)(void *))f, 0, 0); }
int *__get_errno_ptr(void) { return &errno; }
void _init_libc(int c, char **v, char **e, void *aux, void *fini) { (void)c; (void)v; (void)e; (void)aux; (void)fini; }

char _Stdin[80], _Stdout[80], _Stderr[80];
static FILE *F(void *f) { return f == _Stdin ? stdin : f == _Stdout ? stdout : f == _Stderr ? stderr : f; }
int q_fprintf(void *f, const char *s, ...) Q(fprintf);
int q_fprintf(void *f, const char *s, ...) { va_list a; int r; va_start(a, s); r = vfprintf(F(f), s, a); va_end(a); return r; }
int q_vfprintf(void *f, const char *s, va_list a) Q(vfprintf);
int q_vfprintf(void *f, const char *s, va_list a) { return R(vfprintf)(F(f), s, a); }
int q_fflush(void *f) Q(fflush);
int q_fflush(void *f) { return R(fflush)(F(f)); }
int q_fclose(void *f) Q(fclose);
int q_fclose(void *f) { return R(fclose)(F(f)); }
int q_fileno(void *f) Q(fileno);
int q_fileno(void *f) { return R(fileno)(F(f)); }
int q_fputs(const char *s, void *f) Q(fputs);
int q_fputs(const char *s, void *f) { return R(fputs)(s, F(f)); }
int q_fputc(int c, void *f) Q(fputc);
int q_fputc(int c, void *f) { return R(fputc)(c, F(f)); }
size_t q_fwrite(const void *p, size_t s, size_t n, void *f) Q(fwrite);
size_t q_fwrite(const void *p, size_t s, size_t n, void *f) { return R(fwrite)(p, s, n, F(f)); }
int q_setvbuf(void *f, char *b, int m, size_t n) Q(setvbuf);
int q_setvbuf(void *f, char *b, int m, size_t n) { return R(setvbuf)(F(f), b, m, n); }

/* glibc's SH loader applies relative relocations only as counted by DT_RELACOUNT, which Momentics' linker (and ours,
 * the same way) does not write: done here. Momentics' libraries also have an _init, which must run after it: they are
 * loaded from a copy without DT_INIT and DT_FINI. */
static void (*without_init(const char *p, char *copy))(void)
{
    static char b[4 << 20];
    ElfW(Ehdr) *e = (void *)b; ElfW(Phdr) *h; unsigned init = 0; int i, n = 0, fd = R(open)(p, O_RDONLY);
    if (fd >= 0) { n = R(read)(fd, b, sizeof b); close(fd); }
    if (n < (int)sizeof *e || n == sizeof b || memcmp(b, ELFMAG, SELFMAG)) return 0;
    h = (void *)(b + e->e_phoff);
    for (i = 0; i < e->e_phnum; ++i)
        if (h[i].p_type == PT_DYNAMIC) {
            ElfW(Dyn) *d = (void *)(b + h[i].p_offset);
            for (; d->d_tag; ++d) {
                if (d->d_tag == DT_INIT) init = d->d_un.d_ptr;
                if (d->d_tag == DT_INIT || d->d_tag == DT_FINI) d->d_tag = DT_DEBUG;
            }
        }
    if (!init) return 0;
    snprintf(copy, 64, "/tmp/%.50s", strrchr(p, '/') ? strrchr(p, '/') + 1 : p);
    fd = R(open)(copy, O_WRONLY | O_CREAT | O_TRUNC, 0755); write(fd, b, n); close(fd);
    return (void (*)(void))init;
}
static void relocate(struct link_map *m)
{
    ElfW(Dyn) *d; ElfW(Rela) *r = 0; unsigned n = 0;
    for (d = m->l_ld; d->d_tag; ++d) {
        if (d->d_tag == DT_RELACOUNT) return;
        if (d->d_tag == DT_RELA) r = (void *)d->d_un.d_ptr;
        if (d->d_tag == DT_RELASZ) n = d->d_un.d_val / sizeof *r;
    }
    if ((unsigned)r < m->l_addr) r = (void *)((char *)r + m->l_addr);
    for (; n--; ++r)
        if (ELF32_R_TYPE(r->r_info) == R_SH_RELATIVE)
            *(unsigned *)(m->l_addr + r->r_offset) = m->l_addr + r->r_addend;
}
void *q_dlopen(const char *p, int fl) Q(dlopen);
void *q_dlopen(const char *p, int fl)
{
    char copy[64]; void (*init)(void) = without_init(p, copy);
    void *l = R(dlopen)(init ? copy : p, fl);
    if (l) { relocate(l); if (init) ((void (*)(void))((char *)init + ((struct link_map *)l)->l_addr))(); }
    else { char *e = strdup(dlerror()); fprintf(stderr, "[shim] %s\n", e); free(e); }   /* a later dlsym frees it */
    return l;
}

/* gcc 3.3.5's helpers, with their own register rules: Momentics builds take them from the program or libc */
__attribute__((used)) static unsigned udiv(unsigned a, unsigned b)
{
    unsigned q = 0, r = 0; int i;
    for (i = 31; i >= 0; --i) { r = r << 1 | (a >> i & 1); if (r >= b) { r -= b; q |= 1u << i; } }
    return q;
}
unsigned long long __udivdi3_i4(unsigned long long a, unsigned long long b) { return a / b; }
__asm__(".text\n .align 2\n .global __udivsi3_i4\n .type __udivsi3_i4,@function\n__udivsi3_i4:\n"
        " sts.l pr,@-r15\n mov.l r2,@-r15\n mov.l r3,@-r15\n mov.l r6,@-r15\n mov.l r7,@-r15\n"
        " mov.l 1f,r0\n bsrf r0\n nop\n2: lds r0,fpul\n"
        " mov.l @r15+,r7\n mov.l @r15+,r6\n mov.l @r15+,r3\n mov.l @r15+,r2\n lds.l @r15+,pr\n rts\n nop\n"
        " .align 2\n1: .long udiv-2b\n"
        " .global __movstrSI12_i4\n .type __movstrSI12_i4,@function\n__movstrSI12_i4:\n"
        " mov.l @r5,r0\n mov.l r0,@r4\n mov.l @(4,r5),r0\n mov.l r0,@(4,r4)\n mov.l @(8,r5),r0\n rts\n mov.l r0,@(8,r4)\n");

/* ---- files, memory ---- */
static int oflags(int q)
{
    return (q & 3) | (q & 0x008 ? O_APPEND : 0) | (q & 0x080 ? O_NONBLOCK : 0) | (q & 0x100 ? O_CREAT : 0) |
           (q & 0x200 ? O_TRUNC : 0) | (q & 0x400 ? O_EXCL : 0);
}
int q_open(const char *p, int fl, ...) Q(open);
int q_open(const char *p, int fl, ...)
{
    va_list a; int mode;
    va_start(a, fl); mode = fl & 0x100 ? va_arg(a, int) : 0; va_end(a);
    if (!strcmp(p, "/dev/urandom") || !strcmp(p, "/dev/random")) { errno = ENOENT; return -1; }   /* as the CIC */
    return syscall(SYS_openat, AT_FDCWD, p, oflags(fl), mode);
}
int q_shm_open(const char *n, int fl, mode_t mode) Q(shm_open);
int q_shm_open(const char *n, int fl, mode_t mode)
{
    char p[256];
    snprintf(p, sizeof p, "/dev/shmem/%s", n + (*n == '/'));
    return q_open(p, fl, mode);
}
struct q_stat { char a[8]; long size; char b[60]; };
int q_stat(const char *p, struct q_stat *o) Q(stat);
int q_stat(const char *p, struct q_stat *o)
{
    struct stat s; int r = R(stat)(p, &s);
    if (!r) { memset(o, 0, sizeof *o); o->size = s.st_size; }
    return r;
}
struct q_dirent { char a[20]; char name[256]; };
struct q_dirent *q_readdir(DIR *d) Q(readdir);
struct q_dirent *q_readdir(DIR *d)
{
    static __thread struct q_dirent o; struct dirent *e = R(readdir)(d);
    if (!e) return 0;
    strcpy(o.name, e->d_name); return &o;
}
void *q_mmap(void *a, size_t n, int prot, int fl, int fd, long off) Q(mmap);
void *q_mmap(void *a, size_t n, int prot, int fl, int fd, long off)
{
    if (fl & 0x10000) { errno = ENXIO; return MAP_FAILED; }        /* MAP_PHYS */
    return R(mmap)(a, n, (prot >> 8) & 7, (fl & 0x13) | (fl & 0x80000 ? MAP_ANONYMOUS : 0), fd, off);
}

/* ---- time, threads: QNX's 8-byte mutex {count, owner} and condition, on futexes in the second word ---- */
typedef struct { unsigned count, w; } q_sync;
static int fut(unsigned *w, int op, unsigned v, const struct timespec *t)
{
    return syscall(SYS_futex, w, op, v, t, 0, FUTEX_BITSET_MATCH_ANY) ? errno : 0;
}
int q_mutex_init(q_sync *m, const void *a) Q(pthread_mutex_init);
int q_mutex_init(q_sync *m, const void *a) { (void)a; m->count = 0x80000000u; m->w = ~0u; return 0; }
int q_trylock(q_sync *m) Q(pthread_mutex_trylock);
int q_trylock(q_sync *m)
{
    return __sync_bool_compare_and_swap(&m->w, ~0u, 1) || __sync_bool_compare_and_swap(&m->w, 0, 1) ? 0 : EBUSY;
}
int q_lock(q_sync *m) Q(pthread_mutex_lock);
int q_lock(q_sync *m)
{
    unsigned v;
    if (!q_trylock(m)) return 0;
    while ((v = __atomic_exchange_n(&m->w, 2, __ATOMIC_SEQ_CST)) != 0 && v != ~0u) fut(&m->w, FUTEX_WAIT, 2, 0);
    return 0;
}
int q_unlock(q_sync *m) Q(pthread_mutex_unlock);
int q_unlock(q_sync *m)
{
    if (__atomic_exchange_n(&m->w, ~0u, __ATOMIC_SEQ_CST) == 2) fut(&m->w, FUTEX_WAKE, 1, 0);
    return 0;
}
int q_timedwait(q_sync *c, q_sync *m, const struct timespec *t) Q(pthread_cond_timedwait);
int q_timedwait(q_sync *c, q_sync *m, const struct timespec *t)
{
    unsigned s = __atomic_load_n(&c->w, __ATOMIC_SEQ_CST); int r;
    q_unlock(m);
    r = fut(&c->w, FUTEX_WAIT_BITSET | FUTEX_CLOCK_REALTIME, s, t);
    q_lock(m);
    return r == ETIMEDOUT ? Q_ETIMEDOUT : 0;
}
int q_wait(q_sync *c, q_sync *m) Q(pthread_cond_wait);
int q_wait(q_sync *c, q_sync *m) { return q_timedwait(c, m, 0); }
int q_broadcast(q_sync *c) Q(pthread_cond_broadcast);
int q_broadcast(q_sync *c) { __sync_fetch_and_add(&c->w, 1); fut(&c->w, FUTEX_WAKE, 0x7fffffff, 0); return 0; }
int q_signal(q_sync *c) Q(pthread_cond_signal);
int q_signal(q_sync *c) { return q_broadcast(c); }
int q_setsched(int t, int pol, const void *p) Q(pthread_setschedparam);
int q_setsched(int t, int pol, const void *p) { (void)t; (void)pol; (void)p; return 0; }
int q_getsched(int t, int *pol, int *p) Q(pthread_getschedparam);
int q_getsched(int t, int *pol, int *p) { (void)t; *pol = 2; memset(p, 0, 40); p[0] = p[1] = 10; return 0; }
int q_clock(int id, struct timespec *t) Q(clock_gettime);
int q_clock(int id, struct timespec *t) { return R(clock_gettime)(id == 2 ? CLOCK_MONOTONIC : id, t); }

/* ---- signals, processes ---- */
static int sig(int s) { return s == 10 ? SIGBUS : s == 7 ? SIGTRAP : s == 12 ? SIGSYS : s; }
void (*q_signal_(int s, void (*h)(int)))(int) Q(signal);
void (*q_signal_(int s, void (*h)(int)))(int) { return R(signal)(sig(s), h); }
int q_sigaction(int s, const void *a, void *o) Q(sigaction);
int q_sigaction(int s, const void *a, void *o) { (void)s; (void)a; (void)o; return 0; }    /* crashes: seen by qemu */
int q_sigemptyset(unsigned *s) Q(sigemptyset);
int q_sigemptyset(unsigned *s) { s[0] = s[1] = 0; return 0; }
int q_sigfillset(unsigned *s) Q(sigfillset);
int q_sigfillset(unsigned *s) { s[0] = s[1] = ~0u; return 0; }
int q_waitpid(int p, int *s, int o) Q(waitpid);
int q_waitpid(int p, int *s, int o) { return R(waitpid)(p, s, o & 0x40 ? WNOHANG : 0); }

static void where(const char *n, unsigned a)
{
    Dl_info i;
    if (dladdr((void *)a, &i) && i.dli_fname)
        fprintf(stderr, "[shim]   %s %s+0x%x (%s)\n", n, i.dli_fname, a - (unsigned)i.dli_fbase, i.dli_sname ? i.dli_sname : "?");
    else fprintf(stderr, "[shim]   %s 0x%x\n", n, a);
}
static void crash(int s, siginfo_t *i, void *c)
{
    mcontext_t *m = &((ucontext_t *)c)->uc_mcontext;
    fprintf(stderr, "[shim] CRASH signal %d, address %p\n", s, i->si_addr);
    where("at", m->pc); where("called from", m->pr);
    R(signal)(s, SIG_DFL); raise(s);
}
__attribute__((constructor)) static void crash_report(void)
{
    static const int s[] = {SIGSEGV, SIGBUS, SIGILL, SIGFPE}; unsigned k;
    struct sigaction a; memset(&a, 0, sizeof a);
    a.sa_sigaction = crash; a.sa_flags = SA_SIGINFO;
    for (k = 0; k < 4; ++k) R(sigaction)(s[k], &a, 0);
}

/* ---- not emulated: fails, and says so ---- */
#define NO(name, ret) int name(void) { fprintf(stderr, "[shim] %s: not emulated\n", #name); errno = ENOSYS; return ret; }
NO(spawn, -1) NO(spawnl, -1) NO(devctl, ENOSYS) NO(pathmgr_symlink, -1) NO(pathmgr_unlink, -1)
NO(mem_offset64, -1) NO(mmap_device_memory, -1) NO(munmap_device_memory, -1) NO(pci_attach, -1) NO(pci_detach, -1)
NO(pci_attach_device, 0) NO(pci_detach_device, -1) NO(pci_find_device, 1) NO(pci_read_config_bus, 1)
NO(pci_write_config_bus, 1) NO(snd_pcm_open, -ENODEV) NO(snd_pcm_close, -1) NO(snd_pcm_file_descriptor, -1)
NO(snd_pcm_nonblock_mode, -1) NO(snd_pcm_plugin_flush, -1) NO(snd_pcm_plugin_params, -1)
NO(snd_pcm_plugin_playback_drain, -1) NO(snd_pcm_plugin_prepare, -1) NO(snd_pcm_plugin_read, -1)
NO(snd_pcm_plugin_set_disable, -1) NO(snd_pcm_plugin_setup, -1) NO(snd_pcm_plugin_status, -1) NO(snd_pcm_plugin_write, -1)
int ThreadCtl(int c, void *p) { (void)c; (void)p; return 0; }
int sysmgr_reboot(void) { fprintf(stderr, "[shim] REBOOT requested\n"); abort(); }

/* ---- the SH4 timer page read by ClockCycles() ---- */
static void *ticker(void *p)
{
    volatile unsigned *t = p; struct timespec n;
    for (;;) { R(clock_gettime)(CLOCK_MONOTONIC, &n); t[0] = ~(unsigned)n.tv_nsec; usleep(20); }
    return 0;
}
__attribute__((constructor)) static void timer_page(void)
{
    char *p = R(mmap)((void *)0x7bff8000, 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    pthread_t t;
    if (p != (char *)0x7bff8000) { fprintf(stderr, "[shim] no timer page\n"); return; }
    *(unsigned *)(p + 0x14) = ~0u;
    pthread_create(&t, 0, ticker, p + 0x18);
}

/* ---- libusbdi: one phone on the bus. AOA START makes it come back as the accessory 18d1:2d00 ---- */
typedef struct { unsigned char path, devno; unsigned short gen; unsigned vendor, device, dclass, sub, proto, config, iface, alt; } inst_t;
typedef void (*evt_t)(void *, inst_t *);
typedef struct { unsigned n; evt_t ins, rem, ev; } funcs_t;
typedef struct urb { int in, req, value, index; char *buf; unsigned len, status, got; } urb_t;
typedef void (*cb_t)(urb_t *, void *, void *);
typedef struct { int in; q_sync m; urb_t *u; cb_t cb; void *h; int wake[2]; } pipe_t_;
static struct { int up, sock; funcs_t f; inst_t dev; pipe_t_ pin, pout; } usb = {.sock = -1};
static struct { unsigned char len, type, addr, attr; unsigned short max; unsigned char ival; } __attribute__((packed))
    ep[2] = {{7, 5, 0x81, 2, 512, 0}, {7, 5, 0x02, 2, 512, 0}};
enum { DONE = 0x01000000, ABORTED = 0x04000000, IN = 1 };

static void plug(unsigned v, unsigned d)
{
    inst_t i = {.path = 0, .devno = (unsigned char)(usb.dev.devno + 1), .vendor = v, .device = d, .config = 1};
    usb.dev = i;
    if (usb.up) usb.f.ins(&usb, &i);
}
static void unplug(void) { inst_t i = usb.dev; if (usb.up) usb.f.rem(&usb, &i); }
static void *bus_start(void *a) { (void)a; usleep(200000); plug(0x04e8, 0x6860); return 0; }
static void *bus_switch(void *a)
{
    struct sockaddr_in s = {.sin_family = AF_INET, .sin_port = htons(atoi(getenv("EMU_PHONE")))};
    (void)a;
    usleep(200000); unplug(); usleep(500000);
    s.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    usb.sock = socket(AF_INET, SOCK_STREAM, 0);
    if (connect(usb.sock, (void *)&s, sizeof s)) { perror("[shim] phone"); return 0; }
    plug(0x18d1, 0x2d00);
    return 0;
}
static void bg(void *(*f)(void *), void *a) { pthread_t t; pthread_create(&t, 0, f, a); pthread_detach(t); }

static void *pipe_worker(void *a)
{
    pipe_t_ *p = a;
    for (;;) {
        struct pollfd f[2] = {{p->wake[0], POLLIN, 0}, {-1, p->in ? POLLIN : POLLOUT, 0}};
        urb_t *u; cb_t cb; void *h; char c; int r = 0;
        q_lock(&p->m); u = p->u; q_unlock(&p->m);
        if (u) f[1].fd = usb.sock;
        poll(f, 2, -1);
        if (f[0].revents) { read(p->wake[0], &c, 1); if (c != 'a' || !u) { if (c == 'q') return 0; continue; } u->status = ABORTED; }
        else {
            r = p->in ? recv(usb.sock, u->buf, u->len, 0) : send(usb.sock, u->buf + u->got, u->len - u->got, MSG_NOSIGNAL);
            if (r > 0) { u->got += r; if (!p->in && u->got < u->len) continue; }
            u->status = r > 0 ? DONE : ABORTED;
        }
        q_lock(&p->m); cb = p->cb; h = p->h; p->u = 0; q_unlock(&p->m);
        cb(u, p, h);
        if (r <= 0 && !f[0].revents && p->in) unplug();        /* the cable */
    }
}

int usbd_connect(void *parm, void **conn)
{
    usb.f = **(funcs_t **)((char *)parm + 28); usb.up = 1; *conn = &usb;
    if (!usb.dev.devno) bg(bus_start, 0);
    else { inst_t i = usb.dev; usb.f.ins(&usb, &i); }
    return 0;
}
int usbd_disconnect(void *c) { (void)c; usb.up = 0; return 0; }
int usbd_hcd_info(void *c, char *i) { (void)c; memcpy(i + 4, "qemu\0\0\0", 8); i[16] = 1; return 0; }
int usbd_attach(void *c, inst_t *i, size_t n, void **d) { (void)i; (void)n; *d = c; return 0; }
int usbd_detach(void *d) { (void)d; return 0; }
int usbd_reset_device(void *d) { (void)d; return 0; }
void *usbd_device_descriptor(void *d, void **node) { (void)d; *node = &usb; return &usb; }
void *usbd_interface_descriptor(void *d, int c, int i, int a, void **node) { (void)d; (void)c; (void)i; (void)a; *node = &usb; return &usb; }
void *usbd_parse_descriptors(void *d, void *root, int type, int i, void **node) { (void)d; (void)root; (void)node; return type == 5 && i < 2 ? &ep[i] : 0; }
int usbd_open_pipe(void *d, void *desc, void **p)
{
    pipe_t_ *q = desc == &ep[0] ? &usb.pin : &usb.pout;
    (void)d;
    if (desc == &usb) { *p = &usb; return 0; }                 /* control */
    memset(q, 0, sizeof *q); q->in = desc == &ep[0]; q_mutex_init(&q->m, 0);
    if (pipe(q->wake)) return errno;
    bg(pipe_worker, q); *p = q; return 0;
}
int usbd_abort_pipe(void *p) { write(((pipe_t_ *)p)->wake[1], "a", 1); return 0; }
int usbd_close_pipe(void *p) { if (p != &usb) write(((pipe_t_ *)p)->wake[1], "q", 1); return 0; }
urb_t *usbd_alloc_urb(urb_t *l) { (void)l; return calloc(1, sizeof(urb_t)); }
urb_t *usbd_free_urb(urb_t *u) { free(u); return 0; }
void *usbd_alloc(size_t n) { return calloc(1, n); }
void usbd_free(void *p) { free(p); }
int usbd_setup_vendor(urb_t *u, unsigned dir, unsigned short req, unsigned short rt, unsigned short v, unsigned short i, void *b, unsigned n)
{
    urb_t s = {.in = dir & IN, .req = req, .value = v, .index = i, .buf = b, .len = n};
    if (rt != 0x40) return EINVAL;
    *u = s; return 0;
}
int usbd_setup_bulk(urb_t *u, unsigned dir, void *b, unsigned n) { urb_t s = {.in = dir & IN, .buf = b, .len = n}; *u = s; return 0; }
int usbd_io(urb_t *u, void *pipe, cb_t cb, void *h, unsigned ms)
{
    pipe_t_ *p = pipe;
    (void)ms;
    if (pipe != &usb) {
        if (usb.sock < 0) return ENODEV;
        q_lock(&p->m); p->u = u; p->cb = cb; p->h = h; q_unlock(&p->m);
        write(p->wake[1], "s", 1); return 0;
    }
    u->status = DONE; u->got = u->len;
    if (u->req == 51) { u->buf[0] = 2; u->buf[1] = 0; }        /* AOA protocol 2 */
    else if (u->req == 52) printf("[phone] AOA string %d: %s\n", u->index, u->buf);
    else if (u->req == 53) { puts("[phone] AOA START"); bg(bus_switch, 0); }
    return 0;
}
int usbd_urb_status(urb_t *u, unsigned *st, unsigned *got) { *st = u->status; *got = u->got; return 0; }
