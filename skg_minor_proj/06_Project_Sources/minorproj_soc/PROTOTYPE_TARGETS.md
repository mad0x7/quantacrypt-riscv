# Targets for the working Ibex + NTT prototype

Created on 22 November 2026. Use this as the project's working checklist.

Local implementation package: [soc_prototype](soc_prototype/README.md).
The separate [BRAM NTT variant](ntt_accelerator/optimized/README.md), integrated
RTL, board firmware modes, reference cases and build/benchmark tools are prepared.
Use [local verification](soc_prototype/docs/VERIFICATION.md) for completed checks
and [the FPGA run guide](soc_prototype/docs/FPGA_RUN_GUIDE.md) for the lab work,
including T9/T10. Physical pass criteria below remain the checklist authority.

Cross off a target only when its pass criteria have been demonstrated. Record the source/build identity and the relevant log/report beside the checkbox. A screenshot of synthesis or a successful build alone cannot establish firmware or numerical correctness.

## Already demonstrated

- [x] Ibex executes the original bring-up firmware on FPGA: UART startup and RAM/GPIO PASS.
- [x] A small custom C program executes on Ibex: greeting and `12 + 30 = 42`.
- [x] Standalone NTT executes correctly on FPGA: six self-test PASS lines, plus custom ramp forward/inverse checks.

Evidence: screenshots in [fpga_run1](fpga_run1/). These results do not yet establish integrated ML-DSA execution or speedup.

## What counts as a prototype?

| Milestone | Demonstration |
| --- | --- |
| P1: CPU-controlled accelerator | One FPGA bitstream runs Ibex firmware that submits polynomials to NTT over the SoC bus and checks every returned coefficient |
| P2: complete algorithm prototype | ML-DSA-44 keygen/sign/verify runs on Ibex with forward NTT offload enabled; results match the software baseline |
| P3: forward and inverse offload | The ML-DSA pipeline uses both transform directions with the correct ordering/scaling and passes the same comparisons |
| Performance target | A matched benchmark demonstrates lower total latency for the chosen operation, including offload overhead |

P2 is the first end-to-end algorithm prototype. Inverse and pointwise arithmetic may remain in software at that milestone. P3 extends the acceleration coverage. Pointwise multiplication is not currently an operation exposed by the NTT block.

The initial scope is pure ML-DSA-44 key generation, signing, and verification. Additional algorithms need separate firmware, compatibility checks, and benchmarks.

## T0. Preserve the working starting point

- [ ] Save the exact working 100T Ibex project: RTL, constraints, firmware source/image, build settings, and bitstream.
- [ ] Save the exact working optimized NTT project with the same categories of files.
- [ ] Collect exported routed utilization/timing/DRC reports and the NTT host JSON report from those runs.

**Pass:** Both standalone demonstrations can be repeated from the saved projects. Record FPGA part, Vivado version, clocks, optimization settings, source identity, and bitstream hash. Earlier screenshots include different Ibex target sizes, so identify the successful 100T project explicitly.

The local `fpga_run1` folder contains screenshots and notes, not the complete working Vivado projects or the referenced host JSON files. Preserve those from the machine used for the builds.

Evidence / date: ______________________________

## T1. Freeze the first integration configuration

- [x] Write one memory map covering RAM, existing UART/LED registers, and a free aligned NTT register window.
- [x] Keep the existing RV32IMC + machine-CSR firmware target unless a verified board configuration requires otherwise.
- [x] Select one common system clock for the first prototype; 25 MHz is the simplest starting proposal. Update UART dividers and constraints consistently.
- [x] Specify single-owner, polling-based NTT access, including bounded waits and error handling.

**Pass:** The hardware decoder, firmware register definitions, memory depth, linker regions, reset entry, and clock configuration agree. There are no address overlaps. A dual-clock implementation requires a transaction CDC bridge and separate verification before use.

Completed locally, 22 November 2026: [configuration](soc_prototype/config.json),
[implementation contracts](soc_prototype/docs/IMPLEMENTATION.md), and
`soc_prototype/tools/check_config.py` agree for all prepared firmware images.

Evidence / date: ______________________________

## T2. Establish an integrated FPGA resource budget

- [ ] Inspect hierarchical NTT utilization and memory-inference messages to identify the dominant LUT cost.
- [ ] Implement synchronous BRAM-compatible coefficient memories if that diagnosis is confirmed; preserve the two share lanes and scheduled scrubbing.
- [ ] Update the controller for memory read latency and stable output buffering.
- [ ] Rerun affected arithmetic/core/MMIO regressions, preserving numerical comparisons, reset/zeroization, and output-stall checks. Record the new START-to-DONE cycles.
- [ ] Budget CPU RAM provisionally at 256 KiB, or document a smaller size supported by measured firmware memory needs.
- [ ] Synthesize the combined Ibex, RAM, peripherals, adapter, and NTT design and inspect all resource categories.

**Pass:** Memory maps as intended, regressions pass, and combined utilization fits the target. Record LUT/FF/BRAM/DSP use and remaining capacity. Aim for routing/expansion headroom; a percentage below 100 alone does not establish implementation success. Require timing closure and acceptable DRC results on the integrated routed build before programming it.

High synthesis optimization is an optional comparison, not a substitute for this investigation or a required prerequisite.

Evidence / date: ______________________________

## T3. Run the software-only ML-DSA baseline on Ibex

- [ ] Port the ML-DSA startup, linker, UART output, and completion behavior to the actual board SoC.
- [ ] Build firmware for the implemented RAM size and reserve sufficient stack.
- [ ] Run keygen, signing, successful verification, modified-message rejection, and modified-signature rejection on Ibex.
- [ ] Measure stack high-water and keygen/sign/verify cycles. Print after timed intervals.
- [ ] Check repeated runs after reset; account for initialized-data restoration in a design whose RAM retains contents across CPU reset.

**Pass:** The FPGA prints the expected PASS lines and `ALL TESTS PASSED`, the outputs match the reference, and measured stack usage fits the reserved region with documented margin. Save this runnable software-only build as the baseline.

The unchanged stored ML-DSA image exceeds the board's current 64 KiB layout and targets Simple System addresses. More RAM and platform porting are coordinated requirements; changing the linker alone does not allocate hardware RAM.

Read: [demo guide](mldsa44_ibex/mldsa44_ibex/docs/DEMO_GUIDE.md), [validation](mldsa44_ibex/mldsa44_ibex/docs/VALIDATION.md).

Evidence / date: ______________________________

## T4. Verify the Ibex-to-NTT bus adapter in simulation

- [x] Decode the complete physical NTT address window before passing its register offset to `ntt_mmio`.
- [x] Generate exactly one peripheral request for each accepted CPU transaction.
- [x] Return exactly one correctly ordered response, carrying read data or an error.
- [x] Check delayed grants/responses, status reads, input writes, output reads, unsupported write strobes, invalid offsets, and reset handling.
- [x] Confirm that output share-1 reads consume exactly one coefficient pair and that error handling cannot leave firmware waiting forever.

**Pass:** The adapter and firmware run a complete checked transform in simulation. Request/response counts and coefficient order are correct; delayed bus traffic produces no duplicates or losses. Peripheral errors reach the intended CPU exception/error path.

Completed locally, 22 November 2026: [verification](soc_prototype/docs/VERIFICATION.md),
10,551 checked bridge responses, complete actual Ibex NTT tests on two boots,
and dedicated CPU load/store access-error probes (mcause 5/7).

The current NTT MMIO has STATUS but no identity register. The standalone UART PING identity belongs to its UART wrapper; do not assume it is exposed through direct NTT MMIO.

Read: [MMIO contract](ntt_accelerator/docs/MMIO.md), [polling driver](ntt_accelerator/sw/ntt_accelerator.h).

Evidence / date: ______________________________

## T5. Demonstrate P1 on the FPGA

- [ ] Build, route, and program one integrated bitstream with Ibex, memory, UART, and NTT.
- [ ] Have C firmware load 256 coefficient pairs, START, wait with a bound, and read the results through MMIO.
- [ ] Compare every coefficient against an independent reference for impulse, ramp, random, and boundary inputs, in both transform directions.
- [ ] Include nonzero two-share tests and consecutive transforms with cleanup between them.
- [ ] Test reset/zeroize during an operation and demonstrate recovery with a correct later transform.

**Pass:** Ibex firmware reports zero coefficient mismatches and reliable repeated-operation/recovery results on the FPGA. PC UART is used to collect output; it is not the path controlling the NTT computation in this milestone.

Evidence / date: ______________________________

## T6. Demonstrate P2: ML-DSA with forward NTT offload

- [ ] Keep software and accelerated paths selectable for comparison.
- [ ] Replace forward polynomial-transform calls with the verified MMIO driver, canonicalizing signed/lazy software coefficients for hardware input.
- [ ] Check output ordering and reconstruction against software NTT modulo q.
- [ ] Run complete ML-DSA keygen/sign/verify through the accelerated path.
- [ ] Reuse the supported NIST/reference vectors with identical seeds, messages, contexts, and signing randomness; compare expected key/signature bytes and verification decisions.

**Pass:** Software and forward-offloaded paths agree for the supported vector suite, including rejection cases, and the complete demonstration works repeatedly on the FPGA. Stream or split test vectors into batches if storing the whole corpus would exceed RAM. Save a machine-readable result summary rather than counting skipped interfaces as passes.

Evidence / date: ______________________________

## T7. Demonstrate P3: add inverse NTT offload

- [ ] Preserve Dilithium's inverse scaling contract through explicit conversion, or implement a consistently verified standard-domain pipeline.
- [ ] Compare each transform direction independently against the reference.
- [ ] Check polynomial products against an independent negacyclic multiplication model, not only NTT/inverse round trips.
- [ ] Rerun the complete software-versus-accelerated ML-DSA comparisons.

**Pass:** Both transform directions are used by ML-DSA with zero reference mismatches. Keep pointwise multiplication in software unless a separate verified hardware operation is implemented.

Evidence / date: ______________________________

## T8. Establish the measured latency benefit

- [ ] Choose the primary performance target before reporting results: forward NTT first, then an application operation such as signing.
- [ ] Measure software NTT and total offload cycles at a matched clock and CPU/compiler configuration.
- [ ] Include conversion, input transfer, control/wait, output transfer, and driver cleanup in the caller-visible measurement. Break down major costs where useful.
- [ ] Measure complete keygen/sign/verify on the same inputs and record repeated signing-run variation.
- [ ] Report cycles, clock frequency, elapsed time, speedup, and integrated resources together.

**Pass for measurement:** A reproducible comparison report exists with matching numerical outputs and explicit timing boundaries.

**Pass for the performance goal:** Total accelerated latency is lower than software latency for the chosen primary operation: `speedup = software_time / accelerated_time > 1`. Until then, leave the performance goal unchecked. If transfer/conversion dominates, use the breakdown to select an interface or scheduling improvement, then repeat the affected comparison.

The PC self-test's approximately 16.5-second elapsed time is not a core latency benchmark. START-to-DONE cycles alone do not measure the application's offload cost.

Evidence / date: ______________________________

## T9. Firmware robustness and attack experiments

- [ ] Run tampered-message/signature/context/public-key and malformed-input tests supported by the firmware API; require the expected verification decision without crashes or hangs.
- [ ] Exercise invalid accelerator command/access ordering, timeout handling, reset, zeroization, and successful reuse afterward.
- [ ] Inspect residual software and accelerator state according to the buffers/regions the design promises to clear.
- [ ] Inject controlled RTL faults into coefficient memory, twiddle data, or control and record the resulting behavior: wrong output, rejection/detection, timeout, or recovery.
- [ ] State the experiment scope and any observed failures, including faults that are not detected.

**Pass:** Normal/invalid-input behavior and recovery are checked, and fault experiments have documented stimuli and outcomes. An undetected fault is a finding, not a passing protection test. Exploratory timing/toggle measurements do not establish physical side-channel resistance or a protected complete signer.

Read: [security scope](ntt_accelerator/docs/SECURITY.md).

Evidence / date: ______________________________

## T10. Freeze and package the demonstrated prototype

- [ ] Preserve the final source, constraints, firmware ELF/image, bitstream, tool settings, and rebuild/run instructions.
- [ ] Save routed utilization/timing/DRC, numerical/reference results, latency report, and robustness/fault results from identified builds.
- [ ] Repeat the demonstration from a fresh programming/reset sequence and have another team member follow the instructions.
- [ ] Label exactly which milestone is achieved: P1, P2, P3, and whether the performance goal is met.

**Pass:** A teammate can reproduce the stated prototype result from the preserved package. The final report separates functional success, measured speedup, and security experiment findings.

Evidence / date: ______________________________

## Recommended order

Start with **T0 and T1**. Memory/resource work in **T2**, software porting in **T3**, and adapter verification in **T4** can progress independently once the shared configuration is agreed. Converge at **T5**, then **T6**, **T7**, and **T8**. Add robustness checks while each stage is developed; run the broader **T9** experiments once the complete path works. Finish with **T10**.

The next lab session's concrete target is to preserve the working projects, run
the separate BRAM NTT synthesis/test, then build/program the integrated baseline
and CPU NTT images. Configuration and adapter preparation are complete locally.
Follow [the FPGA run guide](soc_prototype/docs/FPGA_RUN_GUIDE.md); keep physical
milestones open until the saved board evidence satisfies their pass criteria.
