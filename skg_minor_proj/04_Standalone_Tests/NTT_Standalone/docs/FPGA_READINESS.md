# FPGA preparation and evidence

Target: **Digilent Arty A7-100T / xc7a100tcsg324-1**. The prepared board top is
`ntt_fpga_top`, with a 100 MHz board input and a 25 MHz target fabric clock.
The lab workflow is [FPGA_QUICKSTART.md](FPGA_QUICKSTART.md).

## What was prepared

- Synthesizable UART RX/TX, a checked packet-to-MMIO bridge, and the board top.
- MMCM clock generation, synchronized reset release, heartbeat/status LEDs.
- Board pin/electrical/timing constraints checked against official Digilent
  sources, with narrowly scoped asynchronous-interface timing exceptions.
- Vivado preflight, simulation, synthesis/implementation, and volatile JTAG
  programming scripts. Failed/partial builds cannot be selected implicitly
  as successful bitstreams.
- A PC client that verifies design identity, loads/reads coefficient pairs,
  checks forward/inverse transforms against independent software oracles,
  saves JSON evidence, and refuses automatic retries after lost responses.
- A lab quick-start, complete learning guide, exact wire protocol, and a
  source-only portable ZIP generator (`python tools/package_fpga.py`).

## Verification status

| Check | Evidence/status |
| --- | --- |
| Original reference tests | **PASS**, 12 tests including the compiled pinned C comparison in the user's WSL run |
| Modular multiplier | **PASS**, 17,123 pipeline results and 20,142 add/subtract/reduction checks |
| Streaming NTT core | **PASS**, 33 complete transforms plus protocol, both-share, control-trace, and zeroization checks |
| Original MMIO interface | **PASS**, 14,514 checked responses and forward/inverse/error recovery |
| PC host unit tests | **PASS**, 8 current offline tests; these emulate a peripheral and do not establish FPGA correctness |
| Serial-to-NTT integration | **PASS**, 2,091 responses / 2,080 MMIO requests; both lanes of forward/inverse transforms, packet validation, timeouts, reset, and exact request counts |
| Production-baud UART | **PASS**, 13 byte checks, baud mismatch, glitch/break/framing/reset |
| Clock/reset wiring | **PASS**, 276 clock periods plus startup, three-edge release, reset and lock loss; simplified simulation primitives only |
| Vivado scripts | PowerShell parser and Tcl structural/source-inventory checks passed; actual Vivado execution is pending |
| FPGA synthesis, resources, place/route, timing, bitstream | **NOT RUN**: Vivado is installed on the friend's PC, not here |
| Physical Arty coefficient test | **NOT RUN**: needs a successfully built/programmed board |
| Ibex integration and full ML-DSA signer | Outside this standalone demo; not implemented by the UART wrapper |

The core regression was run from the user's own PowerShell/WSL environment;
its generated logs and `build/verification_report.json` were inspected here.
Direct WSL execution by the assistant was blocked by the sandbox and automatic
approval review could not complete. This did not block local Python checks or
inspection of the user's real simulator results.

The first new UART simulation compiled but exited before emitting output.
Its automatic tasks and unpacked-array output argument were simplified for
Icarus compatibility, after which both UART tests passed. The clock test then
exposed a test-model startup assumption: the simplified MMCM model does not
simulate FPGA configuration/GSR initialization. The test now checks startup
reset after two fabric edges while LOCKED remains low; the asynchronous
reset/lock-loss and three-edge release tests remain in place and passed.
The arithmetic/board RTL was unchanged during those testbench corrections.

Evidence is intentionally preserved across runs:

- `build/verification_report.json`: original core/MMIO regression PASS.
- `build/fpga/fpga_verification_report.json`: UART and host checks PASS, with
  the earlier clock-test failure retained in that run's overall FAIL status.
- `build/fpga/fpga_verification_tb_ntt_fpga_clock_reset.json`: corrected clock
  test PASS, run separately so the already-passing UART tests were not repeated.
- `build/fpga/preparation_report.json`: combined evidence and current-source
  audit. This records component results; it does not pretend the older failed
  run was a single successful run.

The original runner fingerprinted the generated ROM before regenerating it.
Its recorded ROM hash used Windows CRLF, while the simulator consumed the
same source with Linux LF. The preparation audit checks this exact newline
conversion and all other relevant RTL/testbench hashes. Generation now uses
stable LF bytes and runners fingerprint the ROM after generation. The
generated constants and RTL logic are unchanged.

## Conditions for the first hardware demonstration

1. The Icarus core and wrapper checks have passed. Run the included Vivado
   simulation flow when moving to that toolchain.
2. On the friend's PC, run preflight and the full Vivado build. Require
   `BITSTREAM_READY`, an actual `.bit`, generated clock 40 ns, valid timing
   coverage, nonnegative setup/hold timing, and successful bitstream DRCs.
3. Program the identified Arty A7-100T through JTAG.
4. Run `ntt_fpga.py --port COMx --self-test`; require six transform PASS lines
   and `hardware_test_report.json` with `action: self_test`, `status: PASS`.
5. Save the successful build folder, simulation logs, hardware report, and
   bitstream SHA-256. Record measured LUT/FF/DSP/BRAM and timing values.

No hardware latency, resource utilization, clock closure, masking resistance,
or physical FPGA success is asserted by this preparation. At the target
25 MHz, the verified core cycle counts correspond to 245.76 us forward and
307.20 us inverse **compute-only** durations; these are calculations, not board
measurements. Serial transfer and PC overhead are additional.
