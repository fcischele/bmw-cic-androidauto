/* The part of the QNX 6.3 (SH4, little-endian) system interface that AAPlugin uses, for tools/build/open.
 *
 * Own declarations, not QNX headers: names and prototypes are the ones in the public QNX documentation; sizes, offsets
 * and constant values were read from the machine code of the 1.1.3 release (built with QNX Momentics) and are pinned by
 * the ABI_* checks at the end. Fields that AAPlugin does not use are padding. Every standard header here includes this
 * file. Using something new: declare it here and check its layout on a car, or against a Momentics build. */
#ifndef AAP_QNX_ABI_H
#define AAP_QNX_ABI_H
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

#define _POSIX_VERSION 199506L

/* ---- types ---- */
typedef int ssize_t;
typedef long off_t;
typedef int64_t off64_t;
typedef int pid_t;
typedef unsigned mode_t;
typedef unsigned long time_t;
typedef int clockid_t;
typedef unsigned useconds_t;
typedef uint8_t _uint8;
typedef uint16_t _uint16;
typedef uint32_t _uint32;
typedef uint64_t _uint64;
typedef int8_t _int8;
typedef int16_t _int16;
typedef int32_t _int32;
typedef int64_t _int64;

/* ---- stdio.h ---- */
typedef struct { unsigned char opaque[80]; } FILE;
extern FILE _Stdin, _Stdout, _Stderr;
#define stdin (&_Stdin)
#define stdout (&_Stdout)
#define stderr (&_Stderr)
#define EOF (-1)
#define _IONBF 2
#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2
FILE *fopen(const char *, const char *);
int fclose(FILE *);
int fflush(FILE *);
int fileno(FILE *);
size_t fread(void *, size_t, size_t, FILE *);
size_t fwrite(const void *, size_t, size_t, FILE *);
char *fgets(char *, int, FILE *);
int fputs(const char *, FILE *);
int fputc(int, FILE *);
int puts(const char *);
int putchar(int);
int setvbuf(FILE *, char *, int, size_t);
int rename(const char *, const char *);
int printf(const char *, ...) __attribute__((format(printf, 1, 2)));
int fprintf(FILE *, const char *, ...) __attribute__((format(printf, 2, 3)));
int sprintf(char *, const char *, ...) __attribute__((format(printf, 2, 3)));
int snprintf(char *, size_t, const char *, ...) __attribute__((format(printf, 3, 4)));
int vsnprintf(char *, size_t, const char *, va_list);
int vfprintf(FILE *, const char *, va_list);
int sscanf(const char *, const char *, ...) __attribute__((format(scanf, 2, 3)));
int fscanf(FILE *, const char *, ...) __attribute__((format(scanf, 2, 3)));

off_t lseek(int, off_t, int);

#ifndef __cplusplus   /* AAPlugin.cpp and loader.cpp declare the rest themselves */

struct timespec { time_t tv_sec; long tv_nsec; };
struct timeval { long tv_sec; long tv_usec; };

/* ---- errno.h ---- */
int *__get_errno_ptr(void);
#define errno (*__get_errno_ptr())
#define EOK 0
#define EPERM 1
#define ENOENT 2
#define ESRCH 3
#define EINTR 4
#define EIO 5
#define ECHILD 10
#define EAGAIN 11
#define ENOMEM 12
#define EBUSY 16
#define EXDEV 18
#define EINVAL 22
#define ETIMEDOUT 260

/* ---- string.h, stdlib.h ---- */
void *memcpy(void *, const void *, size_t);
void *memmove(void *, const void *, size_t);
void *memset(void *, int, size_t);
int memcmp(const void *, const void *, size_t);
void *memchr(const void *, int, size_t);
size_t strlen(const char *);
int strcmp(const char *, const char *);
int strncmp(const char *, const char *, size_t);
char *strcpy(char *, const char *);
char *strncpy(char *, const char *, size_t);
char *strchr(const char *, int);
char *strrchr(const char *, int);
char *strstr(const char *, const char *);
size_t strcspn(const char *, const char *);
char *strerror(int);
void *malloc(size_t);
void *calloc(size_t, size_t);
void *realloc(void *, size_t);
void free(void *);
int atoi(const char *);
int rand(void);
int atexit(void (*)(void));
void exit(int) __attribute__((noreturn));
void abort(void) __attribute__((noreturn));
#define EXIT_SUCCESS 0
#define EXIT_FAILURE 1

/* ---- fcntl.h, unistd.h, sys/stat.h, dirent.h, sys/select.h ---- */
#define O_RDONLY 0
#define O_WRONLY 1
#define O_RDWR 2
#define O_APPEND 0x0008
#define O_CREAT 0x0100
#define O_TRUNC 0x0200
#define F_OK 0
int open(const char *, int, ...);
int close(int);
int read(int, void *, size_t);
int write(int, const void *, size_t);
int fsync(int);
int sync(void);
int ftruncate(int, off_t);
int access(const char *, int);
int unlink(const char *);
int mkdir(const char *, mode_t);
int readlink(const char *, char *, size_t);
unsigned sleep(unsigned);
int usleep(useconds_t);
pid_t getpid(void);
pid_t getppid(void);
void _exit(int) __attribute__((noreturn));
struct stat { char _a[8]; off_t st_size; char _b[60]; };
int stat(const char *, struct stat *);
struct dirent { char _a[20]; char d_name[256]; };
typedef struct _dir DIR;
DIR *opendir(const char *);
struct dirent *readdir(DIR *);
int closedir(DIR *);
typedef struct { uint32_t fds_bits[8]; } fd_set;
#define FD_ZERO(s) memset((s), 0, sizeof(fd_set))
#define FD_SET(n, s) ((s)->fds_bits[(unsigned)(n) / 32] |= 1u << ((unsigned)(n) % 32))
int select(int, fd_set *, fd_set *, fd_set *, struct timeval *);

/* ---- time.h, sched.h, pthread.h ---- */
#define CLOCK_REALTIME 0
#define CLOCK_MONOTONIC 2
time_t time(time_t *);
int clock_gettime(clockid_t, struct timespec *);
int nanosleep(const struct timespec *, struct timespec *);
#define SCHED_FIFO 1
#define SCHED_RR 2
#define SCHED_SPORADIC 4
struct sched_param {
    int sched_priority, sched_curpriority, sched_ss_low_priority, sched_ss_max_repl;
    struct timespec sched_ss_repl_period, sched_ss_init_budget;
    int _pad[2];
};
int sched_yield(void);
typedef int pthread_t;
typedef struct { unsigned count, owner; } pthread_mutex_t;
typedef struct { unsigned count, owner; } pthread_cond_t;
typedef struct { uint32_t _opaque[32]; } pthread_attr_t;   /* larger than QNX's: libc.so.2 initialises its own part */
typedef void pthread_mutexattr_t;
typedef void pthread_condattr_t;
#define PTHREAD_MUTEX_INITIALIZER {0x80000000u, 0xffffffffu}
#define PTHREAD_COND_INITIALIZER {0xfffffffbu, 0xffffffffu}
#define PTHREAD_CREATE_DETACHED 1
int pthread_create(pthread_t *, const pthread_attr_t *, void *(*)(void *), void *);
int pthread_join(pthread_t, void **);
int pthread_detach(pthread_t);
pthread_t pthread_self(void);
int pthread_attr_init(pthread_attr_t *);
int pthread_attr_setdetachstate(pthread_attr_t *, int);
int pthread_attr_setstacksize(pthread_attr_t *, size_t);
int pthread_getschedparam(pthread_t, int *, struct sched_param *);
int pthread_setschedparam(pthread_t, int, const struct sched_param *);
int pthread_mutex_init(pthread_mutex_t *, const pthread_mutexattr_t *);
int pthread_mutex_lock(pthread_mutex_t *);
int pthread_mutex_trylock(pthread_mutex_t *);
int pthread_mutex_unlock(pthread_mutex_t *);
int pthread_cond_wait(pthread_cond_t *, pthread_mutex_t *);
int pthread_cond_timedwait(pthread_cond_t *, pthread_mutex_t *, const struct timespec *);
int pthread_cond_signal(pthread_cond_t *);
int pthread_cond_broadcast(pthread_cond_t *);

/* ---- signal.h, ucontext.h ---- */
#define SIGHUP 1
#define SIGINT 2
#define SIGILL 4
#define SIGABRT 6
#define SIGFPE 8
#define SIGKILL 9
#define SIGBUS 10
#define SIGSEGV 11
#define SIGPIPE 13
#define SIGTERM 15
#define SA_SIGINFO 2
#define SIG_DFL ((void (*)(int))0)
#define SIG_IGN ((void (*)(int))1)
typedef struct { uint32_t bits[2]; } sigset_t;
typedef struct { char _a[20]; void *si_addr; char _b[32]; } siginfo_t;
struct sigaction {
    union { void (*sa_handler)(int); void (*sa_sigaction)(int, siginfo_t *, void *); } _u;
    int sa_flags;
    sigset_t sa_mask;
};
#define sa_handler _u.sa_handler
#define sa_sigaction _u.sa_sigaction
void (*signal(int, void (*)(int)))(int);
int sigaction(int, const struct sigaction *, struct sigaction *);
int sigemptyset(sigset_t *);
int sigfillset(sigset_t *);
int kill(pid_t, int);
int raise(int);
typedef struct { uint32_t gr[16], sr, pc, _a[8]; } sh_cpu_registers;
typedef struct { char _a[24]; struct { sh_cpu_registers cpu; } uc_mcontext; } ucontext_t;
#define GET_REGIP(r) ((r)->pc)

/* ---- process.h, spawn.h, sys/wait.h ---- */
#define P_NOWAIT 1
#define SPAWN_SETSIGMASK 0x0002u
#define SPAWN_SETSIGDEF 0x0004u
#define SPAWN_SETSID 0x0200u
#define SPAWN_EXPLICIT_SCHED 0x0400u
#define SPAWN_NOZOMBIE 0x2000u
struct inheritance {
    unsigned flags;
    pid_t pgroup;
    sigset_t sigmask, sigdefault, sigignore;
    unsigned stack_max;
    int policy;
    unsigned nd, runmask;
    struct sched_param param;
};
int spawnl(int, const char *, const char *, ...);
pid_t spawn(const char *, int, const int *, const struct inheritance *, char *const *, char *const *);
#define WNOHANG 0x40
#define WIFEXITED(s) (((s) & 0xff) == 0)
#define WEXITSTATUS(s) (((s) >> 8) & 0xff)
#define WTERMSIG(s) ((s) & 0x7f)
pid_t waitpid(pid_t, int *, int);

/* ---- dlfcn.h ---- */
#define RTLD_NOW 2
void *dlopen(const char *, int);
void *dlsym(void *, const char *);
int dlclose(void *);
char *dlerror(void);

/* ---- sys/mman.h ---- */
#define PROT_READ 0x100
#define PROT_WRITE 0x200
#define PROT_EXEC 0x400
#define PROT_NOCACHE 0x800
#define MAP_SHARED 1
#define MAP_PRIVATE 2
#define MAP_TYPE 0xf
#define MAP_ELF 0x20
#define MAP_PHYS 0x10000
#define MAP_ANON 0x80000
#define MAP_FAILED ((void *)-1)
#define NOFD (-1)
void *mmap(void *, size_t, int, int, int, off_t);
int munmap(void *, size_t);
int shm_open(const char *, int, mode_t);
int mem_offset64(const void *, int, size_t, off64_t *, size_t *);
void *mmap_device_memory(void *, size_t, int, int, uint64_t);
int munmap_device_memory(void *, size_t);

/* ---- sys/neutrino.h, sys/sysmgr.h, sys/pathmgr.h ---- */
#define _NTO_TCTL_IO 1
int ThreadCtl(int, void *);
/* The timer the kernel maps for user programs on SH4: ticks since the last reload (counts down from 0x14 to 0x18's).
 * Momentics returns them in the high word; only cic_entropy.h uses it, for the jitter. */
static inline __attribute__((unused)) uint64_t ClockCycles(void)
{
    return (uint32_t)(*(volatile uint32_t *)0x7bff8014 - *(volatile uint32_t *)0x7bff8018);
}
int sysmgr_reboot(void);
int pathmgr_symlink(const char *, const char *);
int pathmgr_unlink(const char *);

/* ---- devctl.h: direction (from the driver 0x40000000, to it 0x80000000), size, class, command ---- */
#define _QDEVCTL(dir, cls, cmd, type) ((int)((dir) | ((unsigned)sizeof(type) << 16) | ((cls) << 8) | (cmd)))
#define __DIOF(cls, cmd, type) _QDEVCTL(0x40000000u, cls, cmd, type)
#define __DIOT(cls, cmd, type) _QDEVCTL(0x80000000u, cls, cmd, type)
#define __DIOTF(cls, cmd, type) _QDEVCTL(0xc0000000u, cls, cmd, type)
int devctl(int, int, void *, size_t, int *);

/* ---- sys/procfs.h ---- */
typedef struct { char _a[32]; uint64_t base_address; char _b[80]; uint64_t utime, stime; char _c[136]; } procfs_info;
typedef struct { uint64_t vaddr, size; uint32_t flags; char _a[28]; } procfs_mapinfo;
typedef struct { uint64_t vaddr; char path[8]; } procfs_debuginfo;   /* path goes on past the end */
typedef struct { int32_t pid, tid; char _a[48]; uint8_t priority; char _c[111]; uint64_t sutime; char _b[48]; } procfs_status;
#define DCMD_PROC_INFO __DIOF(8, 1, procfs_info)
#define DCMD_PROC_MAPINFO __DIOF(8, 2, procfs_mapinfo)
#define DCMD_PROC_MAPDEBUG_BASE __DIOF(8, 3, procfs_debuginfo)
#define DCMD_PROC_TIDSTATUS __DIOTF(8, 7, procfs_status)

/* ---- hw/pci.h ---- */
struct pci_dev_info {
    uint16_t DeviceId, VendorId;
    char _a[52];
    uint64_t PciBaseAddress[6], CpuBaseAddress[6];
    uint32_t BaseAddressSize[6];
    char _b[32];
};
#define PCI_SUCCESS 0
#define PCI_SHARE 0x01
#define PCI_SEARCH_VENDEV 0x20
#define PCI_MEM_ADDR(a) ((a) & ~0xfull)
int pci_attach(unsigned);
int pci_detach(unsigned);
void *pci_attach_device(void *, uint32_t, uint16_t, struct pci_dev_info *);
int pci_detach_device(void *);
int pci_find_device(unsigned, unsigned, unsigned, unsigned *, unsigned *);
int pci_read_config_bus(unsigned, unsigned, unsigned, unsigned, size_t, void *);
int pci_write_config_bus(unsigned, unsigned, unsigned, unsigned, size_t, const void *);
#define pci_read_config32(bus, df, off, n, buf) pci_read_config_bus(bus, df, off, n, 4, buf)
#define pci_write_config16(bus, df, off, n, buf) pci_write_config_bus(bus, df, off, n, 2, buf)

/* ---- pinned layouts (the size or offset of a mistake does not compile) ---- */
#define ABI_SIZE(t, n) typedef char abi_size_##n[sizeof(t) == (n) ? 1 : -1] __attribute__((unused))
#define ABI_AT(id, t, f, n) typedef char abi_at_##id[offsetof(t, f) == (n) ? 1 : -1] __attribute__((unused))
typedef char abi_align64[__alignof__(uint64_t) == 8 ? 1 : -1];
ABI_SIZE(struct stat, 72);
ABI_SIZE(FILE, 80);
ABI_SIZE(struct sched_param, 40);
ABI_SIZE(struct sigaction, 16);
ABI_SIZE(struct inheritance, 88);
ABI_SIZE(procfs_info, 272);
ABI_SIZE(procfs_mapinfo, 48);
ABI_SIZE(procfs_status, 224);
ABI_SIZE(struct pci_dev_info, 208);
ABI_AT(stat, struct stat, st_size, 8);
ABI_AT(dirent, struct dirent, d_name, 20);
ABI_AT(uctx, ucontext_t, uc_mcontext.cpu.pc, 92);
ABI_AT(sinfo, siginfo_t, si_addr, 20);
ABI_AT(inh, struct inheritance, param, 48);
ABI_AT(pinfo_b, procfs_info, base_address, 32);
ABI_AT(pinfo_u, procfs_info, utime, 120);
ABI_AT(pstat_p, procfs_status, priority, 56);
ABI_AT(pstat, procfs_status, sutime, 168);
ABI_AT(pci_p, struct pci_dev_info, PciBaseAddress, 56);
ABI_AT(pci_s, struct pci_dev_info, BaseAddressSize, 152);
#endif /* !__cplusplus */
#ifdef __cplusplus
}
#endif
#endif
