# Video and DSP

The picture is decoded by the CIC's own video DSP (TI DM642) and written straight into
Carmine hardware layer **L1**. The HMI never decodes H.264 and never copies pixels.

```
libcicaa ──/cicaa_live──> cicaalive ──dspipc──> DM642 (c64avc blob) ──UYVY──> L1
     ▲                         │                                              │
     └── AV_ACK pacing ────────┘                       plugin flip thread ────┘
```

## What the phone is asked for

The request is built during service discovery from `AAP_HD_ON` (written by the installer only
after a verified DSP patch) and `AAP_SD_ONLY` (written at runtime to retry SD after a failed
HD start). `video.txt` can override the margins and dpi.

| Build | Stream | UI area | Notes |
|---|---|---|---|
| **HD** (default) | 1280x720, 30 fps | 1280x480, top-left, 180 dpi | `AAP_HD_ON` exists and `AAP_SD_ONLY` does not |
| **SD** (`--sd`) | 800x480 | 720x360, top-left, 140 dpi | Fallback when HD is not installed or failed |
| `video.txt` | — | `margin_w margin_h [dpi]`, optional `topleft` | Margins above 600x320 or dpi outside 60..400 are ignored |

The display is 1280x480 with wide pixels. In HD the picture fills it exactly. In SD the L1
window is cut to the picture width and centred, leaving the CIC's left arc/menu column
visible.

`maxfps.txt` (5..60, `0` = no limit, default 25) sets how often `libcicaa` acknowledges video.
The ACK period is the pacing for the phone: when the DSP has decoded everything, the next
picture is acknowledged after that period instead of waiting for a full backlog.

## The video ring (`/cicaa_live`)

- 2 MiB of records, single producer (`libcicaa`), single consumer (`cicaalive`).
- The header keeps the latest avcC (up to 512 bytes) and its generation, so a late reader can
  start without waiting for a config record.
- Each record is `{kind, len, idr, pts_us}` followed by the access unit (4-byte aligned).
- The producer never blocks. If the ring is full, or a non-IDR arrives while an IDR is
  required, the frame is dropped and the phone is asked for a fresh IDR (at most once per
  second). `frames_in`, `frames_drop` and `frames_done` feed the ACK pacing.
- `want_idr` is the consumer's request; `libcicaa` turns it into a video-focus toggle, which
  makes Android Auto send an IDR.

## Decoder and DSP image

The decoder is `src/c64avc`: H.264 High profile with CABAC and no B slices. The hot
per-macroblock stages are C64x assembly; the XDAIS/IVIDDEC shim writes UYVY over PCI. The
blob is linked for one specific DSP image, because it is placed in that image's free space and
uses fixed addresses.

`src/cpldspload` (the CarPlay port's loader, with our blob path) links the blob into the car's
own image copy. It knows five DSP images:

| DSP image (bytes) | Where |
|---|---|
| 2363004 | C1A |
| 2356132 | C13 |
| 2362340 | CIC 1023C |
| 2362232 | CIC 1023B |
| 2026684 | CIC 0947B / B0909 |

`cpldsp/hd.on` lists exactly the images for which the HD patch is allowed. The installer
refuses an image it does not know, copies it to `AADUMP/` on the stick for support, and stops
without touching the DSP side.

`src/dspload` then applies our own word patches on the linked image and verifies each site
before writing:

- width check 720 -> 800 (the port's patch already raises it further for HD);
- SPS `pic_width_in_mbs` 46 -> 51;
- the late-frame skip counter store becomes a NOP (Android Auto sends nothing while the
  screen is static; without this, one late frame freezes the picture until N new frames
  arrive);
- the video-decode error print moves from debug level 10 to 1.

`dspload on` creates a RAM prefix link from the stock image to the patched copy and reboots
the DSP. `dspload off` restores the stock image. Flash is never modified; a CIC restart
restores it automatically. `dspload linked` reports whether the link is active.

## L1 display route

`src/plugin/l1` owns hardware layer L1 inside `HmiMain` (the same route the CarPlay port
uses):

- Three 1280x480 UYVY surfaces (2,560-byte stride, about 1.2 MB each), triple buffered: one
  on screen, one holding the newest finished picture, one being written by the DSP.
- L1 takes over from the capture unit, so the reversing camera and other capture sources are
  unbound while AA is shown. Every exit path calls `l1_handback()`, which is idempotent and
  puts the capture and the menu back.
- `HmiMain`'s `lmgrShowDisplayables` import is hooked: a show list containing cid 28 (camera)
  hands L1 back before the original runs.
- L1 is programmed directly through the Carmine registers after the driver update, because
  `gf_layer_set_surfaces` permanently poisons L1's `CAOFS` shadow and would break the
  reversing camera's colours for the rest of the boot.
- Each flip waits for vsync; the layer is re-asserted after each show list and periodically,
  because every show disables gf 6.
- A new picture width makes the plugin cut the L1 window to it and centre it.

`cicaalive` learns the surface bus addresses and stride from
`/dev/shmem/aap.l1` (`"AAL1 n stride bus0 bus1 bus2"`) and publishes the DSP status block in
`/dev/shmem/aap.st`. The plugin's flip thread follows that block.

## cicaalive

`cicaalive live [logfile] [c13]` is spawned by the plugin after L1 is set up and stops on
`/dev/shmem/aap.stop` or when its parent exits.

- Writer protocol = BMW's `writer_dm642.so`: `dspipc_create("dm642.0")`, 0x840c shared
  memory, command channels 0x15/0x14, stream channel 0x20, 0x8400-byte `MPEG` packets with
  MRAE entries, one packet in flight and a buffer-return ack.
- The blob contract needs a session SEI and a host block; `src/cicaalive/cpr.inc` builds them
  and places the SEI in the IDR's buffer. The mailbox tells the DSP where the L1 surfaces are.
- An `AAPB`/`AVCB` blob is required; the host does not fall back to an in-HMI software
  decoder.

### Clock and PTS

Video PTS = arrival time - clock start + lead. The default lead is **50 ms**
(`AAP_VLEAD_MS`); car tests showed that 150/300 ms only add latency. `vlead_ms.txt` can still
raise it or select an experimental mode (`nopts`, `pts-1`), but the default is validated.

The DSP publishes its own A/V clock in status block version 3 (words 32..39). `cicaalive`
currently measures it (`CLKBLK` log lines) and can drive PTS from it with the `dspclk` word
in `vlead_ms.txt`; that is still a switch, not the default. See
[clock-block.md](../notes/clock-block.md) for the design and measurements.

PTS is clamped so that a torn clock sample cannot jump one frame seconds ahead. If a picture
is more than 400 ms old it is not shown: `cicaalive` jumps to the newest IDR already queued in
the ring (no phone round trip) or asks the phone for one, at most every 700 ms.

### Flow control

The next picture waits while the DSP has too many pictures pending. A picture counts as done
when the DSP decoded it (mailbox +0x70) or when the clock block reports it shown, whichever
comes first. Nothing is dropped by flow control; after 250 ms of waiting it catches up by
skipping to a fresh IDR, and after a longer stall flow control is disabled until a picture
completes again.

### Error handling

- Every `AVP_EVENT_ERROR` ends the DSP session; `cicaalive` opens a new one, which recovers in
  about a second (one short flicker).
- A decoded-picture error (broken reference, dropped data) asks for a fresh IDR; AA sends only
  P frames after its first IDR, so a damaged picture would otherwise smear.
- Exit code 3 means the DSP was left stuck; the plugin reboots it before the next session.
- `cicaalive` requests the DM642 debug level needed for the clock start (level 60 on the C13
  DSP, 10 elsewhere) and drops back to level 1 once the clock runs.

## Latency and fast switch

Leaving AA normally gives L1 back but keeps the DSP session, the phone session and the
decoder running. Coming back is immediate: no IBA start, no new DSP session, no IDR. Only a
real stop (phone exit, Disconnect) ends the session. See
[plugin-hmi.md](plugin-hmi.md) for the display lifecycle.

## Related documents

- [Architecture](architecture.md) · [Audio](audio.md) · [Plugin and HMI](plugin-hmi.md)
- [DSP decoder README](../../src/c64avc/README.md) · [CPL integration note](../notes/cpl-integration.md)
