# Your remaining FPGA work: T2–T10

Use this order: **standalone BRAM NTT → software baseline → CPU NTT → forward
ML-DSA → both directions/matched benchmark → robustness → freeze evidence**.
Local source and simulation preparation do not cross off physical milestones.

Commands below start at the workspace root on the Linux machine used for Vivado.
Use `python` in place of `python3` if appropriate on Windows. Native GCC and
RV32-capable RISC-V GCC must be on PATH; the tool supports the `riscv64-unknown-elf-`
driver when it has RV32/ilp32 multilib. Install the versions in `requirements.txt`.
Keep Vivado and the correct Artix-7 part installed. A build-script/tool error is
a failed preparation step, not a hardware pass.

## Prepared images and files

The source handoff ZIP preserves the workspace folder layout and includes the
prepared ELF/bin/MEM/map/stack reports. It has no bitstream: build one on the
Vivado machine for the selected image. Fetch the pinned Ibex Git checkout with
`python3 ibex_setup/tools/fetch_ibex.py` after extracting the archive.

| Build directory under `soc_prototype/build` | Purpose |
| --- | --- |
| `baseline` | Software-only ML-DSA for T3 |
| `ntt` | CPU two-share transform/recovery checks for P1/T5 |
| `forward` / `both` | Separate P2/P3 application firmware |
| `compare-final` | Prepared final three-mode firmware and simulation benchmark |
| `kat-keyGen-1-mode2` | Prepared accelerated NIST key-generation reference case |
| `bus-error-load` / `bus-error-store` | Dedicated expected CPU access-exception tests |

For example, synthesize the prepared final image with
`python3 soc_prototype/tools/build_soc.py synth compare-final`; capture using its
matching `build/compare-final/build_report.json` and bitstream. The stored
`build/compare` is older driver evidence. A new default `compare` build regenerates
the final source. [Measured simulation results](SIMULATION_RESULTS.md) explain
the timing boundaries and expected PASS output.

## 1. Preserve the original (T0)

Copy the working Ibex and NTT projects, firmware and bitstreams from the lab
machine. Export routed utilization/timing/DRC/methodology and physical-test JSON.
The report's `/home/shaunak08/...` paths refer to that machine and are not local
files here. Label the 92.50% synthesized and 92.22% placed measurements separately.
Do not substitute the new RTL into that saved project without making a separate copy.

## 2. First board experiment: optimized standalone NTT (T2)

The new standalone script selects the BRAM core and the existing UART board wrapper:

```sh
python3 ntt_accelerator/optimized/tools/run_tests.py
python3 ntt_accelerator/optimized/tools/run_fpga_tests.py
vivado -mode batch -source ntt_accelerator/optimized/fpga/build.tcl -tclargs full
```

The run directory is printed under `ntt_accelerator/optimized/build/fpga`.
Use `-tclargs synth` first if you want to inspect inference before routing.
Do not compile the original and new `ntt_accelerator` together. The script retains
Medium area optimization, moves unsupported XDC validation into Tcl, and limits
the corrected LOCKED exception to reset synchronization cells.

Before programming, require both share memories to appear in `memory.rpt` as
actual BRAMs, large coefficient FF banks to disappear, resources to fit, and
setup/hold/pulse-width/internal timing coverage to pass. Review methodology/DSP
warnings and route/DRC reports. Compare fresh placed resources with the saved
58,469 LUT baseline; high optimization is optional after this comparison.

Program the printed `ntt_fpga_top.bit` in Vivado Hardware Manager. Close any other
serial program. The original binary host is for this **standalone** bitstream:

```sh
python3 ntt_accelerator/fpga/host/ntt_fpga.py --list-ports
python3 ntt_accelerator/fpga/host/ntt_fpga.py --port /dev/ttyUSB1 --report bram_link.json
python3 ntt_accelerator/fpga/host/ntt_fpga.py --port /dev/ttyUSB1 --self-test --report bram_selftest.json
python3 ntt_accelerator/fpga/host/ntt_fpga.py --port /dev/ttyUSB1 --input ntt_accelerator/fpga/examples/ramp.json --output bram_ramp_ntt.json --report bram_ramp_forward.json
python3 ntt_accelerator/fpga/host/ntt_fpga.py --port /dev/ttyUSB1 --input bram_ramp_ntt.json --inverse --output bram_ramp_recovered.json --report bram_ramp_inverse.json
```

Substitute your actual COM port or Linux device. Require NTT1/input-ready, all
six self-test transforms and both ramp transforms to pass. These remain binary
UART tests and their host seconds remain communication time.

## 3. Software baseline on the integrated platform (T3)

```sh
python3 soc_prototype/tools/build_firmware.py baseline
python3 soc_prototype/tools/build_soc.py synth baseline
```

`build/baseline/fpga_reports` contains the integrated routed reports/bitstream.
Require `status.txt` to say `BITSTREAM_READY` and a successful build exit before
programming. A previous image is renamed to a `.previous` suffix when a new
Vivado attempt starts; a failed attempt has no current ready bitstream.
Check CPU RAM as well as NTT BRAM inference. Expected CPU RAM is 256 KiB, with
128 KiB reserved stack. A smaller board or a 64 KiB RAM project cannot run this
firmware merely by loading its binary.

Program `prototype_arty_top.bit`. The integrated board outputs printable UART
at 115200 8N1; it has no NTT binary PING service. Capture while pressing reset:

```sh
python3 soc_prototype/tools/capture_uart.py --port /dev/ttyUSB1 --output baseline_uart.log --build-report soc_prototype/build/baseline/build_report.json --bitstream soc_prototype/build/baseline/fpga_reports/prototype_arty_top.bit --timeout 300
```

Require mode zero, reference-byte keygen/sign checks, successful verification,
tamper/malformed-input rejection, stack below the guard, and `ALL TESTS PASSED`.
Final LED value 2 means success; all four LEDs lit/value 15 means failure.
Run two CPU resets and a fresh programming sequence. `.data` and BSS restoration
are part of this test. Save stack usage and keygen/sign/verify cycle lines.

## 4. CPU-controlled transform prototype P1 (T4/T5)

```sh
python3 soc_prototype/tools/test_bridge.py
python3 soc_prototype/tools/build_firmware.py ntt
python3 soc_prototype/tools/build_soc.py synth ntt
```

Program that bitstream and capture with the matching `build/ntt/build_report.json`.
Require **24 PASS case lines** (12 each direction), correct individual nonzero
shares/reconstruction, cancellation/recovery PASS, stack output and final success.
This exercises independent impulses, ramps, seeded random and boundary inputs.
The transform is driven by Ibex MMIO, not the host's binary command interface.

Press reset while the CPU test is running, then allow a complete clean test.
Repeat at least ten resets/full runs. A completed new numerical test after an
abort is required; an input-ready LED/status alone is insufficient.

For direct CPU error-path checks, build/program `bus-error-load` and
`bus-error-store` with the same commands. Require their specific expected access
exception PASS (mcause 5 and 7 respectively) plus final success. These dedicated
images accept only the expected exception; ordinary application firmware halts
on any unexpected trap.

## 5. End-to-end ML-DSA P2/P3 and latency (T6–T8)

For separate images, build `forward` then `both` and repeat the baseline procedure.
The most useful matched comparison uses one firmware image and bitstream:

```sh
python3 soc_prototype/tools/build_firmware.py compare
python3 soc_prototype/tools/build_soc.py synth compare
python3 soc_prototype/tools/capture_uart.py --port /dev/ttyUSB1 --output compare_uart.log --build-report soc_prototype/build/compare/build_report.json --bitstream soc_prototype/build/compare/fpga_reports/prototype_arty_top.bit --timeout 300
python3 soc_prototype/tools/analyze_benchmark.py compare_uart.log --scope physical_fpga --build-report soc_prototype/build/compare/build_report.json --output compare_benchmark.json
```

Require modes 0/1/2 all pass exact reference bytes and verification/rejection
checks. Mode 1 must report forward hardware calls; mode 2 must also report inverse
calls. Check the independent forward/inverse microbenchmark comparisons and stack.
Require a fresh reset repeat. P2 is forward-offloaded ML-DSA; P3 adds inverse.

The benchmark includes conversion, driver transfers/polling/scrub, scaling and
software clearing. Record repeated signing intervals, actual frequency, compiler
flags, FPGA resource use, and bitstream hash with the JSON. Report `speedup>1`
only for operations that actually improve. Leave the performance goal open if
the primary forward transform or chosen application operation does not improve.

If it is slower, inspect `NTT_STATS`: conversion indicates residue-preparation
cost, driver combines MMIO/compute/scrub, and map_clear includes reconstruction,
inverse scaling and buffer clearing. A burst/FIFO interface or scheduled read
pipeline can be the next change, but verify it before making performance claims.

## 6. Supported NIST cases in RAM-sized batches (T6/T7)

The host suite checks 115 supported cases and explicitly skips 90 interfaces
outside this API. FPGA validation should eventually check the supported cases
too; the fixed demo is not a substitute for that corpus.

```sh
python3 soc_prototype/tools/list_acvp.py > acvp_cases.csv
python3 soc_prototype/tools/build_firmware.py kat --kat-kind keyGen --tc-id 1 --mode 2
python3 soc_prototype/tools/build_soc.py synth kat-keyGen-1-mode2
```

Use tcIds from `acvp_cases.csv`; repeat for supported `sigGen` and `sigVer`, in
modes 0/1/2 as needed for comparisons. Every case produces `kat_case.json` and
a matching image/build report. Require `PASS: ACVP reference case` plus final
success. Verification cases include both valid and invalid expected decisions.
The linker fails if a selected case cannot fit; split/reduce fixtures deliberately
instead of increasing RAM only in the linker. A new MEM file requires a matching
bitstream here; no UART bootloader is implemented.

## 7. Robustness and controlled attack experiments (T9)

Normal board firmware already checks modified message/signature/context/public
key, a short signature and an invalid pointer/length combination. Log the exact
decision and absence of crash/hang. Do not treat arbitrary secret-key blobs as
validated inputs; this C API expects trusted secret keys.

For each accelerator misuse test, isolate it in a test firmware/RTL bench: START
before full load, share1 without share0, partial/misaligned write, repeated START,
output pop without first-share read, invalid physical address/offset, reset and
zeroization during load/compute/output. Expect a CPU access exception for rejected
MMIO transactions; current board trap handling prints cause/PC and halts. Reset
and require a full correct later transform. Do not ignore a trap and keep writing
the remaining polynomial. A timeout must report failure and request zeroization.

Use a **separate simulation copy** for coefficient-bit flips, one-cycle twiddle
faults, skipped writebacks/control faults, and stalled multiplier-valid faults.
Keep the golden oracle intact. Example injection target in the optimized core
bench: `tb_ntt_accelerator.dut.mem0[7]` after computation has begun. A forced twiddle
target is `dut.zeta`; release it after the chosen arithmetic issue. A suppressed
valid can model non-completion and should exercise a bounded timeout/watchdog.
Record stage/cycle, lane/address/bit, seed, and whether the effect propagated.
Changing the model or expected output to match a fault invalidates the experiment.

The NTT block has no general redundancy-based fault detector. A propagated fault
may produce a wrong transform without setting its error flag. External coefficient
comparison may detect that wrong result; that is a finding about the test system,
not proof of built-in protection. Record undetected corruption as such. Require
zeroization/reset plus a correct fresh operation for recovery.

After scrub, inspect both coefficient arrays, BRAM-read/output registers and
multiplier registers in simulation. Inspect the software buffers the code explicitly
promises to clear. RAM and internal ML-DSA stack remnants are not fully scrubbed
by this prototype. Reset does not physically clear all RAM instantaneously.

Timing/toggle explorations can show leakage candidates. Physical side-channel
resistance needs instrumentation, traces, a defined threat boundary and statistical
evaluation; CPU/MMIO sharing of both lanes does not establish a masked signer.

Suggested evidence columns:

```text
build_hash,test,stimulus,mode,seed,stage_cycle,lane,address,bit,
expected_decision,observed_decision,hardware_error,timeout,recovery,result
```

## 8. Freeze the demonstrated package (T10)

Collect UART logs/JSON, benchmark JSON, supported-case results, fault experiment
CSV, routed utilization/timing/DRC/methodology, source hashes, tool/strategy versions
and board identity in one evidence directory. Preserve the actual bitstream and
matching ELF/bin/MEM/map/stack reports. Then:

```sh
python3 soc_prototype/tools/package_prototype.py --firmware compare --bitstream soc_prototype/build/compare/fpga_reports/prototype_arty_top.bit --reports your_evidence_directory --milestone P3
```

Add `--performance-met` only when your measured primary target improves.
The tool uses explicit source/evidence roots and creates a new archive and SHA-256
manifest under `soc_prototype/releases`. It labels the milestone you supply; it
does not independently certify your physical results. Have another team member
reprogram/reset and repeat the demonstration from the archive before crossing T10.
The archive keeps upstream sources under `dependency_snapshot/ibex`; Git metadata
is omitted. For a normal rebuild, fetch the pinned checkout into
`source/ibex_setup/third_party/ibex` with the supplied dependency script.

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| No UART | Correct USB serial interface, no port owner, reset after monitor opens, 25 MHz/divisor 217, D10 TX pin |
| Firmware trap | mcause/mepc, full addresses, MEM/bitstream match, word writes, coefficient ordering, hardware RAM depth |
| NTT wrong coefficients | Exactly one selected core, all 256 pairs, synchronous output polling, ordering/canonical residues, inverse R scaling |
| No completion | Clock/reset lock, status faults, polling limit, accepted START; reset and require a new full correct test |
| Still near 92% LUT | Did the new arrays infer actual BRAM? Check source selection and `memory.rpt`; do not rely on the ram_style attribute |
| RAM resource/placement failure | Physical width/depth inference and combined utilization; RAM linker size is not a resource allocation report |
| Second reset differs | `.data` load duplicate/BSS initialization, writable fixture mutation, final cleanup and matching reset entry |
| Verilator rejects build path | Use the provided temporary-build wrapper; Make prohibits spaces in the actual build directory |
