# Verification report

Run on **7 December 2026** against the integrated source tree. Toolchain: GNU RV32 cross compiler 14.2, OpenSSL 3.5.5, FuseSoC 2.4.3, Edalize 0.6.8, Verilator 5.032 and Icarus Verilog. For the RTL runs, `FUSESOC` pointed to the workstation's existing FuseSoC executable; no board was connected.

| Command | Expected | Observed | Status |
| --- | --- | --- | --- |
| `make setup` | Install the pinned simulation tools into a project-local environment. | Fresh install succeeded with access to the package registry. [Setup log](../results/setup.log) | **PASS** |
| `make build` | Build separate RV32 ROM/payload ELFs; fit the link regions; package signed image and record. | Boot and payload compiled and linked. See ROM and payload byte sizes and hashes in [firmware build](../results/firmware-build.log). | **PASS** |
| `make test-crypto` | All four C and Python test groups agree with vectors and independent oracles. | Four groups ran and reported `OK`; SHA and HMAC streaming, AES overflow, and ECDSA negative cases passed. [Host log](../results/crypto.log) | **PASS** |
| `make test-guard` | Bad lengths rejected, approved range immutable and reset locks it again. | `PASS: reset, invalid commit, one-shot range, exact fetch and write boundaries`. [Guard/NTT log](../results/ntt-guard.log) | **PASS** |
| `make test-ntt` | Standalone BRAM forward/inverse, MMIO, software reference and arithmetic pass. | 33 complete core transforms and 17,466 checked MMIO responses. [Guard/NTT log](../results/ntt-guard.log) | **PASS** |
| `make test-baseline` | Original bridge and ML-DSA software/forward/both modes pass before and after reset. | Bridge checked 10,551 responses. Both baseline boots logged `ALL TESTS PASSED`. [Bridge](../results/baseline-build.log), [baseline simulation](../results/baseline-sim.log) | **PASS** |
| `make sim` | Real secure RTL compiles and boots only approved images. Storage rejection never yields plaintext. | Two valid boots, eleven required rejections, reset re-lock, and zero retained plaintext on every rejected boot. Valid boot reported 9 forward and 4 inverse NTT calls. [Case transcript](../results/secure-boot.log), [full build/runtime log](../results/secure-rtl.log) | **PASS** |
| `make vivado-files` | Resolve actual `secure_arty_top` dependencies, XDCs and ROM. | Source list generated: 132 RTL files, two base XDCs and two include directories; the import script also adds the implementation reset XDC. [Export log](../results/vivado-files.log) | **PASS** |
| Vivado synthesis/implementation | Routed fit, BRAM inference, 25 MHz timing and clean DRC before bitstream. | Initial restricted invocation hit a license error. The temporary unrestricted trial created a project, began synthesis and was interrupted when GUI project creation was handed back to the user. No completion or routed report. [Trial log](../results/vivado-trial.log) | **PENDING** |
| Physical FPGA | Flash programming, UART, LED, reset and reject tests on Arty A7-100T. | Not run; no board available. | **PENDING** |

The RTL harness checks a failure's UART reason, LED state, that the execution gate never opened, and that the complete record output stayed zero. It reuses the same RAM for the default matrix. Cases include altered image, format, oversized length, classical signature, PQ signature, authentic old version, wrong profile, ciphertext, IV, tag and record length. The digest and signature checks are on different data: SHA-256 compares the copied image, and both signatures bind the manifest containing that expected digest.

The clock counts in the transcripts include simulated firmware, SPI transfers and UART. They are not physical latency measurements, and pre-existing standalone FPGA results do not prove this integrated design fits or meets timing.

## BRAM reset follow-up

The table above records the initial revision. In the updated RTL, clock-only NTT port registers prevent asynchronous reset from directly changing BRAM controls. Reset still hides stale outputs immediately. A command already registered may complete on the next edge; a full scrub follows before inputs are accepted again. No DRC rule was waived and no timing constraint was changed for this fix.

| Check | Observed result on the updated revision | Status |
| --- | --- | --- |
| `make test-ntt` | Reset during a queued dual-port write left the BRAM controls stable between edges and scrubbed both banks before reuse. All 33 complete transforms and 19,130 checked MMIO responses passed. | **PASS** |
| `make test-guard`, `python3 soc_prototype/tools/test_bridge.py`, and `python3 ntt_accelerator/optimized/tools/run_fpga_tests.py` | Boot guard reset, 11,638 Ibex bridge responses, and all three UART/clock-reset wrapper simulations passed. [RTL test excerpts](../results/bram-reset/rtl-checks.log) | **PASS** |
| `make sim` | All 13 cases passed: two accepted boots and eleven expected rejections. [Secure-boot transcript](../results/bram-reset/secure-boot.log) | **PASS** |
| Fresh Vivado 2026.1 synthesis and routing (`secure_arty_top`, `xc7a100tcsg324-1`) | Both NTT banks map to `RAMB36E1`. Zero routing errors. At 25 MHz, WNS is **+6.444 ns**, WHS is **+0.058 ns**, and there are no setup or hold failures. [Memory](../results/bram-reset/memory.rpt) · [Timing](../results/bram-reset/timing.rpt) | **PASS** |
| `report_drc -checks {REQP-1839}` on the fresh routed design | Zero BRAM reset violations. The full DRC has 21 warnings, all DSP pipelining suggestions, and no errors. [BRAM reset DRC](../results/bram-reset/bram-reset-drc.rpt) · [Full DRC](../results/bram-reset/drc.rpt) | **PASS** |
| Bitstream and physical board | The scratch run stopped at routing and reports. No new bitstream was generated and no board was tested. | **PENDING** |

To reproduce the FPGA checks in the existing GUI project, rerun synthesis and implementation, open the implemented design, and generate a fresh DRC and timing summary. Do not use reports from the previous routed run to judge the fix.
