/* libasound.so.2, the part AAPlugin uses. See ../qnx_abi.h for where the layouts come from. */
#ifndef AAP_ASOUNDLIB_H
#define AAP_ASOUNDLIB_H
#include <qnx_abi.h>
#define SND_PCM_OPEN_PLAYBACK 1
#define SND_PCM_OPEN_CAPTURE 2
#define SND_PCM_CHANNEL_PLAYBACK 0
#define SND_PCM_CHANNEL_CAPTURE 1
#define SND_PCM_MODE_BLOCK 1
#define SND_PCM_SFMT_S16_LE 4
#define SND_PCM_START_DATA 1
#define SND_PCM_STOP_STOP 1
#define SND_PCM_STATUS_READY 1
#define SND_PCM_STATUS_RUNNING 3
#define SND_PCM_STATUS_UNDERRUN 4
#define SND_PCM_STATUS_OVERRUN 5
#define PLUGIN_DISABLE_MMAP 2
typedef struct snd_pcm snd_pcm_t;
typedef struct {
    int32_t interleave : 1;
    int32_t format, rate, voices, special;
    char _a[124];
} snd_pcm_format_t;
typedef struct {
    int32_t channel, mode;
    char _a[16];
    snd_pcm_format_t format;
    char _b[304];
    int32_t start_mode, stop_mode;
    char _c[8];
    union { struct { int32_t frag_size, frags_min, frags_max; } block; char _d[264]; } buf;
} snd_pcm_channel_params_t;
typedef struct {
    int32_t channel, mode;
    snd_pcm_format_t format;
    char _a[304];
    union { struct { int32_t frag_size, frags, frags_min, frags_max; } block; char _b[272]; } buf;
} snd_pcm_channel_setup_t;
typedef struct {
    int32_t channel, mode, status;
    uint32_t scount;
    char _a[16];
    int32_t frag, count, free, underrun, overrun;
    char _b[132];
} snd_pcm_channel_status_t;
int snd_pcm_open(snd_pcm_t **, int, int, int);
int snd_pcm_close(snd_pcm_t *);
int snd_pcm_nonblock_mode(snd_pcm_t *, int);
int snd_pcm_file_descriptor(snd_pcm_t *, int);
unsigned snd_pcm_plugin_set_disable(snd_pcm_t *, unsigned);
int snd_pcm_plugin_params(snd_pcm_t *, snd_pcm_channel_params_t *);
int snd_pcm_plugin_setup(snd_pcm_t *, snd_pcm_channel_setup_t *);
int snd_pcm_plugin_status(snd_pcm_t *, snd_pcm_channel_status_t *);
int snd_pcm_plugin_prepare(snd_pcm_t *, int);
int snd_pcm_plugin_flush(snd_pcm_t *, int);
int snd_pcm_plugin_playback_drain(snd_pcm_t *);
ssize_t snd_pcm_plugin_write(snd_pcm_t *, const void *, size_t);
ssize_t snd_pcm_plugin_read(snd_pcm_t *, void *, size_t);
ABI_SIZE(snd_pcm_channel_params_t, 752);
ABI_SIZE(snd_pcm_channel_setup_t, 728);
ABI_SIZE(snd_pcm_channel_status_t, 184);
ABI_AT(pp_rate, snd_pcm_channel_params_t, format.rate, 32);
ABI_AT(pp_start, snd_pcm_channel_params_t, start_mode, 472);
ABI_AT(pp_frag, snd_pcm_channel_params_t, buf.block.frag_size, 488);
ABI_AT(su_rate, snd_pcm_channel_setup_t, format.rate, 16);
ABI_AT(st_over, snd_pcm_channel_status_t, overrun, 48);
ABI_AT(su_frag, snd_pcm_channel_setup_t, buf.block.frag_size, 456);
ABI_AT(st_count, snd_pcm_channel_status_t, count, 36);
#endif
