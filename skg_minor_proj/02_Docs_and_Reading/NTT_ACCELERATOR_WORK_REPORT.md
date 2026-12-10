# NTT Accelerator: Complete Work Record, FPGA Implementation, and Optimization Plan

**Project:** QuantaCrypt — Ibex RISC-V, ML-DSA, and FPGA acceleration  
**Document updated:** 22 November 2026  
**Board:** Digilent Arty A7-100T, FPGA `xc7a100tcsg324-1`  
**Time convention:** India Standard Time, UTC+05:30, unless explicitly marked UTC

The standalone NTT accelerator has been implemented and tested successfully on the Arty A7-100T. Its final placed design uses **58,469 LUTs, or 92.22% of the FPGA**, and **zero block RAM tiles**. Eight physical FPGA transforms passed. The next major improvement is to replace the coefficient arrays with block RAM and verify a substantial resource reduction before integrating the accelerator with Ibex.

This document brings together the original accelerator design, package review, simulation, standalone FPGA preparation, implementation errors, successful build, board tests, and subsequent planning. Your friend supplied the original NTT implementation and standalone lab package. The work recorded here includes reviewing that implementation, preparing and checking the local workflow, diagnosing FPGA build problems, guiding the hardware experiments, and preserving their results.

The latest recorded physical NTT results are from **16 November 2026**. This document reviews those saved results; it does not record a new synthesis or board test on 22 November. Exact dates for the original core's development are not available and are not invented.

## 1. What has been completed

| Work item | Current status | What the evidence establishes |
| --- | --- | --- |
| Forward and inverse NTT core | Completed and verified | Correct transforms of 256 coefficients, including both share lanes |
| Modular arithmetic and multiplier | Completed and verified | Fixed-cost reduction and four-stage multiplier pass arithmetic and pipeline checks |
| Streaming control and zeroization | Completed and verified in RTL | Load, computation, output backpressure, error recovery, and memory scrubbing |
| Generic MMIO peripheral | Completed and verified | Register interface and ordered coefficient transfers |
| Standalone FPGA wrapper | Completed | Board clock/reset, UART bridge, status LEDs, constraints, and host client |
| Fresh local regression | Passed | Core, MMIO, three FPGA wrapper benches, host tests, strict core/MMIO lint, and C header checks |
| Standalone synthesis and implementation | Passed after strategy change | Final design fits the A7-100T and completes routing |
| Routed timing and bitstream | Passed | 25 MHz fabric clock, nonnegative timing slack, generated bitstream |
| Physical FPGA arithmetic | Passed | Six self-test transforms and two custom ramp transforms |
| Evidence archive and project documentation | Completed for the existing baseline | Sources, bitstreams, reports, screenshots, JSON results, and hashes preserved |
| Coefficient storage converted to BRAM | Pending | Both arrays still map to registers and LUT selection/update logic |
| NTT connected to the Ibex SoC | Pending | Ibex and NTT were demonstrated as separate FPGA configurations |
| Full ML-DSA application on this FPGA | Pending | Software baseline exists separately; platform and memory adaptation remain |
| Accelerated ML-DSA, secure boot, and encrypted storage | Pending | These require further system integration and validation |

**A generic MMIO wrapper is already available, but an Ibex bus connection and an integrated FPGA implementation have not yet been completed.**

## 2. Purpose and mathematical foundation

The Number Theoretic Transform, or NTT, accelerates polynomial arithmetic used by ML-DSA. It transforms polynomial coefficients into a representation in which polynomial multiplication can be performed using coefficient-wise multiplication, followed by an inverse transform.

| Parameter | Implemented value |
| --- | --- |
| Polynomial length, `N` | 256 coefficients |
| Modulus, `q` | 8,380,417 |
| Primitive 512th root | 1,753 |
| Coefficient/share width | 23 bits |
| Permitted input/output range | `0` through `8,380,416` |
| Inverse normalization, `N^-1 mod q` | 8,347,681 |
| Polynomial multiplication ring | Modulo `X^256 + 1` |
| Numerical representation | Canonical standard residues |

The parameters support the NTT arithmetic used by ML-DSA-44, ML-DSA-65, and ML-DSA-87. The implemented component processes one polynomial at a time; full key generation, signing, and verification require additional software and arithmetic.

### 2.1 Forward and inverse butterflies

For the forward transform, each butterfly reads coefficients `u` and `v`, multiplies `v` by a public twiddle factor `zeta`, and writes:

```text
t = zeta × v mod q
first output  = u + t mod q
second output = u - t mod q
```

There are eight stages, with butterfly lengths decreasing from 128 to 1. Each stage contains 128 butterflies, giving **1,024 butterflies per transform per share lane**.

The inverse runs lengths from 1 to 128, uses the reverse negative-twiddle sequence, and finally multiplies each coefficient by `256^-1 mod q`. The forward output follows the FIPS bit-reversed odd-root ordering rather than natural coefficient order.

The interface obeys:

```text
INTT(NTT(a)) = a
INTT(NTT(a) × NTT(b)) = a × b mod (X^256 + 1, q)
```

In the second expression, multiplication in the transform domain means ordinary modular pointwise multiplication. That operation is checked in verification but is not exposed as an additional hardware command by the present accelerator.

### 2.2 Two arithmetic-share lanes

Each coefficient is represented by two additive shares:

```text
a = (share0 + share1) mod q
```

The core transforms each share independently using separate coefficient memories and separate multiplier state. Because NTT is linear, adding the output shares modulo `q` gives the transform of the combined input.

For the public hardware demonstration, a coefficient can be loaded as `share0 = a` and `share1 = 0`. The shared-ramp and random tests also exercise nonzero values in both lanes. The core itself does not recombine the shares.

The ordinary UART, MMIO, and CPU interfaces serialize both shares through common paths. Consequently, the demonstrated system establishes functional correctness; a protected complete signing system requires a defined share boundary and physical leakage evaluation.

### 2.3 Modular reduction already implemented

The design uses the modulus identity:

```text
q = 2^23 - 2^13 + 1
2^23 mod q = 8191
```

A 46-bit product is reduced through three fixed shift/add/subtract folds and a final conditional subtraction. The RTL therefore already avoids a general divider, synthesizable `%`, and data-dependent reduction loops.

The multiplier has four registered stages: product, first fold, second fold, and final canonical result. Its pipeline can accept an input every clock, although the current controller waits for each butterfly to finish before issuing the next.

## 3. Source packages and implementation structure

### 3.1 Original component and standalone working copy

| Location | Role |
| --- | --- |
| [Original component README](/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ntt_accelerator/README.md) | Repository NTT core, MMIO wrapper, numerical contract, and verification documentation |
| [Standalone working-copy README](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/README.md) | Local package including the Arty FPGA wrapper and host tools |
| [Local Linux procedure](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/LOCAL_BRINGUP.md) | Prepared workflow for preflight, build review, programming, and board tests |
| [Archived board-build core](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/source/rtl/ntt_accelerator.sv) | Preserved source corresponding to the successful Desktop FPGA build |
| [Evidence manifest](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/manifest.json) | Artifact paths, hashes, screenshots, and original-package comparison |

The local standalone copy was prepared from the extracted Desktop lab package. The actual physical FPGA build was performed through the Desktop `ntt_standalone` Vivado project.

Two small width corrections were applied only to the workspace verification copy:

1. The butterfly's `second_index` was narrowed from nine bits to the eight bits actually used to address coefficients 0–255. The separate `next_block` value remains nine bits because it must represent 256.
2. The subtraction correction in `sub_mod` was expressed as a 23-bit value, removing an unused high bit while retaining the 24-bit subtraction needed to identify underflow.

The regression and strict lint passed after these changes. The saved regression hashes still match the current workspace sources. **These edits were not the cause of the successful FPGA resource reduction:** the evidence archive records that all **77 original ZIP files remained byte-for-byte unchanged in the Desktop package** used for that build.

### 3.2 Core modules

| Module | Work implemented |
| --- | --- |
| [ntt_pkg.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/rtl/ntt_pkg.sv) | Field constants, canonical addition/subtraction, and fixed-cost product reduction |
| [ntt_modmul.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/rtl/ntt_modmul.sv) | Four-stage modular multiplication pipeline and clearing behavior |
| [ntt_twiddle_rom.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/rtl/ntt_twiddle_rom.sv) | Generated standard-domain twiddle constants |
| [ntt_accelerator.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/rtl/ntt_accelerator.sv) | Shared controller, two share memories, butterflies, inverse normalization, streaming output, and scrubbing |
| [ntt_mmio.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/rtl/ntt_mmio.sv) | Bus-neutral synchronous 32-bit register peripheral |
| [ntt_accelerator.h](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/sw/ntt_accelerator.h) | Register definitions and bounded polling integration example |

### 3.3 Controller transaction

The controller states are `S_SCRUB`, `S_INPUT`, `S_READY`, `S_READ`, `S_ISSUE`, `S_WAIT`, `S_OUTPUT`, and `S_FAULT`.

1. Reset starts a 256-cycle scrub of both coefficient arrays.
2. The core accepts exactly 256 coefficient pairs, allowing gaps between accepted inputs.
3. START is accepted only after the complete polynomial has been loaded; the transform direction is captured at that point.
4. The controller reads butterfly operands, issues the multipliers, waits for valid results, and updates both coefficient locations.
5. An inverse transform additionally normalizes all 256 coefficients.
6. DONE pulses when results become available. Output pairs remain stable while the receiver applies backpressure.
7. Reading/accepting a pair clears its consumed locations. A full scrub follows the final pair before the next load.
8. ZEROIZE aborts the transaction, clears transient state, and restarts the scrub. A noncanonical accepted core input causes scrubbing and a sticky fault; reset or ZEROIZE is needed for recovery.

The core's valid-input computation schedule is fixed for each direction. Load gaps, output stalls, scrubbing, and invalid-input recovery are separate from that computation interval.

## 4. Development and implementation history

| Stage | Work performed | Result and significance |
| --- | --- | --- |
| Original accelerator development, before the local lab work | Forward/inverse core, arithmetic package, multiplier, twiddle ROM, MMIO, references, and tests supplied | Established the implementation and numerical/interface contract |
| Platform groundwork, by 15–16 November | Ibex minimal SoC with 64 KiB RAM, UART, GPIO, firmware, and A7-100T build | Established a separately working processor platform for later integration |
| Standalone package review, 16 November | Inspected quickstart, readiness, learning guide, UART protocol, MMIO, RTL, constraints, and build scripts | Confirmed a 25 MHz standalone NTT design already existed in the supplied lab package |
| Local preparation and regression, 16 November | Copied the package into the workspace, corrected two unused-bit lint warnings, and reran checks | Full local regression passed; original Desktop build sources were preserved |
| Vivado preflight, 16 November | Checked tool license, target part, ten production RTL files, and constraints | Host preflight passed with Vivado 2026.1 |
| Initial synthesis/implementation attempt, about 17:45–17:46 | Built the standalone top and inspected utilization/DRC | About 110% LUT demand caused `UTLZ-1`; placement did not run |
| Diagnosis and optimization discussion | Examined RAM inference, variable reads/writes, reset structure, muxes, and host memory pressure | Identified register-based coefficient storage as the main architectural problem |
| Successful synthesis, 18:16:55–18:20:07 | Used `Flow_AreaOptimized_medium` | Reduced synthesized LUTs sufficiently for placement without changing the Desktop RTL |
| Place, route, and timing review, about 18:21–18:24 | Checked placed utilization, route completion, setup/hold, and pulse width | Design fit and met its supplied 25 MHz constraints |
| Bitstream generation, completed 18:26:53 | Generated the standalone configuration | Mandatory bitstream DRC had zero errors; bitstream preserved |
| Programming and link check, by 18:30:50 | Loaded the NTT configuration and connected the Python client to `/dev/ttyUSB1` | NTT1 identity and input-ready status confirmed |
| Hardware self-test, 18:31:03–18:32:43 | Ran impulse, shared-ramp, and random forward/inverse checks | Six transforms passed |
| Custom polynomial demonstration, 18:34:51–18:35:43 | Sent `[0, 1, 2, ..., 255]`, saved forward output, and fed it into the inverse | Both transforms passed; original polynomial recovered exactly |
| Documentation after the experiments | Assembled combined report and persistent evidence archive | Preserved passing results and distinguished proposed changes from completed changes |
| Roadmap, 21 November | Recorded optimization, memory adaptation, integration, benchmarking, and security tasks | Remaining work broken into subtasks and completion criteria |
| Consolidated review, 22 November | Reconciled chat history, source differences, saved reports, and artifact hashes | This Markdown document records the current evidence and priorities |

The user performed the Vivado GUI build, programming, and physical tests. The supporting work supplied review, diagnostics, verification preparation, instructions, and documentation.

## 5. Verification performed before FPGA implementation

The original package included a passing Icarus Verilog regression. A fresh local run on 16 November also passed, including strict Verilator lint of the core/MMIO top. Older package notes saying lint was unavailable describe the earlier environment, not this later local run.

| Verification area | Recorded coverage | Result |
| --- | --- | --- |
| Python mathematical/reference suite | 12 tests | PASS |
| Pinned upstream Dilithium C reference | 32 input polynomials, forward and inverse, with inverse scaling accounted for | PASS |
| Independent vector oracles | 24 direct-evaluation/interpolation cases | PASS |
| Modular multiplier | 17,123 pipeline results, bubbles, and clear cancellation | PASS |
| Add/subtract/full-width reduction | 20,142 SystemVerilog checks | PASS |
| Python reducer model | 100,000 seeded 46-bit random inputs and boundaries | PASS |
| Complete NTT core | 33 transforms; both shares and combined outputs | PASS |
| Fixed schedule | Matching control/address traces within each mode | PASS |
| Core protocol and recovery | Load gaps, backpressure, early/repeated START, mode capture, aborts, reset, range errors, and scrub | PASS |
| Polynomial composition | Roundtrip and negacyclic product checks, including `X^255 × X = -1` | PASS |
| MMIO | 14,514 checked responses and access/recovery cases | PASS |
| Host client | Eight host-only tests | PASS |
| Pin-level UART bridge | 2,091 serial responses, 2,080 MMIO request edges, and complete transforms | PASS |
| UART physical layer | 13 byte checks, production divisor, baud mismatch, framing/break/reset cases | PASS |
| Clock/reset wrapper | 276 clock periods and startup/reset/lock-loss wiring checks using simplified primitive models | PASS |
| Core/MMIO static lint | Strict Verilator lint after the width corrections | PASS |
| C polling header | C11 syntax with warnings treated as errors | PASS |

The six HDL testbenches were `tb_modmul`, `tb_ntt_accelerator`, `tb_mmio`, `tb_ntt_uart_bridge`, `tb_ntt_uart_phy`, and `tb_ntt_fpga_clock_reset`.

The tests use zero, one, `q-1`, impulses, ramps, alternating extremes, signed small coefficients canonicalized modulo `q`, seeded random polynomials, and different share decompositions. Direct evaluation and interpolation provide checks independent of the butterfly implementation. This matters because a roundtrip alone can miss paired ordering or scaling mistakes.

Saved reports:

- [Core/MMIO regression report](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/build/verification_report.json)
- [FPGA wrapper regression report](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/build/fpga/fpga_verification_report.json)
- [Original verification description](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/docs/VERIFICATION.md)

The clock/reset simulation checks wiring and sequencing with simplified models. Actual implementation timing and physical operation were established separately by the later FPGA reports and board tests.

## 6. Standalone FPGA architecture and interface

The standalone top is `ntt_fpga_top`. Its operating path is:

```text
PC Python client
    ↕ USB-UART, binary packets, 115200 baud
UART receiver/transmitter and packet bridge
    ↕ synchronous register requests/responses
ntt_mmio
    ↕ coefficient pairs, START, status, output pairs
NTT controller and shared public twiddle ROM
    ├── share 0 coefficient memory + arithmetic + modular multiplier
    └── share 1 coefficient memory + arithmetic + modular multiplier

100 MHz board oscillator → MMCM/clock buffer → 25 MHz fabric clock
Board reset and MMCM lock → reset synchronization → controller scrub
```

The ten production RTL files consist of the five core/MMIO files and five board files. Simulation testbenches and simulation-only clock primitives are excluded from synthesis.

### 6.1 Board wrapper work

| Module | Function |
| --- | --- |
| [ntt_fpga_top.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/rtl/ntt_fpga_top.sv) | Connects the design to board pins and status LEDs |
| [ntt_fpga_clock_reset.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/rtl/ntt_fpga_clock_reset.sv) | Uses the MMCM and clock buffer to generate 25 MHz and synchronize reset release |
| [ntt_uart_rx.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/rtl/ntt_uart_rx.sv) | Synchronizes incoming serial data, samples bits, and checks framing |
| [ntt_uart_tx.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/rtl/ntt_uart_tx.sv) | Sends serial response bytes |
| [ntt_uart_bridge.sv](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/rtl/ntt_uart_bridge.sv) | Validates packets and issues one MMIO request per accepted command |
| [ntt_fpga.py](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/fpga/host/ntt_fpga.py) | Sends commands, reads actual FPGA results, compares references, and saves reports |

The MMCM configuration converts 100 MHz to 25 MHz using multiplier 10 and output divider 40. Reset release waits for three fabric clock edges; the core then performs its 256-cycle scrub. The UART divisor is 217 at 25 MHz, approximately 115,207 baud.

### 6.2 Board connections and LEDs

| Signal | Pin/settings |
| --- | --- |
| Board oscillator | E3, 100 MHz |
| Active-low reset | C2 |
| FPGA UART RX | A9 |
| FPGA UART TX | D10 |
| LEDs 0–3 | H5, J5, T9, T10 |
| Serial format | 115200 baud, eight data bits, no parity, one stop bit, no flow control |
| Host serial interface used | `/dev/ttyUSB1`, Digilent FTDI interface `if01` |

| LED | Meaning |
| --- | --- |
| LD0 | One-second heartbeat period |
| LD1 | Successful PING or MMIO access observed since reset |
| LD2 | Sticky completion observed through a STATUS read |
| LD3 | Sticky serial/packet/MMIO error indication |

A heartbeat establishes activity in the clock/reset path. Arithmetic correctness is established by comparing returned coefficients.

### 6.3 Register interface

MMIO means memory-mapped input/output: software or the UART bridge controls the accelerator using register reads and writes. The existing peripheral accepts a 12-bit byte offset; no physical Ibex base address has been assigned yet.

| Offset | Register | Operation |
| --- | --- | --- |
| `0x00` | CONTROL | Write `1` for forward START, `3` for inverse START, or `4` for ZEROIZE |
| `0x04` | STATUS | Read busy, input/start readiness, output validity, completion, fault, staged-share, last-output, and rejected-request flags |
| `0x08` | INPUT_SHARE0 | Stage the first share |
| `0x0C` | INPUT_SHARE1 | Commit the second share together with the staged first share |
| `0x10` | OUTPUT_SHARE0 | Read the first share without consuming the pair |
| `0x14` | OUTPUT_SHARE1 | Read the second share and consume the pair |

Accesses must be word-aligned; writes require all four byte strobes. Invalid directions, ranges, partial writes, and unavailable operations return an error without advancing the transaction. A request is accepted on every clock edge with `req_i` high, so a future CPU adapter must avoid repeating an operation while waiting for its response.

The normal sequence is ZEROIZE/readiness, 256 ordered input pairs, START, completion/output polling, 256 ordered output pairs, and readiness after automatic scrub. Complete details are in [MMIO.md](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/docs/MMIO.md).

### 6.4 UART protocol and recovery

The host sends nine-byte binary requests and receives seven-byte responses. Requests support READ, WRITE, and PING; addresses and data use little-endian byte order. The bridge checks markers, fields, and XOR checksums before executing a request.

PING returns **`0x4E545431`**, the NTT1 identity. Response statuses distinguish success, invalid packet, and rejected MMIO operation. The interface allows one outstanding command and has no command queue or automatic retry.

Incomplete packets time out after approximately 20 ms between received bytes. After communication failure, reset or a deliberate PING/ZEROIZE recovery establishes a fresh transaction. An output-share1 read consumes a coefficient, so blindly retrying a lost reply could consume another coefficient.

The protocol is described in [FPGA_UART_PROTOCOL.md](/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone/docs/FPGA_UART_PROTOCOL.md). It uses binary packets and is exercised with the Python client; a printable UART terminal is insufficient for the arithmetic test.

## 7. FPGA implementation problems, fixes, and results

### 7.1 Preflight and initial environment issue

The first restricted Vivado launch reported that a valid license could not be found. A host launch subsequently passed preflight: Vivado 2026.1, BASIC license, selected FPGA part, ten RTL sources, and XDC were available. This was an execution-environment issue and did not establish a fault in the NTT arithmetic or the user's working GUI session.

### 7.2 LUT overutilization failure

The initial synthesis required **69,819 LUTs** against **63,400 available**, or **110.12% utilization**. After implementation optimization the demand was still **69,818 LUT logic cells**.

```text
DRC UTLZ-1: LUT as Logic over-utilized
Required after optimization: 69818
Available compatible LUT sites: 63400
Placement did not run.
```

The coefficient arrays contain:

```text
Per share: 256 × 23 = 5,888 bits
Both shares: 2 × 256 × 23 = 11,776 bits = 1,472 bytes
```

Vivado could not infer RAM from their access pattern. Multiple variable-index writes appeared inside the reset-sensitive controller process, while streaming outputs used asynchronous indexed reads. These semantics did not match the supported block RAM templates.

The storage became **11,776 flip-flops plus large read multiplexers, write-selection logic, and control distribution**. The initial log included two eight-input multiplexers, each spanning 5,888 bits. Both block RAM and distributed RAM remained unused.

The issue is therefore the circuit inferred around a small memory, rather than a large coefficient dataset. An attribute such as `ram_style = "block"` cannot by itself correct incompatible access semantics.

### 7.3 Synthesis time and computer RAM

The large selection/update network made synthesis expensive to elaborate and optimize. Area optimization added further work. For the successful final run, the saved summary recorded approximately three minutes five seconds for `synth_design`, a Memory peak of **3,445.656 MB**, and a separately reported process-group physical-memory peak of **8,730.765 MB PSS**.

Those host-memory figures describe Vivado's working memory and are different measurements; they should not be added together. FPGA block RAM is a separate hardware resource. Reducing concurrent jobs can help host memory pressure, but it does not replace an architectural fix for FPGA LUT usage.

### 7.4 Change that enabled the successful build

The final successful synthesis used **`Flow_AreaOptimized_medium`**. Its recorded command was:

```tcl
synth_design -top ntt_fpga_top -part xc7a100tcsg324-1 \
  -directive AreaOptimized_medium -control_set_opt_threshold 1
```

`AreaOptimized_high` was discussed/explored during diagnosis. The completed baseline is the **Medium** run. The strategy made the existing netlist fit; it did not convert the memories to BRAM.

### 7.5 Final utilization

| Resource/stage | Used | Available | Utilization |
| --- | ---: | ---: | ---: |
| Initial synthesized LUTs | 69,819 | 63,400 | 110.12% |
| Final synthesized LUTs | 58,648 | 63,400 | 92.50% |
| Final placed LUTs | **58,469** | **63,400** | **92.22%** |
| Final placed registers | 12,564 | 126,800 | 9.91% |
| Final placed slices | 15,210 | 15,850 | 95.96% |
| Block RAM tiles | **0** | 135 | **0.00%** |
| DSP blocks | 4 | 240 | 1.67% |
| F7 multiplexers | 4,670 | 31,700 | 14.73% |
| F8 multiplexers | 2,300 | 15,850 | 14.51% |

The design has only **4,931 LUTs** left by the LUT count and very little slice placement margin. An intermediate GUI display was marked out of date and showed a different LUT value; the table uses the final saved reports.

### 7.6 Routed timing and bitstream

| Check | Recorded result |
| --- | --- |
| Fabric frequency/period | 25 MHz / 40.000 ns |
| Worst setup slack, WNS | 9.954 ns |
| Total negative setup slack, TNS | 0.000 ns |
| Worst hold slack, WHS | 0.060 ns |
| Total negative hold slack, THS | 0.000 ns |
| Overall worst pulse-width slack | 3.000 ns |
| Failing setup/hold/pulse-width endpoints | 0 / 0 / 0 |
| Routable nets | All 55,727 routed; zero routing errors |
| Missing clocks/unconstrained internal endpoints | None reported |
| Mandatory bitstream DRC | Zero errors |
| Bitstream run completed | 16 November, 18:26:53 IST |

The routed report states **“All user specified timing constraints are met.”** This establishes operation at the supplied 25 MHz target for the constrained paths. Maximum achievable frequency has not been established.

One reported worst setup path had 30.118 ns data-path delay, of which 29.054 ns, or about 96.5%, was routing. A memory-related control net on that path had fanout 1,075. This supports prioritizing the large memory/control network rather than assuming the modular multiplier is the timing bottleneck.

### 7.7 Warnings remaining in the passing baseline

The build generated a bitstream but retained issues for the next revision:

- Two validation `if` blocks in the XDC were unsupported in that constraint context.
- The MMCM LOCKED exception used an invalid `-from` startpoint; the intended exception needs correction and verification.
- Coefficient RAM inference and reset-style warnings remained.
- Routed DRC reported eight `DPIP-1`, four `DPOP-1`, and four `DPOP-2` DSP pipeline warnings.
- Methodology reported `LUTAR-1` for logic driving asynchronous reset and `XDCB-5` for an inefficient pin query.

The proposed correction was to move validation logic into ordinary build Tcl and review the LOCKED exception using `-through` and the intended reset-synchronizer endpoints. Internal synchronous datapath timing must remain covered. These constraint changes were discussed but were not applied to the successful Desktop baseline.

## 8. Programming and physical FPGA verification

After reviewing the generated configuration, the user programmed the board through Vivado Hardware Manager. The Python host then connected to the NTT interface at `/dev/ttyUSB1`.

The link check returned:

```text
NTT1 identity: 0x4E545431
STATUS: 0x00000004 — input ready
Link report: PASS
```

### 8.1 Six hardware self-test transforms

| Test | Coefficients checked per share | Host elapsed time | Result |
| --- | ---: | ---: | --- |
| Impulse forward | 256 | 16.5067 s | PASS |
| Impulse inverse roundtrip | 256 | 16.4974 s | PASS |
| Shared-ramp forward | 256 | 16.5013 s | PASS |
| Shared-ramp inverse roundtrip | 256 | 16.5094 s | PASS |
| Random forward | 256 | 16.5001 s | PASS |
| Random inverse | 256 | 16.4983 s | PASS |

The client sent input shares to the FPGA, started its operation, read its returned outputs, and compared all 256 coefficients of each share against independent direct evaluation/interpolation. It also checked recombination and the two roundtrips.

Across six transforms, this checked **3,072 returned share coefficients**, in addition to combined-output checks. The saved report has scope `physical_fpga_uart` and top-level status `PASS`.

### 8.2 Custom ramp demonstration

The input was:

```text
share0 = [0, 1, 2, ..., 255]
share1 = [0, 0, 0, ..., 0]
```

The FPGA computed the forward transform. Its saved output was then sent back to the FPGA for the inverse transform.

| Operation | Host elapsed time | Result |
| --- | ---: | --- |
| Custom ramp forward | 16.5047 s | PASS |
| Custom ramp inverse | 16.5020 s | PASS |

The recovered `share0` and combined polynomial were exactly `[0, 1, 2, ..., 255]`; `share1` remained zero. The saved forward result also matched independent evaluation, and its output hash matched the forward report.

The complete board record therefore contains **eight passing transforms and 4,096 returned share coefficients checked**. It establishes functional standalone forward/inverse NTT operation and the UART-to-MMIO path.

### 8.3 Computation cycles versus host elapsed time

| Operation | RTL computation cycles, accepted START to DONE | Time calculated at 25 MHz |
| --- | ---: | ---: |
| Forward NTT | 6,144 | 245.76 microseconds |
| Inverse NTT, including normalization | 7,680 | 307.20 microseconds |
| Complete memory scrub | 256 | 10.24 microseconds |

Forward computation is `1,024 butterflies × 6 clocks`. The inverse adds `256 normalizations × 6 clocks`.

The microsecond values are conversions of the verified RTL schedule at the configured clock. They exclude coefficient load/drain, scrub, polling, and stalls; no direct hardware START-to-DONE counter measurement was recorded. The approximately 16.5-second host durations include UART transactions, USB, and operating-system delays and must not be reported as accelerator compute latency or used to claim CPU speedup.

### 8.4 Scope of the demonstrated result

The tests establish standalone functional correctness for the recorded cases. They do not establish an integrated Ibex peripheral, complete FPGA ML-DSA execution, measured maximum frequency, measured power/energy, or physical masking/fault resistance. Those are distinct remaining milestones.

## 9. Preserved artifacts and how to reproduce the baseline

### 9.1 Evidence index

| Artifact | Preserved record |
| --- | --- |
| Successful NTT bitstream | [ntt_fpga_top.bit](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top.bit) |
| Synthesis utilization | [Synthesized utilization report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/synth_1/ntt_fpga_top_utilization_synth.rpt) |
| Placed utilization | [Placed utilization report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top_utilization_placed.rpt) |
| Routed timing | [Timing summary](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top_timing_summary_routed.rpt) |
| Routed checks | [DRC report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top_drc_routed.rpt), [methodology report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top_methodology_drc_routed.rpt), [route status](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/ntt_fpga_top_route_status.rpt) |
| Physical self-test | [hardware_test_report.json](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/impl_1/hardware_test_report.json) |
| Link identity | [link_check_report.json](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/hardware/link_check_report.json) |
| Custom forward | [Forward report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/hardware/ramp_forward_report.json), [FPGA output](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/hardware/ramp_ntt.json) |
| Custom inverse | [Inverse report](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/hardware/ramp_inverse_report.json), [recovered polynomial](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/ntt_desktop/hardware/ramp_recovered.json) |
| Original files and screenshots | [Evidence manifest](/home/shaunak08/minor_project_fpga/output/evidence/2026-11-16/manifest.json) |
| Combined experiment report | [Combined FPGA Work Report PDF](/home/shaunak08/minor_project_fpga/output/pdf/Combined_FPGA_Work_Report_2026-11-16.pdf) |
| Subsequent roadmap | [Project Roadmap, 21 November](/home/shaunak08/minor_project_fpga/output/docx/QuantaCrypt_Project_Roadmap_2026-11-21.docx) |

The preserved NTT bitstream is **3,825,992 bytes**. Its SHA-256 is:

```text
bde9b155b104b4118d5d539a94ad214580c245bd37bd3d5b9a3ec44c5ae94210
```

Screenshots E05–E11 document the NTT project, initial overutilization, failed placement, intermediate display, final timing, self-test, and custom ramp. E12–E13 capture proposed source/constraint changes and follow-up checks; they are recommendations rather than evidence of completed changes.

### 9.2 Repeatable successful workflow

1. Open the standalone NTT Vivado project and confirm top `ntt_fpga_top` and part `xc7a100tcsg324-1`.
2. Confirm the production clock wrapper supplies 25 MHz and use the intended source/constraint set.
3. Select `Flow_AreaOptimized_medium`, reset the synthesis run, and rerun synthesis. The existing successful result used this strategy.
4. Inspect fresh utilization before implementation, then place and route, review timing/DRC, and generate the bitstream.
5. Program the matching device and generated bitstream through Hardware Manager.
6. Release any serial monitor holding the port, run the link identity check, and run the physical self-test using the Python host.
7. Repeat the custom ramp forward/inverse demonstration and save the new reports separately from the archived baseline.
8. Preserve the exact source revision, tool settings, bitstream hash, and associated reports together.

The package also contains preflight, simulation, build, and programming scripts. A fresh automated build must include the intended strategy and corrected constraint handling; the successful GUI result does not establish that every unmodified script path has passed.

## 10. How to reduce the accelerator's LUT percentage

The first objective is to remove the large coefficient-memory selection/update network. Arithmetic and controller tuning should follow measurements of that revised design. The proposed changes below have not yet produced a new measured FPGA result.

### 10.1 Optimization priorities

| Priority | Proposed optimization | Expected effect | Tradeoff or condition |
| --- | --- | --- | --- |
| 1 | Infer separate true dual-port BRAMs for the two coefficient arrays | Largest opportunity to remove storage-related LUT muxes and flip-flops | Requires a real memory-interface/controller rewrite |
| 2 | Use synchronous memory reads and explicit buffered output | Enables the BRAM architecture and reduces asynchronous selection paths | Schedule and output availability may change |
| 3 | Map the twiddle table to a synchronous ROM/BRAM when beneficial | Can reduce constant-selection logic | Must account for ROM latency; current table is already shared between lanes |
| 4 | Improve DSP register/pipeline inference | Can reduce surrounding fabric logic and improve timing | Preserve clearing and valid alignment; four DSPs are already used |
| 5 | Review widths, address generation, and FSM encoding | Smaller reductions in decode, arithmetic, and control logic | Use proven bounds; measure encoding tradeoffs |
| 6 | Reuse arithmetic within each share lane where schedules permit | Potentially reduces duplicated operators | More cycles/muxing; may hurt timing or save little |
| 7 | Use an appropriate common clock and lean CPU bus adapter during integration | Avoids unnecessary interface/clock-domain overhead | Existing NTT is verified at 25 MHz; Ibex currently runs at 50 MHz |
| 8 | Compare synthesis strategies after the architectural rewrite | Additional mapping and packing improvements | Measure fresh placed results rather than relying on strategy names |
| Optional separate variant | Single-lane public/unshared demonstration build | Can remove one lane's storage/arithmetic | Changes the two-share capability; unsuitable as a drop-in replacement for the intended share architecture |

### 10.2 Replace coefficient arrays with true dual-port BRAM

BRAM is dedicated FPGA memory. Each share requires a logical `256 × 23-bit` memory with two ports, so a butterfly can read and later write its two distinct locations without constructing a large bank of register-selection logic.

The required implementation work is:

1. Give each share its own memory module or supported inference template using clocked memory processes without asynchronous reset on the memory array.
2. Define explicit port addresses, input data, output data, and write enables.
3. Use synchronous reads and capture their returned data before arithmetic issue.
4. Assign the available ports according to controller state rather than inferring separate hardware write ports for every state branch.
5. Keep reset in control/output-valid state and perform data clearing through explicit scrub writes.
6. Define read-during-write behavior and avoid unintended same-address collisions. For butterflies, `j` and `j + len` are distinct valid addresses.

| Controller activity | Required access per share |
| --- | --- |
| Input load | Write the incoming coefficient to one addressed location |
| Butterfly read | Read two distinct locations through the two ports |
| Butterfly writeback | Write two butterfly results through the two ports |
| Inverse normalization | Read and write one location using the shared lane multiplier |
| Output drain | Read a location into an output buffer; clear it only after the pair is accepted |
| Scrub | Write zero at the same public scrub index in both separate share memories |

Retaining one scrub index per clock preserves the existing 256-cycle clearing behavior. The unused port does not need to invent a second clearing schedule.

The two logical memories contain only 11,776 bits in total, but the physical BRAM count depends on legal port-width/depth modes and share separation. Do not infer an exact primitive count from bit capacity alone. The acceptance check is that Vivado actually uses the intended BRAM primitives, the huge register banks disappear, and LUT usage falls substantially.

### 10.3 Account for RAM latency and preserve streaming behavior

A BRAM rewrite must also change how the controller obtains operands and exposes results:

- Drive read addresses and wait the required memory/output-register latency before issuing multiplication.
- Keep the twiddle factor, transform mode, and operand addresses aligned with that butterfly.
- Buffer each returned output pair, including its last flag, and assert valid only when the data is available.
- Hold the buffer stable while the receiver waits. Advance and clear storage only when the pair is accepted.
- Align DONE with the documented result-availability contract and the MMIO sticky completion flag.
- Cancel pending reads and buffered outputs during reset/ZEROIZE; clear the extra transient registers as well as memory.
- Update cycle expectations to the actual deterministic schedule if the rewrite changes latency.

Adding BRAM without these changes can introduce stale data, wrong twiddles, premature completion, or lost/duplicated output coefficients.

### 10.4 Optimize ROM and arithmetic after memory reduction

**Twiddle ROM:** The current core has one twiddle ROM shared between both lanes. Keep that public-factor sharing. Compare its existing constant table with a clocked ROM template and inspect whether BRAM reduces LUTs. Register the selected factor when appropriate and account for synchronous ROM latency. A case-table attribute alone does not prove ROM inference.

**DSP mapping:** The present build already uses four DSP48E1 blocks, consistent with the two 23-bit multipliers. The remaining DSP pipeline warnings concern missing internal input/product/output pipelining. Review reset, enables, and register placement so supported registers can map into DSPs. Use a suitable inference attribute or primitive only when the report shows a benefit. Preserve the explicit clearing contract and retest pipeline cancellation.

**Fixed modular reduction:** Keep the existing modulus-specific folds as the baseline. A general Barrett or Montgomery replacement is not automatically smaller, and a generic divider would usually be a poor LUT-area choice here. Any alternative reducer needs equivalent range, scaling, fixed-schedule, and resource checks.

**Operator reuse:** First examine the hierarchical utilization after the BRAM rewrite. Add/subtract or reduction work may be time-shared within a lane when mutually exclusive operations permit it. Extra multiplexing and controller states can offset the savings. Avoid time-sharing a secret-bearing arithmetic unit between the two shares without redesigning and evaluating the security boundary.

### 10.5 Widths and controller implementation

The current design already uses 23-bit coefficients, 46-bit products, 36-bit first folds, and 27-bit second folds. Modular add/subtract needs the extra carry/borrow information. These widths have range justification and must not be reduced simply to lower a utilization number.

Eight-bit physical coefficient addresses are sufficient, but stage/block counters that must represent 256 still need nine bits. Preserve the already verified width fixes, use sized constants, and avoid accidental promotion to unnecessary generic 32/64-bit arithmetic.

For the eight-state FSM, compare automatic encoding with a compact encoding only after the main memory change. One-hot encoding can improve timing, while compact encoding can reduce state registers but increase decode logic. Select the result using measured LUTs, registers, timing, and correct fixed scheduling.

The existing core already reuses one butterfly datapath per share across all stages. Fully unrolling stages or adding parallel butterflies would usually increase LUT usage, so they are later throughput experiments rather than the first response to the area problem.

### 10.6 Synthesis, constraints, and integration overhead

Keep the current Medium strategy as a measured reference. After fixing memory semantics, compare fresh default and area-oriented builds using the same part, clock, and RTL revision. Check hierarchical and placed utilization, not only the pre-placement LUT estimate.

Constraint cleanup improves the reliability of the timing/build result. It does not provide more physical LUTs. Do not suppress `UTLZ-1`, broadly exclude internal paths, or treat a less demanding clock as a guaranteed area reduction.

For eventual Ibex integration, use the existing compact MMIO contract first. A minimal adapter can preserve the register protocol without introducing an unnecessary full interconnect. The standalone binary UART bridge need not remain in the final CPU-controlled configuration if firmware UART output is sufficient for the demo.

The current CPU and NTT clocks differ. Choosing a common clock avoids a clock-domain adapter, but a 50 MHz NTT target requires a new passing implementation. A 25 MHz common-clock prototype is another choice, with its lower CPU speed recorded in comparisons. If separate clocks are retained, implement and verify an explicit clock-domain crossing.

### 10.7 LUT budgets and how to report improvement

For this A7-100T, percentage is calculated as:

```text
LUT utilization (%) = used LUTs / 63,400 × 100
```

| Possible accelerator budget | Corresponding LUT count |
| --- | ---: |
| 10% | 6,340 |
| 20% | 12,680 |
| 30% | 19,020 |

These are planning thresholds, not predictions of the unbuilt BRAM revision. A proposed first budget could be **at most 20% for the NTT subsystem**, subject to the measured result and final two-share/performance requirements. The combined SoC also needs a separate total-resource budget with routing margin.

Measure each revision with the same board and build conditions, and report LUTs, registers, slices, BRAM, DSPs, setup/hold slack, transform cycles, and integrated transfer time. Record the bitstream/source hashes. A smaller bitstream file is not a reliable measure of fewer LUTs: configuration-file size largely follows the selected FPGA and bitstream settings.

No optimized LUT percentage can be claimed until the rewritten RTL has passed verification, synthesis, placement, routing, and a fresh hardware test.

## 11. Work to be done now

The immediate priority is an optimized, reproducible standalone baseline. The software memory study can proceed alongside it; full integration follows the revised accelerator's verification.

### 11.1 Implement and verify the BRAM-based NTT revision

- [ ] Preserve the current passing bitstream, reports, and original sources as the baseline.
- [ ] Implement separate true dual-port coefficient BRAMs with explicit ports and synchronous reads.
- [ ] Adapt operand capture, twiddle alignment, normalization, output buffering, DONE, and scrub control.
- [ ] Preserve both share lanes and clear all newly added transient state during ZEROIZE/reset.
- [ ] Update tests for new memory hierarchy and any changed fixed-cycle schedule.
- [ ] Rerun the core/MMIO/FPGA wrapper regressions, independent references, host tests, lint, and C header checks.

**Completion criterion:** both transform directions, protocol/error recovery, and zeroization pass with the documented new schedule.

### 11.2 Clean constraints, rebuild, and retest on FPGA

- [ ] Move XDC validation logic to ordinary Tcl and correct the intended MMCM LOCKED exception.
- [ ] Review asynchronous reset generation, the `LUTAR-1` alert, and reset release behavior.
- [ ] Review DSP pipeline warnings and improve inference where it benefits the measured design.
- [ ] Build with the same 25 MHz target first; confirm actual BRAM inference and substantially reduced LUT/register usage.
- [ ] Check setup, hold, pulse width, timing coverage, route completion, DRC, and methodology reports.
- [ ] Generate/program the new bitstream and repeat all six self-tests plus both ramp transforms.
- [ ] Save the new reports and compare them with the 58,469-LUT baseline.

**Completion criterion:** a newly identified bitstream passes hardware checks with measured area improvement and reviewed timing constraints.

### 11.3 Finish the Ibex interface contract and CPU-driven NTT test

- [ ] Choose and document the NTT base address. **`0x80002000` with a 4 KiB decoded region is a proposal, not an implemented address.**
- [ ] Extend the RAM/GPIO/UART address decoder and connect the accelerator's ordered RTL dependencies.
- [ ] Specify one request per accepted transaction, registered response timing, full-word writes, and CPU-visible error handling.
- [ ] Choose a common clock or an explicit clock-domain crossing; account for the current 50 MHz Ibex and 25 MHz NTT settings.
- [ ] Adapt the C polling driver with the selected address, ordering, bounded timeouts, and zeroization/recovery.
- [ ] Run actual Ibex firmware that loads public coefficients, starts forward/inverse NTT, checks every result, and prints PASS/FAIL.
- [ ] Exercise malformed accesses, partial-load aborts, repeated operations, faults, and reset in integrated simulation.

**Completion criterion:** Ibex firmware drives the NTT peripheral correctly through the real SoC bus. This milestone is still pending.

### 11.4 Adapt ML-DSA software and its memory requirements

- [ ] Establish the software-only ML-DSA baseline on the actual Ibex platform before substituting hardware transforms.
- [ ] Adapt startup, linker layout, UART/output, and application loading to the local minimal SoC.
- [ ] Measure code, globals, temporary polynomial buffers, and complete call-chain stack high-water usage.
- [ ] Resolve the memory mismatch: the current SoC has **64 KiB total RAM**, while the existing ML-DSA application targets **1 MiB RAM and a separately reserved 128 KiB stack**.
- [ ] Select larger BRAM-backed RAM, external memory, buffer reuse, or a reduced-memory implementation using the measured requirements. Signing alone currently has a documented 50,720-byte stack frame before nested calls.
- [ ] Start with firmware signature verification for the secure-boot goal, then add signing/key generation where required and feasible.

**Completion criterion:** the selected ML-DSA functions execute on Ibex with correct results and a measured safe memory/stack budget. A host or cross-compiled executable alone does not complete this task.

### 11.5 Use hardware NTT inside ML-DSA

- [ ] Retain a software fallback and replace the selected forward/inverse NTT calls with the verified driver.
- [ ] Preserve natural input order, FIPS output order, canonical coefficient ranges, and share handling.
- [ ] Resolve Montgomery scaling: software `invntt_tomont()` returns `R × INTT(a)`, with `R = 2^32 mod q = 4,193,792`, while the hardware inverse returns normalized standard residues.
- [ ] If retaining the software Montgomery pointwise operation, apply the required `R` conversion after the hardware inverse; otherwise use a consistently standard-domain multiplication path. Test complete polynomial composition, not only standalone transforms.
- [ ] Keep pointwise multiplication in software until a separate hardware operation is designed and verified.
- [ ] Recheck supported known-answer results, complete selected ML-DSA operations, and rejection of modified messages/signatures.

The separate software package records **115 supported pure ML-DSA-44 NIST cases passed**. Its 90 prehash/external-mu cases are outside the current API and are not counted as passes. See [software validation](/home/shaunak08/minor_project_fpga/quantacrypt-riscv/mldsa44_ibex/docs/VALIDATION.md).

**Completion criterion:** accelerated ML-DSA matches the selected software/reference behavior, including representation conversion and negative tests.

### 11.6 Build and benchmark the combined FPGA system

- [ ] Generate one integrated Ibex-plus-NTT bitstream and inspect its actual utilization and routing margin.
- [ ] Verify timing at the selected common/separate clocks and repeat CPU-driven NTT on the physical board.
- [ ] Run the selected full ML-DSA application and record successful verification and tamper rejection.
- [ ] Measure coefficient load, accelerator compute, result drain, and total driver cycles separately.
- [ ] Compare software-only and accelerated runs with identical CPU, clock, compiler, inputs, and measurement boundaries.
- [ ] Repeat variable-latency signing measurements where signing is included; record variability as well as the mean.
- [ ] Measure board power/energy if it is part of the evaluation, and archive benchmark conditions/results.

**Completion criterion:** the integrated configuration passes functionality and has reproducible end-to-end performance results. Adding two standalone resource counts does not prove the combined design will place and route.

### 11.7 Complete secure boot and encrypted-storage work

- [ ] Define trusted boot code, trusted public-key storage, the signed firmware format, and the memory/flash loading path.
- [ ] Verify firmware authenticity before allowing execution, and define failure, tamper, reset, and execution/debug policies.
- [ ] Test altered images, altered signatures, wrong keys, and version/replay handling according to the selected boot policy.
- [ ] Define the storage interface, key provisioning, nonce handling, and authenticated encryption/decryption for the AES-128 storage goal.
- [ ] Specify and implement ECDSA separately if it remains required; the NTT accelerator supports ML-DSA polynomial arithmetic.
- [ ] Define the protected share boundary and randomness/mask sources if a masked signing claim is required.
- [ ] Evaluate physical leakage/fault behavior before making resistance claims about the final implementation.

**Completion criterion:** firmware is authenticated before execution and the selected encrypted-storage/security features have passing functional and relevant security tests. The existing RAM-loaded firmware demonstration does not yet implement secure boot.

### 11.8 Keep final documentation and evidence consistent

- [ ] Update older README/readiness notes that still describe completed FPGA steps as pending.
- [ ] Document the final memory architecture, bus map, driver sequence, scaling conversion, and memory/stack budget.
- [ ] Preserve sources, dependency/tool versions, constraints, firmware, bitstreams, hashes, tests, timing/utilization, and benchmark results for each milestone.
- [ ] Add physical board identity, LED behavior, and repeated-reset evidence where still missing.
- [ ] Update the final report/presentation/demo guide with the optimized and integrated results as they become available.

**The next concrete milestone is: a two-share BRAM-based standalone NTT accelerator with passing regressions, lower measured LUT usage, a fresh timing-passing bitstream, and eight repeated hardware transform checks. The following integration milestone is Ibex firmware loading a polynomial, receiving correct NTT results, and reporting PASS through UART.**
