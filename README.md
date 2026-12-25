> [!NOTE]
> **About this repository.** This is a personal working fork of
> [josemalm32/bmw-cic-androidauto](https://github.com/josemalm32/bmw-cic-androidauto), kept for
> development and testing. It follows upstream 1.1.3 and adds the changes below. For official
> releases, the latest changes and car support, please refer to the upstream project.
>
> - The files are grouped into a clearer layout: `docs/dev`, `docs/notes`,
>   `tests/{host,installer,c64avc_host}`, `tools/{build,dev,emu}`, `scripts` and `extras`.
> - The documentation has been rewritten in English for the current code; historical notes are
>   kept separately under `docs/notes`.
> - A Docker build with an open-source SH4 toolchain (`build.sh`) produces the same release-zip
>   layout.
> - An emulator with a fake phone (`scripts/emu.sh`) and a single test runner
>   (`tests/run_all.py`) make local checks easier.
> - AA Audio over USB is the default; BT Audio is opt-in through `btaudio.on`.
> - Stability fixes cover USB/`io-usb`, the video ring and IDR requests, DSP recovery, the AA
>   audio writer, the input queue and the 0947B camera guard.
> - The legacy 1.1.2 USB payload is under `extras/`, and the shared certificate pair stays in
>   `certs/`.
> - EWESB-Coder-Cic now lives in its own project and is not included here.
>
> Many thanks to the upstream authors and to everyone who contributed tests, logs and car
> reports.

# AAPlugin: Android Auto for BMW CIC HIGH

Native plugin that runs **wired Android Auto** on the screen of a BMW with a **CIC HIGH**
head unit (SH4, QNX 6.3.2). No extra hardware, no screen replacement: it uses the CIC's own
video DSP (TI DM642) to decode the picture, the car's audio path, the iDrive controller and
the steering-wheel buttons.

## What you get

| | |
|---|---|
| **Video** | H.264 decoded on the CIC's DSP by our own decoder, straight to the display layer. **720p** on every supported DSP image, 25 fps with flow control. |
| **Audio** | AA music, navigation and assistant through the car speakers. **AA Audio** (default: music over USB, on the CIC's music DSP) or **BT Audio** (music over the car's Bluetooth). |
| **Microphone** | Car microphone streamed to the phone: Google Assistant, voice search, replies. |
| **iDrive** | Rotary, push, 4 directions, BACK. **MENU** → AA Home, **NAV** → Maps, **MEDIA** → media, **TEL** → phone, **OPTION** → plugin page (AA keeps running). |
| **Steering wheel** | Voice button starts the Assistant; skip keys and F-series scroll wheel change tracks. |
| **Reverse / PDC** | AA steps aside for the camera and PDC view and comes back by itself. |
| **GPS** | The CIC's dead-reckoning position is sent to the phone (tunnels, parking garages). |
| **Autoconnect** | Optional: AA starts by itself when the phone is plugged in. |
| **Language** | The plugin page follows the CIC language (EN, ES, DE, FR, IT, NL, PT, PL). |
| **Recovery** | Broken sessions reconnect by themselves; USB and DSP hangs are recovered without a CIC restart. |

Phone calls go through the car's Bluetooth (HFP), as usual.

## Compatibility

**CIC HIGH only.** NBT, NBT EVO, CIC MID and CCC are not supported.

The plugin needs two things to match your car: the **HmiMain build** (the CIC's HMI
software) and the **DSP image**. The installer checks the DSP image and stops, putting the
previous files back, if it is unknown. The plugin checks HmiMain when it runs: if it is unknown,
the page says `Different HmiMain: not compatible` and Android Auto does not start.

Legend: ✅ confirmed in a car with Android Auto · 🟢 supported, waiting for a first AA report · 🧪 experimental

### HmiMain builds

| HmiMain build | CIC software | Confirmed in | Status |
|---|---|---|---|
| B1107-501-1123L Build 32 (9283417A) | C1A | E81, E82, E90, E91, E92 (incl. Japan), E93 | ✅ |
| B1107-501-1121A Build 11 | C1A | E60, E61, E70, E71 | ✅ |
| B1107-501-1123S Build 46 (Rev 76617) | C1A | F07, F25, F30 | ✅ |
| B1107-501-1123B Build 14 | C1A | F10, F11 | ✅ |
| B1103-500-1048A Build 43 | C16A | E9x LCI | ✅ |
| B1009-500-1019C Build 91 | C13 | E90 LCI | ✅ |
| B1003-500-0947B Build 51 | C10 | E90 LCI | ✅ |
| B1107-501-1123Q Build 41 (Rev 71363) | C1A | | 🟢 |
| B1107-501-1123I Build 23 | C1A | | 🟢 |
| B1107-501-1123C Build 15 | C1A, Japan | | 🟢 |
| B1103-500-1049A Build 44 | C16A | | 🟢 |
| B1009-500-1023AJ Build 100 | | | 🟢 |
| B1009-500-1023B Build 103 | | | 🟢 |
| B1009-500-1023BJ Build 106 | | | 🟢 |
| B1009-500-1023C Build 107 | | | 🟢 |
| B1203-490-1135A Build 68 | China | | 🟢 |
| B1203-490-1143A Build 72 | E89 China | | 🟢 |
| B1203-490-1215A Build 105 | F-series China | | 🟢 |
| L5 B1107-501-1121A | Rolls-Royce | | 🟢 |
| L5 B1203-490-1207A Build 77 | Rolls-Royce China | | 🟢 |
| B0909-500-0920E Build 84 | 2009 | | 🧪 |

Which one do you have? See [Finding your CIC version](docs/guide/cic-version.md).
Your build is not listed? See [Adding support for your car](docs/guide/new-car.md).

### DSP images

| DSP image (bytes) | Found on | Video | Status |
|---|---|---|---|
| 2363004 | C1A | 720p | ✅ |
| 2356132 | C13 | 720p | ✅ |
| 2362340 | 1023C | 720p | 🟢 |
| 2362232 | 1023B | 720p | 🟢 |
| 2026684 | C10 0947B, 0920E | 720p | ✅ |

The original DSP image in flash is never modified: the patched copy is built **in the car**
from your own image and swapped in RAM only. Every CIC restart starts from the original.

## Installation

1. Copy the content of `AAPlugin-<version>.zip` ([Releases](../../releases)) to a FAT32 USB stick.
2. Start the car, wait until the CIC has **fully started**, then plug in the stick.
3. Wait until the CIC restarts by itself, unplug the stick and plug in your phone.

**➡ [Step-by-step guide with pictures](docs/guide/install.md)**: read it the first time. It also
covers what the car needs, the certificate, updating and uninstalling.

## Guides

| | |
|---|---|
| [Installation](docs/guide/install.md) | Install, update, uninstall |
| [Finding your CIC version](docs/guide/cic-version.md) | Is my car supported? |
| [Using Android Auto](docs/guide/usage.md) | Plugin page, buttons, music source |
| [Troubleshooting](docs/guide/troubleshooting.md) | Error messages, reporting a problem |
| [Optional settings](docs/guide/settings.md) | Picture, GPS, keys, right-hand drive |
| [Adding support for your car](docs/guide/new-car.md) | HmiMain build or DSP image not listed |
| [Building from source](docs/guide/building.md) | Tools, build, tests |
| [Trying a build without a car](docs/guide/emulator.md) | Emulator with a fake phone |

Internals for developers: [docs/](docs/README.md). Contributing and security: [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md).

## Layout

```
src/plugin/        HMI plugin: flash loader (loader.cpp) + libaahmi.so (UI, keys, display, audio routing, profiles)
src/libcicaa/      Android Auto protocol: USB/AOA, TLS, channels
src/cicaalive/     feeds the DSP: video pacing, L1 display, AAC clock
src/c64avc/        H.264 decoder for the DM642 (CAVLC + CABAC)
src/aadsp/         AA Audio on the CIC's music DSP
src/dspload/       DSP image patch, link and reboot
src/cpldspload/    current DSP loader from the CarPlay port
src/common/        shared paths and logging
installer/         installer and uninstaller scripts
patches/           mbed TLS and libavc patches
tools/build/       build scripts and the open SH4 toolchain wrapper
tools/dev/         developer utilities (HmiMain profiles, DSP disassembly, helpers)
tools/emu/         emulator and fake phone
tests/             host, installer and decoder tests
docs/guide/        user guides
docs/dev/          developer documentation
docs/notes/        research and historical notes
scripts/           local USB and emulator helpers
extras/            legacy release payloads, not part of the current build
```

## Credits

* [bmw-cic-mmi](https://github.com/wdijahah/bmw-cic-mmi) (CarPlay port): DSP decoder base,
  L1 display route, camera guard, iDrive and scroll-wheel keys, USB recovery, HmiMain
  profiles and DSP images.
* Everyone who contributed code, translations, profiles, logs and car tests: see the
  release notes.

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md): free to use, study, modify and share for any
**noncommercial** purpose. Selling it, selling it pre-installed, or including it in a paid
product or service requires written permission from
[josemalm32](https://github.com/josemalm32). See [NOTICE.md](NOTICE.md) (includes mbed TLS,
Apache-2.0).

## Disclaimer

Not affiliated with BMW or Google. It installs a plugin in the CIC flash and uses internal
CIC functions. Use at your own risk and never operate the screen while driving.
