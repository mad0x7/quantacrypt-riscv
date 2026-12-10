# Vivado workflow for Arty A7-100T

The fixed target is `xc7a100tcsg324-1`. The board supplies 100 MHz; the top's
MMCM produces a **25 MHz target fabric clock**. Actual resource use and timing
must be established by synthesis and routing on the PC with Vivado installed.
These scripts do not require Digilent board files, Block Design, MicroBlaze,
DDR3, or additional Xilinx IP generation.

## Commands on the Vivado PC

Copy the entire `ntt_accelerator` directory, including `rtl`, `fpga`, `tb`,
`tests`, and `tools`. Use PowerShell in that copied directory. Replace the
example executable path with the path on that PC:

```powershell
$vivadoExe = 'C:\Xilinx\Vivado\2024.2\bin\vivado.bat'
.\fpga\scripts\preflight.ps1 -Vivado $vivadoExe
.\fpga\scripts\simulate.ps1 -Vivado $vivadoExe -IncludeCoreTests
.\fpga\scripts\build.ps1 -Vivado $vivadoExe
```

The version/path above is an example, not a requirement or a detected install.
If `vivado.bat` is on PATH, omit `-Vivado`. Simulation invokes `python` by
default to regenerate reference vectors; use `-Python 'C:\path\python.exe'`
when necessary. Python must be a real Python 3.9+ installation.

If PowerShell blocks local scripts, use a one-command process override, for
example `powershell -ExecutionPolicy Bypass -File .\fpga\scripts\build.ps1
-Vivado $vivadoExe`. This does not change the machine's persistent policy.

Preflight checks the source inventory and Vivado's installed device database.
It does not establish that synthesis licensing, routing, or hardware access
will succeed. Missing Artix-7 device support must be added with the Vivado
installer on that PC.

### Vivado command-prompt alternative

From a Vivado command prompt, change to the copied `ntt_accelerator` directory
and use the Tcl files directly. This also works in a Linux shell where Vivado
and Python are on PATH (use `python3` if that is the installed Python name):

```text
vivado -mode batch -source fpga/scripts/preflight.tcl
python tools/generate_vectors.py
vivado -mode batch -source fpga/scripts/simulate.tcl -tclargs all
vivado -mode batch -source fpga/scripts/build.tcl -tclargs full
vivado -mode batch -source fpga/scripts/program.tcl
```

Run the last command only after a successful full build and with the correct
board connected. The scripts end with `exit`; run them as batch commands,
not by sourcing them into an interactive Vivado GUI session. Use `-tclargs
project` or `-tclargs synth` with `build.tcl` for the optional stages below.
The PowerShell wrappers additionally organize Vivado console logs/journals.

## What each phase does

| Phase | Work performed | Success evidence |
| --- | --- | --- |
| Preflight | Confirm files and installed target part | `NTT_PREFLIGHT_PASS` |
| Simulation | Generate vectors, compile HDL, run selected testbenches | Explicit `PASS <testbench>` in each saved log |
| Synthesis | Convert SV into FPGA primitives | `synthesized.dcp`, synthesis reports |
| Implementation | Optimize, place, optimize physical layout, route | `routed.dcp`, routed reports |
| Timing/bitstream | Require timing coverage and nonnegative setup/hold slack, confirm pulse-width checks, run mandatory bitstream DRCs | `BITSTREAM_READY`, `.bit` |
| JTAG | Load volatile configuration into the connected target | `NTT_JTAG_PROGRAMMED`, then host hardware self-test |

`simulate.ps1` runs the three new UART/board testbenches. `-IncludeCoreTests`
also runs the existing modular multiplier, streaming NTT, and MMIO tests.
Testbench timeouts and missing PASS markers make the script fail. The board
clock/reset test uses small simulation-only primitive models, which verify
clock/reset wiring and logic, not physical MMCM lock or timing.

After synthesis, the build requires exactly one generated clock with a 40 ns
period at the fabric BUFG output, matching the UART divider's 25 MHz setting.
The build never lowers DRC severity. `no_clock` and
`unconstrained_internal_endpoints` must both be zero. The worst setup/recovery
and hold/removal slack must be numeric and nonnegative, and the timing report
must state that all user-specified timing constraints are met. A report-format
change that the script cannot interpret causes a failure for review.

Read `exceptions.rpt`: only asynchronous UART/reset inputs and UART/LED outputs
are excluded. Internal NTT paths and the receiver synchronizer's FF-to-FF path
remain timed. `no_input_delay`/`no_output_delay` notices can refer to the
explicitly asynchronous board interfaces; inspect their names before deciding
they are expected. Do not silence unrelated unconstrained endpoints.

## Build outputs and GUI use

Each attempt creates a fresh `build/fpga/<UTC timestamp>-<process ID>/` folder.
`build/fpga/latest_attempt.txt` contains that folder's absolute path.
`status.txt` is one of `RUNNING`, `PROJECT_READY`, `SYNTHESIS_ONLY`,
`BITSTREAM_READY`, or `FAILED`; failures also create `failure.txt`.

The run folder contains the project, checkpoints, utilization/timing/DRC/CDC
reports, recorded source paths, Vivado version, target part, and (after a
successful full build) `ntt_fpga_top.bit`. Tool console logs and journals live
under `build/fpga/logs`. Simulation logs are under `build/fpga_sim`.

```powershell
# Optional stages for learning or diagnosis:
.\fpga\scripts\build.ps1 -Vivado $vivadoExe -ProjectOnly
.\fpga\scripts\build.ps1 -Vivado $vivadoExe -SynthOnly
```

`-ProjectOnly` creates a project that can be opened in the Vivado GUI. Select
the generated `project/ntt_arty_a7_100t.xpr` to inspect sources and hierarchy.
`-SynthOnly` produces synthesis reports without a bitstream. A full build uses
direct implementation commands rather than GUI run objects; open `routed.dcp`
to inspect its completed placement and timing. Neither optional mode qualifies
as a successful full build. Run the full build before the default programmer.

## Program through the shared USB-JTAG/UART port

Connect one Arty A7-100T using a data-capable micro-USB cable and select USB
power according to the board markings/manual. Vivado cable drivers must be
installed. The same cable supplies the serial port used by the host utility.

```powershell
.\fpga\scripts\program.ps1 -Vivado $vivadoExe
```

The script uses the **latest attempt**, and refuses to program if that attempt
failed or stopped before `BITSTREAM_READY`; it does not fall back silently to
an older bitstream. To select a previously successful run, provide its folder
explicitly with `-BuildDirectory 'C:\project\ntt_accelerator\build\fpga\<run>'`.

Programming refuses ambiguous target/device selections and a non-100T FPGA.
If several targets are connected, disconnect the others or inspect Hardware
Manager and pass exact `-Target` and `-Device` names. JTAG can identify the FPGA
density, but cannot prove the PCB identity or package/speed grade. Confirm the
Arty A7-100T board label; the build's part is fixed from the official definition.

Only volatile FPGA configuration is written. Power cycling loses this demo;
run `program.ps1` again. The script does not write configuration flash. After
programming, heartbeat activity shows a running fabric clock; numerical
correctness still requires the host test and its returned-coefficient checks.

## Verification status of this preparation

The PowerShell files passed the PowerShell parser. Tcl files/XDC passed Tcl
structural syntax checks, and the common source inventory was exercised with
a mocked part query. Pin mapping and part selection were verified against
[official Digilent sources](constraints/SOURCES.md).

Vivado is installed on the user's friend's PC and was not available for this
preparation session. These static checks are **not** Vivado compilation,
simulation, synthesis, routing, timing closure, or a board demonstration.
Run the commands above on that PC and retain the generated reports as the
evidence for those stages.
