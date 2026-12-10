# FPGA wrapper implementation notes

The production top is `ntt_fpga_top`. Its ports are `clk100_i`, `reset_ni`,
`uart_rx_i`, `uart_tx_o`, and `led_o[3:0]`. `reset_ni` connects to the Arty A7
red RESET signal. The constraints file provides the package pins.

`ntt_fpga_clock_reset` uses the Artix-7 `MMCME2_BASE` and `BUFG` primitives:
100 MHz oscillator, multiplier 10, VCO 1000 MHz, output divide 40, fabric clock
25 MHz. `release_q[2:0]` asserts reset asynchronously on external reset or loss
of MMCM lock and releases it after three fabric clock edges. The core then
performs its normal 256-cycle memory scrub. No clock is divided in fabric logic.

`ntt_uart_rx` and `ntt_uart_tx` implement 115200 baud, eight data bits, no parity,
one stop bit, least significant bit first. At 25 MHz the rounded divisor is
217, giving approximately 115207.37 baud (+0.0064%). RX uses the two-flop
`rx_meta_q`/`rx_sync_q` synchronizer and samples each data bit near its center.
It checks the stop bit and waits for a high line after a break. These UART
modules require a clock/baud ratio of at least eight clocks per bit.

`ntt_uart_bridge` contains the UARTs and the existing `ntt_mmio`. It produces
one MMIO request pulse per accepted read/write packet and captures the registered
response. It does not change the arithmetic RTL. A complete request is nine
bytes; the response is seven. Byte order and status values are documented in the
host protocol guide. PING returns the integer `0x4e545431` (`NTT1`).

The host must wait for the full response before sending another packet. There
is no command queue, transaction sequence number, or automatic retry. A 20 ms
gap between received bytes discards an incomplete request. A framing error
also discards the partial packet. These cases latch the error LED and return
no response. A complete invalid packet returns status 1. An MMIO rejection
returns status 2. Error responses contain zero data. Unexpected bytes while
sending a response are discarded and latch the error LED. The defensive MMIO
response bound is 32 fabric clocks; the actual integrated MMIO responds in one.

After a serial timeout, leave the line idle for at least 20 ms, discard stale
host receive bytes, and use PING followed by ZEROIZE to establish a fresh
transaction. Do not retry a write or consuming output read automatically: its
response may have been lost after the operation executed. ZEROIZE deliberately
discards an in-progress polynomial. Physical reset also restores the parser.

| LED | Meaning |
| --- | --- |
| LD0 | 1 Hz heartbeat: 0.5 seconds on, 0.5 seconds off |
| LD1 | A successful PING or MMIO request has occurred since reset |
| LD2 | A successful STATUS read observed the core's sticky DONE bit; stays lit after draining results and clears on accepted START/ZEROIZE or reset |
| LD3 | Sticky serial framing, partial-packet timeout, invalid packet, MMIO rejection, or unexpected incoming traffic during a response; clears on successful ZEROIZE or reset |

LD2 is an observation of the STATUS register, not a separate direct core tap.
The host polling sequence reads STATUS and therefore updates it normally.
LD1 remains lit across ZEROIZE because the link has already been exercised.

## Verification sources

- `tb_ntt_uart_bridge.sv` uses independent pin-level UART send/receive tasks and
  the real MMIO/core. It checks every coefficient of both lanes for a forward
  ramp/random pair and an inverse ramp/random pair against the generated
  independent evaluation/interpolation vectors. It also checks checksum and
  field rejection, PING, illegal MMIO, exact request counts, repeated reads,
  partial-packet timeout, framing errors, ZEROIZE, and reset recovery. UART
  timing is accelerated to 16 clocks/bit in this long test.
- `tb_ntt_uart_phy.sv` checks the production 25 MHz / 115200 UART divisor,
  differing host baud timing, stop errors, and reset.
- `tb_ntt_fpga_clock_reset.sv` checks clock/reset wiring with explicitly
  simplified simulation-only primitive models. It does not validate physical
  MMCM behavior, implementation timing, or a bitstream.

Synthesis, placement/routing, timing reports, and real-board tests are separate
checks. A passing RTL simulation does not establish any of those results. UART
and MMIO serialize both shares through ordinary unprotected wires and registers;
use public test polynomials for this demonstration.
