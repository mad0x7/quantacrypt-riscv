# Run your own C program on Ibex — Arty A7-100T

This guide uses your working Ibex minimal SoC, the installed lowRISC C
compiler, and the existing Vivado GUI project. You perform every compile,
build, and hardware test yourself.

The example prints a greeting, calculates `12 + 30`, prints `42`, and lights
LED 0. It then waits until you reset the board.

Record actual commands, outputs, errors, and screenshots in
[today's work record](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/WORK_RECORD_2026-11-16.md)
as you perform the steps. That record distinguishes completed observations
from the expected results in this guide.

## 1. Understand the process

```text
Your C source: main.c
        ↓ C compiler and linker on your computer
RISC-V program: program.elf
        ↓ existing build script converts it
FPGA memory image: program.mem
        ↓ Vivado synthesis, implementation, and bitstream generation
FPGA configuration: arty_top.bit
        ↓ Program Device in Vivado
Ibex executes your program on the board
        ↓
UART displays the result
```

The computer compiles the program and displays serial output. Ibex executes
the program on the FPGA. After programming, the board can execute it with
power alone.

Your hardware is the local **Ibex minimal SoC**. Use its UART registers,
startup, and linker script. The upstream Ibex Simple System has a different
software environment, so its existing firmware is not interchangeable with
this design.

## 2. Identify the files you will use

| Purpose | Location |
| --- | --- |
| Firmware source folder | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/` |
| C source you will edit | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/main.c` |
| UART and LED definitions | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/soc_regs.h` |
| Startup code | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/start.S` |
| Linker script | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/link.ld` |
| Firmware build script | `/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/tools/build_firmware.py` |
| Compiler directory | `/home/shaunak08/riscv-project/lowrisc-toolchain-rv32imcb-x86_64-20260913-1/bin/` |

Use this workspace source copy throughout the guide. Editing the separate
Desktop copy will not change the workspace `main.c` that these commands
compile. Quote paths containing the space in `ibex setup`.

The Vivado project is:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/fusesoc/local_secureboot_minimal_soc_0.1/synth-vivado/local_secureboot_minimal_soc_0.1.xpr
```

Its firmware memory file is:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem
```

The compiler and conversion tools are already installed. This procedure
does not need another compiler installation, a Vitis software project, or
FuseSoC setup.

## 3. Back up the working firmware

Open a normal Linux terminal. Run each line separately:

```bash
cd "/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup"
cp -n sw/main.c sw/main.c.before_c_experiment
cp -n /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program_before_c_experiment.mem
```

`cp -n` preserves an existing backup if you have already made one. Keep those
backup files for the restoration procedure at the end.

You also have the original working 100T bitstream:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/ibex_arty_a7_100t_uart.bit
```

## 4. Write the C program

Open the workspace `sw/main.c` in your preferred text editor. Replace its
contents with this complete program and save it:

```c
#include "soc_regs.h"

static void uart_putc(char c) {
    while ((UART_STATUS & UART_BUSY) != 0u) {
        /* Wait until the transmitter can accept another byte. */
    }
    UART_TX = (uint8_t)c;
}

static void uart_puts(const char *text) {
    while (*text != '\0') {
        uart_putc(*text++);
    }
}

static void uart_put_u32(uint32_t value) {
    char digits[10];
    uint32_t count = 0u;

    /* do/while also prints a single digit when value is zero. */
    do {
        digits[count++] = (char)('0' + (value % 10u));
        value /= 10u;
    } while (value != 0u);

    while (count != 0u) {
        uart_putc(digits[--count]);
    }
}

int main(void) {
    /* Volatile operands keep the calculation observable at runtime. */
    volatile uint32_t a = 12u;
    volatile uint32_t b = 30u;
    uint32_t sum = a + b;

    uart_puts("\r\nHello from my C program on Ibex!\r\n");
    uart_put_u32(a);
    uart_puts(" + ");
    uart_put_u32(b);
    uart_puts(" = ");
    uart_put_u32(sum);
    uart_puts("\r\n");

    GPIO_OUT = 1u;
    uart_puts("Done. Press RESET to run again.\r\n");

    while (1) {
        /* Stay here until the board is reset. */
    }
}
```

This example uses integer arithmetic and a small UART printing function.
`soc_regs.h` supplies `uint32_t`, `uint8_t`, and the peripheral definitions.

Preserve `start.S`, `link.ld`, and `soc_regs.h`. Startup sets up the stack and
calls `main()`. The linker places the program at the addresses expected by
Ibex, including its reset entry at `0x80`.

The existing build does not link the usual C library. That is why this
example uses `uart_puts()` instead of `printf()`.

## 5. Compile the program

In the Linux terminal, run each line separately:

```bash
  cd "/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup"
export IBEX_TOOLCHAIN_BIN="/home/shaunak08/riscv-project/lowrisc-toolchain-rv32imcb-x86_64-20260913-1/bin"
export BUILD_ROOT="/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build"
python3 tools/build_firmware.py
```

The build script selects lowRISC Clang and compiles for:

| Setting | Value |
| --- | --- |
| Instruction set | `rv32imc_zicsr` |
| ABI | `ilp32` |
| Compiler target | `riscv32-unknown-elf` |
| Runtime | Bare-metal, using your startup and linker script |

Successful output includes these lines; the number of initialized bytes
depends on your program:

```text
Firmware built: ... initialized bytes; entry 0x80
RAM image: /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build/synth/firmware/program.mem
```

**Continue only after successful compilation.** If the compiler reports an
error, fix `main.c` and repeat the build. An older output file may still
exist after a failed attempt.

The output directory is:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build/synth/firmware/
```

| Output | Purpose |
| --- | --- |
| `program.elf` | Linked RISC-V executable, including addresses and debugging information |
| `program.bin` | Raw program bytes |
| `program.map` | Linker report showing where program sections are placed |
| `program.mem` | Hexadecimal RAM initialization file used by your FPGA design |

The script generates 16,384 32-bit words in `program.mem`, covering the
SoC's 64 KiB RAM. You can check the word count:

```bash
wc -w /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build/synth/firmware/program.mem
```

The first number should be `16384`. The script already checks the executable
format and reset entry, so you do not need to convert the ELF manually.

## 6. Update the Vivado project's memory image

After the successful build, copy the new `.mem` file into the location used
by your existing Vivado project:

```bash
cp /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build/synth/firmware/program.mem /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem
```

Copy `program.mem` here. The FPGA design's `$readmemh` initialization expects
that hexadecimal word format.

Compiling C and copying the memory image have not yet updated the FPGA.
The following Vivado steps include the new program in a bitstream.

## 7. Open the correct Vivado project

1. Open Vivado.
2. Choose **File → Open Project**.
3. Select the `.xpr` path listed in Step 2.
4. In **Project Summary**, confirm:
   - Top module: **`arty_top`**.
   - FPGA part: **`xc7a100tcsg324-1`**.

Do not create a new RTL project or add all Ibex files manually for this
experiment. The prepared project already contains the required hardware
sources, include paths, compile order, and Arty constraints.

## 8. Check the firmware setting

Open Vivado's **Tcl Console**. Enter:

```tcl
get_property generic [get_filesets sources_1]
```

The setting should include:

```text
MEM_FILE=/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem
```

If that is not the current path, set it using:

```tcl
set_property generic {MEM_FILE=/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem} [get_filesets sources_1]
```

Save the project using **Ctrl+S**.

`MEM_FILE` tells the hardware build which program image to place in RAM.
Vivado does not compile `main.c`; the previous compiler step produced this
image for it.

## 9. Reset synthesis and generate a new bitstream

1. Close an open implemented-design view if Vivado requests it.
2. Open the **Design Runs** tab.
3. Right-click **synth_1 → Reset Run**.
4. Accept resetting the dependent implementation run if prompted.
5. In the Flow Navigator, click **Generate Bitstream**.
6. Accept Vivado's prompt to run synthesis and implementation.
7. Wait for **Bitstream Generation Successfully Completed**.

**Reset synthesis after every firmware memory-image change.** The memory
file is supplied through a parameter, so changing its contents may not
automatically make Vivado mark the old run out of date.

If a build step fails, inspect Vivado Messages and resolve the reported
error before programming.

The new bitstream is:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/fusesoc/local_secureboot_minimal_soc_0.1/synth-vivado/local_secureboot_minimal_soc_0.1.runs/impl_1/arty_top.bit
```

The root `ibex_arty_a7_100t_uart.bit` is your saved original firmware. A GUI
rebuild writes the new result to the implementation path above. Program
this newly generated **`arty_top.bit`** for your C experiment.

## 10. Program the Arty A7-100T

1. Connect the board using its micro-USB programming/UART connector and a
   USB data cable. Confirm that the board is powered.
2. In Vivado, choose **Open Hardware Manager → Open Target → Auto Connect**.
3. Confirm the detected FPGA is **`xc7a100t`**.
4. Right-click the FPGA → **Program Device**.
5. Browse to the newly generated `arty_top.bit` from Step 9.
6. Leave the debug probes field empty if you are not using an ILA.
7. Click **Program** and wait for successful completion.

The program starts immediately after FPGA configuration. Open the serial
terminal and reset the CPU in the next step to capture its first messages.

This is a volatile JTAG configuration. Reprogram after a power cycle unless
you later arrange flash boot separately.

## 11. Open UART monitoring

Use a normal Linux terminal. Check the board's UART port:

```bash
ls -l /dev/serial/by-id/
```

Your previously detected board UART was:

```text
usb-Digilent_Digilent_USB_Device_210319B9B2D8-if01-port0 → ttyUSB1
```

Use the actual mapping shown now; device numbers can change after reconnecting
USB devices.

Before opening another serial session, check for an existing one:

```bash
screen -ls
```

If an existing UART session is **Detached**, resume it with `screen -r`
followed by its session identifier. For example, if the listing shows
`134192.pts-0.SKG-DELL (Detached)`:

```bash
screen -r 134192
```

If the UART session is **Attached**, return to the terminal where it is open.
If there is no existing UART session and the port is `/dev/ttyUSB1`, open it:

```bash
screen -fn /dev/ttyUSB1 115200
```

Type that as one line without a trailing backslash.

For any other serial terminal, use:

| Serial setting | Value |
| --- | --- |
| Baud rate | **115200** |
| Data bits | **8** |
| Parity | **None** |
| Stop bits | **1** |
| Flow control | **None** |

## 12. Reset and observe your program

With UART monitoring open, press and release the board's **red RESET**
button, connected to `ck_rst`. This restarts the CPU.

You should see:

```text
Hello from my C program on Ibex!
12 + 30 = 42
Done. Press RESET to run again.
```

LED 0 should remain on and the other three LEDs should remain off.

The example prints once, then enters its final infinite loop. No more text
is expected until you press RESET. The earlier repeated `tick` output was
part of the previous C program.

At this point, your own compiled C program has executed on Ibex and sent its
result over UART. Press RESET again to rerun it.

## 13. Exit the serial terminal

To close `screen` completely and release the UART port:

1. Press **Ctrl+A**, then release both keys.
2. Press the **backslash key** (`\`).
3. Press **y** when asked to confirm.

**Ctrl+A, then D** detaches the session and leaves it running. Resume such a
session using `screen -r`; it may still hold the serial port.

## 14. Make your next experiment

For a simple second experiment, change the local operands in `main.c`:

```c
volatile uint32_t a = 25u;
volatile uint32_t b = 17u;
```

The example prints the operand values dynamically, so the expected line
becomes:

```text
25 + 17 = 42
```

To try another operation, change the calculation and its printed operator
together. For example:

```c
uint32_t sum = a * b;
```

Change `uart_puts(" + ");` to `uart_puts(" * ");` so the text matches the
calculation. With operands `25` and `17`, the expected result is `425`.

For each change, repeat:

1. Save `main.c`.
2. Compile using Step 5.
3. Copy the new memory image using Step 6.
4. Reset synthesis and generate the bitstream using Step 9.
5. Program the new `arty_top.bit` using Step 10.
6. Open or resume UART monitoring and press RESET.

Changing only the C file does not change the program already loaded onto
the board.

## 15. Restore the original working program

For immediate return to the original `tick` firmware, program the saved:

```text
/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/ibex_arty_a7_100t_uart.bit
```

To restore your workspace source and the GUI project's memory image as well,
run:

```bash
cd "/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup"
cp sw/main.c.before_c_experiment sw/main.c
cp /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program_before_c_experiment.mem /home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem
```

Before generating a bitstream from that restored memory image, reset
synthesis again. Keep the restored `main.c` as the source for future
compilation.

## Limits to keep in mind for your own C programs

| Item | Current setup |
| --- | --- |
| CPU | Ibex, RV32IMC with machine CSRs |
| Program/data RAM | 64 KiB total |
| Reserved stack region | Top 4 KiB of RAM |
| UART transmit byte | `0x80001000` |
| UART busy status | Bit 0 at `0x80001004` |
| LED output | Low four bits at `0x80000000` |
| UART input | Transmit-only hardware; no receive peripheral |
| Standard C library | Not linked by the current build |

For the first experiments, use 32-bit integers, strings, small arrays, and
simple loops. Integer multiply/divide is supported by this CPU configuration.
Ordinary `printf`, `scanf`, `malloc`, and file operations require additional
runtime support. Floating-point or some 64-bit operations can also introduce
library calls that this build does not provide.

The linker checks that static program/data sections do not overlap the
reserved stack region. Large local arrays or deep recursion can still
exhaust the stack at runtime.

RESET retains RAM contents. Startup clears BSS and establishes the stack,
but does not reload initialized global data from a separate ROM image.
The example uses local operands, assigned on every call to `main()`, so its
calculation is repeatable after RESET. For later experiments involving
modified initialized globals, account for that reset behavior or reprogram
the FPGA to reload the initial RAM image.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Compiler executable not found | Set `IBEX_TOOLCHAIN_BIN` exactly as in Step 5 |
| `soc_regs.h` not found | Edit the workspace `sw/main.c`; preserve `soc_regs.h` alongside it |
| Syntax error or build fails | Fix the compiler's reported file/line and rebuild before copying any output |
| Undefined reference to `printf` or another library function | Use the example's UART helpers, or deliberately add the required C runtime support |
| Unsupported `BUILD_ROOT` path | Use the exact path in Step 5; the build-output path must not contain spaces |
| Linker reports firmware overlaps stack | Reduce static code/data usage; the top 4 KiB is reserved for stack |
| Vivado cannot read `program.mem` | Check Step 6 and the `MEM_FILE` setting from Step 8 |
| Old `tick` program still runs | Confirm compilation succeeded, copy the new memory file, reset synthesis, and select the new implementation `arty_top.bit` |
| `screen is terminating` | Check `screen -ls`; resume an existing detached UART session, and verify the current device path |
| Port access denied | Inspect `ls -l /dev/ttyUSB1` and your terminal's `id` output; the device's group/access rules must permit your user |
| No startup text | Open UART first, then press the red RESET button |
| Output stops after `Done` | Expected: this example prints once, then waits for RESET |
| Garbled output | Set 115200 baud, 8 data bits, no parity, 1 stop bit, and no flow control |
| All four LEDs stay on | The startup trap handler uses this pattern; check firmware entry, linker/startup pairing, and unsupported instructions |
| Old simulation regression rejects the new message | The existing regression checks the original firmware strings and LED sequence; update those expectations for a different experiment |

This documentation was checked against the existing source files, compiler
paths, and saved Vivado project. The example has not been compiled or loaded
onto the board as part of writing this guide; those are the steps you will
perform.
