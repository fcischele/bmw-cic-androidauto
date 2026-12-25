# Installer and uninstaller

This folder contains the plain-text sources that the build encrypts/encodes and writes to
the USB stick.

| File | Purpose |
|---|---|
| `copie_scr.plain.sh` | Installer source; `@VERSION@` is replaced by the build version, then the script is encoded as `copie_scr.sh` |
| `uninstall_scr.plain.sh` | Uninstaller source; encoded as the uninstaller stick's `copie_scr.sh` |

The scripts are executed by the CIC's shell when the stick is plugged in after the CIC has
fully started. They are built by:

- `tools/build/build.py` → install stick (`builds/usb/`)
- `tools/build/build_uninstaller.py` → uninstall stick (`builds/uninstall/` and zip)

The encoding helper is `tools/dev/encdec_sh.py` (`transform`), also used by the build.

## Installer behavior

The installer:

1. Copies logs from the CIC to the stick under `AALOGS/` and deletes them from the CIC.
2. Installs changed files into `/mnt/hbdebug/aap` (HDD copy), `/mnt/EFS_RO/Hmi/data/ro/Plugins/AAP`
   (flash plugin) and alternative HmiMain plugin directories when present.
3. Removes the old development plugin (`Plugins/CMD` with `CicMenuDemo.so`) and backs it up
   under `AALEGACY/`.
4. Removes retired settings markers/files after installation (for example the old
   `aaaudio.on` marker; current AA Audio default uses `btaudio.on` for opt-in BT Audio).
5. Reboots the CIC only when payload files changed; cleanup alone does not force a reboot.

The installer writes `AAINSTALL.TXT` (what it did), `AASETTINGS.TXT` (what it found) and
optional `AADUMP/` files on the stick. Progress is shown by `AAP/aapsplash`.

## Uninstaller behavior

`uninstall_scr.plain.sh` removes the plugin from flash and alternative HMI locations, the
HDD copy under `/mnt/hbdebug/aap`, and leaves the rest of the CIC untouched. It copies logs
to `AALOGS/`, writes `AAUNINSTALL.TXT`, and reboots only if something was removed.
`build_uninstaller.py` includes a fallback reboot helper when `builds/build/dspload` exists.

## Further reading

- User instructions: [Installation guide](../docs/guide/install.md)
- Developer details: [Installer internals](../docs/dev/installer.md)
