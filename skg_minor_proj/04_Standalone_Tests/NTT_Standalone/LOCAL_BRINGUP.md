# Standalone NTT on Arty A7-100T — local Linux procedure

Prepared on 16 November 2026 (India Standard Time). Use this workspace copy:

`/home/shaunak08/minor_project_fpga/ntt_accelerator_standalone`

It was copied from `/home/shaunak08/Desktop/ntt_arty_a7_100t_lab./ntt_accelerator`.
Top: `ntt_fpga_top`; part: `xc7a100tcsg324-1`; board input: 100 MHz;
fabric clock: 25 MHz; USB UART: 115200 baud, 8N1, no flow control.

## Checks already performed

- Vivado 2026.1 preflight passed on the host: valid BASIC license, target part
  available, ten RTL sources and the XDC found. Log: `build/linux_preflight.log`.
- Fresh full regression passed: reference checks, all six HDL testbenches,
  host unit tests, strict Verilator lint, and C header syntax check.
  Reports: `build/verification_report.json` and
  `build/fpga/fpga_verification_report.json`; transcript: `build/linux_regression.log`.
- Two unused-high-bit warnings were corrected in the working copy's
  `rtl/ntt_accelerator.sv` and `rtl/ntt_pkg.sv`; arithmetic and protocol
  regression passed after those changes. The original Desktop files were preserved.

The initial restricted Vivado launch returned a licensing error; the host launch
passed. Synthesis, routed timing, bitstream generation, programming, and physical
self-test have not yet been performed. The user will execute these steps.

## 1. Generate the bitstream from a normal Linux terminal

```bash
cd /home/shaunak08/minor_project_fpga/ntt_accelerator_standalone
/home/shaunak08/bin/vivado -mode batch -source fpga/scripts/build.tcl -tclargs full
```

The supplied script creates a project, synthesizes, places, routes, checks
timing and writes the bitstream. The board need not be connected during this
step. Wait for `NTT_BITSTREAM_READY` and a successful command exit. A new build
has its own directory; do not reuse a bitstream from a failed or partial build.
The script ends the Vivado process, so run it in a terminal rather than sourcing
`build.tcl` inside a GUI session that you want to keep open.

## 2. Read the actual build result

In the same terminal:

```bash
ntt_build_dir=$(cat build/fpga/latest_attempt.txt)
cat "$ntt_build_dir/status.txt"
cat "$ntt_build_dir/fabric_clock_period_ns.txt"
cat "$ntt_build_dir/max_slack_ns.txt"
cat "$ntt_build_dir/min_slack_ns.txt"
cat "$ntt_build_dir/timing_summary.rpt"
ls -lh "$ntt_build_dir/ntt_fpga_top.bit"
```

Require `BITSTREAM_READY`, a 40 ns fabric period, nonnegative setup/hold slack,
zero failing timing endpoints and the statement
`All user specified timing constraints are met.` Also inspect the route,
utilization, DRC, CDC, methodology and timing-coverage reports in this directory.
The script checks pulse width and internal clock/timing coverage before writing
the bitstream. Its exceptions cover asynchronous board interfaces; they do not
waive internal datapath timing. If it fails, preserve `failure.txt` and the first
error in `vivado.log` for diagnosis.

Take a screenshot of the build completion and the timing-summary table. Save
the build path for the programming step.

## 3. Program only after reviewing a passing build

Connect the board's PROG/UART micro-USB connector with a data cable. Close any
`screen`, PuTTY or other terminal holding its UART. In the same terminal:

```bash
/home/shaunak08/bin/vivado -mode batch -source fpga/scripts/program.tcl -tclargs "$ntt_build_dir"
```

Require the detected device to be `xc7a100t` and the final marker
`NTT_JTAG_PROGRAMMED`. The supplied script checks build status, part and unique
target/device selection. It programs volatile configuration. After programming,
LD0 is expected to blink; that observation alone is not arithmetic verification.

## 4. Select UART and run the physical self-test

```bash
python3 fpga/host/ntt_fpga.py --list-ports
ls -l /dev/serial/by-id/
```

Select the board's FTDI UART interface ending in `if01`, commonly `/dev/ttyUSB1`.
Use the actual port printed on the host:

```bash
python3 fpga/host/ntt_fpga.py --port /dev/ttyUSB1 --self-test --report "$ntt_build_dir/hardware_test_report.json"
sha256sum "$ntt_build_dir/ntt_fpga_top.bit"
```

Require the NTT1 identity `0x4E545431`, six `PASS` transform messages and report
status `PASS`. The test compares all 256 coefficients of each share and their
recombination against an independent direct reference. The two roundtrips must
also reproduce the original input shares. Record the programmed bitstream hash
alongside the test output. If serial communication fails, close the client,
press the red RESET button and diagnose the error before repeating the test.
This interface uses binary packets rather than printable terminal commands.

Host transfer times include USB/UART and operating-system delays. These results
establish functional standalone NTT operation; they do not measure maximum
clock frequency or certify side-channel resistance.
