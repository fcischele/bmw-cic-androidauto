# Release

A release is a version number, a changelog entry, the built install zip and the matching
uninstaller. The car expects nothing else.

## Versioning

The single source of the version is

```c
#define AAP_VERSION "1.1.3"     /* src/common/aap_paths.h */
```

The build reads it and uses it for:

- the zip names (`AAPlugin-<version>.zip`, `AAPlugin-SD-<version>.zip`);
- `@VERSION@` in the installer and uninstaller scripts;
- `libcicaa`'s startup line and `/dev/shmem/aap.runtime`;
- the log header and the reports (`AAINSTALL.TXT`, `AASETTINGS.TXT`, `AAUNINSTALL.TXT`).

Tags are plain versions (`1.1.3`). Bump `AAP_VERSION`, add a `CHANGELOG.md` section, then tag
the commit.

## Changelog

`CHANGELOG.md` is grouped per version and, inside a version, by `New features`, `Fixes` and
`Documentation`. Keep entries user-facing: what changed, which car/build was tested, and any
known limitation. Do not merge duplicated headings; each version has one of each.

## Build

```bash
./build.sh                              # HD (default)
./build.sh --sd                         # 800x480 variant, if published
python3 tools/build/build_uninstaller.py
```

The uninstaller needs `builds/build/dspload` from a normal build (used only as the reboot
helper if the HDD copy is already gone). Without it the CIC is restarted by hand.

Outputs:

| File | Publish |
|---|---|
| `builds/AAPlugin-<version>.zip` | yes; it includes the project's public certificate pair |
| `builds/AAPlugin-SD-<version>.zip` | same |
| `builds/AAPlugin-Uninstaller-<version>.zip` | yes |

The project's certificate pair is tracked in `certs/` and is public upstream, so release zips
built here include it. If you use a personal or confidential pair, do not publish that zip and
do not commit the pair; put it on the stick root instead. Check the build output:
`Certificate included in the zip (the project pair is public; a personal pair must not be published)`.

## Pre-release checks

1. `git diff --check` and a clean working tree.
2. `python3 tests/run_all.py` — all tests pass or skip for documented missing prerequisites.
3. `./scripts/emu.sh` — the emulator passes with the new zip (and `--sd` if you ship an SD
   build).
4. Inspect `builds/usb/`: `copie_scr.sh` encoded, `AAP/` complete, `AAP/cpldsp/hd.on` and the
   five blobs, `AAPlugin.xml`/`.manifest` with `<id>0</id>`.
5. Car test of anything that changed in the DSP, L1, camera guard, audio routing, installer,
   USB recovery or autoconnect. Record car, HmiMain build, DSP image and phone in the release
   notes.
6. Keep the previous release and its uninstaller available as the known-good fallback.

Useful reports from a test car: `AAINSTALL.TXT`, `AASETTINGS.TXT` (HMI profile and
`REMOTE_HMI`), `AALOGS/<n>/VERSIONS.TXT` and the logs. Do not publish credentials or firmware
dumps; an unknown DSP image is copied to `AADUMP/` and is safe to share as a size/hash report,
not as a full image.

## Release notes

Include:

- version and date;
- new features and fixes from the changelog, with the tested cars/builds;
- the compatibility table changes (new HmiMain profile, new DSP image);
- whether the build is HD or SD;
- the known limitations (for example a build made with the open toolchain is emulator-only
  until a car test);
- a reminder that phone calls stay on Bluetooth and that the installer writes to the CIC.

## After publishing

- Do not rebuild and replace the zip of an existing version; publish a new version instead.
- Keep `toolchains/AAPlugin-<version>.zip` for the Docker build only while `src/c64avc` is
  unchanged since that release. Once the decoder changes, the TI tools are required.
- Update the README compatibility tables only with what was actually tested, and mark
  untested entries as supported/experimental.

## Related documents

- [Building](building.md) · [Installer](installer.md) · [Testing](testing.md)
- [Contributing](../../CONTRIBUTING.md) · [Security](../../SECURITY.md)
