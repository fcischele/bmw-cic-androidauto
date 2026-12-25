# Installation guide

How to install Android Auto on your BMW, step by step. You need a USB stick and a computer;
nothing has to be taken apart.

![The four steps: prepare the stick, plug it into the car, wait for the restart, connect the phone](../images/install/overview.svg)

*The pictures in this guide are drawings. Your screen may look slightly different.*

**Contents:** [Before you start](#before-you-start) ·
[1. Prepare the stick](#step-1-prepare-the-usb-stick) ·
[2. Install](#step-2-install-in-the-car) ·
[3. First connection](#step-3-connect-your-phone) ·
[Problems](troubleshooting.md) ·
[Update](#update) · [Uninstall](#uninstall)

## Before you start

Check these five things first:

- [ ] **The car has a CIC HIGH.** NBT, NBT EVO, CIC MID and CCC do not work.
      Its software must be in the [compatibility table](../../README.md#hmimain-builds):
      [how to find your version](cic-version.md).
- [ ] **`REMOTE_HMI` is coded to `aktiv`.** Without it the CIC does not show the Android Auto
      entry. It is changed with a coding tool (NCS Expert, E-Sys or BimmerCode). Not sure? Go
      ahead: the installer reads it and tells you, see [the menu entry is missing](troubleshooting.md#the-android-auto-entry-is-missing).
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

1. Download `AAPlugin-<version>.zip` from [Releases](../../../../releases). Do not take
   `AAPlugin-Uninstaller`, and do not use the green **Code → Download ZIP** button: that is the source code.
2. Format the stick as **FAT32**.
3. Extract the zip and copy **its content** to the stick, not inside another folder.
4. If `AAHU.CRT` and `AAHU.KEY` were not in the zip, copy yours next to `copie_scr.sh`.
5. Compare your stick with the picture, then eject it safely.

![Right: copie_scr.sh, AAP, AAHU.CRT and AAHU.KEY in the root of the stick. Wrong: everything inside another folder](../images/install/usb-contents.svg)

A few extra `.txt` and `.md` files (licenses) in the root are normal. Keep the file names as they are.

## Step 2. Install in the car

1. **Without the stick**, switch the car on and wait until the CIC has fully started: the menu
   answers and the radio works.
2. **Now plug in the stick.** If it was already in when the CIC started, unplug it and plug it in again.
3. The installer appears by itself. **Do not touch anything** while the bar moves.

   ![Installer screen: INSTALLING, PATCHING DSP](../images/install/installing.svg)

4. When it has finished you see **INSTALLED**. Leave the stick in: the CIC **restarts by itself**.

   ![Installer screen: INSTALLED, DONE - RESTARTING CIC](../images/install/installed.svg)

5. When the CIC is back, unplug the stick. Done!

| The screen says | Meaning |
|---|---|
| `DONE - RESTARTING CIC` | Installed. Wait for the restart. |
| `ALREADY UP TO DATE` | Nothing to change, so there is no restart. |
| `WAITING FOR THE PLUGIN` | Checking an existing installation. Wait up to a minute. |
| **`INSTALL FAILED`** | See [Troubleshooting](troubleshooting.md#the-screen-says-install-failed). |

## Step 3. Connect your phone

1. Plug the phone into the car's USB port and unlock it.
2. On the CIC open **Multimedia → Android Auto**.
3. Select **Connect**.

   ![Android Auto page: Connect, AA Audio, Logging, Autoconnect and the status line](../images/install/plugin-page.svg)

4. The first time, look at the **phone** and accept what Android Auto asks.
5. The status line goes up to `AA connected 100%` and Android Auto appears.

That is all. Next: [how to use it](usage.md), with the buttons, the music source and starting
by itself. If it does not connect, see [Troubleshooting](troubleshooting.md#the-page-opens-but-android-auto-does-not-start).

## Update

Do [step 1](#step-1-prepare-the-usb-stick) and [step 2](#step-2-install-in-the-car) again with
the new version. You do not have to uninstall first.

If you use [optional settings files](settings.md) such as `maxfps.txt`, keep
them on the stick: a file that is missing goes back to its default.

## Uninstall

1. Download `AAPlugin-Uninstaller-<version>.zip` from [Releases](../../../../releases).
2. Extract it to an **empty** FAT32 stick. Do not mix it with the installer.
3. With the CIC fully started, plug in the stick and wait. There is no progress screen: the CIC
   restarts by itself.
4. Unplug the stick. The report is in `AAUNINSTALL.TXT`.

This removes the plugin, its settings and the certificate from the CIC.
