# Troubleshooting

The installer writes two reports to the stick: **`AAINSTALL.TXT`** (what it did) and
**`AASETTINGS.TXT`** (what it found). Open them on a computer with any text editor.

## Nothing happens when I plug in the stick

- Wait until the CIC has fully started, then unplug the stick and plug it in again.
- `copie_scr.sh` and `AAP` must be in the root, as in [the picture](install.md#step-1-prepare-the-usb-stick).
- Check that the stick is FAT32, not exFAT or NTFS, or try another stick.

## The screen says INSTALL FAILED

![Installer screen: INSTALL FAILED, ERROR 83 - SEE AAINSTALL.TXT](../images/install/failed.svg)

The installer puts the previous files back by itself: look for `ROLLBACK_OK` in
`AAINSTALL.TXT`. If it says `ROLLBACK_FAILED`, or the power was cut, keep the stick as it is
and plug it in again: the installer first repairs the interrupted installation.

| Error | Cause | What to do |
|---|---|---|
| 81 | Files missing or damaged on the stick | Copy the whole zip again |
| 82 | Cannot write to the CIC's hard disk | Try again; if it stays, open an issue |
| 83 | Usually an unknown DSP image: your car is not supported yet | The image is copied to `AADUMP/`. See [Adding support for your car](new-car.md) |
| 85, 86 | Cannot write the plugin to the flash (86 also means no space) | Try again; if it stays, open an issue |
| 87 | The video decoder could not be prepared | Copy the whole zip again; if it stays, open an issue |
| other | | Open an issue with `AAINSTALL.TXT` |

## The Android Auto entry is missing

1. Open `AASETTINGS.TXT` on the stick and look at the `REMOTE_HMI` line.
2. If it says `nicht_aktiv`, code `REMOTE_HMI` to `aktiv` and restart the CIC.
3. If it says `aktiv`, plug the stick in once more with the CIC fully started and wait: the
   installer notices that the plugin did not load and tries the other connection setting.
   After the restart, check the menu again.

## The page opens, but Android Auto does not start

| Status line | What to do |
|---|---|
| `Waiting for phone 20%` | Unlock the phone. Try another **data** cable. |
| `Check the phone cable` | Unplug the phone, plug it in again and select **Connect**. |
| `Unable to start AA` | Look at `AASETTINGS.TXT`: with `certificate=no`, put `AAHU.CRT` and `AAHU.KEY` on the stick and install again. Otherwise unplug the phone and try once more. |
| `Different HmiMain: not compatible` | Your CIC software is not supported yet. See [Adding support for your car](new-car.md). |
| `CIC not responding; restart the CIC.` | Restart the CIC: hold the volume knob for about 30 seconds. |

## Reporting a problem

Without logs a problem usually cannot be found, so please:

1. Turn **Logging** on in the plugin page and repeat the problem.
2. Plug in the install stick: the logs are moved to `AALOGS/1`, `AALOGS/2`, ...
3. Open an issue with the template *Problem with Android Auto* and attach, in one zip,
   `AAINSTALL.TXT`, `AASETTINGS.TXT` and the newest `AALOGS/<n>` folder.
4. Turn **Logging** off again.

Never attach `AAHU.KEY`: it is a private key.
