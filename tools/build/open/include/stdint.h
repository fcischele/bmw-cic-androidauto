/* gcc's own, but 64-bit types aligned to 8 as in QNX (gcc aligns them to 4 on SH): it moves fields in structures. */
#define int64_t _gcc_int64_t
#define uint64_t _gcc_uint64_t
#include <stdint-gcc.h>
#undef int64_t
#undef uint64_t
typedef long long int64_t __attribute__((aligned(8)));
typedef unsigned long long uint64_t __attribute__((aligned(8)));
