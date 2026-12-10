# FPGA USB-UART protocol, version NTT1

The PC sends binary bytes over the Arty A7's built-in USB-UART. No terminal text
commands are implemented. Settings are **115200 baud, 8 data bits, no parity,
one stop bit, no flow control**. Each byte's data bits travel least significant
bit first. Multibyte address/data fields are little-endian.

The bridge talks to the unchanged register interface in [MMIO.md](MMIO.md).
Only one owner and one outstanding command are supported. Receive the complete
reply before sending the next request. There is no packet queue or automatic
retry. An output-share1 read consumes data, so retrying a lost response could
consume the next coefficient.

## Requests: exactly 9 bytes

| Byte | Meaning |
| --- | --- |
| 0 | Start marker `A5` |
| 1 | Opcode `01` READ, `02` WRITE, or `03` PING |
| 2 | Register byte-offset bits 7:0 |
| 3 | Register byte-offset bits 15:8; bits 15:12 must be zero |
| 4..7 | Unsigned 32-bit data, least significant byte first |
| 8 | XOR of bytes 0..7, including the start marker |

READ requires data=0. WRITE uses full 32-bit strobes. PING requires both
address=0 and data=0 and performs no MMIO access. The bridge validates complete
packets before producing a single MMIO request pulse. An address may contain
`A5` within the packet; it is ordinary data once collection has started.

An unaligned/read-only/unavailable MMIO access is a valid packet that receives
MMIO error status 02. Bad checksum/opcode/reserved address bits or invalid
READ/PING fields receive packet error 01 without executing MMIO.

## Responses: exactly 7 bytes

| Byte | Meaning |
| --- | --- |
| 0 | Start marker `5A` |
| 1 | `00` success; `01` packet invalid; `02` MMIO rejected |
| 2..5 | Unsigned 32-bit result, least significant byte first |
| 6 | XOR of bytes 0..5 |

Successful READ returns the register contents. Successful WRITE returns zero.
PING returns the integer **`0x4E545431`**. That spells NTT1 when written most
significant byte first; its actual little-endian wire bytes are `31 54 54 4E`.
Error replies return zero data. XOR detects some transmission errors; it is
not a CRC, authentication, encryption, or cryptographic integrity mechanism.

## Exact examples

```text
PING request:       A5 03 00 00 00 00 00 00 A6
PING response:      5A 00 31 54 54 4E 25
READ STATUS:        A5 01 04 00 00 00 00 00 A0
WRITE ZEROIZE:      A5 02 00 00 04 00 00 00 A3
successful write:   5A 00 00 00 00 00 5A
MMIO error reply:   5A 02 00 00 00 00 58
```

## One transform

1. PING to confirm the expected bridge identity.
2. WRITE CONTROL(0x00)=4 to ZEROIZE; poll STATUS bit2 until input-ready and
   verify there is no fault/pending share.
3. Repeat 256 times: WRITE INPUT_SHARE0(0x08), then INPUT_SHARE1(0x0C).
4. Check STATUS bit1; WRITE CONTROL=1 for forward or 3 for inverse.
5. Poll STATUS bit3 (output-valid) and bit4 (sticky completion).
6. Repeat 256 times: READ OUTPUT_SHARE0(0x10), then OUTPUT_SHARE1(0x14).
   The latter read pops one coefficient pair. STATUS bit7 marks the last pair.
7. After the final pair the core scrubs itself. Wait for STATUS bit2 before
   loading again.

All shares must be canonical `0..8380416`. Forward and inverse operate on
each share independently. The host recombines only for public test checks.

## Timeout and recovery

A gap of approximately **20 ms between received packet bytes** discards an
incomplete packet and latches LD3. It executes no MMIO request and sends no
reply. A bad UART stop bit also discards a partial packet. Unexpected input
while responding is dropped and latches LD3. Host software should send the
entire nine-byte packet in one write.

The bridge bounds its MMIO response wait to 32 clocks. The integrated MMIO
responds normally in one clock; this defensive timeout returns status02. It
does not give permission to retry a modifying operation.

The Python client's default reply timeout is three seconds. It accepts
fragmented serial reads, verifies the response checksum and marker, and stops
on desynchronization. It never automatically retries a command. After a
communication failure the simplest recovery is to close the client, press
the board's RESET button, and restart. A software recovery can leave the line
idle for at least 20 ms, flush stale incoming bytes, reconnect, PING, then
ZEROIZE. This deliberately abandons the previous polynomial.

Host-only packet/driver tests are under `fpga/host/tests`. Real pin-level serial
tests are in `fpga/tb`; real-board coefficient comparison uses `--self-test`.
These are different forms of evidence and must not be conflated.
