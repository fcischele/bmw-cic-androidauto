# Building

Only needed to change the code. Users install a [release](../guide/install.md).

Two paths are supported: a native QNX Momentics build (official) and a Docker build with an
open-source SH4 toolchain (no QNX licence). Both run `tools/build/build.py` and produce the
same layout.

## Requirements

| Tool | Notes |
|---|---|
| **QNX Momentics 6.3.x** | SH4 target toolchain (`ntosh-gcc-3.3.5`, `ntosh-as`, `ntosh-ld`, `ntosh-strip`). Not distributed here |
| **TI C6000 code generation tools 7.4.24** | Builds the `c64avc` DSP blob. Only needed when `src/c64avc` changes |
| **mbed TLS 3.6.7** | Git submodule `third_party/mbedtls`. `git submodule update --init third_party/mbedtls` |
| **Python 3.8+** | Build scripts and tests |
| **bash** | On Windows use Git for Windows' bash, not WSL's |

`tools/build/open/` (used by Docker) contains our own declarations of the QNX functions. The
car's libraries are not needed: link stubs are generated during the build from
`tools/build/link_providers.json` and `libdspipc_symbols.json`. `car_symbols.json` lists the
functions the 1.1.3 release imports; a new import stops the build at link time until it is
added there, after confirming the car has it.

## Native build

```bash
git clone --recursive <repository URL>
cd bmw-cic-androidauto
python3 tools/build/build.py
```

| Variable | Default |
|---|---|
| `QNX_HOST` | `C:/QNX630/host/win32/x86` |
| `QNX_TARGET` | `C:/QNX630/target/qnx6` |
| `C6X_ROOT` | `Downloads/c6000_7.4.24` in the home folder |
| `MBEDTLS_DIR` | `third_party/mbedtls` |

Options:

| Option | Effect |
|---|---|
| `--sd` | 800x480 build without the HD patch; HD is the default |
| `--out DIR` | output folder (default `builds/`) |
| `--hd` | accepted for compatibility; HD is already the default |

## Docker build

The image uses Debian 13's open-source SH4 GCC through `tools/build/open`, so no QNX licence
is needed. The only file to supply is the DSP decoder:

| File in `toolchains/` | What |
|---|---|
| `toolchains/AAPlugin-1.1.3.zip` | The release. Its decoder is reused while `src/c64avc` is unchanged since 1.1.3. Not usable with `--sd` |
| `toolchains/c6000_7.4.24/` | TI C6000 CGT 7.4.24 for Linux, installed (`bin/`, `include/`, `lib/`), copied without symlinks |

```bash
./build.sh          # -> builds/AAPlugin-<version>.zip
./build.sh --sd     # same options as tools/build/build.py
```

`build.sh` checks the toolchain, sets `PREBUILT_DSP_ZIP` when it reuses the release decoder,
initializes the mbed TLS submodule and runs `docker compose run --rm --build build "$@"`.

On WSL keep the repository on the Linux disk, not under `/mnt/c`.

> Builds made with the open toolchain have not been tried in a car yet, only in the
> [emulator](emulator.md). Keep the official release and the uninstaller stick at hand.

## What the build does

1. Reads the version from `#define AAP_VERSION` in `src/common/aap_paths.h`.
2. Applies the mbed TLS patches from `patches/mbedtls-*.patch` to **copies** in
   `builds/build/patched`; the submodule is never modified.
3. Compiles `libcicaa.so` with mbed TLS (`cicaa_config.h` reduced configuration), `-Os` for
   the target, `-O3` for the per-block TLS hot paths. `-DAA_HD` enables HD.
4. Builds `cicaalive`, `aadsp`, `dspload`, `cpldspload` and `aapsplash`, linking them against
   generated stubs for the car's `libdspipc.so`, `libgf.so.1` and layermanager client.
5. Builds `libaahmi.so` from `src/plugin` and the tiny flash `AAPlugin.so` from
   `loader.cpp`. `libavc` patches in `patches/libavc-*.patch` belong to the old decoder path
   and are not part of the current build.
6. Compiles the UI translations from `src/plugin/aap_i18n.h` into `texts.bin`.
7. Builds the `c64avc` blob for every DSP image listed in `cpldsp/hd.on` (or copies it from
   `PREBUILT_DSP_ZIP`), and stages `cpldsp/dspload`.
8. Downloads nothing. Stages `builds/usb/AAP/`, encodes `copie_scr.sh` with
   `tools/dev/encdec_sh.py`, copies `AAPlugin.xml`/`.manifest` (compacted, connector `0`),
   adds licenses and writes the zip.

`AAPlugin.xml` and `.manifest` are packaged compacted. The installer still expects exactly
one `<id>0</id>` line in the manifest, which it rewrites when another connector id is needed.
Compacting them differently lost the menu entry on a car (2026-12-20); `compact_descriptor()`
verifies that the canonical XML did not change.

## Outputs

| Output | Contents |
|---|---|
| `builds/usb/` | Content of the install stick: `copie_scr.sh`, `AAP/`, optional `AAHU.CRT`/`AAHU.KEY` |
| `builds/AAPlugin-<version>.zip` | The same plus license texts and `AAPLUGIN-INSTALL.txt` |
| `builds/AAPlugin-SD-<version>.zip` | Same for `--sd` |
| `builds/uninstall/` | Uninstaller stick, made by `build_uninstaller.py` |
| `builds/AAPlugin-Uninstaller-<version>.zip` | Uninstaller zip |

All of `builds/` and `toolchains/` are git-ignored. `certs/` is tracked (see below).

## Certificate

A `*.crt` + `*.key` (PEM) pair in `certs/` is added to the stick and the zip as `AAHU.CRT` /
`AAHU.KEY`. The project's pair is tracked in `certs/` and is public (the upstream project
publishes it). Do not add a personal or confidential pair there; put your own `AAHU.CRT` /
`AAHU.KEY` on the stick root instead (both names are git-ignored). The pair cannot be generated
at home: phones expect one signed by Google Automotive Link. See [SECURITY.md](../../SECURITY.md).

## DSP blob

If `src/c64avc` changes, build the blob with the TI tools:

```bash
TI_CGT=<c6000_7.4.24> IMAGE=2363004 src/c64avc/scripts/dsp_build.sh
```

See [src/c64avc/README.md](../../src/c64avc/README.md) for all images and variables. The
stick's build expects `$BUILD/dsp-*-c64avc/blob.bin` or the prebuilt release zip.

## Tests

```bash
python3 tests/run_all.py
```

Details in [testing.md](testing.md). Host tests need Python, `gcc` and `g++`; some need the
mbed TLS sources, DSP images or an HmiMain ELF and skip when those are absent.

## Related documents

- [Release](release.md) · [Emulator](emulator.md) · [Installer](installer.md)
- [Building from source (user guide)](../guide/building.md)
