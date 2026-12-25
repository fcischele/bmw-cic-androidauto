# Architecture

> Historical working note, translated from Spanish. It describes an earlier state of the
> project in some places. Current developer documentation is in [docs/dev](../dev/).
> More contributor findings: [hallazgos.md](hallazgos.md).

```
 phone ──USB──> libcicaa.so (in HmiMain, own thread)
                 AOA -> AA version -> TLS 1.2 -> service discovery
                 H.264 video ──> shm /cicaa_live  (avcC + length-prefixed frames)
                 AAC/PCM audio ─> shm /cicaa_audio
                 input <── cicaa_input() (iDrive from the plugin)
                                   │
 AAPlugin.so (HMI plugin) ─────────┤ opens the native video route and starts
                                   v
                 cicaalive (process) ──dspipc──> TI DM642 DSP ──> video layer 26
                                                       └──> car audio (source C4)
```

## HMI plugin (`src/plugin`)

* HmiMain loads it at boot from `Plugins/AAP` (a 3-letter folder name: the CIC plugin
  scanner only keeps 4 bytes of the directory name).
* Uses the firmware's `PluginApp` (`libAppFramework`) with native handlers
  (`raAction` → `Delegate{object, stub}`) and `updateModel` for text.
* **Native video route** (the same one BMW's DVD player uses), always on the HMI
  ProcUnit thread, which is reached through the HMI executor:
  1. audio: connection C4 (DM642 audio goes to the speakers);
  2. video: source connection 8 → sink 1, `SetSource(8)`, `StartVideo`;
  3. starts `cicaalive`, applies the geometry (input crop / output rectangle);
  4. opaque logical layer 26 + `LayerToolkit` enable;
  5. the menu layer (cid 256) is set to alpha 0 so HMI composes only the video.
  On stop this is undone in reverse order and the source and rectangles are restored.
* Before calling any HmiMain address, 32 bytes of code are compared
  (`iba_firmware.h`, `iba_marshal.h`). With another firmware nothing is touched.
* **iDrive:** while video is shown, a `terminalUI` page (210) is opened and receives
  the keys: 13/14 wheel → relative `65536`; 8 press → `DPAD_CENTER`; 9..12
  directions → `DPAD_*`; 2 → `BACK`. If focus is lost (MENU) or Back is pressed, the
  picture is removed but AA stays connected.

## libcicaa (`src/libcicaa`)

* io-usb → AOA accessory mode → bulk endpoints → AA protocol.
* TLS 1.2 with mbed TLS 3.6.7 (reduced configuration `cicaa_config.h`). The CIC has
  no `/dev/random`: entropy comes from timer jitter, chained with a seed in RAM
  (`/dev/shmem/aap.seed`).
* Service discovery: video 800x480 at 30 fps with margins 160/160 (AA draws its UI
  in 640x320), dpi 140, no touchscreen (knob interface); media audio AAC-LC 48 kHz
  and voice/system PCM 16 kHz; microphone announced, not implemented [historical].
* Requests an IDR when the reader starts (video focus change).

## cicaalive (`src/cicaalive`)

Own writer for the DSP, compatible with BMW's `writer_dm642.so`:
`dspipc_create("dm642.0")`, 0x840c shared memory, command channels 0x15/0x14 and
stream channel 0x20, 'MPEG' packets of 0x8400 bytes with MRAE entries and one in
flight at a time.

* Video `AVC1` (avcC header + 4-byte length-prefixed frames), PTS = arrival − clock
  start + `vlead` (300 ms) [historical default].
* Audio `M4AC`: AAC AUs from the phone. The DSP only starts the clock with
  "Audio Pipe ES buffer is Full", so it is filled with silent AAC when the phone
  sends no audio. A cushion of ~0.35 s protects against USB bursts.
* **Experimental no-PTS mode** (`vlead_ms.txt` = `nopts` or `pts-1`). In the DSP,
  `avSyncShowFrame` (≈0x81f19ad0) compares the frame PTS with -1: without one it takes
  the "Show Vid no pts" path and shows the frame on decode, without checking delay
  or dropping it ("skip frame at output", 0x81f205cc). AA does not need A/V sync.
  Not tested in a car.
* If the DSP reports a stream error, it resends the header and waits for an IDR.

## DSP patch (`src/dspload`)

The DM642 H.264 decoder (`dvd_dm642.bin`, C64x) is limited to 720x576.
Two changed `mvk` instructions:

| Offset (file) | C64x address | Before → after | What it is |
|---|---|---|---|
| 0x094518 | 0x81f147e4 | `mvk 0x2d0,a4` → `mvk 0x320,a4` | `vddSetupDecoder`: width ≤ 720 → 800 |
| 0x1ddcfc | 0x819527ec | `mvk 0x2e,a5` → `mvk 0x33,a5` | SPS: `pic_width_in_mbs` < 46 → 51 |

`dspload patch` builds it in the car from the flash image, checking the size and
the original words. `dspload on` creates a procnto prefix link
(`pathmgr_symlink`) from the original image to the patched one and restarts the DSP
(`devctl 0x8004050c`); `dev-dspipc` reloads the firmware from its path. The link
lives in RAM: restarting the CIC restores the original image.

Other DSP limits, not touched (which is why there is no full-screen 1280):

| C64x address | What it is | Effect |
|---|---|---|
| 0x81952814 | SPS: `mvk 0x654` | total macroblocks ≤ 1620 (PAL area). 800x480 = 1500 fits; 1280x720 = 3600 does not |
| 0x81f148ac | `mvk 0x2d0,b12` | stride / frame pool width = 720. At 800 the PAL image is striped and only 9 frames are reserved ("ReEstablishVport: MEMORY ALLOCATION ERROR") |
| — | video output | PAL output 720 px wide: anything to the right of 720 is not visible. That is why AA draws at width 640 (margin 160) |

## DSP reverse-engineering notes

* **`dvd_dm642.bin` format:** TI boot table (entry 0x819de0a0, 69 sections
  `{size, address, data}`), in 32-bit big-endian words of a little-endian memory.
  To disassemble: reverse each word and use capstone `CS_ARCH_TMS320C64X`.
  Strings are found after reversing; the code loads its addresses with a pair of
  `mvk` (low 16 bits, signed) + `mvklh` (`-0x7e74` = 0x818c...).
* **FourCCs** the DSP code actually builds (with `mvkl`/`mvkh` pairs): audio
  `M4AC`, `M1A3`, `DTSA`, `DVDA`, `MLP `, `HAAC`, `PCMA`; video `AVC1`, `MP1V`, `MP2V`.
  `RAWA`/`LPCM` only exist in the host's MP4 parser. The audio fourcc selector is
  around 0x81f1a674 ("unsupported audio stream 4cc=%c%c%c%c"). In the car, PCM
  (`PCMA`/`DVDA`) was rejected; `M4AC` (AAC) works.
* **A/V sync (`avSync*`):** `avSyncStartClock`, `avSyncShowFrame`,
  `avSyncSetPlaybackSpeed`, `avSyncUpdateClocks`, `avSyncFieldInterrupt`… The
  clock starts with "Audio Pipe ES buffer is Full" → "AVPipeReady" → "StartRefClk";
  without audio it waits in `waitForAudioData` (hence the silent AAC).
* **Drops:** if a frame with PTS arrives late at the output, the DSP skips it
  ("avSync: skip frame at output, id=%d (%d frames to skip)", code around
  0x81f205cc). These are the brief freezes when load reaches 100%.
* **Frames without PTS:** `avSyncShowFrame` (≈0x81f19ad0) compares the frame PTS
  with -1; if it is -1 it prints "Show Vid no pts ref=%d,frm=%d" and shows it
  without checking whether it is late. This is the basis of the experimental
  `nopts` / `pts-1` mode in cicaalive. There are also "SyncOffCount" and
  "Clk Start No PTS's", not studied yet.
* **DSP messages:** they arrive on dspipc command channel 0x15. cicaalive sets the
  debug level to 10 (`SetDbgLvl`, command 0x82) because it needs the clock start
  messages; there are about 11 per second and they cost DSP cycles. Since 1.0.1
  it drops to level 1 one second after the clock starts (every new session opens
  again at 10). Not tested in a car.
* **Load and delay** (v57, car): DSP load 60–100% while AA runs. The delay comes
  mostly from `vlead` (300 ms PTS margin), needed while video is synchronized with
  the audio clock.

## Files and writes in the car

| Path | Who | When |
|---|---|---|
| `Plugins/AAP/*` (flash) | installer | on install |
| `/mnt/hbdebug/aap/*` | installer | on install |
| `/mnt/hbdebug/aap/geom.txt`, `keymap.txt`, `vlead_ms.txt` | installer | only if present in the USB stick root (`default` deletes them); no reboot |
| `/mnt/hbdebug/aap/logs.on` | plugin | only when Logs is pressed |
| `/mnt/hbdebug/aap/logs/*.log` | plugin, libcicaa, cicaalive | only with logs ON |
| `/dev/shmem/aap.stop`, `aap.seed`, rings `/cicaa_*` | all | RAM, lost on restart |
| DSP image prefix link | dspload | RAM |

More data found by contributors (GPS, keys, DSP, HmiMain profiles): [hallazgos.md](hallazgos.md).
