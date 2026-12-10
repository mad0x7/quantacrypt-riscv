# Follow one transform through the implementation

Read this with the named source files open. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md)
describes the complete project; [FPGA_LEARNING_GUIDE.md](FPGA_LEARNING_GUIDE.md)
explains the mathematics and FPGA concepts in greater depth. This walkthrough
connects those ideas to the actual symbols and control flow in the source.

## 1. Begin with the software algorithm

Open [tools/reference_model.py](../tools/reference_model.py).

- `Q`, `N`, `ROOT`, and `INV_N` define the field and transform.
- `bitrev8()` reverses the eight bits of a twiddle/output index.
- `ZETAS` contains `ROOT^BitRev8(k) mod Q`.
- `ntt()` implements the forward butterfly stages.
- `intt()` implements the inverse stages and normalization.
- `ntt_direct()` evaluates the polynomial directly at each prescribed root.
- `intt_direct()` reconstructs coefficients through independent interpolation.
- `negacyclic_schoolbook()` checks polynomial products without using an NTT.

The Python butterfly model is easy to read because it uses loops and `% Q`.
In hardware, the controller implements the loops over multiple clock edges,
while fixed-width arithmetic implements the modular operations.

For one forward butterfly, identify these quantities:

```text
u = a[j]
v = a[j + length]
t = zeta * v mod q
a[j]          = u + t mod q
a[j + length] = u - t mod q
```

For inverse mode, the sum becomes the first result; the difference is
multiplied by the selected negative twiddle for the second result. All final
inverse coefficients are multiplied by `INV_N`.

`canonical()` normalizes Python values modulo q. The RTL interface requires
already-canonical unsigned shares and rejects invalid values. Keep that
interface difference in mind when preparing hardware inputs.

## 2. Read the field arithmetic package

Open [rtl/ntt_pkg.sv](../rtl/ntt_pkg.sv). The package is loaded before modules
that `import ntt_pkg::*`; this is why source order matters.

`add_mod(a,b)` forms a 24-bit sum of two 23-bit values, subtracts q, and chooses
the original or corrected result. Canonical operands make one correction
sufficient. `sub_mod(a,b)` forms the difference and adds q when subtraction
underflows. These functions are combinational circuits.

The product reducer uses:

```text
2^23 = 8191 mod q
x = low + high * 2^23
x mod q = (low + high * 8191) mod q
high * 8191 = (high << 13) - high
```

`fold_first()` reduces a 46-bit input into a 36-bit intermediate.
`fold_second()` produces a 27-bit intermediate. `fold_final()` folds again
and applies one final conditional subtraction. The widths cover the full
46-bit input range, including the boundary tests used by the verification
suite.

**What to look for:** temporary widths, the high/low bit slices, and the
conditional correction. The fixed number of folds makes the circuit's
operation count independent of the operand value.

## 3. Follow the modular multiplier pipeline

Open [rtl/ntt_modmul.sv](../rtl/ntt_modmul.sv).

| Registered stage | State holding the data | Computation |
| --- | --- | --- |
| 1 | `product_q` | `a_i * b_i` |
| 2 | `fold1_q` | First modular fold |
| 3 | `fold2_q` | Second modular fold |
| 4 | `result_o` | Final fold and correction |

`valid_q` advances alongside the data. `out_valid_o = valid_q[3]` identifies
a valid result. When a stage has no valid input, its data register is assigned
zero. Reset and `clear_i` clear both validity and arithmetic state.

All nonblocking assignments in the `always_ff` block read the register values
from before the current edge. Consequently, stage 2 uses the previous product,
and stage 3 uses the previous first fold. This is how separate pipeline stages
operate in parallel rather than collapsing into one long combinational path.

The multiplier can accept a valid operand pair every clock. The surrounding
controller currently uses it once per butterfly and waits for that result
before beginning the next butterfly.

## 4. Understand the twiddle ROM

Open [rtl/ntt_twiddle_rom.sv](../rtl/ntt_twiddle_rom.sv) and
[tools/generate_vectors.py](../tools/generate_vectors.py).

The ROM is a combinational `case` table indexed by `index_i`. It returns the
public constant `zeta_o`. `rom_source()` derives the entries from the Python
twiddle sequence. Entry zero is defined but unused by the transform schedule.

Twiddle selection and data ordering form part of the numerical contract.
Forward stage lengths decrease from 128 to 1; inverse lengths increase from
1 to 128. The same twiddle is used for all butterflies within a block, and
the controller changes the twiddle index when the block finishes.

The generator also produces independent expected-result vectors. Its random
fixtures use reproducible test seeds; they do not supply cryptographic masks
for deployment.

## 5. Read the streaming core in three passes

Open [rtl/ntt_accelerator.sv](../rtl/ntt_accelerator.sv).

### Pass A: storage and datapath

`mem0` and `mem1` each hold 256 coefficients for one share. `a0_q`, `b0_q`,
`a1_q`, and `b1_q` hold the current butterfly operands. `u_mul0` and `u_mul1`
have separate arithmetic pipeline state. `u_twiddle` supplies public constants
to both lanes.

The assignments to `factor`, `mul_a0`, and `mul_a1` select the multiplier inputs:

- Forward butterfly: multiply the second operand by the forward twiddle.
- Inverse butterfly: multiply the modular difference by the negative twiddle.
- Normalization: multiply a coefficient by `N_INV`.

The core applies the same public schedule to both lanes without recombining
their data.

### Pass B: streaming contract

`in_ready_o` permits loading during `S_INPUT`. A pair is accepted on a rising
edge with `in_valid_i && in_ready_o`. `io_index_q` counts accepted pairs.
After coefficient 255, the controller enters `S_READY`.

`start_ready_o` signals that a full polynomial is present. An accepted
`start_i` captures `inverse_i` into `inverse_q`, initializes the transform
indices, and starts computation.

In `S_OUTPUT`, `out_valid_o` stays high. The current pair and `out_last_o`
remain stable until the caller asserts `out_ready_i`. Consumption clears the
current memory locations and advances `io_index_q`.

`busy_o` includes computation and scrubbing. Readiness signals indicate
whether a particular input, START, or output transaction is legal. `done_o`
is a completion pulse; output validity persists until the results are drained.

### Pass C: controller states

| State | Action | Usual next state |
| --- | --- | --- |
| `S_SCRUB` | Clear one address in each share array per clock | `S_INPUT`, or `S_FAULT` after a fault scrub |
| `S_INPUT` | Accept canonical coefficient pairs | `S_READY` after 256 pairs |
| `S_READY` | Wait for accepted START | `S_READ` |
| `S_READ` | Register the current butterfly/normalization operands | `S_ISSUE` |
| `S_ISSUE` | Present one valid input to both multipliers | `S_WAIT` |
| `S_WAIT` | Wait for both results, write memory, update loop indices | `S_READ` or `S_OUTPUT` |
| `S_OUTPUT` | Hold and drain 256 result pairs | `S_SCRUB` |
| `S_FAULT` | Hold the fault until reset/ZEROIZE | `S_SCRUB` on recovery |

`len_q` represents the current butterfly length. `start_q` identifies the
block start, `j_q` the butterfly's first address, and `k_q` the twiddle index.
`second_index = j_q + len_q`; `next_block` determines whether to advance to
another block or another stage. `scale_q` selects the inverse normalization
pass after the inverse butterfly stages.

### One butterfly's clocks

Take the accepted START edge as edge 0 for the first butterfly:

| Edge | Controller/pipeline event |
| --- | --- |
| 1 | `S_READ` samples the operands |
| 2 | `S_ISSUE` launches the multiplication; product stage registers |
| 3 | First fold registers while the controller waits |
| 4 | Second fold registers |
| 5 | Final modular result and its valid bit register |
| 6 | Controller observes the registered valid result and writes butterfly outputs |

Each lane executes 1,024 butterflies, giving `1024 * 6 = 6144` clocks.
Inverse normalization adds `256 * 6 = 1536`, giving 7,680 total. Load gaps,
output stalls, and scrubbing occur outside this computation count.

### Cleanup and failures

`zeroize_i` has priority over normal operations. It clears transient control
and operands, suppresses streaming transfers, and restarts the scrub. Reset
also enters scrubbing. An accepted noncanonical core input sets `error_o`,
scrubs memory, and enters a sticky fault. Reset or ZEROIZE restores operation.

Keep the clock running for the complete scrub. These operations clear digital
state inside the component; callers manage any copies already held outside it.

## 6. Follow one register transaction

Open [rtl/ntt_mmio.sv](../rtl/ntt_mmio.sv) beside [MMIO.md](MMIO.md).

The `always_comb` block decodes the request before its sampling edge.
`request_rdata` and `request_error` describe the response; control flags such
as `stage_input`, `in_valid`, and `out_ready` describe its permitted side effect.
The `always_ff` block registers `rsp_valid_o`, `rdata_o`, and `error_o`.
Every edge with `req_i=1` is a request, so holding it high repeats an operation.

An input-share0 write stores `staged_share0` and sets `input_pending`.
An input-share1 write supplies the second share, commits the pair to the core,
then clears staging. Output-share0 reads set `output_share0_seen`; the following
output-share1 read consumes the pair. Repeated share0 reads are permitted and
do not consume output.

`done_sticky` makes the core's short DONE pulse visible to a polling caller.
`protocol_error_sticky` records rejected requests. It is distinct from the
core's own fault flag. Invalid ranges, directions, strobes, addresses, or
access order produce error responses without performing the rejected operation.

The wrapper is a generic synchronous register interface. An Ibex SoC must
adapt its particular bus handshake and error behavior to this contract.

## 7. Connect the core to the board and PC

Open these files together:

- [ntt_fpga_clock_reset.sv](../fpga/rtl/ntt_fpga_clock_reset.sv): `MMCME2_BASE`
  and `BUFG` derive 25 MHz from 100 MHz. `release_q` holds reset until three
  fabric edges after lock and asserts it asynchronously on reset/lock loss.
- [ntt_fpga_top.sv](../fpga/rtl/ntt_fpga_top.sv): instantiates clock/reset and
  the bridge, and generates the one-second heartbeat.
- [ntt_uart_rx.sv](../fpga/rtl/ntt_uart_rx.sv): synchronizes the RX input,
  samples near bit centers, checks the stop bit, and handles a sustained break.
- [ntt_uart_tx.sv](../fpga/rtl/ntt_uart_tx.sv): registers an 8N1 frame and
  selects each bit for serial transmission.
- [ntt_uart_bridge.sv](../fpga/rtl/ntt_uart_bridge.sv): collects a nine-byte
  request, validates its fields/XOR, pulses one MMIO request, and sends a
  seven-byte response.

The bridge's `IDLE` and `COLLECT` states receive a packet. `BUS_WAIT` captures
the registered MMIO response. `SEND` and `TX_DRAIN` transmit the complete reply
before accepting the next command. The RX packet-gap timeout abandons an
incomplete packet without executing MMIO. PING returns the `NTT1` identity.

Use [FPGA_UART_PROTOCOL.md](FPGA_UART_PROTOCOL.md) for exact bytes and
[RTL_NOTES.md](../fpga/RTL_NOTES.md) for LED behavior. The XDC maps the top's
logical ports to the selected board's pins and defines timing requirements.

## 8. Read the client and future CPU driver

Open [fpga/host/ntt_fpga.py](../fpga/host/ntt_fpga.py).

`encode_request()` and `decode_response()` implement the wire format.
`NTTDevice.command()` sends one request, accumulates possibly fragmented
serial reads, checks the reply, and bounds the wait. Transport failures mark
the connection desynchronized; modifying/consuming operations are not
automatically retried.

`NTTDevice.transform()` validates inputs, ZEROIZEs, writes 256 pairs, waits for
START-ready, issues forward/inverse START, waits for output, reads 256 pairs,
and waits for post-output cleanup. `check_transform()` compares both returned
shares and their reconstruction against independent direct oracles.
`self_test()` exercises impulse, shared ramp, and random forward/inverse data.

[sw/ntt_accelerator.h](../sw/ntt_accelerator.h) provides equivalent register
constants and a bounded C polling example. It still needs a valid physical
base address, SoC-specific device ordering/barriers, and CPU/bus error handling.
The upstream Dilithium `invntt_tomont()` adds a Montgomery factor; replacing
that call with this inverse requires the scaling conversion explained in README.

## 9. Connect implementation choices to evidence

The arithmetic tests stress widths, reduction boundaries, pipeline bubbles,
and clearing. Core tests compare independent transform vectors and individual
share outputs, fixed control traces, handshakes, and erasure/recovery. MMIO
and UART tests stress exactly-once requests, access order, malformed traffic,
and error recovery.

See [VERIFICATION.md](VERIFICATION.md) and [FPGA_READINESS.md](FPGA_READINESS.md)
for recorded passes. The clock test uses simplified primitive models and
checks wiring/reset logic; Vivado implementation and the physical board test
establish clock/resource/hardware results.

Exercises: trace the first butterfly's two addresses; identify the edge that
commits input share1; trace a stalled output; explain an early START rejection;
identify every register cleared by ZEROIZE; compare a forward block transition
with an inverse stage transition. Then explain the complete path from the
PC's JSON input to the core's memories and back to the reference comparison.
