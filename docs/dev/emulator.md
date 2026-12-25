# Emulator

The emulator runs the SH4 `libcicaa.so` from a release zip in QEMU against a fake Android Auto
phone on a PC. It is a protocol test, not a car simulator.

```bash
./build.sh          # makes the zip
./scripts/emu.sh    # runs the newest zip in builds/
```

`scripts/emu.sh` builds the `emu` Docker target and runs `tools/emu/emu.py` inside it.
`tools/emu/shim.c` stands in for QNX (libc, USB, shared memory, io-audio), and the Python
side is the phone.

## What is tested

| Step | Check |
|---|---|
| AOA | The fake phone answers protocol 51/52/53 and re-enumerates as an accessory |
| TLS | The head unit presents `hu.crt`/`hu.key`; the phone verifies it |
| Service discovery | Channels are opened, the video configuration is read |
| Input | Rotary, push and release arrive as the expected key events |
| Sensors | A position event arrives |
| Audio | The speech channel is acknowledged |
| Video | Every picture that comes out is identical to the one the phone sent |

The run fails if any of these checks fail. `--unplug` pulls the cable halfway and checks that
the session ends cleanly instead of hanging.

## Usage

| Command | What |
|---|---|
| `./scripts/emu.sh` | 1280x720 video, newest zip in `builds/` |
| `./scripts/emu.sh --sd` | 800x480 video (SD build) |
| `./scripts/emu.sh --unplug` | Pull the cable in the middle |
| `./scripts/emu.sh toolchains/AAPlugin-1.1.3.zip` | A specific zip, for example the official release |
| `python3 tools/emu/emu.py --seconds 20` | Longer stream (inside the emu container) |

Output in `builds/emu/`:

| File | Content |
|---|---|
| `video.mp4` | The whole stream that came out |
| `screen.png` | Its visible part, cropped as on the CIC display |
| `cicaa.log` | The same log the car would write |

A crash is reported with the address and the function.

## What it does not cover

- `AAPlugin.so` / `libaahmi.so` (the page and HmiMain), `cicaalive`, `aadsp`, `dspload`,
  `aapsplash`: these need the car's HMI, DSPs and display.
- The installer and the flash/HDD layout.
- The microphone and real sound output.
- Real timing: a PC is much faster than the CIC, and QEMU does not model USB or DSP load.
- A real phone: the fake one accepts any certificate pair and sends a fixed stream.

A build that passes here can still fail in the car; car testing is still required for
anything that touches the DSP, L1, audio routing or the installer.

## Related documents

- [Emulator guide](../guide/emulator.md) · [Testing](testing.md) · [USB and Android Auto](usb-aa.md)
