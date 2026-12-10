# Architecture and integration contracts

This is the **secure** target defined by `secure_soc.core`. The same SoC RTL retains a separate `SECURE_BOOT=0` target with the original writable/executable bring-up RAM. The final simulation and `secure_arty_top` both select `SECURE_BOOT=1`; never ship `prototype_arty_top` as the secure design.

## Hardware and address map

Ibex exposes separate instruction and data request/grant/response interfaces. The SoC accepts one outstanding request per port. Normal RAM/ROM reads and simple MMIO accesses respond after clocked staging; an invalid access returns an error rather than aliasing a memory address. The existing NTT MMIO bridge preserves its request/response and byte-enable handling. There is no DMA or other RAM writer. The 100 MHz board input drives an MMCM and BUFG to obtain 25 MHz; reset is released only after configuration end-of-startup, clock lock and reset synchronization.

| Address | Resource | Behavior |
| --- | --- | --- |
| `0x00000000–0x0000ffff` | Boot ROM, 64 KiB | Instruction and read-only data; reset entry `0x80`; configured by `boot.mem`. |
| `0x20000000–0x2003ffff` | RAM, 256 KiB | NX on reset. The first 64 KiB is the image capacity; only the committed image bytes become executable, and those bytes then reject writes. |
| `0x20010000` | Record handoff | 32-bit length and up to 256 plaintext bytes; cleared at startup. |
| `0x20011000–0x2003ffff` | Firmware scratch and stack | Non-executable, stack top at the exclusive end `0x20040000`. |
| `0x80000000` | GPIO | Four LEDs. `0010` is payload success; `1111` is reject/failure. |
| `0x80001000`, `0x80001004` | UART TX and status | 115200 8N1, status bit 0 is busy. |
| `0x80002000–0x80002fff` | NTT | Existing control, share input/output, status and zeroize registers. |
| `0x80003000` | SPI command | Full-word write with a 24-bit flash address starts a `0x03` read of four bytes. |
| `0x80003004`, `0x80003008` | SPI status and data | Bit 0 busy; result packs the first flash byte in bits `[7:0]`. |
| `0x80004000` | Boot commit/status | Read bit 0 for state; one allowed full-word write of an aligned length `4..65536`. |

The SPI reader sends a single-lane command/address at 6.25 MHz, uses `STARTUPE2` for the dedicated flash clock, and primes the clock with chip select high after reset. It cannot erase or program flash. The instruction gate and write protection compare the accepted request address against the one-shot length; reset invalidates that permission even when RAM retains bytes. While locked, boot can write the candidate but cannot fetch it. After signature/record verification firmware commits, fences, and transfers control to the start of the same RAM copy. Boot ROM itself remains available for traps.

## Verified firmware format

The image starts at flash `0x800000`. All integer fields are unsigned and little-endian. The 56-byte manifest is exactly what both signers sign; no optional algorithm metadata or pointers are parsed from flash.

| Offset | Field |
| --- | --- |
| `0` | 4-byte magic `QCB1` |
| `4` | Format version `1` |
| `8` | Profile `3` (require ECDSA and ML-DSA; checked against ROM policy) |
| `12` | Image version, must be at least the ROM's floor `2` |
| `16` | Padded image byte length, a multiple of 4 in `4..65536` |
| `20` | Reserved, must be zero |
| `24` | 32-byte SHA-256 digest of the full padded image |
| `56` | 64-byte ECDSA signature: raw big-endian `r || s`; SHA-256 of the manifest |
| `120` | 2420-byte pure ML-DSA-44 detached signature of the manifest, empty context |
| `2540` | Padded RV32 image, entry point fixed at `0x20000000` |

Both keys are built into the ROM, never taken from the package. The board NTT driver uploads 256-coefficient polynomials and reads the two output shares, reassembles coefficients and applies inverse scaling where needed. Only the polynomial transforms cross the accelerator boundary; the ML-DSA parser, SHAKE, pointwise arithmetic, and signature decision stay in C. Mode 2 exercises both transform directions. It does not claim side-channel resistance: for public-data verification the existing driver sets the second input share to zero.

## Authenticated storage format

At flash `0x820000`, the boot firmware expects one record: `QCR1`, format `1`, record ID `1`, nonzero sequence, ciphertext length `1..256`, then a 16-byte big-endian AES initial counter. The first four numbers are little-endian 32-bit fields after the magic. The 36-byte header is followed by exactly `length` ciphertext bytes. The full 32-byte HMAC tag starts at `align4(36 + length)`; alignment bytes are not interpreted and are outside the MAC. The tag covers the exact **header and ciphertext**, including the record ID, sequence, length and counter. It uses a different key from AES. The boot code verifies it on the bounded RAM copy, then decrypts into the handoff buffer only on success. It publishes the length last. The demo requires that record for handoff, so a failed record leaves execution locked and the handoff buffer cleared.

## Trust boundary

- The demonstrator protects against modified **data slots**, assuming a trusted bitstream, correct hardware, a valid ROM and the specified flash interface. It does not authenticate the FPGA bitstream itself.
- Verified code runs in machine mode. The execute/write guard freezes precisely the loaded image; it is not a general filesystem, privilege boundary, debug authorization mechanism, or key vault.
- The fixed ROM version floor rejects old version numbers below it. Replays at/above the floor and valid old storage records are not generally prevented. There is no writable persistent version state.
- The AES/MAC keys and sample record are public demo material. Production deployments need private provisioning, distinct per-key AES counter ranges across resets, persistent replay policy, protected configuration, and a separate assessment for side channels, fault injection, and hardware DRC/timing.
