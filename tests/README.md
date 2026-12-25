# Tests

Host-side tests and helper harnesses. None of these requires the QNX toolchain or a car;
they run on a PC with Python 3.8+ and `gcc`/`g++` where noted.

## Layout

| Path | Contents |
|---|---|
| `run_all.py` | Runs the available tests and prints a summary; suitable for local checks and CI |
| `host/` | Host tests for audio, USB, video helpers, plugin logic, profiles and installer-adjacent behavior |
| `installer/` | Installer and uninstaller script tests using mocked CIC tools in a temporary tree |
| `c64avc_host/` | PC harness for the `src/c64avc` decoder and CAVLC helpers |

Some tests are simulations of the CIC/firmware behavior, not substitutes for a car test.
Tests that require external files or optional Python modules print a skip message.

## Running

From the repository root:

```bash
python3 tests/run_all.py
```

Run a subset or one test:

```bash
python3 tests/run_all.py host
python3 tests/host/test_audio_default.py
python3 tests/installer/test_installer_recovery.py
```

Tests can also be run directly with `python3 tests/<category>/<name>.py`.

## Optional dependencies

- `tests/host/test_gcm_flow.py`: mbed TLS 3.6.7 sources in `third_party/mbedtls` (or
  `MBEDTLS_DIR`) and a C compiler.
- `tests/host/test_tls_gcm.py`: mbed TLS sources plus the Python `cryptography` module.
- `tests/host/test_hd_profiles.py`: paths to a C13 and a C1A DSP image as arguments.
- `tests/host/test_b0909.py` and other HmiMain tests: an extracted HmiMain ELF argument.

See [docs/dev/testing.md](../docs/dev/testing.md) for details and coverage notes.
