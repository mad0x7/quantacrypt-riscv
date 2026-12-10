# Separate BRAM-compatible NTT variant

The working original files in `../rtl` remain available. Select this directory's
`rtl/ntt_accelerator.sv` instead of the original module, with the shared package,
multiplier, twiddle ROM and MMIO wrapper. Never compile both core definitions.

Two independent true-dual-port synchronous memories replace asynchronous indexed
output/read selection and reset-sensitive array writes. Control/output registers
still reset; memory is scrubbed by explicit writes. The lane separation and
modulus-specific arithmetic are preserved. Actual Vivado BRAM inference and LUT
reduction require the new resource report.

| Interval | Original | This variant |
| --- | ---: | ---: |
| Forward accepted START → first valid output/DONE | 6,144 | 7,170 clocks |
| Inverse accepted START → first valid output/DONE | 7,680 | 8,962 clocks |
| Scrub/read-register cleanup before input ready | 256 | 258 clocks |
| Output pair fetch after a pop | Continuous | Two fetch clocks |

Use ready/valid or STATUS polling. The output buffer is stable while stalled.
All read/output and multiplier registers are zero when scrub has completed.
Reset/zeroize hide stale outputs immediately while physical memory wiping finishes.

From the workspace root:

```sh
python3 ntt_accelerator/optimized/tools/run_tests.py
python3 ntt_accelerator/optimized/tools/run_fpga_tests.py
vivado -mode batch -source ntt_accelerator/optimized/fpga/build.tcl -tclargs full
```

The regression uses separate core/MMIO benches with the revised latency/valid
schedule. Pin-level wrapper benches remain shared. Logs and source-hashed reports
are in `optimized/build`. The FPGA script uses Medium area synthesis and writes
separate results under `optimized/build/fpga`; it moves validation out of XDC and
uses the corrected, narrowly scoped MMCM LOCKED exception. It needs a fresh Vivado
run, timing review and hardware test before an area reduction is claimed.

See [integrated implementation](../../soc_prototype/docs/IMPLEMENTATION.md) and
[FPGA run instructions](../../soc_prototype/docs/FPGA_RUN_GUIDE.md).
