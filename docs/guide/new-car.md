# Adding support for your car

The plugin must know two things about your CIC: the **HmiMain build** (its menu software) and the
**DSP image** (its video software). Check the [compatibility tables](../../README.md#compatibility)
first: your car may already be supported.

## For users: send the files

1. **DSP image.** If it is unknown, the installer stops with `ERROR 83` and copies it to
   `AADUMP/` on the stick by itself.
2. **HmiMain.** Create an empty file named `dumpflash` (no `.txt`) in the `AAP` folder of the
   stick, then plug the stick in. The installer copies the CIC flash to `AADUMP/fs0.img`. It takes
   a few minutes; progress is on the screen. Delete `AAP/dumpflash` afterwards.
3. Upload the `AADUMP` files to a cloud drive: they are too large for GitHub.
4. Open an issue with the template *New HmiMain / DSP support* and add the link and
   `AAINSTALL.TXT`.

If the DSP image is unknown, the installer stops before the flash copy. Send what you have.

## For developers: make an HmiMain profile

The plugin calls HmiMain functions at fixed addresses, and compares their code before using them.
Another build usually has the same code, moved. `tools/dev/hmi_profile.py` finds the new addresses.

1. Extract HmiMain from the flash copy:

   ```bash
   python tools/dev/hmi_profile.py --extract fs0.img HmiMain
   ```

2. Make the profile:

   ```bash
   python tools/dev/hmi_profile.py HmiMain --name "E.. ..."
   ```

3. Add the output to `src/plugin/iba_profiles.h`, give its `kXlat_X` / `kSigFix_X` tables a name
   of their own (for example `kXlatE61`, `kSigFixE61`) and add a line to `kIbaProfiles`.
4. For the reverse / PDC guard add a row to `kCamBuilds` in `src/plugin/AAPlugin.cpp`. Without
   it the plugin works, but that guard stays off.
5. Test in the car with **Logging** on: `plugin.log` shows the profile in use.

If an address is missing or ambiguous, no incomplete table is printed. Find it by hand
(disassembly) and pass it with `--pin 0xOLD=0xNEW`. Check every line the tool warns about.
Builds from another CIC software version, such as C16A, usually need a few of these.

> [!CAUTION]
> Reading `/dev/fs0` is safe. Never copy anything **to** `/dev/fs0*`.

More: [architecture](../notes/arquitectura.md) and [findings](../notes/hallazgos.md).
