# Ibex on Arty A7-100T — work record, 16 November 2026

This is the running record for today's work. For each major step, record the
action, its reason, the actual output/error, the interpretation, and the
supporting screenshot or photograph. Add new entries as experiments proceed.

Date/time convention: **16 November 2026, India Standard Time
(Asia/Kolkata, UTC+05:30)**. The initial entries were reconstructed from
today's conversation. Exact action times are not invented. The first UART
screenshot visibly shows `Nov 16 16:02`; other entries are ordered by the
conversation rather than assigned estimated times.

The user performs firmware edits, compilation, Vivado builds, and board
tests. Documentation and read-only review support those steps. A suggested
command, expected result, or inspected C example is not recorded as an
executed test.

## Current results

| Item | Status | Evidence/limit |
| --- | --- | --- |
| Board model | User confirmed Arty A7-100T | Board-label photograph still to be collected |
| Correct 100T bitstream identified | Confirmed from bitstream header and build files | Original Desktop file targets 35T |
| Persistent Vivado project prepared | File/configuration checks completed | 124 referenced source/constraint files exist |
| Original firmware simulation | Passed today | Two boots, UART framing, RAM/GPIO checks, LED sequence |
| Original firmware on hardware | UART output confirmed | Screenshot shows startup, RAM/GPIO PASS, and repeated `tick` |
| Physical LEDs | Photo/video evidence pending | UART GPIO PASS establishes register readback, not visible LED behavior |
| Second serial failure | Detached session identified holding UART | Host `screen -ls` and `fuser` agree on process 134192 |
| Serial reattachment | Instructions supplied | No follow-up screenshot of the reattached session supplied yet |
| Own C example | Guide and code prepared; reviewed by inspection | Not compiled or loaded as part of documentation work |
| Own C program's new bitstream | Pending user build | Existing timing figures belong to the earlier original-firmware build |
| Own C output and LED 0 | Pending user test | Expected greeting, `12 + 30 = 42`, and LED 0 on |

## EXP-001 — identify the board and inspect the Desktop bitstream

**Action.** Inspected `/home/shaunak08/Desktop/ibex_imp1.bit` and asked for
the board model. The user confirmed **Arty A7-100T / xc7a100t**.

**Reason.** The configuration file must target the actual FPGA device.
The top-module name `arty_top` alone does not identify which FPGA size or
which peripheral design was built.

**Observed output.** The Desktop bitstream header reported:

```text
Top/design: arty_top
Device: 7a35ticsg324
Build date: 2026/11/07
Build time: 16:14:59
Vivado version: 2026.1
File size: 2192212 bytes
```

**Interpretation.** This is a 35T configuration, so the guide directed the
user to a matching 100T configuration. No screenshot of an actual failed
attempt to program the 35T file was supplied; this was an inspection finding.

**Proof to collect.** A photograph showing the Arty A7-100T label, and a
Vivado Hardware Manager screenshot showing the detected `xc7a100t` device.

## EXP-002 — identify the working SoC, firmware, and board connections

**Action.** Read the packaged RTL, constraints, C firmware, startup, linker
script, and generated build files. The Desktop source package was compared
with the workspace package; the relevant local RTL, firmware, constraints,
and documentation matched.

**Reason.** UART output requires a complete chain: Ibex executes the correct
firmware, firmware writes the correct peripheral address, the UART uses the
correct clock divider, and the wrapper routes TX to the USB serial bridge.

**Inspected configuration.**

| Item | Value |
| --- | --- |
| FPGA target | `xc7a100tcsg324-1` |
| Top | `arty_top` |
| CPU | Ibex RV32IMC, machine CSRs, FPGA register file, no instruction cache |
| Board oscillator / SoC clock | 100 MHz / 50 MHz |
| RAM | 64 KiB |
| Firmware entry / stack top | `0x80` / `0x10000` |
| Reserved stack | 4 KiB |
| Clock pin | E3 |
| Reset | Active-low `ck_rst`, C2 |
| FPGA UART TX | D10, connected to the onboard USB serial bridge |
| LEDs 0–3 | H5, J5, T9, T10 |
| UART settings | 115200 baud, 8 data bits, no parity, 1 stop bit, no flow control |
| LED register | `0x80000000` |
| UART TX / busy status | `0x80001000` / bit 0 at `0x80001004` |

**Logic.** The wrapper converts 100 MHz to 50 MHz and holds/synchronizes reset
until the clock is usable. Firmware polls the UART busy bit before writing
each byte. The C program is initialized into RAM through the bitstream.
The UART implementation is TX-only, so it does not receive uploaded programs
or keyboard input.

**Scope.** This is the local minimal SoC. It is not interchangeable with
the upstream Ibex Simple System software environment.

## EXP-003 — preserve the 100T project and inspect earlier build results

**Action.** Located the completed packaged 100T build, then copied its
project, sources, firmware outputs, and build files into the persistent
workspace folder:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/
```

Absolute references in the copied project/configuration were relocated.
The copied bitstream was retained at:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/ibex_arty_a7_100t_uart.bit
```

**Reason.** The earlier generated project was under `/tmp`. A persistent
copy gives the user a stable Vivado GUI project and preserves its source
order, include paths, constraints, and firmware setting.

**Observed checks.**

```text
All 124 project file references exist.
Part: xc7a100tcsg324-1
TopModule: arty_top
MEM_FILE: /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem
```

The packaged exported RTL matched the current local sources. The 64 KiB
memory image matched the padded board-firmware binary and contained the
expected startup/PASS/`tick` strings. The earlier synthesis log recorded:

```text
$readmem data file .../synth/firmware/program.mem is read successfully
232 Infos, 222 Warnings, 0 Critical Warnings and 0 Errors encountered.
```

**Earlier build output, dated 15 November 2026.**

```text
100T bitstream device: 7a100tcsg324
Build date/time: 2026/11/15 17:22:07
Worst setup slack: 1.410 ns
Total negative setup slack: 0.000 ns
Worst hold slack: 0.077 ns
Failing setup/hold endpoints: 0 / 0
All user specified timing constraints are met.
```

The earlier I/O report assigned `uart_tx` to D10 and `ck_rst` to C2. The
board firmware was 968 initialized bytes with ELF entry `0x80`.

**Interpretation.** These are inspected results of the earlier original
firmware build. They are not results of a new C-experiment build today.
UART/LED outputs have no external output-delay constraints in this setup;
the timing statement applies to the supplied constraints.

**Artifact identities.**

| Artifact | SHA-256 |
| --- | --- |
| Desktop 35T `ibex_imp1.bit` | `72b4bb7ee294fc53c652fb1029c69771f42d2492903031a0dac64285df7d048e` |
| Preserved 100T `ibex_arty_a7_100t_uart.bit` | `0b37344b5122c2bd333830415c4660bfda030a50c08e84c11111875fedc6ab75` |

The 100T copy's hash matches its source artifact; its bitstream bytes were
not changed by relocating the project files.

## EXP-004 — rerun the original firmware simulation

**Action.** Ran the existing packaged simulation executable for the
original bring-up firmware.

**Reason.** This checks CPU execution, peripheral transactions, UART
framing, and restart behavior before interpreting the physical board test.
The second boot retains RAM and checks startup behavior after reset.

**Actual output (UART CRLF line endings shown escaped as `\r\n`).**

```text
Boot 1 passed after 309382 clocks: UART framing, firmware RAM/GPIO checks, LED sequence.
Ibex minimal SoC alive\r\n
RAM and GPIO test: PASS\r\n
tick\r\n
tick\r\n
tick\r\n
Boot 2 passed after 309382 clocks: UART framing, firmware RAM/GPIO checks, LED sequence.
Ibex minimal SoC alive\r\n
RAM and GPIO test: PASS\r\n
tick\r\n
tick\r\n
tick\r\n
PASS: two successful Ibex boots, including reset with retained RAM.
```

The simulation command exited successfully. It also emitted the repeated
environment message `Failed to create stream fd: Operation not permitted`.
That message did not prevent the two-boot regression from passing.

**Interpretation.** Original-firmware simulation passed. This is not a
simulation or compiler test of the later new C example.

## EXP-005 — record the agent-side Vivado launch error

**Action.** Attempted to open the copied project through an agent-side
Vivado batch command to inspect its implemented design.

**Reason.** A successful opening would provide another direct check of
the relocated project's settings and implemented I/O.

**Actual error.**

```text
ERROR: Vivado Design Suite cannot be launched because a valid license was not found.
Visit the Vivado Licensing page to choose and generate the right license.
```

The command returned exit code **42** before opening the project.

**Interpretation and limit.** This error occurred in the agent's restricted
execution environment. The user's later UART screenshot demonstrates
successful hardware firmware execution. No evidence establishes that the
user's working Vivado GUI session had the same licensing error. The copied
project was checked from its saved files, not confirmed by this failed
batch opening.

## EXP-006 — obtain original firmware UART output on the board

**User action/result.** The user opened UART monitoring with:

```bash
screen -fn /dev/ttyUSB1 115200
```

They supplied screenshot **E01**, showing repeated `tick` messages followed
by these startup lines and more `tick` messages:

```text
Ibex minimal SoC alive
RAM and GPIO test: PASS
tick
tick
tick
```

**Reason for UART monitoring and RESET.** UART exposes program output.
Opening the monitor before pressing the red RESET button captures startup
messages that otherwise print before the monitor is ready.

**Interpretation.** This confirms the original firmware was executing on
hardware and producing readable UART output. The startup lines appearing
again in the terminal history indicate the program restarted. The physical
reset action itself was not photographed.

The firmware's RAM/GPIO PASS covers initialized data, BSS clearing, a
16-word RAM buffer, byte/halfword stores, and GPIO register readback. It is
not an exhaustive test of every byte of the 64 KiB RAM. Physical LED
sequencing still needs a photo/video or a clear user observation recorded.

**Evidence.**

![E01 — original firmware UART startup and PASS output](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/01_uart_original_firmware_pass.png)

## EXP-007 — first `screen is terminating` error

**User action.** Screenshot **E02** showed:

```text
$ screen -fn /dev/ttyUSB1 115200\
> clear
[screen is terminating]
```

It also showed the board's serial-by-ID link resolving to `ttyUSB1`.

**Reason for inspecting the exact command.** Shell punctuation affects
which arguments the serial program actually receives.

**Interpretation.** The trailing backslash continued the command onto the
next line. With the displayed next line `clear`, the baud argument became
`115200clear`. This malformed command needed correction. No reproduction
test was performed to isolate it from any simultaneous port-use issue.

**Correction supplied.**

```bash
screen -fn /dev/ttyUSB1 115200
```

Type it on one line without a trailing backslash. If the shell shows a `>`
continuation prompt, cancel with Ctrl+C and enter the clean command.

**Evidence.**

![E02 — trailing backslash, continuation prompt, and screen termination](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/02_screen_trailing_backslash_error.png)

## EXP-008 — valid command still terminates; inspect the real host

**User action/result.** Screenshot **E03** showed the corrected command:

```text
$ screen -fn /dev/ttyUSB1 115200
[screen is terminating]
```

The USB serial link still resolved to `ttyUSB1`. The corrected command was
valid, so another cause had to be checked.

**Reason for diagnostics.** A missing port, insufficient access, or an
existing serial session can prevent a new monitor from opening. Read-only
device/session checks distinguish those causes.

**Initial restricted-environment outputs.**

```text
ls: cannot access '/dev/ttyUSB1': No such file or directory
ls: cannot access '/dev/serial/by-id/': No such file or directory
There is a screen on:
    134192.pts-0.SKG-DELL (Dead ???)
Remove dead screens with 'screen -wipe'.
Cannot open a network socket.
Specified filename /dev/ttyUSB1 does not exist.
```

These checks could not see the actual host USB device or process namespace.
The restricted `id` output also did not represent the user's real host
group list. The `Dead ???` result was inconclusive; no session was wiped or
killed based on it.

**Authorized real-host check.** Read-only checks were repeated with host
access. Relevant actual results:

```text
/dev/ttyUSB1: character device, owner root, group plugdev, permissions crw-rw----+
usb-Digilent_Digilent_USB_Device_210319B9B2D8-if01-port0 -> ../../ttyUSB1

There is a screen on:
    134192.pts-0.SKG-DELL (11/16/26 16:04:35) (Detached)

Port holder: user shaunak08, PID 134192, command screen
Process: SCREEN -fn /dev/ttyUSB1 115200
Host user groups include plugdev.
```

**Interpretation.** An existing detached `screen` process was still holding
the UART port. Host access/group information did not indicate that a group
change was needed for this session.

**Remedy supplied.** Resume the existing monitor:

```bash
screen -r 134192
```

Then press the red RESET button to see startup output. This was an
instruction for the user; a subsequent reattachment screenshot was not
provided at the time of this record.

**Evidence.**

![E03 — correctly entered command still terminates](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/03_screen_correct_command_termination.png)

## EXP-009 — explain how to exit the serial session

**Instruction.** Press **Ctrl+A**, release both keys, press the
**backslash key** (`\`), then press **y** to confirm.

**Reason.** This closes the `screen` session and releases the serial port.
Ctrl+A followed by D only detaches the session, so the monitor can keep
running in the background.

**Status.** Exit instructions supplied. No screenshot of the exit action
or resulting session list was supplied.

## EXP-010 — clarify C compilation versus Ibex execution

**User question.** The user asked whether a C compiler is built into Ibex,
and how the C-written `tick` firmware runs if it is not.

**Explanation.** The lowRISC compiler runs on the computer. It translates
C into RISC-V machine instructions before programming. Those instructions
are placed into RAM through the bitstream, and Ibex executes them on the
FPGA. The UART terminal displays the result; it does not execute the C
program. No compiler is required on the board during execution.

**Inspected toolchain.**

```text
/home/shaunak08/riscv-project/lowrisc-toolchain-rv32imcb-x86_64-20260913-1/bin/
riscv32-unknown-elf-clang exists
riscv32-unknown-elf-objcopy exists
```

The existing build targets `rv32imc_zicsr`, `ilp32`, and
`riscv32-unknown-elf`. The compiler's distribution name contains additional
extensions, but the build selects the instruction set supported by this
SoC.

**Reason for the current workflow.** The 64 KiB bare-metal SoC has no
operating system or filesystem and cannot host an ordinary GCC/Clang
installation. Compilation on the computer followed by execution on Ibex
is the supported workflow.

**User working preference.** The user requested explanations and steps,
with testing performed by the user. Preparation of an autonomous C test
was stopped. No new C firmware was written, compiled, or programmed during
that preparation.

## EXP-011 — document the first user-written C experiment

**Action.** Created the complete guide:

[Run your own C program](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/RUN_YOUR_OWN_C_PROGRAM.md)

**Reason.** Give the user a repeatable procedure that connects source code,
compiler output, RAM initialization, Vivado generation, and observed board
behavior. Backup and restoration steps preserve a route to the working
original firmware.

**Documented experiment.** A complete C program prints a greeting, reads
local volatile operands `12` and `30`, prints their sum through a small
unsigned-decimal UART helper, lights LED 0, and waits for RESET.

**Expected output — not yet observed.**

```text
Hello from my C program on Ibex!
12 + 30 = 42
Done. Press RESET to run again.
```

**Logic behind the major steps.**

| Step | Reason |
| --- | --- |
| Back up `main.c` and the original GUI memory image | Preserve the known working program for restoration |
| Change only `main.c` | Retain the startup/linker pairing and peripheral definitions |
| Use local volatile operands | Initialize operands on every run and keep the runtime calculation observable |
| Poll UART busy before sending each byte | Prevent writes before the transmitter is ready |
| Use a small decimal-print helper | The current `-nostdlib` build does not supply ordinary `printf` |
| Compile for the installed RV32 toolchain settings | Generate instructions and ABI suitable for the configured Ibex core |
| Continue only after successful compilation | Avoid copying an old output file after a failed build |
| Copy the new `program.mem` to the GUI firmware path | Supply the hexadecimal word image that `$readmemh` initializes into RAM |
| Confirm `MEM_FILE` | Verify synthesis reads the intended image |
| Reset `synth_1` after every memory change | External memory-file content changes may not mark the old Vivado run stale |
| Generate and program the new implementation `arty_top.bit` | Include and load the changed firmware; the root saved bitstream still contains the original firmware |
| Open UART before RESET | Capture the one-shot startup and result messages |
| Record output and LED 0 | Match the observed behavior to the source and expected result |

**Status.** The guide and C example were reviewed by inspection. Paths and
project settings were checked. No compilation, new bitstream generation,
or board test of this example was performed. Those results must be added
when the user executes the steps.

## EXP-012 — establish the running documentation and preserve evidence

**User request.** Keep proper documentation for all today's work, explain
the logic of major steps, record each encountered output/error, and suggest
useful screenshots/photos along the way.

**Action.** Created this dated record and copied the three supplied
screenshots from temporary attachment paths into:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/
```

**Reason.** Temporary attachments may disappear. Persistent original image
files let the report refer to evidence without depending on a temporary
directory. The copies are byte-for-byte identical to the supplied images.

| ID | File | What it proves |
| --- | --- | --- |
| E01 | [01_uart_original_firmware_pass.png](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/01_uart_original_firmware_pass.png) | Original firmware startup/PASS/heartbeat UART output |
| E02 | [02_screen_trailing_backslash_error.png](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/02_screen_trailing_backslash_error.png) | Malformed command, continuation line, and termination |
| E03 | [03_screen_correct_command_termination.png](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/03_screen_correct_command_termination.png) | Valid command still terminates and UART device mapping |

The [evidence manifest](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/evidence/2026-11-16/manifest.json)
records original attachment paths, descriptions, file sizes, and SHA-256
hashes. No board photos have been supplied yet.

The earlier UART guide was updated to acknowledge the observed hardware
output, scope the agent-side licensing error accurately, and include the
detached-session/exit explanation. The own-C guide links to this record so
new actual results can be added alongside the expected procedure.

## Evidence to collect at the next checkpoints

| When | Suggested screenshot/photo | Why it is useful |
| --- | --- | --- |
| Before the next experiment | Board photo with A7-100T label, USB connection, and power indicator visible | Establishes board identity and physical setup |
| After saving the new C program | Editor screenshot showing the source path, operands, UART messages, and `main()` | Identifies the actual source used for the experiment |
| After compiling successfully | Terminal screenshot showing the build command, success output, entry `0x80`, and memory-image path | Links the source/build procedure to its generated firmware artifact |
| Before generating the bitstream | Vivado Project Summary plus `MEM_FILE` Tcl Console output | Establishes top, device target, and memory-image selection |
| After generating | Vivado bitstream-completion screenshot and the new timing summary if reviewing timing | Records the new build result; do not substitute the earlier build's timing figures |
| Before clicking Program | Hardware Manager programming dialog showing `xc7a100t` and the new implementation `arty_top.bit` path | Identifies which configuration was loaded |
| After opening UART and pressing RESET | UART screenshot containing the greeting, `12 + 30 = 42`, and `Done` | Demonstrates the user's compiled program ran on Ibex |
| At the same run | Board photo showing LED 0 on; short video if demonstrating changing LEDs/reset | Establishes the physical GPIO result |
| At an error | Full command and complete error output, followed by a second capture of the successful retry | Preserves the failure and the correction |

Suggested names for new evidence are `04_c01_source.png`,
`05_c01_compile_success.png`, `06_c01_vivado_settings.png`,
`07_c01_bitstream_success.png`, `08_c01_program_device.png`,
`09_c01_uart_result.png`, and `10_c01_board_led0.jpg`. Assign the next
available evidence ID when images arrive; these files are currently pending.

For each later arithmetic experiment, record the input values, operation,
predicted result, actual UART result, and source/bitstream used. If timing
experiments are later requested, measure a defined code region with the
cycle counter and account for UART printing separately.

## Additional inspection errors and their scope

These were encountered during environment/file discovery, not as failures
of the board's C program:

| Message/result | Context and interpretation |
| --- | --- |
| `Failed to create stream fd: Operation not permitted` | Repeated in restricted tool launches; several commands and the original simulation still completed successfully |
| `find: ... Permission denied` for private `/tmp` service directories | Search could not inspect unrelated protected directories; the needed project and firmware files were found |
| `find: '/tools': No such file or directory` | An optional tool-location search path was absent; Vivado/toolchain paths were found elsewhere |
| `fatal: not a git repository (or any of the parent directories): .git` | The outer workspace was not a Git repository; this was a status-check result, not a synthesis or firmware failure |
| Restricted process listing showed only the tool environment | It could not diagnose the real host serial session; host read-only diagnostics were used for that purpose |
| No applicable `AGENTS.md` found in inspected project locations | File-search result; no project-specific instruction file was identified |

## Template for the next entry

### EXP-013 — title to be filled when the next step occurs

- **Date/time:** record actual known time in IST, or say time not recorded.
- **Objective:** what this step is intended to demonstrate.
- **Action and exact command/settings:** what the user actually executed.
- **Reason/logic:** why the action is needed.
- **Expected result:** prediction made before the test.
- **Actual output/error:** preserve exact text, including warnings.
- **Interpretation:** what the result establishes and what remains uncertain.
- **Correction/retry:** change made and the retry's actual result.
- **Evidence:** screenshot/photo ID and persistent path.
- **Next step:** pending action, without claiming it has already been done.
