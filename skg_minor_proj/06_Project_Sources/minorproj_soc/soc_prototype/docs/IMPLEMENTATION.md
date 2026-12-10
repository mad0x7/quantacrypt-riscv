# What was created and why

Date: 22 November 2026. This package implements the local preparation work for
the existing T1–T8 target list and leaves physical FPGA acceptance to the lab.

| Target | Local handoff status | What remains in the lab |
| --- | --- | --- |
| T1 | Configuration frozen; decoder/header/linker/ELF/MEM consistency passes | Confirm the selected Arty A7-100T build on your board |
| T2 | Full report reviewed; separate synchronous-memory NTT built and regressions pass | Confirm BRAM inference, combined resources and routed timing |
| T3 | Board startup/runtime/RAM port and baseline firmware built; mode 0 passes actual Ibex simulation | Program baseline, capture cycles/stack, repeat reset |
| T4 | Adapter and actual Ibex error paths pass simulation | No remaining local adapter implementation step |
| T5 | CPU two-share NTT/recovery firmware passes two simulated boots | Demonstrate P1 with integrated bitstream |
| T6 | Selectable forward ML-DSA passes native cases and actual Ibex comparison | Demonstrate P2 and supported reference cases on FPGA |
| T7 | Inverse scaling, independent products and both-direction application checks pass | Demonstrate P3 on FPGA |
| T8 | Matched simulation benchmark includes complete caller overhead | Repeat the matched benchmark on the routed board build |
| T9/T10 | Test stimuli, pass criteria, capture and evidence packaging documented | Run experiments and preserve the demonstrated physical package |

See [measured results](SIMULATION_RESULTS.md) for the final driver and image
identity, and [the FPGA guide](FPGA_RUN_GUIDE.md) for your test sequence.

## Frozen hardware and firmware configuration (T1)

| Region/property | Contract |
| --- | --- |
| Board/part | Arty A7-100T, `xc7a100tcsg324-1` |
| CPU | Imported/pinned Ibex, RV32IMC plus machine CSRs, FPGA register file, fast M, cache disabled |
| Common clock | 25 MHz, MMCM 100 MHz input → 800 MHz VCO → divide 32 |
| CPU RAM | `0x00000000..0x0003ffff`, 256 KiB, executable/writable, synchronous instruction/data ports |
| Reset entry | `0x80`; vector table base zero |
| Reserved stack | `0x00020000..0x0003ffff`, 128 KiB, stack pointer starts at `0x40000` |
| GPIO | `0x80000000`: final 2 = success, 15 = failure |
| UART | TX `0x80001000`, busy status `0x80001004`, 115200 8N1, actual divisor 217 |
| NTT | Full 4 KiB decode at `0x80002000`, existing offsets `0x00..0x14` |
| Ownership | One CPU owner, synchronous blocking polling, no interrupts/DMA/CDC |

`config.json`, hardware decoder/depth, `sw/board.h`, linker and startup embody
these choices. Link assertions reject images overlapping the stack. Changing the
linker alone does not change RAM hardware. NTT has no identity register; the NTT1
PING value belongs to the standalone binary UART wrapper.

## Separate memory optimization (T2)

`ntt_accelerator/optimized` selects an alternate module with the original interface.
Each share has its own `256 × 23` array. Two posedge-only processes provide the
two physical ports; neither memory nor memory-read register has a reset. All
load, butterfly, scale, output-clear and scrub writes pass through those ports.
Read-during-write values are not used for computation; butterfly addresses differ.
Both ports take enables, addresses and write data from clock-only command
registers so asynchronous reset cannot directly change the BRAM pins.

`S_READ → S_READ_WAIT → S_CAPTURE → S_ISSUE → S_WAIT` accounts for command and
synchronous read latency. `S_OUT_READ → S_OUT_WAIT → S_OUT_CAPTURE → S_OUTPUT`
exposes a buffered pair. Between popped pairs there are three fetch clocks. Valid
remains low during the fetch and the pair stays stable under backpressure. DONE
coincides with the first valid output pair.

START-to-DONE is **8,195 forward / 10,243 inverse** clocks, measured in regression.
At 25 MHz these are 327.80/409.72 µs compute-only. The previous BRAM schedule was
7,170/8,962; the original non-BRAM variant was 6,144/7,680. The older caller
benchmarks are historical and do not cover the new schedule.

Scrubbing writes 256 zeros, then uses two cleanup clocks to overwrite memory
read registers with an already-zero word and complete control cleanup: 258 clocks.
Reset/zeroize immediately hide outputs, clear resettable arithmetic/output state,
and stop issuing new commands. A write already staged can complete on the next
edge. The full scrub after release clears both banks and their read and command
registers before input is re-enabled; this is not instantaneous physical erasure.

Separate core/MMIO test copies retain reference, sharewise, fixed-trace,
output-stall and zeroization coverage with the revised schedule. The original
working RTL and FPGA sources remain available.

## CPU transactions (T4/T5)

`ibex_ntt_bridge.sv` grants one request when idle, issues one NTT MMIO request
on the accepted edge, and captures its registered reply on the following edge.
While pending, grants are suppressed. Full physical decode prevents low-offset
aliases. Every request completes once, including errors; unsupported strobes,
offsets and ordering become CPU load/store access errors through `data_err`.

The SoC matches this reply to its existing two-edge RAM/MMIO response timing.
RAM expands from 16,384 to 65,536 words with 16-bit word indices and an 18-bit
byte address region. RAM staging/read/write processes keep the original absence
of reset to permit BRAM inference; reset can allow an already staged RAM store
to complete, as in the imported platform.

The `ntt` firmware checks all 24 independent vector cases, individual nonzero
shares and reconstruction; then checks bounded-wait behavior, mid-compute
zeroization, and successful reuse. The FPGA is controlled by Ibex loads/stores.
The PC collects printable UART output in this integrated configuration.

## Firmware, reset and memory (T3)

`sw/start.S` uses the board vector/entry map, restores `.data` from an immutable
load-image duplicate, clears BSS, enables mcycle/minstret, disables interrupts,
and paints the stack with `0xa5a5a5a5` before calling C. Retained-RAM resets can
therefore rerun the same program even after writable globals were modified.
The duplicate is immutable by software convention; this is a bring-up memory,
not a hardware-protected boot ROM.

`board_platform.c` supplies UART, rollover-safe RV32 cycle reads, freestanding
memory routines, stack high-water output and trap reporting. Paint-based stack
use is a high-water estimate; the lower guard must remain intact, and reserve
margin is required because untouched padding can hide some stack-pointer movement.
The imported C package's signing frame is 50,720 bytes before nested calls;
the physical test must confirm complete-call-chain use.

## ML-DSA representation and selected acceleration (T6/T7)

Original vendored arithmetic is preserved. `ntt_software.c` copies its NTT routine
with names changed. `ntt_dispatch.c` selects:

| Mode | Forward | Inverse |
| --- | --- | --- |
| 0 | Software | Software |
| 1 | Hardware | Software |
| 2 | Hardware | Hardware plus required scaling |

Signed/lazy C inputs are canonicalized modulo q. Hardware forward ordering
matches software modulo q. Hardware inverse is normalized; C expects
`R × INTT` where `R=4193792`. After reconstruction, Montgomery reduction of
`x × R²`, with `R²=2365951`, produces the required centered `x × R` output.
The software Montgomery pointwise arithmetic remains unchanged.

Residue conversion uses a rounded radix-2^23 fold instead of a CPU divide:
the rounded quotient is in [-256,256] for every int32 input, its product with q
fits int32, and the remainder lies between -6,283,009 and 6,283,008. Adding q to
a negative remainder makes it canonical. Full-width boundary/random C checks
compare this conversion with ordinary `%` independently.

The board-only transfer routine checks input readiness once before the complete
load. With interrupts disabled, exclusive ownership, and already-canonical inputs,
readiness remains asserted through all 256 pairs; checking it before every pair
is redundant. START, each output pair and post-scrub still use bounded status
polls. The generic two-share driver remains unchanged and is used in the CPU NTT
test; application transfer uses the board-specific zero-second-share path.

Application offload uses share0=coefficient/share1=0; it is a functional prototype,
not a masked signer. The hardware two-lane behavior is separately tested with
nonzero shares. Ordinary CPU/MMIO paths and software buffers are outside the
protected lane boundary. Static temporary driver arrays are cleared after each
success; a fatal failure halts after requesting accelerator zeroization, and reset
clears software BSS. Internal ML-DSA stack frames are not all scrubbed.

Host tests run all 115 supported ACVP cases in each arithmetic mode. Host modes
1/2 use a standard-domain transform model and establish the conversion/application
contract; actual bus execution is checked by RTL/full-system simulation and FPGA.
The 90 prehash/external-mu cases are explicitly outside the implemented API.
`kat` builds one supported NIST case at a time so the full corpus need not fit RAM.

## Caller-visible benchmarks (T8)

`compare` runs identical seeded keygen, three identical signing calls, successful
verification and tamper/malformed-input checks in modes 0/1/2. Every mode checks
public/secret-key and signature bytes against native software reference fixtures.
Separate forward/inverse microbenchmarks compare software against total offload.
The timer surrounds the call; UART printing follows it.

Total offload includes canonicalization, input validation/transfers, ZEROIZE and
pre-scrub, start/wait, output transfers, post-scrub, reconstruction/scaling,
software clearing and statistics overhead. `NTT_STATS` separates conversion,
driver and output mapping/clearing. Driver contains both compute and bus work;
it is not a hardware compute counter. Signing samples use identical public test
inputs; use additional inputs to characterize rejection-loop variation.

`analyze_benchmark.py` records cycles, ms at the configured clock, sample range,
mean and matched speedup. Values below one are a failure of the latency goal,
even if the hardware is functionally correct. Pair board numbers with the exact
bitstream, routed resources and timing. A software-versus-hardware transform
comparison alone does not establish faster complete signing.
