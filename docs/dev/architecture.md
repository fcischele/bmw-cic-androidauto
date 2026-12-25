# Architecture

AAPlugin runs wired Android Auto on a BMW CIC HIGH (SH4, QNX 6.3.2). It is not a separate
application: it lives inside the CIC's HMI process (`HmiMain`) and reuses the head unit's
own video DSP, display layer, audio paths, iDrive and steering-wheel keys.

```
 phone ──USB──> libcicaa.so  (worker thread inside HmiMain)
                  AOA switch -> AA version -> TLS 1.2 -> service discovery
                  H.264 ──> shm ring /cicaa_live   (avcC + length-prefixed NALs)
                  PCM   ──> shm ring /cicaa_audio  (3 byte rings: media, speech, system)
                  input <── cicaa_input() from the plugin (keys, rotary, GPS, ByeBye)
                                     │
 AAPlugin.so (flash shim) ──dlopen──> libaahmi.so (HDD)
   HMI page, keys, i18n, display lifecycle, camera guard, audio routing
                                     │
                                     ├─ opens the video/audio route and Carmine L1 surfaces
                                     ├─ spawns cicaalive ──dspipc──> DM642 video DSP
                                     ├─ spawns aadsp     ──dspipc──> dra300 music DSP
                                     └─ runs dspload    (image patch + RAM prefix link)
```

## Processes and threads

There is one long-lived process (the CIC's `HmiMain`) plus short helpers. The plugin never
creates a second HMI process.

| Component | Runs in | Notes |
|---|---|---|
| `AAPlugin.so` | `HmiMain` | Thin flash shim (`src/plugin/loader.cpp`). Loads `libaahmi.so` from the HDD and retries every second if the HDD is not mounted yet |
| `libaahmi.so` | `HmiMain` | The plugin itself: page, keys, i18n, IBA/display route, L1, camera guard, audio routing, autoconnect |
| `libcicaa.so` | `HmiMain` | Android Auto protocol, loaded on Connect. One session worker thread |
| `cicaalive` | own process | Reads both shared rings, paces video, flips L1, writes the DM642 via `libdspipc` |
| `aadsp` | own process | Music DSP (`dra300`) writer and AUX-in renamer |
| `dspload` / `cpldspload` | own process | Patches the DSP image copy and swaps it in RAM |
| `aapsplash` | own process | Installer progress on its own layer-manager displayable |

Threads inside `libaahmi.so`:

- the **HMI thread** (the car's executor). Every call into HmiMain, the layer manager and
  `libgf` happens here, marshalled through the executor.
- the **aux thread**, 100 ms ticks: autoconnect, speech/microphone routing, DSP audio
  session bookkeeping. It never calls HmiMain directly.
- the **log writer** (`aap_alog.h`): asynchronous, so components log without blocking.

`libcicaa.so` runs its session at a flat, bounded priority so heavy decrypting cannot starve
the HMI: `SCHED_SPORADIC` priority 11 for 10 ms per 50 ms, priority 8 beyond that; round-robin
8 if the kernel refuses it.

## Data flow

### Video

1. `libcicaa.so` validates incoming NALs and packs them into `/cicaa_live`
   (`src/libcicaa/aa_video_native.c`). The producer never blocks: if the ring is full it
   drops and then waits for a fresh IDR, asking the phone for one.
2. `cicaalive` reads the ring, converts each access unit into `MPEG`/MRAE packets and writes
   them to the DM642 through the BMW `dspipc` writer protocol.
3. The DSP decodes H.264 with the `c64avc` blob and writes UYVY into three Carmine L1
   surfaces whose bus addresses the plugin published in `/dev/shmem/aap.l1`.
4. `cicaalive` publishes the DSP status block (clock, flips, decoded count) in
   `/dev/shmem/aap.st`; a flip thread in the plugin shows each finished picture.

Details, geometry and clock handling: [video-dsp.md](video-dsp.md).

### Audio

- AA media (channel 4) arrives as PCM and goes into ring 0 of `/cicaa_audio`. `aadsp ring`
  streams it to a `dra300` decoder; an audio connection of the CIC's own takes that decoder
  to the speakers.
- AA speech (channel 5) goes into ring 1 and is played on `FABNavi` by `libcicaa` itself.
- AA system sounds (channel 6) go into ring 2 and are mixed into the media stream by `aadsp`.

Details and routing choices: [audio.md](audio.md).

### Input and sensors

The plugin turns iDrive and steering-wheel events into `cicaa_input()` calls: key code,
rotary steps, GPS position and the ByeBye request. `libcicaa` queues them and drains the
queue from the session thread, never from the HMI thread.

## Generated files and switches

All runtime state uses the paths in `src/common/aap_paths.h`.

| Path | Who | Lifetime |
|---|---|---|
| `Plugins/AAP/AAPlugin.{so,xml,manifest}` (flash) | installer | persistent |
| `/mnt/hbdebug/aap/` binaries, DSP image, `hu.crt`/`hu.key` | installer | persistent |
| `/mnt/hbdebug/aap/logs.on`, `logs/*.log` | plugin, `libcicaa`, `cicaalive`, `aadsp` | only while logging is on |
| `/mnt/hbdebug/aap/{btaudio.on,autoconnect.on}` | plugin buttons | persistent |
| `/mnt/hbdebug/aap/*.txt` | installer (optional settings) | persistent |
| `/dev/shmem/aap.*` | plugin, `cicaalive`, `aadsp`, `dspload` | RAM, lost on restart |
| `/cicaa_live`, `/cicaa_audio` | `libcicaa` -> `cicaalive` / `aadsp` | RAM |

The DSP image is never written to flash. The installer builds a patched copy on the HDD and
`dspload on` creates a RAM prefix link that redirects `dev-dspipc` to it; a CIC restart
restores the stock image.

## Startup sequence

1. `HmiMain` loads `AAPlugin.so` from flash. The shim marks `/dev/shmem/aap.loaded`, registers
   its HMI ProcUnit and loads `libaahmi.so` when the HDD is available.
2. `libaahmi.so` checks the HmiMain build against its address profiles before any native call.
3. The user opens the plugin page and presses **Connect**. The plugin checks the certificate
   and DSP image, opens the display/audio route, spawns `cicaalive` and starts a session.
4. `libcicaa.so` switches the phone to accessory mode, negotiates the AA version, performs
   TLS, answers service discovery and opens the channels.
5. When the first picture arrives, the plugin shows L1 and the DSP audio writer starts.

## Failure handling

- USB: dead-link detection, `io-usb` restart and controller reset; see [usb-aa.md](usb-aa.md).
- Video: a new DSP session is opened after a DSP error; a late reader jumps to the newest
  queued IDR; flow control waits instead of dropping pictures.
- Audio: AUX-in path falls back from `0x80` + decoder 3 to `0x9A` + decoder 1; a stalled
  decoder asks the plugin to rebuild the connection.
- Installer: every changed file is backed up and verified before it is replaced; an
  interrupted run rolls back on the next one; see [installer.md](installer.md).

## Related documents

- [Audio](audio.md) · [Video and DSP](video-dsp.md) · [USB and Android Auto](usb-aa.md)
- [Plugin and HMI](plugin-hmi.md) · [Installer](installer.md) · [Testing](testing.md)
