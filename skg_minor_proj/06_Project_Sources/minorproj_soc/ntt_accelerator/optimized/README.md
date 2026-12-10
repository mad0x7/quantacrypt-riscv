# Separate BRAM-compatible NTT variant

The working original files in `../rtl` remain available. Select this directory's
`rtl/ntt_accelerator.sv` instead of the original module, with the shared package,
multiplier, twiddle ROM and MMIO wrapper. Never compile both core definitions.

Two independent true-dual-port synchronous memories replace asynchronous indexed
output/read selection and reset-sensitive array writes. Both BRAM ports receive
their enables, addresses and write data from clock-only command registers, so
asynchronous reset does not directly change the memory pins (`REQP-1839`). The
lane separation, arithmetic and software interface are unchanged.

| Interval | Original | This variant |
| --- | ---: | ---: |
| Forward accepted START → first valid output/DONE | 6,144 | 8,195 clocks |
| Inverse accepted START → first valid output/DONE | 7,680 | 10,243 clocks |
| Scrub/read-register cleanup before input ready | 256 | 258 clocks |
| Output pair fetch after a pop | Continuous | Three fetch clocks |

Use ready/valid or STATUS polling. The output buffer is stable while stalled.
Reset/zeroize hide stale outputs immediately. A command already in the port
registers can finish at the next clock edge; no new commands are issued while
reset/zeroize is asserted. After release, the full scrub clears both memories,
the read/output and command registers, and the multiplier before input is ready.

From the workspace root:

```sh
python3 ntt_accelerator/optimized/tools/run_tests.py
python3 ntt_accelerator/optimized/tools/run_fpga_tests.py
vivado -mode batch -source ntt_accelerator/optimized/fpga/build.tcl -tclargs full
```

The regression uses separate core/MMIO benches with the revised latency/valid
schedule, including reset during a pending dual-port write. Pin-level wrapper
benches remain shared. Logs and source-hashed reports are in `optimized/build`.
The FPGA script uses Medium area synthesis and writes
separate results under `optimized/build/fpga`; it moves validation out of XDC and
uses the corrected, narrowly scoped MMCM LOCKED exception. It needs a fresh Vivado
run, timing review and hardware test before an area reduction is claimed.

See [integrated implementation](../../soc_prototype/docs/IMPLEMENTATION.md) and
[FPGA run instructions](../../soc_prototype/docs/FPGA_RUN_GUIDE.md).
