# USB and Android Auto

`libcicaa.so` is the head unit side of wired Android Auto. The CIC has no AOA support of its
own, so this library **is** the AOA host: it talks to `io-usb` (`libusbdi.so.2`), switches the
phone to accessory mode and then speaks the AA protocol over the resulting bulk pipes.

## Finding and switching the phone

1. Connect to `io-usb` as a client driver and log every device.
2. Pick a phone candidate. Apple devices, hubs, mass storage, HID and audio interfaces are
   skipped; MTP/PTP (class 6), vendor-specific (`0xff`) and misc (0) are accepted.
3. AOA protocol through control requests on endpoint 0: vendor request **51** (get
   protocol), **52** (send identity strings), **53** (AOA start). A device that refuses is
   remembered, so another candidate is tried next.
4. The phone re-enumerates as `18d1:2d00` (or `2d01` with ADB). The library attaches to it,
   opens bulk IN/OUT pipes and hands `send`/`recv` to the protocol core.

`libusbdi` I/O is asynchronous on this `io-usb`; the transport uses callbacks and a
speculative read so that a bulk transfer never blocks the session.

Two leftovers are handled explicitly:

- **Phone already in accessory mode** at open (previous session ended on the phone side):
  send AOA start again and wait 8 s, once per open. Attaching immediately failed on a Pixel
  4a until the cable was re-plugged.
- **Phone stuck in an old session**: version answered, TLS not, and frames of the previous
  session still arriving. The library resets the phone's USB port and retries once.

`aa_usb_open()` waits up to 30 s for a phone. This was reduced from 120 s so a **Connect**
without a phone does not stay armed and connect by surprise later.

## Session stages

| Stage | What happens |
|---|---|
| 1 | AA `VERSION_REQUEST` / `VERSION_RESPONSE` |
| 2 | TLS handshake (head unit is the TLS client) |
| 3 | `AUTH_COMPLETE` |
| 4 | `SERVICE_DISCOVERY_REQUEST` -> response |
| 5 | Channel open requests |
| 6 | Sensor and input binding, video focus |
| 7 | Session active: video, audio, input |

TLS uses mbed TLS 3.6.7 (the submodule is patched for this target). The CIC has no
`/dev/random`; entropy comes from `/dev/urandom` or `/dev/random` when present, otherwise from
timer jitter chained through a RAM-only seed in `/dev/shmem/aap.seed`. The head-unit
certificate and key are `/mnt/hbdebug/aap/hu.crt` and `hu.key`; without them the phone rejects
the handshake.

## What the CIC announces

- **Video** channel 3: H.264, 30 fps, geometry from `video.txt` (HD 1280x720 by default).
  See [video-dsp.md](video-dsp.md).
- **Input** channel 1: rotary and DPAD key codes; touch is announced but unused.
- **Sensor** channel 2: `DRIVING_STATUS` (parked). `NIGHT_DATA` is **not** announced, because
  reporting "day" overrode the phone's automatic day/night setting.
- **Location** sensor 1: the CIC's dead-reckoning position, about 1 Hz, accuracy 10 m. It is
  sent only once video runs. The plugin reads `vehicle.location` from the RHMI data model and
  passes it as `CICAA_IN_LOCATION`; `gps.txt` with `off` disables it.
- **Audio** channels 4-6 (media, speech, system) and microphone input channel 7. Details in
  [audio.md](audio.md).

Each frame is encrypted separately after `AUTH_COMPLETE`. Multi-frame messages use
FIRST/MIDDLE/LAST with a total length; video fragments are validated, and a damaged access
unit is rejected and a fresh IDR requested.

## Input, focus and ByeBye

- The plugin calls `cicaa_input(CICAA_IN_KEY, ...)` and `CICAA_IN_REL`; the session thread
  drains the queue at most every 100 ms, never from the HMI thread. A GPS queue may fill only
  half, so Disconnect and keys still fit.
- `CICAA_IN_BYEBYE` sends `SHUTDOWN_REQUEST` with reason `USER_SELECTION`; the phone answers
  `SHUTDOWN_RESPONSE` and the session ends cleanly.
- A video-focus toggle (`NATIVE` -> `PROJECTED`) forces the phone to send an IDR. This is used
  when the reader attaches late or the frame ring dropped pictures.
- Video ACKs are paced by `maxfps.txt` (default 25) using the number of pictures the DSP
  finished.

## Dead link and `io-usb` recovery

The CIC's `io-usb` can wedge. A bulk OUT that times out while nothing comes in either, and
where `io-usb` never reports the phone removed, marks the link **dead**: nothing of that
connection is touched again.

If the phone is still listed in the same configuration, the library:

1. logs the EHCI controller registers (read-only);
2. stops `io-usb` with `SIGTERM`; if it does not exit, turns bus mastering off, resets each
   controller and sends `SIGKILL` (a killed `io-usb` would otherwise keep DMA-writing into
   freed memory);
3. disconnects the dead client connection;
4. starts `io-usb` again with the same arguments as `starter.cfg` process 36, and waits for
   its name.

If the phone was reported removed, the connection is only closed and no restart happens.
`io-usb` has `MaxProcessRestarts 0` in `starter.cfg`, so nobody else would restart it.

Everything of this process that used the old `io-usb` is dead; the next `aa_usb_open()` uses a
fresh connection. A USB stick may need a CIC restart after a recovery; this is documented in
the log.

## Autoconnect

Autoconnect is off by default (`autoconnect.on` is created by the plugin button). The policy
is in `src/plugin/aa_autoconnect.h`:

- **Boot gate:** no USB polling until the CIC has been up at least 30 s with 5 s of sampled
  idle time, or 60 s regardless. Idle time is read from `procnto`'s idle thread through
  procfs.
- **Stable candidate:** a phone generation must be seen for 2 s (6 s while recovering from a
  previous USB problem) before a Connect is queued.
- **Cool-down:** after an automatic session, 5 s. Two automatic sessions that never showed a
  picture pause autoconnect until the phone is unplugged or Connect is pressed.
- **Interrupted starts:** if the CIC is restarted during an automatic start, autoconnect
  pauses. Unplugging the phone or pressing Connect clears it, so the setting being on always
  means it can start again.
- **USB watcher failures:** a few retries 10 s apart, then once a minute; a transient
  `io-usb` outage never leaves autoconnect silently off.
- **Manual override:** Connect resets the pause; Disconnect (`g_user_off`) stops autoconnect
  until the next Connect.
- The watcher has its own `io-usb` connection and only reads the device list. It is closed
  before the transport opens its own; handing the connection over caused a hung EHCI and a
  CIC reset (car, 2026-12-20).

## Logging

Everything is silent unless `/mnt/hbdebug/aap/logs.on` exists. `libcicaa` then writes
`logs/cicaa.log` with the stage, service discovery, channel events, video pacing, audio
statistics and the reason the session ended (`RESULT ...`).

## Related documents

- [Architecture](architecture.md) · [Plugin and HMI](plugin-hmi.md) · [Audio](audio.md)
- [Troubleshooting](../guide/troubleshooting.md) for user-facing symptoms
