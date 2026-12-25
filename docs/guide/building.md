# Building from source

Only needed to change the code. To install, use a [release](install.md).
No QNX or TI licence? Go straight to [Docker](#docker).

## What you need

| Tool | Notes |
|---|---|
| **QNX Momentics 6.3.x** | SDK and GPL components with the SH target. Own license, not distributed here. Check: `ntosh-gcc-3.3.5 --version` |
| **TI C6000 code generation tools 7.4.24** | Compiles the video decoder for the DSP |
| **Python 3.8+** | |
| **bash** | On Windows, the one from Git for Windows |
| **mbed TLS 3.6.7** | Included as a git submodule |

The car's libraries are not needed: link stubs are generated during the build.

## Build

```bash
git clone --recursive <repository URL>
cd bmw-cic-androidauto
python tools/build/build.py
```
Cloned without `--recursive`? Run `git submodule update --init third_party/mbedtls`.

| Variable | Default |
|---|---|
| `QNX_HOST` | `C:/QNX630/host/win32/x86` |
| `QNX_TARGET` | `C:/QNX630/target/qnx6` |
| `C6X_ROOT` | `Downloads/c6000_7.4.24` in your home folder |
| `MBEDTLS_DIR` | `third_party/mbedtls` |

`--sd` builds the 800x480 variant instead of 720p; `--out` changes the output folder.

| Output | What |
|---|---|
| `builds/usb/` | Content of the install stick |
| `builds/AAPlugin-<version>.zip` | The same plus licenses |
| `builds/AAPlugin-Uninstaller-<version>.zip` | Made by `python tools/build/build_uninstaller.py`, after a build |

## Docker

No QNX licence needed: the image uses Debian's open-source SH4 GCC in place of Momentics (see `tools/build/open/`).
The only file to supply is the DSP video decoder. Put one of these in `toolchains/`, which git ignores:

| File | What |
|---|---|
| `toolchains/AAPlugin-1.1.3.zip` | The release: its decoder is reused, while `src/c64avc` is unchanged since 1.1.3. Not for `--sd` |
| `toolchains/c6000_7.4.24/` | [TI C6000 CGT 7.4.24](https://www.ti.com/tool/download/C6000-CGT/7.4.24) for Linux, installed (`bin/`, `include/`, `lib/`); copy it, no symlinks |

```bash
./build.sh          # -> builds/AAPlugin-<version>.zip
./build.sh --sd     # same options as tools/build/build.py
```

On WSL keep the repository on the Linux disk, not under `/mnt/c`.

> [!WARNING]
> Builds made with the open toolchain have not been tried in a car yet, only in the [emulator](emulator.md). Keep the official release and the
> uninstaller stick at hand.

`tools/build/open/include/` has our own declarations of the QNX functions, with structure layouts checked against the
1.1.3 binaries. `car_symbols.json` lists the functions that release imports: a new one stops the build at link time
until it is added there, after checking that the car has it.

## Certificate

A `*.crt` and a `*.key` (PEM) in `certs/` are added to the stick and the zip as `AAHU.CRT` and
`AAHU.KEY`. Both files are tracked in this repository: it is the project's shared certificate
pair, already public upstream. To use your own pair instead, put `AAHU.CRT` and `AAHU.KEY` in
the stick root (both names are git-ignored) or replace the files locally before building.
The pair cannot be made at home: phones expect one signed by Google Automotive Link.

## Tests

They run on a PC with Python, `gcc` and `g++`, without the QNX tools. See
[tests/README.md](../../tests/README.md) and [docs/dev/testing.md](../dev/testing.md).

```bash
python tests/run_all.py
python tests/installer/test_installer_recovery.py
```

`tests/host/test_gcm_flow.py` and `tests/host/test_tls_gcm.py` need the mbed TLS sources (the first one through
`MBEDTLS_DIR`); `tests/host/test_hd_profiles.py` needs the paths of a C13 and a C1A DSP image.
