# Local verification and remaining board acceptance

The following evidence belongs to the new local implementation, not the earlier
standalone FPGA screenshots. JSON reports contain source hashes; firmware reports
identify the image, compiler flags and RAM/clock map.

| Check | Result/evidence |
| --- | --- |
| Pinned Ibex import | QuantaCrypt setup imported; pinned upstream dependency fetched |
| Fixed configuration/ELF/image agreement | `tools/check_config.py` passes for all prepared images |
| NTT mathematical suite | 12 reference tests, direct evaluation/interpolation, pinned C comparison |
| Arithmetic RTL | 17,123 multiplier and 20,142 add/sub/reduction checks pass |
| BRAM core RTL | 33 complete checked transforms, per-share and reconstructed correctness, independent polynomial product, fixed traces, stalls, reset/zeroize and fault recovery |
| BRAM MMIO RTL | 17,466 checked responses, both directions and protocol recovery pass |
| Ibex bridge RTL | 10,551 checked responses, physical-window aliases, strobes/offset/order errors, forward/inverse and recovery pass |
| Standalone UART bridge with new core | 2,092 serial responses / 2,081 MMIO edges, two complete transforms, corruption/timeouts/reset pass |
| UART PHY | 13 production-divisor/framing/baud mismatch checks pass |
| Clock/reset wrapper | 276 periods and startup/reset/loss-of-lock sequencing with simplified primitive models pass |
| ML-DSA native tests in modes 0/1/2 | API/malformed-input checks and 12 independent negacyclic polynomial products per mode pass |
| NIST native/model validation | 115 supported cases per mode pass; 90 outside-API cases explicitly skipped per mode |
| RISC-V firmware compilation | Baseline, forward, both, compare, CPU NTT, keyGen case 1 and load/store error probes build |
| Actual Ibex CPU NTT image | All 24 cases plus cancellation/recovery pass on two retained-RAM boots |
| Actual Ibex exception probes | Invalid load reaches mcause 5; partial write reaches mcause 7; dedicated images pass twice |
| Actual Ibex NIST keyGen case 1 | Mode 2 matches the NIST key bytes and passes two boots |
| First complete actual Ibex ML-DSA comparison | All three modes match key/signature reference bytes and rejection decisions on two boots |
| Final optimized firmware comparison | `build/compare-final`: all modes and independent transform checks pass on two boots; total forward/inverse speedups 1.497×/1.317× and both-direction signing 1.120× in simulation |
| Final firmware refresh | NTT and accelerated NIST keyGen tcId 1 images rebuilt and rerun; each passes twice |
| Full-width canonical conversion | 10,007 boundary/random int32 values match independent modulo conversion; affected native suite passes |

Primary reports:

- `ntt_accelerator/optimized/build/verification_report.json`
- `ntt_accelerator/optimized/build/fpga_tests/report.json`
- `soc_prototype/build/bridge/report.json`
- `soc_prototype/build/host/report.json`
- Each firmware directory's `build_report.json`, `.map`, `.su`, ELF/bin/MEM files
- Each completed full-system test's `sim_report.json` and `sim.log`
- `soc_prototype/build/compare-final/benchmark.json`; [results and timing boundaries](SIMULATION_RESULTS.md)
- `soc_prototype/build/delivery_check.json`: final image/model identity, complete logs, Python syntax and documentation-link audit

Final application stack high-water is 52,536 bytes (`0xcd38`) within a 131,072-byte
reserve. The final prepared comparison is `compare-final`; old `compare` logs
describe the earlier driver. A fresh default `compare` build uses current source.

Native modes 1/2 deliberately use an independent standard-domain transform model,
so those ACVP results validate arithmetic/representation integration rather than
physical MMIO. Full-system tests use the actual pinned Ibex and selected NTT RTL.
The simulation harness decodes UART at divisor 217, requires final success/LED,
rejects traps/failure output, and repeats each image with retained RAM through two
boots. See the completed `sim_report.json` files for their actual run status.

The complete model compiles with Verilator 5.032. Its mixed dependency set emits
timescale and other lint warnings under `-Wno-fatal`; successful simulation is not
a claim of strict lint cleanliness. Icarus reports its usual always_comb constant
select sensitivity limitations. Functional checks still compare every output.

Vivado synthesis/place/route, confirmed physical BRAM mapping, integrated resource
budget, hardware latency, maximum frequency, power and physical security tests
remain lab work. The provided Tcl flows are prepared but require that first actual
Vivado run. The previous 92.22% placed NTT report cannot be used as the new design's
area report. Refer to the FPGA guide for exact pass criteria and saved evidence.
