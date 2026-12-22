# Installation guide

How to install Android Auto on your BMW, step by step. You need a USB stick and a computer;
nothing has to be taken apart.

![The four steps: prepare the stick, plug it into the car, wait for the restart, connect the phone](images/install/overview.svg)

*The pictures in this guide are drawings. Your screen may look slightly different.*

**Contents:** [Before you start](#before-you-start) ·
[1. Prepare the stick](#step-1-prepare-the-usb-stick) ·
[2. Install](#step-2-install-in-the-car) ·
[3. First connection](#step-3-connect-your-phone) ·
[Problems](#if-something-goes-wrong) ·
[Update](#update) · [Uninstall](#uninstall)

## Before you start

Check these five things first:

- [ ] **The car has a CIC HIGH.** NBT, NBT EVO, CIC MID and CCC do not work.
      See [Compatibility](../README.md#compatibility).
- [ ] **`REMOTE_HMI` is coded to `aktiv`.** Without it the CIC does not show the Android Auto
      entry. It is changed with a coding tool (NCS Expert, E-Sys or BimmerCode). Not sure? Go
      ahead: the installer reads it and tells you, see [the menu entry is missing](#the-android-auto-entry-is-missing).
- [ ] **A USB stick formatted as FAT32.** Formatting erases the stick: copy your files somewhere else first.
- [ ] **An Android phone** with Android Auto, and a USB cable that carries **data**. Some
      cables only charge.
- [ ] **A head-unit certificate**: the two files `AAHU.CRT` and `AAHU.KEY`. Look in the
      release zip; if they are not there, you must add your own. Without them the plugin
      installs, but Android Auto does not connect.

> [!WARNING]
> The installer writes to the CIC. Do it parked, with a charged battery, and do not switch the
> car off or pull the stick until it has finished. You do this at your own risk.

## Step 1. Prepare the USB stick

1. Download `AAPlugin-<version>.zip` from [Releases](../../../releases). Do not take
   `AAPlugin-Uninstaller`, and do not use the green **Code → Download ZIP** button: that is the source code.
2. Format the stick as **FAT32**.
3. Extract the zip and copy **its content** to the stick, not inside another folder.
4. If `AAHU.CRT` and `AAHU.KEY` were not in the zip, copy yours next to `copie_scr.sh`.
5. Compare your stick with the picture, then eject it safely.

![Right: copie_scr.sh, AAP, AAHU.CRT and AAHU.KEY in the root of the stick. Wrong: everything inside another folder](images/install/usb-contents.svg)

A few extra `.txt` and `.md` files (licenses) in the root are normal. Keep the file names as they are.

## Step 2. Install in the car

1. **Without the stick**, switch the car on and wait until the CIC has fully started: the menu
   answers and the radio works.
2. **Now plug in the stick.** If it was already in when the CIC started, unplug it and plug it in again.
3. The installer appears by itself. **Do not touch anything** while the bar moves.

   ![Installer screen: INSTALLING, PATCHING DSP](images/install/installing.svg)

4. When it has finished you see **INSTALLED**. Leave the stick in: the CIC **restarts by itself**.

   ![Installer screen: INSTALLED, DONE - RESTARTING CIC](images/install/installed.svg)

5. When the CIC is back, unplug the stick. Done!

| The screen says | Meaning |
|---|---|
| `DONE - RESTARTING CIC` | Installed. Wait for the restart. |
| `ALREADY UP TO DATE` | Nothing to change, so there is no restart. |
| `WAITING FOR THE PLUGIN` | Checking an existing installation. Wait up to a minute. |
| **`INSTALL FAILED`** | See [If something goes wrong](#if-something-goes-wrong). |

## Step 3. Connect your phone

1. Plug the phone into the car's USB port and unlock it.
2. On the CIC open **Multimedia → Android Auto**.
3. Select **Connect**.

   ![Android Auto page: Connect, AA Audio, Logging, Autoconnect and the status line](images/install/plugin-page.svg)

4. The first time, look at the **phone** and accept what Android Auto asks.
5. The status line goes up to `AA connected 100%` and Android Auto appears.

**Choose where the music comes from**

| **AA Audio** | Music plays | Use it when |
|---|---|---|
| on | over the USB cable | you want everything through Android Auto |
| off (BT Audio) | over the car's Bluetooth | the phone is already paired for music |

Changing it ends the running session: select **Connect** again. Phone calls always use the
car's Bluetooth, so keep the phone paired.

**Start by itself:** turn on **Autoconnect** and you no longer have to press Connect.

**Leave Android Auto:** press **MENU** or any car button. It keeps running in the background. To
end it, select **Disconnect** on the same page (it is shown only while a session is running).

The buttons and the steering wheel are described in [What you get](../README.md#what-you-get).

## If something goes wrong

The installer writes two reports to the stick: **`AAINSTALL.TXT`** (what it did) and
**`AASETTINGS.TXT`** (what it found). Open them on a computer with any text editor.

### Nothing happens when I plug in the stick

- Wait until the CIC has fully started, then unplug the stick and plug it in again.
- `copie_scr.sh` and `AAP` must be in the root, as in [the picture](#step-1-prepare-the-usb-stick).
- Check that the stick is FAT32, not exFAT or NTFS, or try another stick.

### The screen says INSTALL FAILED

![Installer screen: INSTALL FAILED, ERROR 83 - SEE AAINSTALL.TXT](images/install/failed.svg)

The installer puts the previous files back by itself: look for `ROLLBACK_OK` in
`AAINSTALL.TXT`. If it says `ROLLBACK_FAILED`, or the power was cut, keep the stick as it is
and plug it in again: the installer first repairs the interrupted installation.

| Error | Cause | What to do |
|---|---|---|
| 81 | Files missing or damaged on the stick | Copy the whole zip again |
| 82 | Cannot write to the CIC's hard disk | Try again; if it stays, open an issue |
| 83 | Usually an unknown DSP image: your car is not supported yet | The image is copied to `AADUMP/`. See [Adding support for your car](../README.md#adding-support-for-your-car) |
| 85, 86 | Cannot write the plugin to the flash (86 also means no space) | Try again; if it stays, open an issue |
| 87 | The video decoder could not be prepared | Copy the whole zip again; if it stays, open an issue |
| other | | Open an issue with `AAINSTALL.TXT` |

### The Android Auto entry is missing

1. Open `AASETTINGS.TXT` on the stick and look at the `REMOTE_HMI` line.
2. If it says `nicht_aktiv`, code `REMOTE_HMI` to `aktiv` and restart the CIC.
3. If it says `aktiv`, plug the stick in once more with the CIC fully started and wait: the
   installer notices that the plugin did not load and tries the other connection setting.
   After the restart, check the menu again.

### The page opens, but Android Auto does not start

| Status line | What to do |
|---|---|
| `Waiting for phone 20%` | Unlock the phone. Try another **data** cable. |
| `Check the phone cable` | Unplug the phone, plug it in again and select **Connect**. |
| `Unable to start AA` | Look at `AASETTINGS.TXT`: with `certificate=no`, put `AAHU.CRT` and `AAHU.KEY` on the stick and install again. Otherwise unplug the phone and try once more. |
| `Different HmiMain: not compatible` | Your CIC software is not supported yet. See [Adding support for your car](../README.md#adding-support-for-your-car). |
| `CIC not responding; restart the CIC.` | Restart the CIC: hold the volume knob for about 30 seconds. |

Still stuck? Turn on **Logging**, repeat the problem, plug in the install stick and open an
issue as described in [Reporting a problem](../README.md#reporting-a-problem).

## Update

Do [step 1](#step-1-prepare-the-usb-stick) and [step 2](#step-2-install-in-the-car) again with
the new version. You do not have to uninstall first.

If you use [optional settings files](../README.md#settings-optional) such as `maxfps.txt`, keep
them on the stick: a file that is missing goes back to its default.

## Uninstall

1. Download `AAPlugin-Uninstaller-<version>.zip` from [Releases](../../../releases).
2. Extract it to an **empty** FAT32 stick. Do not mix it with the installer.
3. With the CIC fully started, plug in the stick and wait. There is no progress screen: the CIC
   restarts by itself.
4. Unplug the stick. The report is in `AAUNINSTALL.TXT`.

This removes the plugin, its settings and the certificate from the CIC.
