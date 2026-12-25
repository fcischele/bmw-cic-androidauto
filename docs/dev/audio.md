# Audio

Android Auto audio has three parts: media (music, navigation, assistant), speech (the
Assistant's own replies and prompts) and system sounds (beeps, key clicks). The car
microphone is the input side. Phone calls never go through AA; they stay on the car's
Bluetooth HFP link.

## The two media modes

The plugin's **AA Audio** button selects how AA media is played. It is read at every service
discovery, so a change takes effect at the next **Connect** (the plugin disconnects when the
button is pressed).

| Mode | File on the HDD | What happens |
|---|---|---|
| **AA Audio** (default) | none | Media channel 4 is announced and sent over USB as PCM; `aadsp` plays it on the CIC's music DSP (`dra300`) |
| **BT Audio** | `/mnt/hbdebug/aap/btaudio.on` | Channel 4 is **not** announced; the phone plays music over Bluetooth A2DP and the CIC keeps its own source and keys |

Speech (channel 5), system (channel 6) and the microphone input (channel 7) are announced in
both modes. A phone that finds no audio sink at all can end the session with "No audio
playback service".

## Channels and rings

`libcicaa.so` requests PCM S16LE, no AAC:

| AA channel | Content | Shared ring |
|---|---|---|
| 4 | media, 48 kHz stereo | `/cicaa_audio` ring 0 |
| 5 | speech, 16 kHz mono | `/cicaa_audio` ring 1 |
| 6 | system, 16 kHz mono | `/cicaa_audio` ring 2 |
| 7 | microphone input, 16 kHz mono | not a ring; `libcicaa` sends it to the phone |

Each ring is 256 KiB, one producer (`libcicaa`) and one reader. `wpos` is a monotonic byte
counter, so the producer never blocks: it overwrites and the reader notices that it fell
behind. `gen` bumps on every `AV_START`, so a new session never replays old audio.

On a host test build the same code writes `aa_audio_<ch>.pcm` files instead of using shared
memory.

## AA Audio path (default)

The plugin spawns `aadsp ring 3` (or `1` on the fallback path) once the AA picture is up.
`aadsp`:

1. attaches to ring 0 and starts at the current write position;
2. pulls media PCM at the decoder's rate, mixes the system sounds from ring 2 into it (16 kHz
   mono linearly upsampled to 48 kHz, saturated), and sends silence when the phone is idle so
   the decoder keeps running;
3. keeps a small target buffer (see `dra300_ms.txt`, 60..1000 ms, default 600) and trims
   slowly rather than jumping; it never stops the decoder for an underrun;
4. reads the ring with a fixed nominal rate of 48015 frames/s (the CIC clock plus about
   312 ppm) and corrects against the actual buffer level.

If speech is routed through the voice connection (`0x58`), the plugin starts the writer with
the extra argument `mix-voice`, so AA speech (ring 1) is mixed into the music stream too.

### Taking the decoder to the speakers

The writer alone is not audible: the CIC audio manager must connect a source to the decoder.
The preferred path is the **AUX-in connection `0x80`** with **`dra300` decoder 3**.

- `aadsp aux dec2` finds the AUX-in source name `"AUX1"` in `CicHighEceUsaSecond`'s heap and
  overwrites it with `"DEC2"` (same length). Decoder index 2 is decoder 3, which no CIC
  player uses. The addresses are saved in `/dev/shmem/aap.aux`, so a later `aux1` can put
  `AUX1` back.
- `aadsp aux probe` only counts the name bodies and changes nothing.
- The scan touches only private writable heap after the `Second` image, because that process
  is watchdog supervised.
- Exit codes: 0 ok, 2 usage, 3 no `CicHighEceUsaSecond`, 4 no `AUX1`, 5 too many matches,
  6 I/O error, 7 state file does not match memory.

Fallback when `dec2` fails: connection **`0x9A`** (`eSRC_ES_HDD_1`) with **decoder 1**. It is
audible, but that path is shared with the CIC's own HDD player. The plugin logs which path it
uses; a missing `aadsp` also selects the fallback.

Per AA session the order matters:

1. `aadsp aux dec2` (a separate process; it may take seconds and never runs on the HMI
   thread);
2. `aadsp ring <decoder>`;
3. about 1.5 s later, the connection (`0x80` or `0x9A`);
4. at session end, the connection is removed, the writer gets `SIGTERM`, and `aux1` restores
   the AUX-in name.

A session is only connected while the AA picture is visible, no voice connection is active,
the writer is alive and the connection is still `0x80` (checked with a 2.5 s age limit). A
stalled decoder (no buffer returned for 2 s, twice in a row) drops
`/dev/shmem/aadra_stall`, and the plugin rebuilds the connection. This was needed because
after an Assistant reply the music DSP sometimes stopped consuming, and restarting only the
decoder did not recover it.

## Speech and the microphone

`libcicaa` plays AA speech itself on the CIC's `FABNavi` output (io-audio playback device 0,
16 kHz mono), and captures the car microphone from `FACBMIC` (capture device 0).

| Connection | Meaning |
|---|---|
| `0x2E` | microphone -> SDS (the car microphone to the CIC) |
| `0x58` | `eSRC_NAV_AUTO` -> speakers, the navigation prompt route used for AA speech |
| `0x31` | `eSRC_SDS` + `FABSDS`: only reaches the speakers with BMW voice control (SVS); not used |

Speech mode is decided in every session-loop pass and reported to the plugin:

- `want = 1`: microphone open (Assistant listening);
- `want = 2`: AA voice / prompt playing (the answer wins over the post-microphone hold);
- `want = 0`: neither.

`FABNavi` is written **only** while the plugin reports connection `0x58` granted, through
`cicaa_voice_connection()`. Writing it before the CIC built `0x58` was the suspected cause of
a CIC reset during a navigation prompt. Meanwhile the PCM waits in ring 1.

Microphone details:

- `FACBMIC` stays open while AA is visible, so the first opener wins against the car's own
  voice service.
- Four voices are captured. The default speech voice is index 1 (BMW's `FACBMIC,2`). While
  the microphone connection is up, `libcicaa` compares peaks; once one voice clearly carries
  speech it becomes the microphone voice and is saved as `"N auto"` in `mic_voice.txt`. A
  hand-written `mic_voice.txt` fixes the voice and disables detection.
- Capture is mono, converted to 16 kHz, packetized to 1024-byte AA frames (32 ms) and sent
  with at most two unacknowledged packets. After an ack stall the newest 150 ms are kept.
- `MICDBG` log lines report the peak and mean of all four voices once per second while the
  microphone is in use, so a missing route (all zeros) is visible.

The voice button on the steering wheel starts the Assistant; the plugin asks for the
microphone before the phone opens channel 7, which is why `0x2E` can be requested early.

## Audio outside AA

Phone calls and BT Audio music use the car's normal Bluetooth path and are not touched. The
plugin's `btaudio.on` only stops announcing AA media; everything else stays as it is.

## Testing switches

| File | Content |
|---|---|
| `dra300_ms.txt` | music buffer in ms, 60..1000 (default 600) |
| `mic_voice.txt` | `0`..`3` for a fixed `FACBMIC` voice, or `N auto` for the last detected one |

`aadsp tone <decoder> <beeps> <seconds>` is a manual test mode (beeps, then a 660 Hz tone) and
`aadsp aux probe` inspects the AUX-in name without changing it. Both are diagnostic only.

## See also

- [Architecture](architecture.md) · [Plugin and HMI](plugin-hmi.md) · [Testing](testing.md)
