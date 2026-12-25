# Optional settings

Android Auto works without any of these. Each setting is a small text file.

**To change one:** put the file in the root of the install stick and plug it in, as for an
[installation](install.md#step-2-install-in-the-car). The CIC does not restart; the value is used
the next time Android Auto starts.

**To go back to the default:** remove the file from the stick, or write `default` as its first
word, and plug the stick in again.

> [!IMPORTANT]
> Keep the files you use on the stick. Every time the installer runs, a setting whose file is
> missing goes back to its default.

| File | Content | Default |
|---|---|---|
| `driver.txt` | `right` for right-hand drive | `left` |
| `gps.txt` | `off`: the phone uses its own GPS, not the car's position | on |
| `maxfps.txt` | Pictures per second, `5` to `60` (`0` = no limit) | `25` |
| `video.txt` | `margin_w margin_h [dpi]`, see below | `80 120 140` |
| `keymap.txt` | Lines `cic_key android_key`, for example `12 22` | built-in map |
| `connector.txt` | Menu connection, `0` or `124` (a change restarts the CIC). Only if the [menu entry is missing](troubleshooting.md#the-android-auto-entry-is-missing) | detected |

**`video.txt`**: the margins leave part of the picture free. A lower dpi makes everything smaller,
so more fits. Margins above `600 320` and a dpi outside `60` to `400` are ignored.

## For tests only

| File | Content |
|---|---|
| `dra300_ms.txt` | Music buffer in ms, `60` to `1000` (default `600`) |
| `vlead_ms.txt` | Video timing experiments, see `live()` in `src/cicaalive/live.inc` |
| `segt.on` | Empty file: DSP transfer tests |
