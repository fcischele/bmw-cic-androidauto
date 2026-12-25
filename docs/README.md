# Documentation

## User guides

| I want to... | Read |
|---|---|
| install, update or remove Android Auto | [Installation](guide/install.md) |
| know if my car is supported | [Finding your CIC version](guide/cic-version.md) |
| know the buttons and the options | [Using Android Auto](guide/usage.md) |
| solve or report a problem | [Troubleshooting](guide/troubleshooting.md) |
| change the picture, GPS or keys | [Optional settings](guide/settings.md) |
| get an unsupported car working | [Adding support for your car](guide/new-car.md) |
| compile the code | [Building from source](guide/building.md) |
| try a build without a car | [Emulator](guide/emulator.md) |

## Developer documentation

Working documentation for developers, maintained with the current code.

| Document | Contents |
|---|---|
| [Architecture](dev/architecture.md) | Processes, data flow, video/audio/input/display |
| [Audio](dev/audio.md) | AA Audio default, `btaudio.on`, routing, AUX paths |
| [Video and DSP](dev/video-dsp.md) | Decoder, `cicaalive`, L1, clock, flow control |
| [USB and Android Auto](dev/usb-aa.md) | AOA, service discovery, TLS, channels, recovery |
| [Plugin and HMI](dev/plugin-hmi.md) | HmiMain profiles, keys, i18n, display lifecycle |
| [Installer](dev/installer.md) | Install, cleanup, rollback, uninstall, reboot rules |
| [Building](dev/building.md) | Docker and QNX builds, outputs, certificates |
| [Emulator](dev/emulator.md) | Emulator, fake phone, coverage and limits |
| [Testing](dev/testing.md) | Test layout, dependencies and how to run them |
| [Release](dev/release.md) | Versioning, build, zip and pre-release checks |
| [DSP decoder](../src/c64avc/README.md) | H.264 decoder and DSP blob build |

## Research and historical notes

Background material, design notes and older investigations. Some describe an earlier state
of the project; see [notes/README.md](notes/README.md) for status and topics.
