# Testing

Tests run on a PC with Python 3.8+, `gcc` and `g++`. None requires the QNX toolchain, a car,
or a phone. They are simulations of the CIC behavior, not substitutes for a car test.

## Running

From the repository root:

```bash
python3 tests/run_all.py            # all categories
python3 tests/run_all.py host       # only host tests
python3 tests/run_all.py installer c64avc
python3 tests/host/test_audio_default.py
```

`run_all.py` runs each test as a separate process with a 300 s timeout and prints one line per
test: `[PASS]`, `[SKIP]` or `[FAIL]`, followed by a summary. The exit code is 1 if any test
failed.

A test is **skipped** when it exits 0 and prints a line starting with `SKIP` (for example
`SKIP: mbed TLS sources not found`). This is how optional prerequisites are handled, so CI can
run the whole suite without the private files.

## Layout

| Path | Contents |
|---|---|
| `tests/run_all.py` | Runner and categories (`all`, `host`, `installer`, `c64avc`) |
| `tests/host/` | Host tests for protocol, audio, video helpers, plugin logic, profiles, USB and installer-adjacent behavior |
| `tests/installer/` | Installer and uninstaller tests with mocked CIC tools in a temporary tree |
| `tests/c64avc_host/` | PC harness for the `src/c64avc` decoder and CAVLC helpers |

### Host tests

The host tests compile the relevant C/C++ source (sometimes with a small harness) or interpret
the plugin/installer logic with Python. They cover, among others:

- AA protocol: lifecycle, RX PTS, packet validation, video session ids, video NALs, ACK
  pacing (`test_aa_lifecycle`, `test_aa_rx_pts`, `test_video_nals`, `test_vack`, ...).
- Audio: default mode, discovery, start/setup, flow, writer loss, speech routing, ASN mixing,
  voice session end, PTT (`test_audio_*`, `test_speech_route`, `test_asn_mix`, ...).
- USB: other devices, prefetch, watcher, restart retry, autoconnect
  (`test_usb_*`, `test_autoconnect`).
- Plugin/HMI logic: executor, loader, key scan, skip keys, camera slot, TUI keys, progress,
  languages (`test_hmi_*`, `test_skip_key`, `test_cam_slot`, `test_legacy_tui`,
  `test_packaged_languages`, ...).
- DSP/video helpers: recovery, stale link, flip statistics, cadence, reader crash, HD
  profiles (`test_dsp_*`, `test_flip_stats`, `test_cadence`, `test_hd_profiles`).
- TLS: GCM flow and a full handshake (`test_gcm_flow`, `test_tls_gcm`).
- Firmware-specific: B0909 selector, HmiMain tests (`test_b0909`, `test_audio_ptt`).

### Installer tests

They run `installer/copie_scr.plain.sh` and `uninstall_scr.plain.sh` under `ksh`/`sh` against
fake `dspload`, `codingtool`, mount points and payloads. Covered: recovery/rollback after an
interrupted install, cleanup of retired files, connector id selection, uninstaller behavior.

### Decoder harness

`tests/c64avc_host/check_c64avc.py` builds the host decoder with `c64avc_dec_host.c`, generates
CAVLC streams with `gen_cavlc.py`, and compares frames. `test_rgbout.c` checks the UYVY output
path. These tests need only a host C compiler.

## Optional prerequisites

| Test | Needs |
|---|---|
| `test_gcm_flow.py` | mbed TLS 3.6.7 sources (`third_party/mbedtls` or `MBEDTLS_DIR`) and a C compiler |
| `test_tls_gcm.py` | mbed TLS sources plus Python `cryptography` |
| `test_hd_profiles.py` | Paths to a C13 and a C1A DSP image, passed as arguments |
| `test_b0909.py`, `test_audio_ptt.py` | An extracted HmiMain ELF, passed as an argument |

When the prerequisite is missing the test prints `SKIP` and exits 0. In this environment
`cryptography` is not installed, so `test_tls_gcm.py` skips; `ffmpeg` is available for the
emulator.

## Writing a test

- Put host tests in `tests/host/test_<topic>.py`; they are picked up automatically.
- Use only the standard library unless the dependency is documented and the test skips
  cleanly without it.
- Compile C sources into a temporary directory; never write into the repository or into
  `builds/` from a test.
- Print `SKIP: reason` and exit 0 for a missing optional prerequisite; exit nonzero for a real
  failure.
- Keep tests independent: each runs in its own process from the repository root.

## What the tests do not replace

- A car test is still needed for the DSP, L1, camera hand-back, audio routing, installer
  behavior and USB recovery. The tests verify logic and packet formats, not timing on the CIC.
- The [emulator](emulator.md) covers the AA protocol end to end but only `libcicaa.so`.

## Related documents

- [tests/README.md](../../tests/README.md) · [Emulator](emulator.md) · [Building](building.md)
- [Contributing](../../CONTRIBUTING.md)
