# Building from source

Only needed to change the code. To install, use a [release](install.md).

## What you need

| Tool | Notes |
|---|---|
| **QNX Momentics 6.3.x** | SDK and GPL components with the SH target. Own license, not distributed here. Check: `ntosh-gcc-3.3.5 --version` |
| **TI C6000 code generation tools 7.4.24** | Compiles the video decoder for the DSP |
| **Python 3.8+** | |
| **bash** | On Windows, the one from Git for Windows |
| **mbed TLS 3.6.7** | Included as a git submodule |

The car's libraries are not needed: link stubs are generated from `tools/`.

## Build

```bash
git clone --recursive <repository URL>
cd bmw-cic-androidauto
python tools/build.py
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
| `out/usb/` | Content of the install stick |
| `out/AAPlugin-<version>.zip` | The same plus licenses |
| `out/AAPlugin-Uninstaller-<version>.zip` | Made by `python tools/build_uninstaller.py`, after a build |

## Certificate

A `*.crt` and a `*.key` (PEM) in `certs/` are added to the stick and the zip as `AAHU.CRT` and
`AAHU.KEY`. The pair is included in this private repo.

> [!WARNING]
> A zip built this way contains the private key: do not publish it. For a public release, build
> without `certs/`.

The pair cannot be made at home: phones expect one signed by Google Automotive Link.

## Tests

They run on a PC with Python, `gcc` and `g++`, without the QNX tools. Each one is a script:

```bash
python tools/test_installer_recovery.py
```

`test_gcm_flow.py` and `test_tls_gcm.py` need the mbed TLS sources (the first one through
`MBEDTLS_DIR`); `test_hd_profiles.py` needs the paths of a C13 and a C1A DSP image.
