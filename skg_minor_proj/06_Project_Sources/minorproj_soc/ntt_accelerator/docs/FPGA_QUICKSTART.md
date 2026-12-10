# Arty A7-100T: take this to the lab

Prepared for the **Digilent Arty A7-100T**, FPGA **xc7a100tcsg324-1**,
with **Vivado on your friend's PC**. Your target lab day is **16 November 2026**.
This is a standalone NTT hardware demonstration controlled by a PC over the
board's USB-UART connection. It does not require an Ibex processor.

Read [FPGA_READINESS.md](FPGA_READINESS.md) for what has actually been tested.
All six HDL testbenches have passed in Icarus through the recorded runs.
Vivado simulation/build and the physical board test remain to be done on your
friend's PC. **No bitstream has been generated here.**

## 1. What you need to take

| Item | Required detail |
| --- | --- |
| FPGA board | Digilent **Arty A7-100T**, not A7-35T or S7 |
| USB cable | A working **Micro-USB data cable** for the board's PROG/UART connector; a charging-only cable will not work |
| PC | Your friend's PC with Vivado, Artix-7 device support, and Xilinx/Digilent cable drivers |
| Python | Python 3.9 or later on that PC; enable Python on PATH, or supply its full path |
| Python dependency | `pyserial` 3.5 for communication with the board |
| Project | Copy the complete prepared `ntt_accelerator` folder or extract the supplied lab ZIP |
| Lab evidence folder | Keep the build reports, `.bit` file, simulation logs, and hardware test JSON |

No external UART adapter, PMOD wiring, DDR controller, block design, SDK/Vitis
project, or board-definition installation is required for this demo. The
scripts select the FPGA part directly. Keep the board's normal USB power
configuration; if its jumpers were changed, check the
[Digilent reference manual](https://digilent.com/reference/programmable-logic/arty-a7/reference-manual)
before powering it. The XDC pin mapping and official sources are recorded in
[constraints/SOURCES.md](../fpga/constraints/SOURCES.md).

**Arrange before the lab:** copy the folder and install/check `pyserial` while
internet access is available. Ask your friend to run preflight and simulation
today if possible. FPGA implementation may take several minutes or longer;
do not leave the first synthesis run until the demonstration slot.

## 2. Open the folder on the Vivado PC

Extract to a short local path such as `C:\ntt_accelerator`. Avoid running from
inside a ZIP, a cloud-synced folder, or a very long Windows path. The scripts
resolve source paths themselves, including spaces, but short paths make Vivado
and its generated projects easier to manage.

Open **PowerShell**. The commands below assume:

```powershell
Set-Location 'C:\ntt_accelerator'
$vivadoExe = 'C:\Xilinx\Vivado\2024.2\bin\vivado.bat'
```

**Replace that example Vivado path with the installed version's real path.**
Newer installations may be under `C:\AMDDesignTools` or another chosen folder.
Locate `bin\vivado.bat` from the Vivado shortcut's target if necessary. The
scripts also work without `-Vivado` when Vivado is already on PATH.

```powershell
python --version
python -m pip install -r .\fpga\host\requirements.txt
.\fpga\scripts\preflight.ps1 -Vivado $vivadoExe
```

Preflight checks the design files, Vivado version, and installed support for
`xc7a100tcsg324-1`. If the part is missing, modify the Vivado installation to
include Artix-7 devices. An installed Vivado executable alone is insufficient.
If `python` opens the Microsoft Store, use `py -3` or your Python installation's
full executable path. The simulation wrapper accepts `-Python 'C:\...\python.exe'`.

If Windows blocks locally copied scripts, first inspect the script, then use
the **Vivado command prompt** alternative in [BUILD_NOTES.md](../fpga/BUILD_NOTES.md).
Follow your friend's PC policy rather than changing its system-wide policy.

## 3. Simulate before building

This uses the simulator included with Vivado; WSL/Icarus is not required on
your friend's PC.

```powershell
python -m unittest discover -s .\fpga\host\tests -v
.\fpga\scripts\simulate.ps1 -Vivado $vivadoExe -IncludeCoreTests
```

Require all six HDL testbenches to report an explicit `PASS`:

```text
tb_modmul
tb_ntt_accelerator
tb_mmio
tb_ntt_uart_phy
tb_ntt_uart_bridge
tb_ntt_fpga_clock_reset
```

The last test uses simplified MMCM/BUFG models to check wiring and reset
sequencing; it is not a physical clock/timing test. The long serial test runs
faster UART timing in simulation, while the separate PHY test checks the
production divisor. Inspect `build\fpga_sim\status.txt` and per-test logs.
`PASS` means the simulation completed with expected answers, not that the
FPGA has been programmed. Fix failures before continuing.

On the original laptop, the existing WSL/Icarus installation can instead run:

```powershell
.\verify_fpga.ps1
```

On Linux/WSL with Icarus installed, use `python3 tools/run_fpga_tests.py`.
This runs the original core regression, offline host tests, and new wrapper
tests. Its evidence is `build/fpga/fpga_verification_report.json`.

## 4. Build the actual FPGA configuration

```powershell
.\fpga\scripts\build.ps1 -Vivado $vivadoExe
```

The script creates a Vivado project, synthesizes the design, places and routes
it, checks timing, runs bitstream DRCs, and writes a `.bit` file. A successful
full build ends with **`BITSTREAM_READY`**. Every attempt has its own directory
under `build\fpga\`; `latest_attempt.txt` gives the most recent path.

```powershell
$buildDir = (Get-Content .\build\fpga\latest_attempt.txt -Raw).Trim()
Get-Content (Join-Path $buildDir 'status.txt')
Get-Content (Join-Path $buildDir 'timing_summary.rpt')
Get-Content (Join-Path $buildDir 'utilization.rpt')
```

Before programming, confirm:

- The build status is `BITSTREAM_READY` and `ntt_fpga_top.bit` exists.
- Setup and hold timing pass; the timing report says the specified constraints
  are met. The generated fabric clock is 25 MHz / 40 ns.
- Review DRC, CDC, methodology, and resource reports. Do not lower DRC severity
  or add broad false paths to make a failing build look successful.
- Check LUT, FF, DSP, and BRAM counts. This core's coefficient memories may map
  into registers/multiplexers; no BRAM or resource count is promised beforehand.

If synthesis fails, start with the **first error** in the build log. If timing
fails, inspect its failing path before altering RTL or clocking. Any clock
change must also update the UART's `CLK_HZ` and heartbeat counter consistently.
The prepared design already uses a conservative bring-up target of 25 MHz;
meeting it must still be established by implementation.

Optional learning/debugging commands:

```powershell
.\fpga\scripts\build.ps1 -Vivado $vivadoExe -SynthOnly
.\fpga\scripts\build.ps1 -Vivado $vivadoExe -ProjectOnly
```

These do **not** produce a program-ready bitstream. A later partial or failed
attempt becomes the latest attempt, so run a successful full build before
using the default programming command. To inspect in the GUI, open the `.xpr`
under that attempt's `project` folder or the saved `routed.dcp` checkpoint.

## 5. Connect and program the board

1. Connect the Arty's **PROG/UART Micro-USB** port to the PC using the data cable.
2. Verify power, then check Windows Device Manager for the board's USB serial
   COM port. Vivado uses the same cable for JTAG.
3. Close other applications connected to that COM port. A normal serial terminal
   is not the test client: this demo uses binary request packets.
4. Program the volatile FPGA configuration:

```powershell
.\fpga\scripts\program.ps1 -Vivado $vivadoExe
```

The script verifies the selected build and JTAG device. With multiple targets
connected, disconnect the extra boards or use explicit target/device selection
after inspection as described in BUILD_NOTES. It does not program flash.

The equivalent GUI sequence is **Open Hardware Manager → Open Target → Auto
Connect → select xc7a100t → Program Device**, choose the new
`ntt_fpga_top.bit`, and program. No `.ltx` probes file is required.

After programming, **LD0 should blink once per second**. If it does not, check
the bitstream, power, board model, clock, and reset before debugging Python.
The board's red RESET button restarts this design; **PROG** clears/reloads FPGA
configuration and is not the same reset. Power cycling loses a JTAG-loaded
configuration, so program again. An existing flash design may load at power-up.

## 6. Run a real hardware correctness test

```powershell
python .\fpga\host\ntt_fpga.py --list-ports
python .\fpga\host\ntt_fpga.py --port COM5
python .\fpga\host\ntt_fpga.py --port COM5 --self-test
```

**Replace `COM5` with the detected board port.** The first connection should
print `NTT1 identity 0x4e545431`. The test then checks six complete transforms:
an impulse forward/roundtrip, a nontrivially shared ramp forward/roundtrip,
and random forward/inverse inputs. Each compares all 256 coefficients in each
share against an independent Python evaluation/interpolation model.

There are roughly 1,000 serial request/response exchanges per transform, so
allow time for USB/Windows serial buffering. A few seconds to several minutes
for the whole test can be normal depending on the PC/driver. Messages appear
after each completed transform. The program has bounded command/status waits;
on a timeout it fails instead of silently repeating a possibly executed read
or write. It reports elapsed host time, which includes serial transfers and
does not measure core compute latency.

Success requires **six transform PASS lines and a report with `status: PASS`**:

```text
build/fpga/hardware_test_report.json
```

The report's `action` must be `self_test`; a successful PING alone does not
verify NTT arithmetic. PING-only invocations use a separate link-check report.

| Indicator | Interpretation |
| --- | --- |
| LD0 blinking | Clock/reset/heartbeat logic is running |
| LD1 lit | At least one valid PING or MMIO request was accepted |
| LD2 lit | Host STATUS polling observed completed computation; this does not mean the answer was correct |
| LD3 lit | A UART packet/framing/timeout or MMIO operation failed |
| Python self-test PASS | Every returned coefficient in the selected hardware tests matched its reference |

The self-test finishes with ZEROIZE, so LD2 and LD3 clear; LD1 remains lit.
No LED alone substitutes for the coefficient comparison.

## 7. Try your own coefficients

`fpga/examples/ramp.json` contains `[0,1,...,255]`. All coefficients must be
canonical integers `0 <= a < 8380417`; convert a signed coefficient `x` with
`x % 8380417` before placing it in the JSON file.

```powershell
python .\fpga\host\ntt_fpga.py --port COM5 --input .\fpga\examples\ramp.json --output .\build\fpga\ramp_ntt.json
python .\fpga\host\ntt_fpga.py --port COM5 --input .\build\fpga\ramp_ntt.json --inverse --output .\build\fpga\ramp_roundtrip.json
```

A JSON list uses `share0=a, share1=0`. An object can explicitly provide
`{"share0": [...256...], "share1": [...256...]}`. Output files contain both
shares and the recombined coefficients; the second command can read that
output directly. `ramp_roundtrip.json` should reconstruct the original ramp.
The tool compares custom transforms with the independent oracle as well.

This interface is for **public functional tests**. Ordinary USB-UART, MMIO,
and Python code expose both shares; this setup is not a protected masked
signer. The arithmetic is in standard residues, not Montgomery-scaled values.

## 8. Fast troubleshooting

| Symptom | First check |
| --- | --- |
| No JTAG target and no COM port | Cable is a data cable; correct connector; power and USB/cable drivers |
| JTAG target but no COM port | FTDI USB serial driver/interface in Device Manager |
| Wrong FPGA detected | Actual board label must say Arty A7-100T; do not use this bitstream for a different board |
| COM access denied | Close PuTTY/Tera Term/Arduino monitors and other copies of the client |
| Heartbeat works, PING times out | Correct COM port, 115200 8N1, latest bitstream, then press RESET and retry |
| Packet or MMIO error | Stop client, press RESET, rerun PING and self-test; inspect report/log |
| Self-test mismatch | Save failing index/values and report; do not report hardware success; rerun simulation and check bitstream provenance |
| Missing test vectors | Run `python tools/generate_vectors.py`; use wrapper scripts for correct simulation working paths |
| Timing/parser check fails | Save the report and `failure.txt`; do not bypass checks; use report format/tool version to diagnose |

## 9. What to save for your demonstration/report

Keep the full successful build directory, simulation logs, and hardware test
JSON. Record Vivado version, board model/revision, top module, FPGA part, target
clock, WNS/WHS, LUT/FF/DSP/BRAM counts, and six hardware test results. Record a
bitstream fingerprint:

```powershell
Get-FileHash (Join-Path $buildDir 'ntt_fpga_top.bit') -Algorithm SHA256
```

For learning, continue with [FPGA_LEARNING_GUIDE.md](FPGA_LEARNING_GUIDE.md).
For the exact serial protocol, see [FPGA_UART_PROTOCOL.md](FPGA_UART_PROTOCOL.md).
For future CPU integration, retain [MMIO.md](MMIO.md) and
`sw/ntt_accelerator.h`: the next Ibex milestone is a real SoC bus adapter and
firmware integration, which are not part of this standalone UART demo.
