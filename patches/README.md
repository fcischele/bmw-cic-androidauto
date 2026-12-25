# Patches

Patches applied by the build to third-party sources. The original sources are never
modified in place; `tools/build/build.py` copies them to the build directory and applies
the matching patches.

## mbed TLS 3.6.7 (`mbedtls-*.patch`)

Applied to a copy of `third_party/mbedtls` (mbed TLS 3.6.7 submodule).

| Patch | Purpose |
|---|---|
| `mbedtls-3.6.7-x509-utc-offset.patch` | Supports the legacy head-unit certificate `UTCTime` with an explicit numeric timezone (`CICAA_X509_UTC_OFFSET`), without relying on `time_t`/`mktime` |
| `mbedtls-gcm-aligned.patch` | SH4 little-endian GCM: keeps the accumulator in four native registers, reads aligned `H` rows by value and tolerates unaligned/aliased input and output |

## libavc e67b0aa (`libavc-*.patch`)

Patches for the H.264 decoder sources used when the DSP decoder blob is built from source.
They reduce memory/buffering for the DM642 DSP and adjust single-core parsing behavior.

| Patch | Purpose |
|---|---|
| `libavc-e67b0aa-aa-limits.patch` | Limits SPS/PPS counts to 4 and updates error masks for the DSP build |
| `libavc-e67b0aa-bitstream-cap.patch` | Caps the pre-SPS bitstream buffer and the access-unit buffer for the DSP |
| `libavc-e67b0aa-cavlc-window.patch` | Uses one lookahead window for CAVLC `coeff_token`/`run_before` parsing, mapping `CLZ` to `LMBD` on C64x |
| `libavc-e67b0aa-no-film-grain-sei.patch` | Skips film-grain SEI parsing |
| `libavc-e67b0aa-no-fmt-conv.patch` | Adds `aavc_no_fmt_conv` so the DSP path can skip format conversion and read the decoded picture directly |
| `libavc-e67b0aa-row-buffers-reset.patch` | Resets per-row parse buffers after each parsed macroblock group |
| `libavc-e67b0aa-row-buffers-utils.patch` | Sizes single-core parse buffers for a few MB rows instead of a whole frame |
| `libavc-e67b0aa-small-fgc-tables-common.patch` | Shrinks the film-grain SEI interval table in `common/ih264_defs.h` |
| `libavc-e67b0aa-small-fgc-tables.patch` | Same table size reduction in `decoder/ivd.h` |
| `libavc-e67b0aa-yield-hook.patch` | Adds `aavc_yield_fn`, called between MB rows so the host can send the previous picture over PCI |

See [Building from source](../docs/guide/building.md) and [DSP decoder](../src/c64avc/README.md)
for how the decoder is built and packaged.
