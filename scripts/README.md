# Scripts

Local helper scripts for development and USB preparation.

| Script | Purpose |
|---|---|
| `scripts/emu.sh` | Builds the emulator image and runs the newest release zip against the fake phone. Arguments are passed to the emulator (`--sd`, `--unplug`, a zip path, ...). See [Emulator guide](../docs/guide/emulator.md) |
| `scripts/copy_to_usb.sh` | Copies `builds/usb/` to the root of a connected FAT32 USB stick, verifies every copied file and optionally unmounts the stick |
| `copy_to_usb.sh` (in the separate EWESB project) | EWESB-Coder-Cic was moved out of this repository; its USB copy helper lives with that project on the Desktop |

Run both from anywhere; they change to the repository root themselves.

```bash
./scripts/emu.sh
./scripts/copy_to_usb.sh
```

`copy_to_usb.sh` uses `lsblk` and optionally `udisksctl` (util-linux/udisks2) and asks for
confirmation before replacing `AAP/` on the selected USB stick.
