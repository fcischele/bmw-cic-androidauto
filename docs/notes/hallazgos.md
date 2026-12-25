# Contributor findings

> Historical working note, translated from Spanish. Sections marked *(PR #4)* came from a
> research branch and may not match the current code. In particular:
>
> * Section 6 describes the old default (BT Audio). The current default is **AA Audio over
>   USB**; BT Audio is opt-in through `/mnt/hbdebug/aap/btaudio.on`.
> * Several items in section 7 (microphone, AA voice, steering-wheel voice button) were
>   implemented in later releases; check [docs/dev](../dev/) for current behavior.
>
> More background: [arquitectura.md](arquitectura.md).

Data gathered in the car and in firmware by the project's contributors (Z4 E89 tester,
Cars Done with the E60 LCI, F30 port, E9x LCI with C16A). In brackets, the commit.
Sections marked *(PR #4)* are on the `contrib-z4-patches` branch, not yet merged into
`main`.

## 1. GPS / CIC position → phone  [96327af] *(PR #4)*
- The CIC computes position by dead reckoning (wheel speed + gyroscope):
  stable in tunnels and parking garages where the phone's GPS fails.
- Obtained via RHMI: in `AAPlugin.xml` → `<raDataRequestModel id="230" modelType="vehicle.location"/>`
  (provider `CLocationProvider` in HmiMain 9283417A).
- Other models available in the same list: `vehicle.speed`, `vehicle.acceleration`,
  `vehicle.mileage_in_km`, `vehicle.tankrange`, `mmi.units`.
- Handler registered in create; `activateDataUpdate` on Connect (like Today/PIM apps).
- Value: wide string `"lat,lon"` in CIC units (2^32 = 360°), ~1 Hz. `"0,0"` after
  boot = ignore.
- Symbols via dlsym: `PluginApp::addDataUpdateHandler/activateDataUpdate`, `Parcel::readWString`,
  `BasicString<unsigned short>`; if even one is missing the feature is disabled.
- libcicaa: announces the LOCATION sensor (1); input `CICAA_IN_LOCATION (9)` → SensorEvent LocationData
  {ts, lat_e7, lon_e7, accuracy 10 m}, only while video is active. Conversion: `e7 = (raw * 1.8e9) >> 31`.

## 2. Steering-wheel / panel skip keys → phone  [80580c9] *(PR #4)*
- HmiMain exports the key proxy classes by name. Entry 8 of the vtable (handler) is patched in
  `CPxyControlElementsMFL::CSearchSwitch1` (steering wheel) and `CPxyCECenterStack::CPushButtonSkip`
  (panel `|<< >>|`).
- Only one writable vtable word changes (no code). Calls the original first.
- State from getter: 1/2 pressed, 0 released, each state arrives twice. Steering wheel 1 = next,
  panel 1 = previous.
- Sends KEYCODE_MEDIA_NEXT (87)/PREVIOUS (88). Hook in Connect (not create → no boot loop),
  verified against 12 bytes of the getter; `aap_destroy()` restores it.

## 3. DM642 DSP (dvd_dm642.bin) *(PR #4)*
- Base: see [arquitectura.md](arquitectura.md#dsp-reverse-engineering-notes).
- **1 MiB ring** of elementary stream [7124786]: a NAL crossing the wrap is decoded badly
  (freeze/artifacts, AVP_EVENT_ERROR every 1–2 min). Fix: if a frame ends in the last 60 KB,
  add a filler NAL (type 12) that passes 4 KB past the boundary. Exact padding to the
  boundary was not enough.
- **Skip counter after a late frame** [5820c50]: third patch at file 0x09ba68 / DSP 0x81f1bd34:
  `stw A0,*A3` (0x000c0275) → NOP with parallel bit (0x00000001). AA only sends frames when the
  image changes → before, it froze (logs "skip frame" with 39).
- **Clock drift** [55e0b25]: DSP displays on its clock, phone delivers faster → +~1 ms/s of
  delay (≈1 s, freeze at ~20 min). Shifting PTS does not help. Solution: vlead 50 ms (150/300 worse),
  one "fresh start" at 2.5 s, watchdog with DSP message 0xe7 type 1 (on-screen PTS at offset 20,
  45 kHz): if >350 ms for 2 s → resync (at most every 30 s); IDR requested when the DSP emptied the queue.
  Result ~190 ms, never >~350 ms.
- After DSP error: new DSP session [07f8f04].

## 4. Geometry / resolution
- 720 px = maximum width the DM642 DVD decoder outputs (800 → 80 columns missing; full 800
  needs more DSP patches → line noise) [b1ecf77].
- Z4 *(PR #4)*: 800x480 stream, margins w80/h120 → AA area 720x360 top-left; geometry
  (0,0,720,360) → (256,0,960,480) (4:3 scale for a 1280x480 screen).
- **Geometry hold**: after StartVideo the DVD service resets the rects to its PAL window (several times);
  the plugin reapplies them every tick (~250 ms). Fade-in: alpha 0 until 4 stable ticks (max 12 / ~3 s).
- E60 LCI [a4543f8]: scaler accepts up to ~600 px width. Full screen without distortion:
  `video.txt` = `200 256 96` (area 600x224), `geom.txt` = `100 128 600 224 0 0 1280 480`.
  `video.txt` = `margin_w margin_h [dpi]` (default 160 160 140). `driver.txt` = `right` for RHD.

## 5. Supported HmiMain firmwares (profiles)
- 9283417A (C1A, E9x) – base code addresses.
- Rev 58135 `B1107-501-1121A Build 11` (E60, CI63F1 9273157A / ZB 9273159): text −0x120..−0xfe4 per
  region, data/vtables −0x116c [3e34983].
- Rev 76617 `CIC_L6_1107 B1107-501-1123S Build 46` (F30): text +0xa0/+0xbc/+0x3fc/+0x408 per region,
  data/vtables +0x7dc; 54 addresses, 2 SigFix [ef34a1b, d210413].
- C16A `CIC_L6_1103_Release B1103-500-1048A Build 43`, Rev 50823 (E9x LCI, SHA256 `0195a336…`): another
  software version, not a simple shift: text −0x6d64..−0x295d8 by blocks, data/vtables
  −0x406dc..−0x40c70; 58 addresses, 3 SigFix (2 by literals, 1 by the role function `0x08d6ebbc`,
  whose code is different). Mapped by hand: `hmi_profile.py` does not find the changed function.
  Car-tested with the 1.0 binary patched with these addresses; the skip-key addresses
  and the source build have not been tested.
- Unknown firmware → touches nothing ("Different HmiMain").
- **How to get HmiMain**: it is not a file in the CIC; it lives in the 2nd boot image
  (`memifs2 -o 0x00740000` in `/etc/starter.cfg`). Read-only raw copy: `cp /dev/fs0 /fs/usb0/fs0.img`
  (NEVER write to /dev/fs0*). Then `tools/dev/hmi_profile.py --extract fs0.img HmiMain` and
  `tools/dev/hmi_profile.py HmiMain --name ...` (47 fingerprints, checks vtables by C++ type name).
- Alternative HmiMains run from `/mnt/hbuser` (`-ro=/mnt/hbuser/f30/ro`) and only read manifests from
  their `ro/Plugins` → installer copies there too [85c39d2].

## 6. Audio / session *(PR #4)*
- Old default **BT Audio**: media channel ch4 was not announced → music over A2DP; C4 connection
  released after showing video. AA Audio uses 0xC4 (IBA audio) outside source management, narrow
  volume window; there is no other connection label for DSP audio without disk [bafabeb].
- Without a NIGHT_DATA sensor (it forced "day"); waits 30 s for the phone (not 120) [c7706d3].
- Loss of focus (MENU, PDC, OPTION) → video resumes by itself; `live_video_ready()` only waits for SPS/PPS;
  IDR from cicaalive answered in `input_drain()` (<100 ms) [c922f44].

## 7. Microphone, AA voice and voice button (E9x LCI, C16A software)
None of this section was implemented in this repo's code when these notes were written. They are
data from an E9x LCI with C16A software, tested in the car with a separate module loaded in
HmiMain (built outside this repo with GCC for SH4). Addresses marked *C16A* belong to that HmiMain
(`B1103-500-1048A Build 43`); the others are the 9283417A addresses already used by the plugin.

### io-audio devices
- Capture 0 `FACBMIC` (`/dev/snd/FACBMIC`): car microphone, 4 voices; the voice is in **voice 2**
  (BMW voice recognition config: `Inp_1 = PAL,FACBMIC,2,…`). Without an active voice audio connection
  it only delivers zeros.
- Playback 1 `FABSDS`: output for the BMW voice-dialog prompts (`AmxPrompting_1`).

### Audio connection 0x31
- The same call with which the plugin requests `0xC4` (`0x08b9d308` on `cm+0x6c8`; release:
  `0x08b9d460` on `cm+0x760`) with id **`0x31`** connects the microphone to FACBMIC and makes
  FABSDS audible. It is the connection requested by the BMW voice control
  (`CSpeechActivationFilter::onISpeechDialogStatus`, together with `0x2C`, which was not investigated).
- `0x31` displaces `0xC4`: music goes silent, just like with BMW voice control.
- Requested right after `0xC4` at image start → `0xC4` rejected and no picture. It must be
  requested only when the phone opens the microphone.
- Releasing `0x31` does **not** bring `0xC4` back by itself: it must be requested again.
- With `0x31` active, the BMW voice service (`scp`) opens FACBMIC; whoever opens first keeps the
  audio. Solution: open capture when the AA picture is shown and keep it open.
- Calls run only on the HMI thread, through the ProcUnit executor (like the IBA steps).
  `PluginApp::post()` from the AA session thread hung the HMI.

### Microphone: AA protocol channel 7
1. Assistant opens → channel 0 `VOICE_SESSION_REQUEST` (0x0011).
2. Channel 7 `0x8005` with open = 1 (field 1) and max_unacked = 2 (field 4) → respond `0x8006` with
   `08 00 10 00` (session 0, status 0 = OK; status 1 = rejected).
3. Send a `0x0000` every 32 ms: 8-byte timestamp (µs, big endian) + 1024 bytes PCM
   (16 kHz, mono, S16LE). The phone acknowledges each packet with `0x8004`.
4. Channel 7 `0x8005` with open = 0 → end. The Assistant's response arrives on channel 5.
- Capture used: `snd_pcm_open(card 0, dev 0, capture)`, 16 kHz, 4 voices, S16LE, fragment 2048;
  only voice 2 is sent from each frame.

### AA voice (channel 5): Assistant responses
- With the DSP in AAC mode, `cicaalive` only passes channel 4, so channel 5 never plays
  (issue #12, point 2).
- It works to play it on FABSDS while `0x31` is active: `snd_pcm_open(card 0, dev 1, playback)`,
  16 kHz mono S16LE, fragment 1024, max 12 fragments, reading channel 1 of `/cicaa_audio`.
- Channel 5 arrives faster than real time and with AV start/stop per phrase. It needed:
  0.35 s prebuffer; not stopping on AV stop but when everything has been played (and
  `playback_drain` before closing); keeping `0x31` for about 4 s after closing the microphone, so the
  response does not wait for the connection change; keeping the read position between phrases, so
  old voice is not repeated.
- Navigation prompts use the same channel; they were not explicitly tested.

### Steering-wheel voice button (PTT) → Assistant
- Proxy `CPxyControlElementsMFL::CPTTButton1` (symbol `_ZTVN22CPxyControlElementsMFL11CPTTButton1E`);
  the handler is at symbol + 32, the same entry as the skip keys in section 2.
  *C16A*: vtable `0x091cc9c8`, handler `0x08b7b4e8`.
- Here calling the original first does not work: it would start BMW voice control. For a status
  message (`*(u8*)(msg+8) == 12`) it does the same as the handler, `valid(this,0)` →
  `decode(msg, this+124, 3)` → `valid(this,1)`, but **without** notifying the listeners
  (`notify(this+80, this)` and `notify(this+112, this)`). Value at `this+124`: 1 = pressed, 0 = released.
  *C16A*: valid `0x08cf17c0`, notify `0x08b2e528`, decode `0x08b7ba78`.
- Each press reaches **3 instances** of the proxy: send the key only on the first value change.
- KEYCODE_SEARCH (84), down and up back-to-back, opens the Assistant. Only while the AA picture is visible;
  outside it, the original handler is called and BMW voice control works as usual.

### Unsolved
- Volume button (press): does not reach any HMI proxy (24 proxies probed with the AA picture
  visible), so it is not useful as play/pause. Muting is done by the audio system without going through the HMI.
- PDC: `sensors.PDCStatus` and `driving.gear` as `raDataRequestModel` are registered, but data never
  arrives; via CDS (`cdsAddPropertyChangedEventHandler`, `cdsGetPropertyAsync`) nothing responds to a
  local plugin either.
