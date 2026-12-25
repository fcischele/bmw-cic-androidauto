# Installer

The installer and uninstaller are QNX `ksh` scripts on a FAT32 USB stick. The CIC runs
`/fs/usb0/copie_scr.sh` when a stick is plugged in **after** the head unit has fully started;
a stick already present at boot is not executed. The scripts are encoded with
`tools/dev/encdec_sh.py` during the build.

Two destinations are written:

| Destination | Content |
|---|---|
| `/mnt/hbdebug/aap` (HDD) | `libcicaa.so`, `libaahmi.so`, `cicaalive`, `aadsp`, `dspload`, `texts.bin`, `hu.crt`/`hu.key`, patched `dvd_dm642_aa.bin`, `h264blob.bin`, `hd.on`, settings |
| `/mnt/EFS_RO/Hmi/data/ro/Plugins/AAP` (flash) | `AAPlugin.so`, `.xml`, `.manifest` |
| `/mnt/hbuser/*/ro/Plugins/AAP` (if present) | `.xml`, `.manifest` for an alternative HmiMain |

The original flash DSP image is never touched.

## Stick layout

Built by `tools/build/build.py` (`builds/usb/`, zipped as `AAPlugin-<version>.zip`):

```
copie_scr.sh          encoded installer
AAP/                  payload (binaries, blobs, texts, aapsplash)
AAHU.CRT, AAHU.KEY    certificate pair (project pair from certs/, tracked and public)
AAPLUGIN-*.md/.txt    licenses and install note
```

The optional settings (`driver.txt`, `gps.txt`, `maxfps.txt`, `video.txt`, `keymap.txt`,
`connector.txt`, ...) sit in the stick root, next to `copie_scr.sh`. A missing file means "use
the built-in default", not "keep the previous value".

## Install flow

1. Find the stick: the script uses the folder it was started from, else scans the known mount
   points for `AAP/`. Some CICs mount the removable disk at `/fs/usb1`, `/mnt/usb0`, ...
2. Start `AAP/aapsplash` for progress on its own layer-manager displayable; it reads
   `/tmp/aap_progress`.
3. Verify the helper (`dspload verify`) before using it for comparisons.
4. Record boot diagnostics: plugin and runtime versions from `/dev/shmem/aap.loaded` and
   `aap.runtime`.
5. Copy existing logs to `AALOGS/<n>/` with `VERSIONS.TXT`, verify each file, then delete it
   from the CIC only if the copy matched. A failed or short copy stays on the CIC.
6. Mount flash read/write only when the plugin files must change.
7. Back up every file that will be replaced into `<dest>/.install-prev`, verify the backup,
   write a `pending` marker. A failed or interrupted install is rolled back by the next run
   (`INTERRUPTED_INSTALL` -> `ROLLBACK_OK`).
8. Install the HDD payload and the certificate; require the mandatory files to be present
   (`PAYLOAD_MISSING` otherwise).
9. Patch the DSP image (see below); refuse an unknown image and copy it to `AADUMP/` on the
   stick for support.
10. Install the flash plugin, checking space first (`PLUGIN_NO_SPACE`). Each file is written
    as `.new`, verified, then renamed; the working copy is never unlinked to make room.
11. Toggle the connector id when needed (see below), back up and remove the old development
    plugin (`Plugins/CMD` -> `AALEGACY/`), and copy `.xml`/`.manifest` to an alternative
    HmiMain if one exists.
12. Write `aap.reboot_pending` to RAM for any payload change, commit (delete `pending`, clear
    the backups), install the optional settings, remove retired AA files, and write
    `AASETTINGS.TXT`.
13. Reboot only when something changed (`INSTALLED_REBOOTING`, screen `DONE - RESTARTING
    CIC`). Cleanup alone never reboots (`UP_TO_DATE_NO_REBOOT`, `ALREADY UP TO DATE`).

The report is `AAINSTALL.TXT` on the stick. Progress messages on the CIC are
`2 STARTING`, `5 SAVING LOGS`, `10 CHECKING FILES`, `20 INSTALLING LIBCICAA`,
`30 INSTALLING CICAALIVE`, `45 PATCHING DSP`, `70 INSTALLING PLUGIN`, `95 CHECKING SETTINGS`,
`100 DONE`.

### DSP patching

The current route always uses the CarPlay port's decoder, installed as `AAP/cpldsp/`:

1. `dspload off` removes any old link, so the loader sees the stock image.
2. `cpldsp/dspload image <size>` identifies the DSP image. Known: 2363004 (C1A), 2356132 (C13),
   2362340, 2362232, 2026684.
3. The matching `h264blob*.bin` is linked into `/tmp/aap_dsp.bin`.
4. Our `dspload words` verifies and applies the extra word patches (width, SPS, late-frame
   skip, log level).
5. If `cpldsp/hd.on` lists the image, `dspload hdwords` applies the HD patch and `hd.on` is
   written; otherwise the build stays SD.
6. The result is installed as `dvd_dm642_aa.bin`; a failure stops with
   `CPR_DSP_PATCH_FAILED` and **does not** fall back to the old libavc path.

### Connector id

Some firmwares (for example B1003-500-0947B Build 51) only list the menu entry with MOST
connector id 124 instead of 0. Order of precedence:

1. `connector.txt` in the stick root (digits only);
2. the id this installer found working before (`connector_auto.txt`);
3. the payload's id.

When the plugin files are already installed and `REMOTE_HMI` is `aktiv`, the installer waits
up to 60 s for `/dev/shmem/aap.loaded`. If the plugin did not load, it tries the other id and
remembers the result (`<id> try:<previous>`, then `gave_up`). If `REMOTE_HMI` is not `aktiv`,
the id is left alone; the user must code `REMOTE_HMI=aktiv` first.

### Settings

`keymap`, `vlead_ms`, `video`, `driver`, `gps`, `dra300_ms` and `maxfps` are copied from the
stick root when present. A file whose first word is `default`, or a file that is not on the
stick, removes the installed copy so the built-in default applies. Settings never trigger a
reboot; they are read at the next AA start. A pulled-out stick must not remove anything, so
removals happen only while the stick's payload is still there (`STICK_GONE` otherwise).

Flag files such as `segt.on` are created/removed the same way. Retired files (`zoom.on`,
`full_video.txt`, `geom.txt`, `cpr.on`, `aaaudio.on`, ...) are removed after the DSP and plugin
checks, even on an unchanged install.

## Rollback

The installer is built around "verify before replace":

- a backup is written as `.part`, verified, then renamed; only then is the live file replaced;
- a `.missing` marker means "this install created the file", so rollback deletes it;
- flash and HDD destinations on the same filesystem are restored with `mv`, even when the HDD
  is full;
- `pending` is removed only after every destination has been verified. An interrupted install
  is rolled back at the start of the next run;
- if a rollback fails, the verified backups and the USB helper stay for a retry.

Some CICs have no `rmdir` in `PATH`; the script defines one that only removes an empty
directory. `mkdir -p` is replaced by a recursive `mkdir` because some units return `ENOSYS`
for `/mnt`.

## Uninstaller

`tools/build/build_uninstaller.py` produces `AAPlugin-Uninstaller-<version>.zip` with
`AAPUNINST/` (and optionally `dspload` as reboot helper). The script only acts when that
folder is present:

1. copy logs to `AALOGS/`;
2. remove the flash plugin and any alternative HmiMain copy;
3. remove `/mnt/hbdebug/aap` (libraries, DSP image, keys, settings); if the log copy failed,
   the logs are kept and the rest is removed, asking to free the stick and run it again;
4. reboot only if something was removed, using the helper kept in `/tmp` or telling the user
   to restart the CIC by hand.

Report: `AAUNINSTALL.TXT` on the stick. Nothing else on the CIC is touched.

## Reports

| File | Written by |
|---|---|
| `AAINSTALL.TXT` | installer |
| `AASETTINGS.TXT` | installer: plugin/runtime/certificate presence, HMI profile, `REMOTE_HMI` and `RESULT` |
| `AAUNINSTALL.TXT` | uninstaller |
| `AALOGS/<n>/VERSIONS.TXT` | plugin and runtime versions for that log set |
| `AADUMP/dvd_dm642.bin` | unknown DSP image, for adding support |
| `AALEGACY/` | old development plugin |

## Related documents

- [Building](building.md) · [Release](release.md) · [Architecture](architecture.md)
- [Installation guide](../guide/install.md) · [Troubleshooting](../guide/troubleshooting.md)
