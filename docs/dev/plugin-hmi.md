# Plugin and HMI

The plugin is two shared objects and one page:

| File | Where | Role |
|---|---|---|
| `AAPlugin.so` | flash `Plugins/AAP` | Thin shim loaded by `HmiMain`; only loads `libaahmi.so` and retries while the HDD spins up |
| `libaahmi.so` | `/mnt/hbdebug/aap` | The plugin: page, keys, i18n, display route, camera guard, audio routing, autoconnect |
| `AAPlugin.xml` / `.manifest` | flash `Plugins/AAP` | Page layout and plugin manifest (application type Multimedia) |

The split matters: `HmiMain` finds the flash plugin at boot even if the HDD is not mounted,
and `libaahmi.so` can be updated without touching the boot path. The shim marks
`/dev/shmem/aap.loaded`, so the installer can tell whether this boot loaded the plugin.

## HmiMain compatibility

The plugin calls private `HmiMain` functions at fixed addresses. Each address is checked
against a short code signature before it is used; a mismatch means "Different HmiMain: not
compatible" and Android Auto does not start. Nothing is written or called on an unknown
build.

`src/plugin/iba_profiles.h` holds one profile per supported HmiMain build: text/data/vtable
offsets, signature fixes, the camera-guard row, the executor offset and the role used for
connection handles. The matched profile is written to `/mnt/hbdebug/aap/hmi_profile.txt` and
reported by the installer (`AASETTINGS.TXT`, `VERSIONS.TXT`).

Known builds are listed in the README table. `tools/dev/hmi_profile.py` generates a profile
from an extracted `HmiMain`, and [Adding support for your car](../guide/new-car.md) describes
the process. Most profiles come from the CarPlay port's work, with the author's agreement.

**B0909-500-0920E Build 84** is experimental. It uses the executor at offset `0x438`, a
`0x2000`-prefixed connection handle and the PU role captured on the HMI thread. The extended
connection table and the camera guard have no validated layout for that build and are skipped;
the normal callbacks and the L1 path are used. See [b0909.md](../notes/b0909.md).

Alternative HmiMains run from `/mnt/hbuser/*/ro` and read manifests from their own
`ro/Plugins`; the installer copies the `.xml`/`.manifest` there too, while the `.so` stays on
flash.

## The plugin page

`AAPlugin.xml` defines one page with:

| Control | Action |
|---|---|
| **Connect** | Start the AA session (or bring it back if it runs in the background) |
| **Disconnect** | End the session on the phone too (`SHUTDOWN_REQUEST`) |
| **AA Audio** | Radio button: AA Audio over USB (default) or BT Audio (`btaudio.on`) |
| **Logging** | Creates/removes `logs.on`; everything is silent while it is off |
| **Autoconnect** | Creates/removes `autoconnect.on`; off by default |
| Status line | Connection progress, profile, audio mode and errors |

The page is also reachable with **OPTION** while AA is on screen; AA keeps running in the
background. The manifest's MOST connector id is `0` in the payload and is substituted by the
installer when a car needs `124`.

## Languages

The page follows the CIC language (`mmi.language`): English, Spanish, German, French, Italian,
Dutch, Portuguese and Polish. The English text in the code is the key; every visible string is
translated through `aap_i18n.h`.

- The CIC reports a numeric language code. Code 8 is Dutch on a C13 E9x; 18 is Polish.
- Texts are UTF-8 in the source, installed as `texts.bin` (with a hash and language count)
  and sent to the HMI as UTF-16 through `BasicString<unsigned short>`; otherwise accents
  become `?` or Latin-1 bytes.
- Unknown texts are returned unchanged, so a missing translation falls back to English.

## Keys

The AA page uses a `terminalUI` (id 210). While AA is shown, the plugin hooks its hard-key
handler and forwards:

| Key | Result |
|---|---|
| Rotary (13/14) | relative step, `CICAA_IN_REL` |
| Push | `DPAD_CENTER` |
| 4 directions | `DPAD_UP/DOWN/LEFT/RIGHT` |
| 2 | `BACK` |
| MENU | leave the page; AA keeps running (fast switch) |
| NAV / MEDIA / TEL | AA Maps / media / phone |
| OPTION | plugin page |

`keymap.txt` (lines `cic_key android_key`) overrides the built-in map; the plugin logs each
key until the map is trusted.

Steering-wheel and panel skip keys are handled by patching one vtable word of
`CPxyControlElementsMFL::CSearchSwitch1` and `CPxyCECenterStack::CPushButtonSkip`, after
checking the getter's code. They send `KEYCODE_MEDIA_NEXT`/`PREVIOUS` to the phone. The hook is
installed on Connect, not at boot, and restored when the plugin is unloaded. Builds without a
validated handler skip the hook.

The steering-wheel voice button starts the Assistant; the plugin asks for the microphone
before the phone opens channel 7 (see [audio.md](audio.md)).

## Display lifecycle

1. `Connect` starts `cicaalive`, which sets up L1 through the plugin. The plugin takes L1 from
   the capture unit and shows its own display list with cid **29** once the first picture is
   on the layer.
2. The HMI menu layer (cid **256**) is set to alpha 0, so only the video is composed. The
   plugin re-asserts L1 after every show list, because each show disables gf 6.
3. The HMI's `lmgrShowDisplayables` import is hooked. A list with cid **28** (camera/PDC)
   hands L1 back before the original runs.
4. Leaving AA (`MENU`, focus loss, OPTION) gives L1 back and restores the HMI list, but keeps
   the session, `cicaalive` and the DSP running (**fast switch**). Coming back is immediate:
   no new session, no new DSP session, no IDR.
5. A real stop (phone exit, Disconnect) hands L1 back, reaps `cicaalive`, switches the DSP
   audio off and opens the plugin page when the hand-back is done.

All L1 exits go through one idempotent hand-back: L1 disabled with neutral colour adjustments,
the capture unit bound back, the menu alpha restored. This is what keeps the reversing camera
working after AA.

### Focus events and visibility

- A focus loss while AA is shown hides AA at the next tick (about 250 ms), not inside the
  focus handler: doing it inside OPTION's `setActiveApp` made the HMI refuse the show list
  and left a black screen.
- A focus return, or the AA page's visibility event (component `AA_SCREEN`, event 11,
  parameter 23), resumes the display even if no focus event arrives (seen after a phone call).
- A focus loss followed by the camera view within 3 s counts as the camera's; AA comes back
  after it.

### Camera guard

The reversing camera / PDC view is detected when the active application is 11..13 or when
HmiMain blocks L1 by showing cid 28. Then:

- L1 is handed back and the menu alpha is restored;
- HmiMain re-applies **its own** display list (never `{256}` alone, which would drop the
  camera's cid 28);
- page events are held back while the view is on screen and for 2 s after it;
- when the view is gone, AA takes L1 again and its page is opened if needed. If the user
  switched to another application during the view, AA stays hidden.

The guard needs a per-build row of addresses and passes its own code checks; without a row it
falls back to L1-blocked detection and `{256}`. Issue 47 (zoomed camera, missing side menus)
and issue 31 (CIC stuck in the menu after reverse) are the reason for it.

## GPS

The plugin registers `vehicle.location` (RHMI model 230) and activates the update on Connect.
The value is `"lat,lon"` in CIC units (2^32 = 360 degrees), about 1 Hz; `"0,0"` after boot is
ignored. It is passed as `CICAA_IN_LOCATION`; `libcicaa` sends it as a location sensor event
only once video runs. `gps.txt` with `off` disables it.

## Autoconnect

Off by default. When `autoconnect.on` exists, the aux thread watches USB with the policy in
[usb-aa.md](usb-aa.md#autoconnect): boot gate, stable candidate, cool-down, and a pause after
two automatic sessions that showed no picture. The plugin's Connect button always overrides.

## Logging

`logs.on` turns on `logs/plugin.log` (plugin), `logs/cicaa.log` (`libcicaa`),
`logs/cicaalive.log` (video/DSP), `aadsp.log` (audio) and `l1*.log` (display). The log writer
is asynchronous and nothing is written while logging is off. The installer copies the logs to
`AALOGS/<n>/` on the stick before it changes anything.

## Related documents

- [Architecture](architecture.md) · [Audio](audio.md) · [Video and DSP](video-dsp.md)
- [USB and Android Auto](usb-aa.md) · [Installer](installer.md)
