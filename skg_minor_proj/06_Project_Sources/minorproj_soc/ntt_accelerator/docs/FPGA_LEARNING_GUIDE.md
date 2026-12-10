# Understanding and running the NTT accelerator on an FPGA

This guide explains the hardware, the FPGA build process, and how to interpret
the results. The prepared target is the **Digilent Arty A7-100T**, using Vivado
and a USB-UART connection to a PC. Follow [FPGA_QUICKSTART.md](FPGA_QUICKSTART.md)
for the commands and the lab checklist, then use this guide to understand each
step. The board-specific flow is described in
[BUILD_NOTES.md](../fpga/BUILD_NOTES.md), and the new serial hardware is described
in [RTL_NOTES.md](../fpga/RTL_NOTES.md).

The accelerator performs a 256-coefficient forward or inverse NTT for ML-DSA.
The PC sends input coefficients and checks output coefficients; the FPGA
performs the transform. This demonstration is a useful milestone toward the
project's Ibex system. An Ibex processor is not needed to demonstrate the NTT
datapath through this UART interface.

## 1. What must exist before an FPGA can run the design?

SystemVerilog source describes a circuit. It needs a complete surrounding
system before it can interact with a physical board.

| Requirement | Why it is needed | Where it fits here |
| --- | --- | --- |
| Synthesizable arithmetic and controller | Define the transform hardware | `rtl/ntt_pkg.sv`, `ntt_modmul.sv`, `ntt_twiddle_rom.sv`, `ntt_accelerator.sv` |
| A usable interface | Load inputs, choose the operation, and read results | `rtl/ntt_mmio.sv` |
| Board top module | Connect the circuit to clock, reset, UART, and LEDs | `fpga/rtl/ntt_fpga_top.sv` |
| Clock and reset circuitry | Give the circuit a valid clock and controlled startup | `fpga/rtl/ntt_fpga_clock_reset.sv` |
| UART transport | Convert PC bytes into register operations | UART modules under `fpga/rtl/` |
| Correct FPGA device selection | Synthesis and implementation must target the fitted device | Arty A7-100T device selection in the build flow |
| Pin and timing constraints | Connect logical signals to pins and define timing requirements | Board XDC under `fpga/constraints/` |
| Simulation and reference tests | Find arithmetic and protocol errors before hardware use | `tb/`, `fpga/tb/`, `tests/`, and Python tools |
| Vivado build flow | Turn the circuit into a device configuration | Tcl and PowerShell files under `fpga/scripts/` |
| JTAG connection and cable driver | Transfer the configuration into the FPGA | Board USB programming connection and Vivado Hardware Manager |
| PC test program and serial driver | Exercise the programmed circuit and check its answers | Host utility described in the quickstart |
| Hardware evidence | Establish what the actual board did | Saved reports, bitstream identity, and host verification output |

The existing C header is useful for a later processor-connected system. It is
not a substitute for an FPGA top module, and it does not by itself create an
Ibex system.

## 2. Where each part runs

```text
PC                                                        Arty A7-100T
-------------------------------                           ----------------------
Python test vector/reference
       |
Python host utility
       | serial bytes through USB
       +-----------------------------------------------> USB-UART bridge chip
                                                               | RX pin
                                                          UART receiver
                                                               |
                                                          packet decoder
                                                               |
                                                          ntt_mmio
                                                               |
                                                       ntt_accelerator
                                                         /          \
                                                    share 0       share 1
                                                    memory        memory
                                                    multiplier    multiplier
                                                         \          /
                                                          separate outputs
                                                               |
                                                       response encoder
                                                               |
Python result comparison <---------------------------- UART transmitter

Vivado -- JTAG over USB ------------------------------> FPGA configuration

Board 100 MHz oscillator --> MMCM --> 25 MHz system clock
Board RESET + MMCM lock -------> reset synchronization --> hardware reset
```

The board's USB bridge is a separate chip; USB packets do not enter the NTT
core. On the FPGA side, the interface uses ordinary UART RX and TX signals.
Programming over JTAG and sending transform data over UART are different jobs,
even when the board carries both through the same USB connector.

Python, the reference model, and the testbench are not loaded into this FPGA
configuration. The synthesizable hardware is loaded. In a future Ibex system,
firmware would run on a processor implemented inside the FPGA, and its program
memory would be another part of the design.

## 3. What the NTT computes

The polynomial is represented by 256 coefficients:

```text
a(X) = a[0] + a[1]X + ... + a[255]X^255
q    = 8,380,417
```

Every coefficient used at the hardware boundary is an unsigned integer from
`0` through `8,380,416`. Arithmetic wraps modulo `q`. For example, the signed
coefficient `-1` must be represented as `8,380,416` before it enters the
hardware. Sending a negative Python integer's two's-complement representation
as a 32-bit register value does not perform this conversion.

The NTT changes the representation of the polynomial so that polynomial
multiplication can be computed using independent products in the transform
domain. For the negacyclic polynomial ring used here:

```text
c(X) = a(X)b(X) mod (X^256 + 1, q)

A = NTT(a)
B = NTT(b)
C[i] = A[i] * B[i] mod q       for each i
c = INTT(C)
```

The accelerator exposes forward NTT and normalized inverse NTT. Pointwise
multiplication is not a separate accelerator command. A test can do that
middle step in software to check the complete mathematical composition.

### Ordering is part of correctness

The forward input uses natural coefficient order. Its output position `i`
is the polynomial evaluated at:

```text
1753^(2 * BitRev8(i) + 1) mod q
```

`BitRev8` reverses the eight bits of an index: `BitRev8(0)=0`,
`BitRev8(1)=128`, and `BitRev8(2)=64`. The first three evaluation exponents
are therefore 1, 257, and 129. Do not sort the outputs or add an extra bit
reversal before passing them to this inverse transform.

The twiddle ROM contains:

```text
zeta[k] = 1753^BitRev8(k) mod q, k = 1..255
```

The inverse uses the reverse negative-twiddle sequence and finishes with
multiplication by `256^-1 mod q = 8,347,681`.

### One real butterfly, step by step

A forward butterfly combines two values `u` and `v` with a public twiddle `z`:

```text
t = z * v mod q
first  = u + t mod q
second = u - t mod q
```

At the first forward stage, the first pair is at coefficient indices 0 and
128, and `z = 4,808,194`. Suppose this share's values are `u=3` and `v=5`:

```text
z*v             = 24,040,970
t               = 24,040,970 - 2*8,380,417 = 7,280,136
first           = 3 + 7,280,136             = 7,280,139
second          = 3 - 7,280,136 + 8,380,417 = 1,100,284
```

Both outputs are canonical residues. This is one butterfly inside the
transform; it is not the final NTT of the polynomial. The core repeats this
operation across eight stages, reducing butterfly separation from 128 to 1.
Each stage has 128 butterflies, giving `8 * 128 = 1,024` butterflies per lane.

### Why two shares are present

Each coefficient has two inputs satisfying:

```text
a[i] = (share0[i] + share1[i]) mod q
```

The NTT is linear, so transforming the shares separately preserves this
relationship:

```text
NTT(share0 + share1) = NTT(share0) + NTT(share1) mod q
```

The core has separate memories and multiplier instances for the two lanes.
For a simple public-vector demo, `share0=a` and `share1=0` is valid. To test
both datapaths, choose a public reproducible share vector `r`, and use
`share0=r`, `share1=(a-r) mod q`. Check each output share independently as
well as their recombination. Deterministic test shares are test data; they
are not a source of deployment masking randomness.

## 4. Reading the existing RTL

Read these files in this order:

| File | Main idea to understand |
| --- | --- |
| `rtl/ntt_pkg.sv` | Canonical modular addition/subtraction and the fixed reduction functions |
| `rtl/ntt_modmul.sv` | Registered multiplication and reduction pipeline |
| `rtl/ntt_twiddle_rom.sv` | A lookup of public constants from the transform definition |
| `rtl/ntt_accelerator.sv` | Memories, handshakes, controller, addresses, and transform scheduling |
| `rtl/ntt_mmio.sv` | The rules that turn register operations into streaming operations |
| `fpga/rtl/` | Board clock/reset and the UART transport around those existing blocks |

### Registers, combinational logic, and nonblocking assignments

An `always_ff @(posedge clk_i ...)` block describes state updated on clock
edges. The `<=` assignments are nonblocking: right-hand sides use the values
from before that edge, and state updates become visible after the edge.
Several assignments inside that block do not act like sequential Python
statements updating a variable immediately.

`assign` and `always_comb` describe combinational logic. An expression such as
`a_i * b_i` requests a hardware multiplication circuit; it does not call a
software multiplication routine at runtime. The synthesis tool decides how to
map that circuit into available FPGA resources.

### Why modular reduction has fixed stages

A 23-bit by 23-bit product needs 46 bits. The field has the useful property:

```text
2^23 = 8,388,608 = q + 8,191
```

Write a number as `low + high * 2^23`. Modulo `q`, it has the same value as
`low + high * 8191`. Also, `8191 * high = (high << 13) - high`, so each fold
can use shifts, additions, and subtraction.

The multiplier pipeline registers the full product, the first fold, the
second fold, and the final correction. The widths decrease through 46, 36,
27, and 23 bits. The implementation uses a fixed number of folds and a
conditional subtraction rather than a data-dependent subtraction loop.
Input bounds and intermediate widths are essential: truncating an
intermediate value to save bits without proving its range can change the
result.

### The controller's lifecycle

| State | Meaning |
| --- | --- |
| `S_SCRUB` | Clear one location per cycle in both memories; keep input unavailable |
| `S_INPUT` | Accept 256 valid input share pairs, allowing gaps between them |
| `S_READY` | The polynomial is loaded; wait for an accepted START |
| `S_READ` | Register the current butterfly operands from memory |
| `S_ISSUE` | Submit the product to both share multipliers |
| `S_WAIT` | Wait for the pipeline result, write results, and advance public loop counters |
| `S_OUTPUT` | Offer coefficient pairs; hold a pair stable until accepted |
| `S_FAULT` | Wait for reset or ZEROIZE after an invalid core input has been scrubbed |

For inverse mode, the controller follows the butterfly stages with 256
normalization operations, each multiplying by `N_INV`.

On the streaming interface, a transfer occurs only on a rising edge where
both `valid` and `ready` are high. The producer must hold its offered data
until acceptance. The core holds output data and `out_last_o` stable if the
consumer pauses. A one-cycle `done_o` pulse means results have become
available; it does not mean the consumer has read them.

Reset starts a 256-cycle scrub. Draining the last output also starts a
256-cycle scrub. ZEROIZE suppresses external data handshakes immediately and
restarts scrubbing. Keep the clock running through the whole scrub. Holding
ZEROIZE high continuously restarts it, so it must be released for scrubbing
to finish.

`busy_o` is high during scrub and computation. It is low while waiting for
input, START, or output consumption. Therefore, `busy=0` alone does not tell
you which operation is legal. Inspect the corresponding ready/valid signal.

## 5. From streaming signals to registers

The UART transport talks to `ntt_mmio`, a small synchronous register
interface. The complete access rules are in [MMIO.md](MMIO.md).

| Byte offset | Register | Role |
| --- | --- | --- |
| `0x00` | CONTROL | `1` starts forward; `3` starts inverse; `4` requests ZEROIZE |
| `0x04` | STATUS | Reports input/start readiness, output validity, busy, completion, and errors |
| `0x08` | INPUT_SHARE0 | Stage the next coefficient's first share |
| `0x0C` | INPUT_SHARE1 | Commit both shares and advance to the next input coefficient |
| `0x10` | OUTPUT_SHARE0 | Read the current first share |
| `0x14` | OUTPUT_SHARE1 | Read the second share and consume the pair |

A complete operation follows this order:

1. Request ZEROIZE and wait for input ready.
2. Write share 0, then share 1, for each of the 256 coefficients.
3. Confirm START ready and write the desired START command.
4. Wait for output valid.
5. Read share 0, then share 1, for each of the 256 output coefficients.
6. Check completion/errors and wait for post-output scrub to finish before
   beginning another polynomial.

The order is significant. Reading output share 1 consumes a pair; reading
share 0 alone does not. Writing the next share 0 before committing the
previous share 1 would overwrite staging state, so the wrapper rejects it.
Rejected register accesses return an error and set a sticky protocol-error
status bit. ZEROIZE or reset clears that status.

The MMIO request is sampled once for every rising edge with `req_i=1`.
Holding it high for three cycles creates three accesses. A bridge must
generate one request per intended register operation and collect its
registered response. This is especially important for consuming output
reads. The interface is bus-neutral; it does not implement AXI, APB, or the
complete Ibex bus protocol.

## 6. Understanding the serial link

The prepared transport uses **115200 baud, 8 data bits, no parity, and one
stop bit**. Idle is high. A byte is transmitted as one low start bit, eight
data bits least-significant-bit first, and one high stop bit. Therefore a
byte occupies ten bit times, about 86.8 microseconds at 115200 baud.

The FPGA samples an asynchronous RX signal through synchronizer flip-flops,
then samples near each bit's center. The synchronizer reduces the chance
that an asynchronous transition propagates metastability into the parser.
It does not by itself decode bytes or provide error correction.

The byte parser recognizes a framed register command, validates its opcode,
address, data fields, and XOR checksum, then performs the register access.
A response returns the access status and read value. PING provides an
identity check that does not require loading a polynomial. See the protocol
details in [RTL_NOTES.md](../fpga/RTL_NOTES.md) and the host documentation in
the quickstart.

Only one command is outstanding at a time: send a complete request, then
wait for its complete response. This avoids needing a queue or matching
several responses to several requests. Send the request as one byte string;
typing it manually in a terminal can trigger the inter-byte timeout.

The checksum catches many transmission errors, but an XOR checksum is not
cryptographic authentication or a guarantee that every corruption will be
detected. Framing errors or a long gap inside a partial packet discard that
packet. A host timeout after an operation is ambiguous: the FPGA may have
executed the operation even if its response was lost. Do not blindly resend
an input write or an output-consuming read. Recover the link and restart
the polynomial using the documented recovery procedure.

### What the LEDs tell you

| LED | Meaning in this demo |
| --- | --- |
| LED0 | Heartbeat, approximately 0.5 seconds on and 0.5 seconds off |
| LED1 | A successful PING or MMIO command has been seen since reset |
| LED2 | Completion was observed through a successful STATUS read; cleared by an accepted START, ZEROIZE, or reset |
| LED3 | A UART, packet, or MMIO error has been latched; cleared by successful ZEROIZE or reset |

The heartbeat confirms activity in the board clock/reset path. The
completion LED is a convenience indication based on status reads, not an
independent check of the NTT result. A coefficient comparison in the host
test establishes whether a requested public test transform returned the
expected values.

## 7. Clock, reset, and pin constraints

### Why the top module uses a clock manager

The board supplies a 100 MHz clock. The prepared design uses an MMCM with a
1,000 MHz internal VCO and an output divide of 40 to produce a 25 MHz system
clock. A global clock buffer distributes that clock through dedicated
clocking resources.

The 25 MHz period is 40 ns. This is the initial build target, chosen to give
the current memory/mux structure generous timing margin. A chosen frequency
becomes an implemented timing result only after place-and-route reports
show that the design meets it. It is not a measured maximum frequency.

The clock module holds the fabric in reset while the MMCM is not locked.
The external active-low reset and loss of lock assert reset asynchronously;
the fabric reset is released through three flip-flops on the system clock.
This provides immediate reset assertion and coordinated release after the
clock is running. It also gives the core time to enter its own scrub
sequence. A reset synchronizer is not a general switch debouncer.

Avoid creating a slower clock by toggling an ordinary logic register and
using that signal as a clock for a large part of the design. A clock enable
can slow state updates while keeping one clock domain; a clock manager and
global buffer are appropriate when a separate clock frequency is needed.

### What an XDC file means

An XDC is a set of constraints, not executable FPGA datapath logic:

- `PACKAGE_PIN` selects the physical device pin for a top-level port.
- `IOSTANDARD` selects the electrical interface expected on that pin.
- `create_clock` describes the board clock's period to static timing
  analysis. It does not create an oscillator.
- Generated-clock relationships describe derived clocks. Vivado understands
  supported clock primitives, but the generated clocks still need to be
  visible and correct in its clock reports.
- Timing exceptions identify paths that do not obey an ordinary synchronous
  launch/capture relationship, such as the asynchronous input to the first
  UART synchronizer stage.

Use the supplied constraints for the Arty A7-100T and the named top ports.
Port names are exact identifiers, including capitalization and vector
indices. A pin copied from a different board may be valid on the FPGA
package but connected to a completely different circuit.

UART names are directional: FPGA RX receives the USB bridge's transmitted
data, and FPGA TX drives the bridge's receive input. Be careful when reading
schematic labels that describe the direction from the USB chip's viewpoint.

### Why exceptions must be narrow

The external UART bitstream has no synchronous timing relationship with
the FPGA clock, so the path into the first synchronizer stage is treated
specially. The path from the first synchronizer flip-flop to the next one
must still be timed. Reset assertion is asynchronous, while its synchronized
release is implemented deliberately.

Setting a false path over the entire design can make negative slack
disappear without making the hardware correct. Inspect the actual exception
scope and the unconstrained-path report. Asynchronous external interfaces
may have documented exceptions; unexplained unconstrained internal register
paths are a build problem.

## 8. What Vivado does with the files

### Step A: read and elaborate

Vivado parses the SystemVerilog, resolves parameters and packages, finds the
selected top, and expands instantiated modules into a hierarchy. The package
must be read before modules importing it. A missing module, wrong file type,
or wrong top selection is often discovered here.

`ntt_fpga_top` is the physical board top for this demo. Selecting the raw
streaming core as top would expose dozens of coefficient/control pins at
the board boundary and omit the UART/clock/reset wrapper.

Testbenches contain stimulus, checks, simulation delays, and simulation
system tasks. They belong in simulation sources. They are not part of the
board synthesis source list. Simulation-only clock-primitive models also
must not replace real Xilinx primitives during synthesis.

### Step B: synthesize

Synthesis turns the elaborated design into a netlist of logic, registers,
memories, arithmetic resources, and clock resources for the selected FPGA.
It also optimizes that netlist. Unused logic can disappear; a source-level
array is not a guarantee of a physical RAM block.

After synthesis, inspect:

- The hierarchy and whether the intended core, two lanes, and UART wrapper
  are present.
- Errors and warnings about unsupported constructs, unresolved modules,
  inferred latches, trimming, and clock inference.
- Resource counts by hierarchy and inferred memories/multipliers.
- Whether I/O ports match the supplied constraints.

Synthesis success alone does not establish that the circuit fits after
routing or meets the requested clock period.

### Step C: optimize, place, and route

Optimization adjusts the netlist. Placement selects physical locations for
cells. Routing chooses actual wires and switches between those cells.
Timing-driven optimization may replicate, rearrange, or otherwise change
logic to meet constraints. Wire delay becomes much more concrete after
routing, so post-route timing is the result used for the programming gate.

### Step D: review static timing and design-rule checks

Static timing analysis checks the delay of timing paths against the clock
relationships and constraints. It is not an exhaustive simulation of input
vectors.

| Report item | Meaning |
| --- | --- |
| Setup slack / WNS | Margin for data arriving before a capturing clock edge; negative worst setup slack is a violation |
| Hold slack / WHS | Margin for data remaining stable after a capturing clock edge; negative worst hold slack is a violation |
| TNS | Aggregate negative setup slack across failing endpoints; helps show how widespread a setup problem is |
| Failing endpoints | How many timing endpoints violate the specified requirement |
| Unconstrained paths | Paths for which the tool lacks a required timing constraint or clock relationship |
| Clock summary | Which clocks exist, their periods, and their relationships |
| DRC | Design-rule checks such as invalid clocking, missing I/O standards, or unconstrained pins |

Review both setup and hold. Lowering the clock frequency can help some setup
problems; it does not automatically repair hold violations. A path's start
point, end point, logic depth, and routing delay tell you what actually needs
attention. Fix the reason for a critical DRC instead of lowering its
severity merely to permit bitstream generation.

### Step E: generate the bitstream

Vivado writes the device configuration only after the build's required
checks pass. The bitstream configures LUT functions, routing, memories,
clocking resources, and other device settings. A `.bit` file is not an
executable program interpreted by an operating system on the FPGA.

Preserve the build logs and timing/utilization reports with the bitstream.
After an RTL or constraint change, build again. Programming a previously
generated bitstream does not test the edited source files.

### Step F: program over JTAG

Hardware Manager or the provided programming flow discovers the connected
device and transfers the bitstream. Device selection matters when several
boards or devices are visible. Check that the detected part matches the
intended A7-100T configuration.

This demo programs the FPGA's volatile configuration through JTAG. Removing
power loses that configuration; power cycling may load a different image
already stored in the board's flash. Reprogram the prepared bitstream before
comparing results after a power cycle. Making the demo boot from flash is a
separate operation.

### Step G: verify on the actual board

First confirm the heartbeat and PING identity, then perform a public-vector
transform and compare every output coefficient. Follow that with inverse
and nontrivial shared-input checks. Keep the host output as evidence.

An FPGA programming-success message establishes that the configuration was
transferred. It does not establish correct arithmetic, correct UART wiring,
or correct host ordering. Each layer needs its own observation.

## 9. Resources: what to look for in the synthesized circuit

| Resource | What it provides | Likely uses in this design |
| --- | --- | --- |
| LUT | Small configurable Boolean function | Modular arithmetic, control decoding, ROM logic, and muxes |
| Flip-flop | A stored bit updated by a clock | Pipeline, counters, control, and possibly coefficient storage |
| DSP48E1 | Dedicated arithmetic hardware | Some or all of the 23-by-23-bit products |
| Block RAM | Dense memory with specific synchronous port behavior | Available on the FPGA, but not guaranteed by these arrays |
| Distributed RAM | Memory constructed from suitable LUT resources | A possible mapping when access patterns permit it |
| MMCM / BUFG | Clock generation and global distribution | 100 MHz to 25 MHz clock path |

There are `2 * 256 * 23 = 11,776` coefficient-storage bits in the two source
arrays. That is a logical capacity calculation, not a resource-utilization
prediction. The implementation also needs addressing, selection, control,
arithmetic, and transport logic.

Each share memory can receive two butterfly writes and has an asynchronous
streaming output read. These access patterns make ordinary block-RAM
inference unlikely. Vivado may use registers and a substantial read/write
multiplexer network. Large muxes can create timing pressure even when the
number of stored bits appears small.

A DSP48E1 has a 25-by-18-bit multiplier shape. A 23-by-23-bit multiply does
not directly match a single such multiplication port pair. Vivado may
decompose it, combine DSPs and fabric, or use fabric according to its
optimization decisions. Asynchronous reset on pipeline state can also
affect whether registers are packed into dedicated arithmetic resources.
Read the synthesized utilization report; do not infer an exact DSP count
from the two RTL multiplier instances.

A later performance revision could redesign memory accesses for explicit
synchronous RAM ports and pipeline the associated reads/writes. That changes
the controller schedule and needs renewed correctness and timing tests.
Adding a RAM attribute alone does not create ports that the memory primitive
does not support.

## 10. Latency, throughput, and honest performance measurements

The current verified controller schedule is six clocks per butterfly per
lane. Both share lanes run together, so having two shares does not double
the transform's computation cycle count.

| Operation | Computation/scrub cycles | Time at a successfully implemented 25 MHz |
| --- | ---: | ---: |
| Forward NTT, accepted START to DONE | 6,144 | 245.76 microseconds |
| Inverse NTT including normalization | 7,680 | 307.20 microseconds |
| One full memory scrub | 256 | 10.24 microseconds |

These times are conversions of cycle counts at the intended clock. They
exclude coefficient loading, result draining, UART overhead, host scheduling,
and software reference calculations. A 40 ns system clock period produces
`6,144 * 40 ns = 245.76 us` for the forward computation.

The four-stage modular multiplier can accept an input each cycle. The current
controller waits for one butterfly to complete before starting the next.
Therefore the multiplier's possible initiation rate is not the accelerator's
achieved butterfly rate.

### Why the first UART demonstration feels slower

One register operation uses nine request bytes and seven response bytes.
At 115200 baud with ten bits per byte:

```text
one register transaction's wire time = 16 * 10 / 115200
                                    = 1.3889 milliseconds
```

Loading 256 pairs uses 512 register writes. Draining 256 pairs uses 512
register reads. Those 1,024 transactions alone require about 1.422 seconds
of wire time, before status polls, commands, turnaround, USB/driver delays,
and host overhead. A full forward-and-inverse round trip performs this
transport twice.

That transfer overhead does not imply that the butterfly datapath is taking
seconds. Conversely, quoting only the 245.76-microsecond calculation does
not describe the end-to-end UART operation. Record both quantities and label
them accurately.

For a later speedup claim, compare equivalent operations and conventions:

1. Measure the software baseline on the intended Ibex system.
2. Measure hardware input transfer, START-to-DONE, and output transfer.
3. State the processor and accelerator clock rates.
4. Include any canonicalization or Montgomery conversion needed by the
   surrounding software.
5. Report repeated measurements and the conditions under which they were
   collected.

An ILA or a hardware cycle counter can measure the core interval directly.
Adding debug probes changes the implemented design and can affect timing.
Use public vectors when collecting waveforms.

## 11. Verification layers and what each proves

| Layer | What it checks | What still needs a later layer |
| --- | --- | --- |
| Python reference | Mathematical definitions and independent oracle agreement | Actual HDL implementation |
| Core RTL simulation | Arithmetic, scheduling, handshakes, shares, and scrub behavior | Board transport and physical implementation |
| MMIO simulation | Register ordering, rejection behavior, and control | UART byte handling and external pins |
| Serial simulation | Packet parsing, byte timing, bridge requests, and responses | Real USB bridge, board clocks, physical timing |
| Synthesis | Supported hardware and mapped resource structure | Routed timing and board behavior |
| Place-and-route/timing/DRC | Physical implementation satisfies specified constraints | Correctness of the constraints and real-board operation |
| Board result comparison | The programmed device returns correct results for tested cases | Exhaustive correctness or security certification |

A forward/inverse round trip is useful, but it can conceal a matching pair
of ordering or scaling errors. Compare the forward result directly against
an independent mathematical oracle and compare the inverse directly too.
The existing reference model includes direct evaluation/interpolation as
well as the butterfly algorithm for this reason.

Use at least zero, an impulse, a nontrivial ramp or seeded polynomial, and a
case where both shares are nonzero. Boundary values such as `q-1` expose
unsigned arithmetic and correction mistakes. Protocol tests should include
incomplete packets, invalid accesses, reset, and recovery in addition to
successful transforms.

See [VERIFICATION.md](VERIFICATION.md) and the saved run reports for the
existing regression record. The current quickstart/verification record is
the source of truth for checks actually run on the newly prepared FPGA
wrapper. This guide does not certify a Vivado run, timing closure, a generated
bitstream, or a board test merely because the supporting files exist.

## 12. A diagnostic workflow when something fails

Work from the first failing layer. Repeatedly rebuilding arithmetic will
not repair a missing COM-port driver, and changing the baud rate will not
repair a synthesis error.

| Symptom | First checks |
| --- | --- |
| Vivado command not found | Use the installed Vivado launcher/path documented in the quickstart; verify the process environment |
| Device part not available | Confirm Artix-7 device support is installed and the build selects the A7-100T part |
| Package/module not found | Check file order, SystemVerilog file type, complete source list, and selected top |
| Too many unconstrained ports | Check that the board top, rather than the raw core or a testbench, is selected |
| Pin constraint matches no ports | Compare top-level signal names exactly with the XDC |
| Setup timing fails | Inspect the worst routed path; identify memory mux, arithmetic, or routing bottlenecks before changing RTL or clock settings |
| Hold timing fails | Review clock relationships, routing, and exceptions; a lower frequency alone is not a general fix |
| JTAG device absent | Check power, USB data cable, programming connector, cable drivers, and hardware-server connection |
| Programming succeeds, heartbeat absent | Confirm the correct bitstream, external reset released, clock constraints, MMCM lock/reset path, and LED mapping |
| Heartbeat works, COM port absent | Inspect the USB serial driver and Windows Device Manager; a cable/driver issue can affect one USB function differently |
| COM port cannot open | Close other terminal/serial applications using it and select the actual board port |
| PING times out | Check port, 115200 8N1, programmed design identity, RX/TX pin direction, and reset state |
| PING works, command fails | Check opcode/fields/checksum, complete writes, and the expected MMIO state |
| Error LED remains on | Read the failure output; recover with successful ZEROIZE/reset, then restart the polynomial |
| Results shifted or duplicated | Check exactly 256 inputs and outputs, share order, consuming reads, and unintended retry/repeated requests |
| Results disagree by a scale factor | Check standard-residue versus Montgomery conventions and inverse normalization |
| Works once, then fails | Wait for the complete post-output scrub and restart with the proper state; check stale serial response bytes |

For a repeatable failure, save the full command, complete output, input
vector, first mismatching coefficient/index, expected/actual values, and the
bitstream identity. A statement such as “the output is wrong” loses the
information needed to distinguish transport, ordering, and arithmetic bugs.

## 13. How this becomes an Ibex accelerator later

The UART demo exercises the existing MMIO peripheral from a PC. The next
integration replaces that command source with an adapter for the selected
Ibex SoC's interconnect:

```text
Ibex load/store unit
        |
SoC interconnect and address decode
        |
bus-specific adapter
        |
ntt_mmio
        |
ntt_accelerator
```

The required work includes:

1. Choose the actual Ibex system and its peripheral bus protocol. Do not
   assume every Ibex-based project exposes the same interconnect.
2. Allocate an aligned peripheral address region without overlapping RAM,
   ROM, or other devices. The offsets in `MMIO.md` are not a physical base
   address.
3. Translate one accepted processor/bus access into exactly one MMIO
   request. Handle grants, response timing, errors, outstanding-access
   limits, byte strobes, and bus backpressure according to that bus.
4. Provide a compatible clock/reset domain or a proper clock-domain
   crossing. The current MMIO wrapper assumes synchronous signals.
5. Map the peripheral as uncached device memory, add ordering/barrier rules
   required by the platform, and serialize access among firmware contexts.
6. Compile firmware using `sw/ntt_accelerator.h` after adapting the base
   address and platform access rules. Define bounded timeout and bus-fault
   handling.
7. Run known-answer tests through real processor loads/stores, then measure
   the software baseline and complete offload path on the same platform.
8. Integrate with ML-DSA's transform conventions and verify the complete
   higher-level operation, including all required scale conversions.

### The Montgomery convention matters

This hardware uses ordinary canonical residues. Its inverse satisfies:

```text
INTT(NTT(a)) = a
```

The upstream Dilithium routine named `invntt_tomont()` instead includes the
Montgomery factor:

```text
R = 2^32 mod q = 4,193,792
invntt_tomont(A) = R * INTT(A) mod q
```

The upstream pointwise Montgomery multiply contributes `R^-1`. If you retain
that pointwise routine and replace `invntt_tomont()` with this hardware
inverse, multiply each hardware inverse result by `R mod q` to preserve the
software convention. Alternatively, use ordinary modular pointwise products
throughout a consistently standard-domain path. Replacing only the forward
transform needs canonicalization but not an extra Montgomery factor.

For shared linear scale conversion, apply the same public factor to each
share independently. This does not justify multiplying corresponding shares
of two secret-shared operands: that operation requires a different masked
multiplication construction.

## 14. What the demonstration does and does not establish about security

The digital design provides separate arithmetic lanes, public fixed
computation schedules, output gating, and deterministic scrubbing. These
are useful properties. They do not by themselves prove resistance to power,
electromagnetic, glitch, or fault attacks.

The PC, UART byte registers, shared MMIO paths, and ordinary host software
serialize or handle both shares. This demonstration is outside the protected
share boundary and should use public test vectors. A successful two-share
test establishes linear arithmetic behavior, not a leakage-resistant
end-to-end signer.

Before real signing secrets are involved, the complete design needs a
defined threat model, protected mask generation and consumption, inspection
of synthesized/placed share resources, and appropriate physical evaluation.
NTT acceleration also does not implement the rest of ML-DSA signing, such
as SHAKE, sampling, rejection checks, and secret lifecycle management.
See [SECURITY.md](SECURITY.md) for the project's full scope and assumptions.

## 15. A learning plan for the lab

### Before connecting the board

Read the quickstart once. Identify the board top, the ordered synthesis
source list, the constraints, the build output directory, and the host
command. Run the reference and RTL checks available on the machine. In the
source, trace one coefficient from its share-0 write, through share-1 commit,
to an accepted streaming input.

### After programming

Observe the heartbeat, run PING, and inspect the initial status. Run a simple
known-answer transform, then a nontrivial forward/inverse test. Keep the
complete host output. Inspect timing and utilization reports from the same
build and write down what they actually show.

### Exercises to deepen understanding

1. Calculate the two outputs of the worked first-stage butterfly by hand,
   then check the Python model's arithmetic.
2. Explain why NTT of `[1,0,...,0]` is a vector of ones, and why this is a good
   initial hardware vector but an incomplete test suite.
3. Find the exact RTL state that increments `io_index_q` during input and
   during output. Explain what would happen if the corresponding transaction
   were repeated accidentally.
4. Draw the four arithmetic pipeline registers and label their widths.
   Explain why the controller's butterfly interval is six cycles even though
   the multiplier has four stages.
5. Find the worst routed setup path in Vivado. Is its delay mostly logic or
   routing? Identify the source RTL responsible for its endpoints.
6. Compare the synthesis memory report with the logical 11,776-bit storage
   calculation. Explain why a low BRAM count does not mean the coefficient
   arrays disappeared.
7. Compare core cycle-derived time with the host operation's elapsed time.
   Estimate how much is explained by serial traffic.
8. Explain which files would change to replace UART requests with an Ibex
   bus adapter, and which arithmetic files should remain the same.

### Suggested lab record

| Item | Value to record |
| --- | --- |
| Date and board label/revision | |
| Vivado version and selected device | |
| Source revision/hash and constraint identity | |
| Bitstream path/hash | |
| Input clock / system clock | 100 MHz / intended 25 MHz; confirm implemented reports |
| Post-route setup and hold slack | |
| LUT / flip-flop / DSP / BRAM use | |
| Documented timing exceptions and DRC result | |
| COM port and serial settings | |
| PING identity and test cases run | |
| Coefficients compared / mismatch count | |
| Core cycle count versus host elapsed time | |
| Problems observed and how they were resolved | |

For the demonstration, a defensible statement is: “This source was built for
this device, the routed design met these constraints, and the programmed
board returned these expected test results.” Fill in each part only after
collecting its evidence.

## Further reading within this project

- [FPGA quickstart and lab checklist](FPGA_QUICKSTART.md)
- [Vivado and board build notes](../fpga/BUILD_NOTES.md)
- [FPGA RTL and serial protocol notes](../fpga/RTL_NOTES.md)
- [Core and numerical interface overview](../README.md)
- [Register-level contract](MMIO.md)
- [Existing verification record](VERIFICATION.md)
- [Security scope](SECURITY.md)
- [Python mathematical reference](../tools/reference_model.py)
- [Executable source walkthrough](../tools/explain_accelerator.py)
- [FIPS 204, Algorithms 41–43](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf)
