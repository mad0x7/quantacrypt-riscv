# Ibex + BRAM NTT prototype

This is the implementation package for the local portions of T1–T8. Start with
[the FPGA run guide](docs/FPGA_RUN_GUIDE.md); [changes and contracts](docs/IMPLEMENTATION.md)
explain the design. [Verification](docs/VERIFICATION.md) records what was actually run.
[Review of the supplied report](docs/FPGA_REPORT_REVIEW.md) explains the resource diagnosis.
[Measured simulation results](docs/SIMULATION_RESULTS.md) show 1.497× total forward
NTT speedup and 1.120× complete signing speedup with both directions offloaded.
These still require confirmation on a timing-passing FPGA build.

The working original NTT remains in `ntt_accelerator/rtl`. The new implementation
is `ntt_accelerator/optimized/rtl/ntt_accelerator.sv`. They have the same module name:
select **one** in each build. The supplied standalone design remains usable.

Ibex came from the requested QuantaCrypt repository, revision
`aa52118f32ba2d64b7b2bc6d5079a82a63bb9e43`. Its setup pins upstream lowRISC Ibex at
`af456e25575013668ab56725268126f6b0feca35`. The imported bring-up package is in
`ibex_setup`; the integrated design is separate here.

The prototype implements pure **ML-DSA-44** keygen/sign/verify. Pointwise products
and SHAKE remain software. Secure boot, AES storage, and ECDSA from the broader
project report require separate implementation work.

## Commands

Run from the workspace root. On a Linux/WSL machine with RISC-V GCC, native GCC,
C++/Make, Icarus, Verilator (5.032 or newer), and Python:

```sh
python3 -m pip install -r soc_prototype/requirements.txt
python3 ibex_setup/tools/fetch_ibex.py
python3 ntt_accelerator/optimized/tools/run_tests.py
python3 soc_prototype/tools/test_host.py
python3 soc_prototype/tools/test_bridge.py
python3 soc_prototype/tools/build_firmware.py ntt
python3 soc_prototype/tools/build_firmware.py compare
python3 soc_prototype/tools/build_soc.py sim compare
```

Once a full model passes, `tools/run_sim_image.py <firmware> --model-from ntt`
can run additional images using a verified model, provided the RTL/harness and
pinned Ibex checkout remain unchanged. It checks identity before reuse.

Separate firmware builds are `baseline`, `forward`, and `both`. `compare` runs
all three paths with identical compiler settings and fixed inputs in one image.
Every mode checks key/signature bytes against native software fixtures.
The prepared final comparison image is `build/compare-final`; stored `build/compare`
is earlier driver evidence. To build the final source in a separate named directory,
use `build_firmware.py compare --label compare-final`. A fresh ordinary `compare`
build also uses the final source.
The `ntt` image checks 24 independent forward/inverse vector cases, individual
nonzero shares, and cancellation/recovery through the actual CPU bus.

The build tool creates a complete 256 KiB word image, ELF, binary, link map,
stack-usage files, and source/artifact hashes under `soc_prototype/build/<name>`.
CPU reset restores initialized data, clears BSS, and paints the stack. Full-system
simulation runs the same retained-RAM model through two boots.

Use Vivado on the FPGA machine for implementation:

```sh
python3 soc_prototype/tools/build_soc.py synth ntt
```

This resolves Ibex with FuseSoC, exports ordered sources, and invokes the supplied
non-project Tcl flow with the Medium directive, resource reports and timing checks.
It is prepared for board testing; consult the verification document for whether
Vivado has actually been run on this machine. Output reports/bitstream are in
`build/ntt/fpga_reports`. FPGA source changes require a fresh implementation.

The temporary simulator directory avoids Verilator's explicit prohibition on
spaces in build paths; output is copied back into the workspace. `.work/tools`
contains this session's private WSL tool bootstrap. A standard installed toolchain
is the portable route; the project's source does not depend on those private paths.

All physical milestones remain open until your FPGA results satisfy the pass criteria.

`python3 soc_prototype/tools/package_handoff.py` creates a portable source/firmware
preparation ZIP after the local checks. It excludes the private tool bootstrap and
requires fetching the pinned Ibex Git dependency on the receiving machine.
`package_prototype.py` is the later T10 tool for archiving actual FPGA evidence
with a demonstrated bitstream.
