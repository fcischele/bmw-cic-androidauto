# Finding your CIC version

Android Auto works only with the CIC software versions in the
[compatibility table](../../README.md#hmimain-builds). Here is how to find yours.

## What you are looking for

| Name | Example | Who uses it |
|---|---|---|
| **HmiMain build** | `B1107-501-1123L Build 32` | This project. It is the exact answer |
| **CIC software** | `C1A` | Coders and workshops. A good first indication |

In a build name, the last number is roughly the year and week: `1123` is 2011, week 23. The final
letter matters too: `1123L` and `1123S` are different builds.

| CIC software | HmiMain builds known here |
|---|---|
| C10 | `B1003-500-0947B` |
| C13 | `B1009-500-1019C` |
| C16A | `B1103-500-1048A`, `B1103-500-1049A` |
| C1A | `B1107-501-...` |

An older name, such as C09, is not in the list. Only `B0909-500-0920E` (2009) is older than C10,
and it is experimental.

## Which method?

| Method | You need | Result |
|---|---|---|
| [1. Service menu](#method-1-the-hidden-service-menu) | Nothing | Firmware versions, not always the build name |
| [2. Coder or workshop](#method-2-a-coder-or-a-workshop) | Diagnostic cable and software | CIC software (C13, C1A...) |
| [3. The installer](#method-3-let-the-installer-tell-you) | The install stick | Supported or not, and which build |
| [4. Flash copy](#method-4-read-it-from-a-flash-copy) | The install stick and a computer | The exact build, even if not supported |

Start with 1 or 2: they change nothing in the car.

## Method 1: the hidden service menu

Parked, with the CIC fully started:

1. Press **MENU** to open the main menu.
2. Push the iDrive controller **forward** (up) and hold it for at least **10 seconds**.
3. Turn it **3 clicks right**, then **3 clicks left**.
4. Turn it **1 right**, **1 left**, **1 right**.
5. **Press** it once.
6. Open **Settings**: the service menu is the **last entry** of the list.

Look through its pages for software or firmware versions and take photos. Only look: do not start
tests or change anything. If the entry is not there, repeat the sequence a little more slowly.

*This sequence comes from owners' forums and was not tested by this project.*

## Method 2: a coder or a workshop

Ask for the **software version of the CIC**. On the E-series, forum users report that reading the
CIC module with **NCS Expert** shows it as `C13`, `C1A` and so on. While connected, also have
**`REMOTE_HMI`** checked: it must be `aktiv`.

If they can see the HmiMain **program number**, it gives the build:

| Program number | HmiMain build |
|---|---|
| 9283417A | `B1107-501-1123L` |
| 9257175A, 9257177A, 9257179A | `B1103-500-1049A` |
| 9248099A | `B1009-500-1023C` |
| 9248097A | `B1009-500-1023BJ` |
| 9244660A | `B1009-500-1023B` |
| 9244662A, 9246336A | `B1009-500-1023AJ` |

This is not the number on the label of the unit, which does not change when the software is updated.

## Method 3: let the installer tell you

This **installs the plugin** if the DSP image is known. You can [uninstall it](install.md#uninstall) afterwards.

1. [Install](install.md) as usual. If it stops with `ERROR 83`, the software is usually not
   supported: go to [Adding support for your car](new-car.md).
2. After the restart open **Multimedia → Android Auto** and select **Connect**.
3. Plug the stick in again, wait for the end and open `AASETTINGS.TXT` on a computer.

| `hmi_profile=` | Meaning |
|---|---|
| a build name | Supported: this is your build |
| `UNKNOWN` | Not supported. Use method 4 to get its name |
| `missing` | The plugin has not checked yet: repeat from point 2 |

`9283417A (E9x)` is the build `B1107-501-1123L`.

## Method 4: read it from a flash copy

1. Make the copy `fs0.img` with the stick, as explained in
   [Adding support for your car](new-car.md#for-users-send-the-files). It only reads the CIC flash,
   but it is part of a normal installation, and needs a known DSP image.
2. On a computer with Python and this repository:

   ```bash
   python tools/hmi_profile.py --extract AADUMP/fs0.img HmiMain
   grep -a -o "CIC_L[56]_[ -~]*" HmiMain
   ```

   The result looks like `CIC_L6_1107_Release B1107-501-1121A Build 11 - Rev:58135`.

## I have it. Now what?

- **In the [compatibility table](../../README.md#hmimain-builds):** go to the [installation guide](install.md).
- **Not in the table:** update the CIC or ask for support, see [Adding support for your car](new-car.md).
- **E90 LCI from early 2009:** read [its own guide](e90-lci-2009.md) first.
