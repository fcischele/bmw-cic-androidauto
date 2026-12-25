# Trying a build without a car

```bash
./build.sh          # makes the zip
./scripts/emu.sh    # runs its libcicaa.so against a fake phone
```

The unmodified SH4 library from the zip runs in QEMU. `tools/emu/shim.c` stands in for QNX and `tools/emu/emu.py` is an
Android Auto phone: it switches to accessory mode, does the TLS handshake, opens the channels and sends a test video. The
run fails unless every picture comes out identical and the keys, the position and the speech channel work.

| Command | What |
|---|---|
| `./scripts/emu.sh` | 1280x720 video, newest zip in `builds/` |
| `./scripts/emu.sh --sd` | 800x480 video |
| `./scripts/emu.sh --unplug` | The cable is pulled halfway |
| `./scripts/emu.sh toolchains/AAPlugin-1.1.3.zip` | Another zip, for example the official release |

`builds/emu/` gets `video.mp4` (the whole stream), `screen.png` (its visible part, as on the car's
display) and `cicaa.log` (the same log as in the car).
A crash is reported with the address and the function.

## What it does not cover

- `AAPlugin.so` and `libaahmi.so` (the menu, inside the car's HmiMain), `cicaalive`, `aadsp`, `dspload`, `aapsplash`:
  they need the car's own software, DSPs and display.
- The installer, the microphone and the sound output.
- Real timing: a PC is much faster than the CIC. A real phone: the fake one accepts any certificate pair.

A build that passes here can still fail in the car.
