# Measured integrated simulation results

The final Ibex + NTT comparison passes exact reference keys/signatures and
verification/rejection checks in all three modes, including two complete boots
with retained RAM. Caller-visible NTT and application latency both improve in
this simulation. **These are simulated CPU cycle measurements, not physical
FPGA results.**

Evidence: [final UART log](../../../fpga_preparation/soc_prototype/build/compare-final/sim.log),
[simulation report](../../../fpga_preparation/soc_prototype/build/compare-final/sim_report.json),
[matched benchmark JSON](../../../fpga_preparation/soc_prototype/build/compare-final/benchmark.json), and
[firmware identity](../../../fpga_preparation/soc_prototype/build/compare-final/build_report.json).

## Transform latency, including offload overhead

| Operation | Software cycles | Total hardware offload cycles | Software ms at 25 MHz | Offload ms at 25 MHz | Speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forward NTT | 79,548 | 53,144 | 3.18192 | 2.12576 | 1.497× |
| Inverse NTT | 86,152 | 65,432 | 3.44608 | 2.61728 | 1.317× |

Each measurement repeats once per boot. Both transforms are checked independently
against the software result modulo q. The inverse offload includes the scaling
needed by Dilithium's `invntt_tomont` contract. The microbenchmark prints mode 1
because it runs before the mode-1 application; it directly calls the same board
driver used for both directions in mode 2.

The caller timer includes residue conversion, MMIO loads/stores, polling, hardware
compute, input/output scrubbing, reconstruction/inverse scaling, software buffer
clearing and statistics overhead. UART printing happens after the interval.
The core-only 7,170/8,962 cycles must not replace these total-offload numbers.

## Complete ML-DSA-44 operations

| Operation | Mode | Cycles | ms at 25 MHz | Speedup versus mode 0 |
| --- | --- | ---: | ---: | ---: |
| Key generation | 0: software | 4,848,676 | 193.94704 | 1.000× |
| Key generation | 1: forward offload | 4,742,312 | 189.69248 | 1.022× |
| Key generation | 2: both directions | 4,658,400 | 186.33600 | 1.041× |
| Signing | 0: software | 13,007,059 | 520.28236 | 1.000× |
| Signing | 1: forward offload | 12,288,523 | 491.54092 | 1.058× |
| Signing | 2: both directions | 11,617,215 | 464.68860 | 1.120× |
| Verification | 0: software | 5,158,599 | 206.34396 | 1.000× |
| Verification | 1: forward offload | 4,918,917 | 196.75668 | 1.049× |
| Verification | 2: both directions | 4,834,935 | 193.39740 | 1.067× |

Signing has six samples per mode: three identical fixed-input calls on each of
two boots. Key generation and verification have two samples per mode. The
deterministic simulator produces identical intervals across these repeats. Both
directions reduce this signing interval by approximately **10.7%**; a 1.120×
speedup is not a 12% reduction in time.

The complete application gain is smaller than the transform gain because SHAKE,
pointwise multiplication and other signing/verification work remain on Ibex.
Additional seeds/messages are needed to characterize signing rejection-loop
variation. The ms columns are cycle-to-time conversions at the proposed 25 MHz.

## Memory and correctness evidence

- Complete comparison stack high-water: **52,536 bytes** (`0xcd38`, about 51.3 KiB).
  Reserved stack: 131,072 bytes, with 78,536 bytes of measured margin. Stack
  painting estimates use; FPGA runs must repeat the guard/high-water check.
- CPU NTT firmware: all 24 independent two-share cases, bounded timeout,
  mid-compute zeroize and checked recovery pass on two boots.
- Accelerated NIST key generation, tcId 1: expected key bytes pass on two boots.
- Separate CPU load/store probes observe access exceptions mcause 5/7 and pass.
- Native arithmetic/API validation: 115 supported NIST cases in each mode; 90
  cases per mode are outside the implemented API and explicitly skipped.

## Reproducing the final comparison

From the workspace root with the toolchain listed in the README:

```sh
python3 soc_prototype/tools/build_firmware.py compare --label compare-final
python3 soc_prototype/tools/build_soc.py sim compare-final
python3 soc_prototype/tools/analyze_benchmark.py soc_prototype/build/compare-final/sim.log --scope rtl_simulation --build-report soc_prototype/build/compare-final/build_report.json --output soc_prototype/build/compare-final/benchmark.json
```

The stored `build/compare` is an earlier driver measurement. Use
**`build/compare-final` for the prepared final image**. A fresh default `compare`
build also compiles the final source; the directory name does not select an older
implementation. Separate baseline/forward/both, NTT and NIST images have been
rebuilt from the final firmware source.

The final driver eliminates redundant per-input status polls under exclusive
ownership and uses a bounded radix fold for canonicalization. Output and
completion polling remain bounded. The optimized RTL remains separate from the
original working core.

Vivado has not been run here. Actual BRAM inference, combined LUT/FF/BRAM/DSP
use, setup/hold/pulse-width timing, bitstream programming and physical latency
are still required. Follow [the FPGA run guide](FPGA_RUN_GUIDE.md); the previous
92.22% placed design is a baseline, not the new design's area result.
