# FPGA, memory, and accelerator latency: a study guide

Prepared on 22 November 2026 from your questions, the saved FPGA results, and the current sources.

This is a learning roadmap for the concepts needed to interpret your results and plan integration. The checkpoints are things to learn or verify, not a judgment of your ability. Start with sections 1-5; the later sections connect them to the project.

For the implementation checklist and milestone pass criteria, use [PROTOTYPE_TARGETS.md](PROTOTYPE_TARGETS.md).

## 1. What has actually been demonstrated?

| Item | Current evidence |
| --- | --- |
| Ibex executes firmware on FPGA | Startup, RAM/GPIO PASS, and UART output in `fpga_run1` |
| A small custom C program runs on Ibex | Screenshot prints the greeting and `12 + 30 = 42` |
| Standalone NTT works on FPGA | Six forward/inverse self-test PASS lines, plus a custom ramp test |
| ML-DSA C implementation is correct on the development computer for its supported interfaces | Stored native/reference results, including 115 supported NIST cases |
| That ML-DSA program runs on your FPGA | Not tested, as you confirmed |
| Ibex controls NTT inside one integrated SoC | Still to implement and test |
| NTT acceleration reduces Ibex execution time | Still to measure |
| Complete accelerated ML-DSA is faster | Still to measure |

The current achievement is functional FPGA bring-up of both components. It gives you a working starting point for the acceleration experiment.

The earlier readiness guides describe the preparation stage and still contain pending-hardware statements. The November 16 screenshots provide newer standalone hardware evidence.

**Checkpoint:** Explain separately what ran on the PC, what ran on Ibex, and what ran in the standalone NTT circuit.

## 2. What is inside an FPGA?

An FPGA chip has a fixed supply of several different resources. Your RTL and constraints tell Vivado how to configure and connect them.

| Resource | Plain-language role | Example in this project |
| --- | --- | --- |
| LUT: look-up table | Implements small logic functions | Address decoding, arithmetic logic, selecting between data values |
| Flip-flop / FF | Stores a bit of state between clock edges | Controller state, counters, pipeline registers |
| BRAM: block RAM | Dedicated memory blocks built into the FPGA | CPU program/data RAM, accelerator coefficient storage |
| DSP block | Dedicated arithmetic hardware, especially multiplication | Modular multiplier product calculation |
| Clock resources | Distribute or generate clocks | MMCM and clock buffers |
| I/O | Connects the FPGA to board signals | UART, LEDs, reset |

The FPGA has these resources before you program it. Synthesis does not manufacture additional physical RAM or LUTs. It maps your requested hardware onto the existing resources. Placement and routing assign physical locations and wires.

The board also has components outside the FPGA. Using external memory requires its own controller and integration; it is not automatically available to Ibex because it exists on the board.

**Checkpoint:** Explain why a design can run out of LUTs while still having unused BRAM or DSP capacity.

## 3. What does LUT percentage mean?

For the NTT target, the saved reports use 63,400 available LUTs:

| Saved synthesis view | Used LUTs | Percentage |
| --- | ---: | ---: |
| Original | 69,819 | 110.12% |
| Medium optimization | 58,602 | 92.43% |

The percentage is `used LUTs / available LUTs * 100`. It measures occupied logic capacity. It is not the fraction of execution time spent computing, a CPU load reading, or a power measurement.

110% means the mapped design requests more LUTs than the device contains. The original placement error records that capacity problem. At 92.43%, 4,798 LUTs remain in that saved view. The utilization screenshot has an out-of-date-design banner, so retain an exported routed utilization report from the successful build for the final result table.

The integrated design needs room for Ibex, its interfaces, peripherals, and the accelerator. The final resource total must come from the combined build. Adding percentages from reports for different FPGA sizes is misleading; some saved Ibex screenshots target a 35T device, while the NTT target is 100T.

### Does a larger LUT percentage increase latency?

There is no direct conversion from LUT percentage to latency.

- More parallel arithmetic can consume more LUTs and finish in fewer cycles.
- Sharing one arithmetic unit can save area and require more cycles.
- Unnecessarily large memory multiplexers can consume many LUTs without doing more useful arithmetic.
- A densely occupied device can be harder to route. Longer paths can limit the clock frequency or prevent timing closure.

If a design still takes the same number of cycles and runs at the same clock, its latency is unchanged even if synthesis lowers LUT usage. The medium optimization run proves a resource reduction; it does not, by itself, prove a speed improvement.

**Checkpoint:** Give one reason that increasing hardware resources could improve speed, and one reason it could fail to improve speed.

## 4. What is BRAM-compatible memory?

The accelerator must store coefficients while it performs the NTT. The current core declares:

```systemverilog
logic [22:0] mem0 [0:255];
logic [22:0] mem1 [0:255];
```

These arrays request two memories of 256 words, each word 23 bits wide. Together they hold 11,776 bits, or 1,472 bytes of coefficient information. They are the two arithmetic-share memories.

An array declaration describes the required behavior. It does not guarantee that Vivado will use a physical BRAM. The surrounding read, write, and reset logic determines which FPGA implementation can support that behavior.

The current RTL reads two coefficients per lane for a butterfly, writes two results, and exposes an asynchronous output read. Multiple indexed writes inside the controller and the output access pattern make straightforward BRAM inference difficult. Registers and their selection/write logic can consume much more general logic than a dedicated memory block.

**BRAM-compatible memory means writing the memory's behavior in a form that the FPGA's BRAM hardware supports, so Vivado can map the array into it.**

A typical implementation uses synchronous reads and explicit memory ports. A true dual-port memory has two independently addressed access ports. The controller schedules loads, butterfly reads/writes, output reads, and scrubbing onto those ports.

Conceptually:

```text
Current implementation concern:
coefficient arrays -> many storage registers + selection/write logic

Proposed memory implementation:
coefficient arrays -> dedicated BRAM blocks + port/control logic
```

This is an area investigation supported by the source structure. Hierarchical utilization and memory-inference messages are needed to establish exactly how much area it will save.

### What changes when reads become synchronous?

For the proposed synchronous memory, a read address is presented and data becomes available after a clock edge. The controller must wait/capture that data before using it. It must also hold output data stable if the receiver is waiting.

The rewrite can change cycle counts. It may greatly improve area even if it adds some cycles. The effect on clock frequency and total latency needs measurement after the change.

Memory contents should be cleared through scheduled writes, preserving the existing scrub/zeroization behavior. Resetting an entire array in a way the hardware cannot implement can prevent BRAM inference. Adding only `ram_style = "block"` does not repair an incompatible access pattern.

**Checkpoint:** Explain why two RTL arrays of the same size can produce very different FPGA utilization.

## 5. Two different memory changes are being discussed

| Change | Whose memory? | Purpose |
| --- | --- | --- |
| Make NTT coefficient storage BRAM-compatible | Accelerator-local memory | Reduce the LUT cost of implementing the existing coefficient storage |
| Increase Ibex program/data RAM | CPU-visible system memory | Give ML-DSA enough room for code, buffers, and stack |

These address separate problems. Making the NTT storage use BRAM does not automatically increase Ibex's RAM. Increasing CPU RAM does not automatically fix the NTT storage's LUT usage. Both consume resources from the same FPGA, so budget them together.

### Why does the ML-DSA program need more RAM?

Your small C program has a few variables and a few strings. ML-DSA keeps polynomial matrices, vectors, keys, signatures, and temporary values in memory.

There are three main categories:

- **Code and constants:** machine instructions and read-only values.
- **Static data:** buffers that exist for the life of the program, including zero-initialized BSS.
- **Stack:** space used by function calls and local working arrays. Nested calls can add to the active requirement.

The stored RV32 build reports:

| Category | Bytes |
| --- | ---: |
| Code/constant data | 16,089 |
| Initialized writable data | 52 |
| Zero-initialized static data | 6,364 |
| Signing function's individual stack frame | 50,720 |
| Stack reservation in the existing linker | 131,072 |

Code plus static data is 22,505 bytes. Adding just the signing frame gives 73,225 bytes, already greater than the current 65,536-byte system RAM, before accounting for nested calls. These figures belong to the recorded compiler build; different flags or refactoring can change them.

The current board guide describes 64 KiB RAM and a 4 KiB stack reservation. The unchanged ML-DSA image does not fit that layout. A reserved stack is an allocation, not a measurement of actual usage; measure call-chain stack high-water on the target.

### Do we have to synthesize more RAM?

For the straightforward implementation, enlarge the SoC's RAM configuration so more of the FPGA's existing BRAM capacity is allocated to CPU memory. Then rebuild the FPGA design and rebuild firmware for that actual memory map.

This requires coordinated changes to the hardware RAM depth/address decoding, firmware linker regions and stack, and the memory initialization/loading flow. Changing only a linker size cannot create hardware memory. Changing only hardware memory does not update the firmware's assumptions.

A 256 KiB CPU RAM configuration is a reasonable initial planning target because it accommodates the current 128 KiB stack reservation and recorded static image. It is not a proven minimum or a guarantee of integrated fit. Confirm the available BRAM budget and the implemented memory configuration first.

Another route is to reduce/reuse ML-DSA workspaces. Moving an array from stack to a global changes where it lives but does not by itself reduce total memory.

The NTT accelerator's small local memory does not replace all ML-DSA working memory. It holds a polynomial's two shares, while the algorithm maintains additional state.

**Checkpoint:** Explain why changing a C linker script alone cannot increase the RAM physically implemented for Ibex.

## 6. What does the supplied ML-DSA C program do?

The supplied demo is a complete software baseline for pure ML-DSA-44. It generates keys, signs a fixed message, verifies the signature, and checks rejection after message/signature modification. Its NTT, inverse NTT, SHAKE, and polynomial arithmetic all run in C. It does not call the FPGA NTT accelerator yet.

Existing documentation is available:

- [Beginner demo guide](mldsa44_ibex/mldsa44_ibex/docs/DEMO_GUIDE.md): the demo's steps and output.
- [Code walkthrough](mldsa44_ibex/mldsa44_ibex/docs/CODE_WALKTHROUGH.md): how keygen, signing, verification, and NTT arithmetic work internally.
- [ML-DSA README](mldsa44_ibex/mldsa44_ibex/README.md): API, platform assumptions, build instructions, and measurement scope.
- [Validation record](mldsa44_ibex/mldsa44_ibex/docs/VALIDATION.md): what was tested and the memory figures above.

Its existing platform layer targets Ibex Simple System, including different RAM/output addresses from your custom board SoC. Port startup, linker layout, output, and completion behavior before a board run. Enough RAM is one requirement; platform compatibility is another.

**Checkpoint:** Explain why the first software-only FPGA run is useful even though the project goal is hardware acceleration.

## 7. How do cycles become latency?

Latency is the elapsed time to finish a defined operation:

```text
time in seconds = clock cycles / clock frequency in Hz
```

At 25 MHz, one cycle takes 40 ns. The current core's simulation checks record:

| Operation | START-to-DONE cycles | Calculated duration at 25 MHz |
| --- | ---: | ---: |
| Forward NTT | 6,144 | 245.76 microseconds |
| Inverse NTT | 7,680 | 307.20 microseconds |

These are compute-only calculations from the verified cycle schedule and configured clock. They are not a measured FPGA software-versus-hardware speedup. BRAM/controller changes require updating these counts.

The approximately 16.5 seconds printed by the PC NTT tests include serial transactions and host overhead. They describe that testing path, not the accelerator's compute duration.

Ibex will access the integrated NTT through the SoC bus. UART can print results after a benchmark; it should not be inside the timed computation interval.

Clock comparisons matter: 10,000 cycles at 50 MHz take 200 microseconds; 10,000 cycles at 25 MHz take 400 microseconds. Compare software and accelerated builds at a matched clock where possible, and always report both frequency and cycles.

**Checkpoint:** Explain why a design that uses fewer cycles can still take longer in seconds if its clock is lower.

## 8. Is the accelerator reducing latency yet?

That speedup has not been established by the current results. The accelerator works correctly, but the corresponding software time on Ibex has not been compared with an integrated offload time.

For one NTT, measure:

```text
T_software = time for the software NTT on Ibex

T_offload = prepare/convert data
          + write inputs
          + start and wait
          + hardware computation
          + read outputs
          + any required output conversion

speedup = T_software / T_offload
```

Include any cleanup/wait needed before the next operation when measuring repeated-operation throughput. The current MMIO protocol transfers two shares: at least 512 input stores and 512 output loads per transform, plus control/status operations.

An illustrative example, not a project measurement:

| Operation | Example time |
| --- | ---: |
| Software NTT | 1.00 ms |
| Hardware computation | 0.25 ms |
| Preparation, transfer, and control | 0.35 ms |
| Total offload | 0.60 ms |

The useful speedup is `1.00 / 0.60 = 1.67x`. Comparing only the 0.25 ms core computation would overstate the application benefit.

If speedup is above 1, the measured operation is faster. If it is 1, it is unchanged. Below 1 means the offload path is slower for that benchmark. Correct hardware alone does not decide which result you will get.

### Full ML-DSA speedup is a separate measurement

ML-DSA also spends time on hashing, sampling, pointwise products, packing, and other operations. An NTT speedup improves only the accelerated portion.

Illustrative example: if transforms account for 60% of the original time and become 4x faster, with the rest unchanged, total speedup is:

```text
1 / (0.40 + 0.60 / 4) = 1.82x
```

Use a transform speedup that already includes offload costs. Measure the actual fraction instead of assuming 60%. Signing also has rejection attempts, so record multiple runs and report its latency variation.

**Checkpoint:** Explain why a 4x faster NTT does not imply a 4x faster signer.

## 9. What should the first benchmark collect?

First port and run the software baseline on Ibex with sufficient memory. Then integrate a minimal MMIO-controlled NTT and compare the same inputs. Offload forward NTT first; the hardware's normalized inverse needs conversion to match Dilithium's Montgomery-scaled inverse.

| Measurement | Why collect it? |
| --- | --- |
| Software forward/inverse NTT cycles | Baseline on the actual CPU |
| Total offload cycles | Measures the benefit seen by firmware |
| Preparation, load, compute/wait, readback/conversion breakdown | Identifies the main remaining costs |
| Complete keygen/sign/verify time | Measures the benefit at algorithm level |
| CPU/fabric clock and compiler settings | Makes comparisons interpretable |
| Correctness results for the same vectors | Establishes that the timed operations do the same job |
| LUT/FF/BRAM/DSP and routed timing | Shows the hardware cost and achievable clock |
| Stack high-water | Checks the actual firmware RAM requirement |

Start the counter before a complete operation and stop after its result is available. Print after stopping. Compare equivalent coefficient ordering/scaling and account for wrapper conversion costs. Keep seeds/randomness and test inputs controlled when comparing signing runs.

A useful project result is a measured correctness/performance/resource trade-off. If transfer dominates, possible later improvements include a more efficient interface or retaining data near the accelerator. Those choices should follow measurements.

## 10. Study order and references

1. Read sections 1-5 here: FPGA resources, LUT occupancy, BRAM inference, and the two memory budgets.
2. Read [DEMO_GUIDE.md](mldsa44_ibex/mldsa44_ibex/docs/DEMO_GUIDE.md), then open `examples/demo.c` alongside it.
3. Read sections 7-9 here: cycles, elapsed time, and the benchmark.
4. Read [NTT FPGA learning guide](ntt_accelerator/docs/FPGA_LEARNING_GUIDE.md), especially the RTL, resource, and performance explanations.
5. Read [MMIO.md](ntt_accelerator/docs/MMIO.md) for how Ibex will load/start/read the accelerator.
6. Read [ML-DSA code walkthrough](mldsa44_ibex/mldsa44_ibex/docs/CODE_WALKTHROUGH.md) for the algorithm internals.
7. Read [SECURITY.md](ntt_accelerator/docs/SECURITY.md) before defining attack simulations or masking claims.

The immediate questions to resolve experimentally are the inferred memory implementation, integrated resource budget, target firmware RAM usage, and measured offload speedup. This guide documents them without claiming they have already been resolved.

### Evidence and source map

- [November 16 work record](../../04_Standalone_Tests/Ibex_UART_and_Custom_C/WORK_RECORD_2026-11-16.md) and [small C program guide](../../04_Standalone_Tests/Ibex_UART_and_Custom_C/RUN_YOUR_OWN_C_PROGRAM.md): custom SoC RAM, UART, clock, and program-loading assumptions.
- [Original NTT utilization](../../05_Images_and_Videos/03_Lab_Photos_and_Shared_Images/WhatsApp%20Image%202026-11-16%20at%205.49.42%20PM.jpeg) and [optimized utilization view](../../05_Images_and_Videos/03_Lab_Photos_and_Shared_Images/WhatsApp%20Image%202026-11-16%20at%207.51.32%20PM.jpeg): saved LUT figures.
- [NTT self-test screenshot](../../05_Images_and_Videos/03_Lab_Photos_and_Shared_Images/WhatsApp%20Image%202026-11-16%20at%207.51.34%20PM.jpeg): physical-board correctness results and host elapsed times.
- [Current coefficient-memory RTL](ntt_accelerator/rtl/ntt_accelerator.sv) and [NTT README](ntt_accelerator/README.md): memory access pattern, cycles, transform contract.
- [ML-DSA validation](mldsa44_ibex/mldsa44_ibex/docs/VALIDATION.md) and [stored signing stack report](mldsa44_ibex/build/ibex/src/sign_core.su): recorded firmware memory figures.
- [ML-DSA linker](mldsa44_ibex/mldsa44_ibex/platform/ibex/link.ld) and [output/cycle helpers](mldsa44_ibex/mldsa44_ibex/examples/platform.c): current platform assumptions.
