# Contributing

Thanks for helping improve AAPlugin. This repository is a native Android Auto implementation
for the BMW CIC HIGH (SH4, QNX 6.3.2). Most changes are low-level and some touch the car's
flash/boot path, so keep changes small and state what was tested and where.

## Before you start

- Read the [architecture](docs/dev/architecture.md) and the user [guides](docs/README.md).
- Car testing is limited; always say whether a change was tested on a car, in the emulator or
  only with host tests.
- Do not add a personal certificate private key or publish a release built with one (see
  [SECURITY.md](SECURITY.md)). The project's shared pair in `certs/` is public.

## Repository layout

| Path | Contents |
|---|---|
| `src/` | C/C++ sources for the plugin, protocol, video/audio helpers and loaders |
| `installer/` | Installer and uninstaller shell scripts |
| `patches/` | Patches applied during the build to mbed TLS and libavc |
| `tools/build/` | Build scripts and open SH4 toolchain wrapper |
| `tools/dev/` | Developer utilities (HmiMain profiles, disassembly, helpers) |
| `tools/emu/` | Emulator and fake Android Auto phone |
| `tests/` | Host, installer and decoder tests |
| `docs/guide/` | User guides |
| `docs/dev/` | Developer documentation |
| `docs/notes/` | Research notes and historical material |
| `scripts/` | Local USB and emulator helper scripts |
| `extras/` | Legacy release payloads, not part of the current build |

## Building

Requirements depend on what you build:

- **Docker build (recommended on Linux/WSL):** Docker with Compose, and one of the TI DSP
  toolchains or the `toolchains/AAPlugin-1.1.3.zip` release. See
  [Building from source](docs/guide/building.md#docker).

  ```bash
  ./build.sh
  ```

- **Native QNX Momentics build:** QNX 6.3.x SH4 toolchain, TI C6000 CGT 7.4.24 and Python 3.8+.

  ```bash
  python3 tools/build/build.py
  ```

The output goes to `builds/` (ignored by git).

## Tests

Host tests run on a PC with Python 3, `gcc` and `g++`; no QNX tools are required. Run the
suite from the repository root:

```bash
python3 tests/run_all.py
```

Or run one test directly:

```bash
python3 tests/host/test_audio_default.py
python3 tests/installer/test_installer_recovery.py
```

Some tests need optional tools or sources:

- `tests/host/test_gcm_flow.py` and `tests/host/test_tls_gcm.py` need the mbed TLS submodule
  (`git submodule update --init third_party/mbedtls`; `MBEDTLS_DIR` can override it) and the
  second one also needs Python `cryptography`.
- `tests/host/test_hd_profiles.py` takes the paths of a C13 and a C1A DSP image.
- Tests that need an HmiMain ELF or DSP image skip with a message when the argument is absent.

See [tests/README.md](tests/README.md) and [docs/dev/testing.md](docs/dev/testing.md).

## Code style

- Follow the surrounding C/C++ style. The code runs on QNX 6.3.2 with an old GCC 3.3.5 on
  SH4; avoid newer language/library features unless they are already used nearby.
- Keep edits focused. Do not reformat unrelated code.
- Comments and documentation must be in English.
- Shell scripts are `bash`/`ksh` compatible where the installer requires it; quote variables
  and keep error handling explicit.
- Python tools target Python 3.8+ and standard library unless documented otherwise.

## Commits and pull requests

- One logical change per commit; explain the problem and the test performed.
- Run relevant tests and `git diff --check` before pushing.
- Do not commit `builds/`, `toolchains/`, generated objects or local caches.
- Do not commit certificate private keys. If your change affects installer or boot behavior,
  describe the recovery path.
- If a change needs a car check, say so explicitly in the pull request and keep the previous
  known-good release available.

## Reporting problems

Use the GitHub issue templates. For a problem report, include the plugin version, car,
HmiMain build, DSP image, phone/Android version and logs collected while reproducing the
issue. For a new car, follow [Adding support for your car](docs/guide/new-car.md).
