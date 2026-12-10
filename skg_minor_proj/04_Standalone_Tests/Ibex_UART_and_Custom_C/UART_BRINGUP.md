# Ibex UART bring-up on Arty A7-100T using Vivado GUI

## Checked files

The Desktop file `/home/shaunak08/Desktop/ibex_imp1.bit` is an `arty_top`
bitstream built on 7 November 2026 for `7a35ticsg324`. Your board is an
Arty A7-100T, so use the 100T file below.

Ready bitstream:

`/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/ibex_arty_a7_100t_uart.bit`

Vivado project:

`/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/fusesoc/local_secureboot_minimal_soc_0.1/synth-vivado/local_secureboot_minimal_soc_0.1.xpr`

This is a saved copy of the packaged 15 November 2026 build. Its target is
`xc7a100tcsg324-1`, and its top module is `arty_top`. Sources, include paths,
compile order, constraints, and the firmware memory image are included. The
memory-file setting points to this persistent workspace folder.

The original 100T build reports WNS 1.410 ns, TNS 0.000 ns, and zero failing
setup/hold endpoints. The current two-boot simulation passed UART framing,
RAM/GPIO checks, and LED sequencing. On 16 November 2026, the user supplied
a hardware UART screenshot showing startup, RAM/GPIO PASS, and repeated
`tick` messages. Physical LED photo/video evidence remains pending. See
[today's work record](/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/WORK_RECORD_2026-11-16.md)
for the evidence and test limits.

A fresh Vivado launch during this check stopped with "a valid license was
not found," in the agent's restricted execution environment, before it could
open the copied project. Project source paths and settings were checked from
the saved project file. This does not establish a license problem in the
user's working GUI session. If the GUI itself shows that error, resolve it
using Vivado's license manager before continuing.

## 1. Connect the board

1. Connect the board's micro-USB programming/UART connector to your computer
   using a USB data cable.
2. With USB power, select USB power using the board's power-source jumper if
   needed. Confirm the power indicator lights.
3. The onboard USB interface supplies both JTAG programming and UART.
   No Pmod UART module or external UART wires are needed.

## 2. Program the existing bitstream

1. Open Vivado 2026.1. You can program from Hardware Manager without opening
   a design project.
2. Choose **Open Hardware Manager → Open Target → Auto Connect**.
3. Check the detected FPGA is `xc7a100t`.
4. Right-click the FPGA and choose **Program Device**.
5. Browse to `ibex_arty_a7_100t_uart.bit` at the ready-bitstream path above.
   The debug probes field can stay empty.
6. Click **Program** and wait for successful completion. The board's DONE
   indicator should light, and the four monochrome LEDs should cycle.

This loads the FPGA for the current power session. Reprogram after a power
cycle. Flash programming is unnecessary for the first UART test.

## 3. Open serial monitoring

Vivado Hardware Manager programs the FPGA. Use a separate serial terminal to
view UART text.

If using a graphical terminal such as PuTTY, select **Serial**, choose the
board's UART port, and use these settings:

| Setting | Value |
| --- | --- |
| Speed | 115200 baud |
| Data bits | 8 |
| Parity | None |
| Stop bits | 1 |
| Flow control | None |

On this Linux machine, `screen` is already installed. To find the port, open
a normal terminal after connecting the board and run:

```sh
ls -l /dev/serial/by-id/
```

Arty's FTDI UART is normally the interface ending in `if01`, commonly
`/dev/ttyUSB1`. Use the actual path shown on your machine; the number can
change when other USB serial devices are connected. For example:

```sh
screen -fn /dev/ttyUSB1 115200
```

In screen, press **Ctrl+A**, release both keys, press the **backslash key**
(`\`), then press **y** to close the session. Ctrl+A followed by D detaches
it and leaves it running. Use `screen -ls` to find an existing session and
`screen -r SESSION_ID` to resume a detached UART monitor.

## 4. Reset the CPU and check the result

With the serial terminal open, press and release the board's **red RESET**
button connected to `ck_rst`. Use RESET for restarting the CPU; the PROG
button controls FPGA reconfiguration.

Expected output:

```text
Ibex minimal SoC alive
RAM and GPIO test: PASS
tick
tick
```

The LEDs advance through `0001 → 0010 → 0100 → 1000`, approximately every
half-second. Each step prints another `tick`. This firmware is the first
UART hello test. The UART is transmit-only, so typing in the serial terminal
does not produce a response.

Firmware is already initialized into block RAM by the bitstream. You do not
upload an ELF through this UART, and you do not need a Vitis software project
for this test.

## 5. Rebuild the FPGA in the Vivado GUI

You can skip this section when using the ready bitstream.

1. Select **File → Open Project** and open the `.xpr` listed above.
2. In **Project Summary**, confirm top `arty_top` and part
   `xc7a100tcsg324-1`.
3. Select **Open Implemented Design** to inspect the existing completed build.
4. For a fresh build, open the **Design Runs** tab, right-click **synth_1**,
   and choose **Reset Run**. Allow its dependent implementation run to reset.
5. Click **Generate Bitstream**. Accept Vivado's prompt to run synthesis and
   implementation, then wait for completion.
6. Program the newly generated `arty_top.bit` from:

   `/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/fusesoc/local_secureboot_minimal_soc_0.1/synth-vivado/local_secureboot_minimal_soc_0.1.runs/impl_1/arty_top.bit`

The root `ibex_arty_a7_100t_uart.bit` is the saved original build. GUI rebuilds
write to the implementation path above; select that newer file after edits.

The Vivado project uses exported RTL under its `src/` directory. Make RTL
edits through the files shown in Vivado Sources. Editing the Desktop RTL
does not update this project's exported sources automatically.

## 6. Change the message to literal Hello

The ready image prints `Ibex minimal SoC alive`. To change the startup line,
edit this firmware source:

`/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/sw/main.c`

Replace:

```c
uart_puts("Ibex minimal SoC alive\r\n");
```

with:

```c
uart_puts("Hello from Ibex on Arty A7-100T!\r\n");
```

Save the source. With the prepared `.xpr` open, enter the following in
Vivado's **Tcl Console** to compile firmware using the installed RISC-V
toolchain and update this project's RAM image:

```tcl
set env(IBEX_TOOLCHAIN_BIN) {/home/shaunak08/riscv-project/lowrisc-toolchain-rv32imcb-x86_64-20260913-1/bin}
set env(BUILD_ROOT) {/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build}
puts [exec /usr/bin/python3 {/home/shaunak08/minor_project_fpga/quantacrypt-riscv/ibex setup/tools/build_firmware.py} 2>@1]
file copy -force {/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware_build/synth/firmware/program.mem} {/home/shaunak08/minor_project_fpga/arty_a7_100t_gui/firmware/program.mem}
reset_runs synth_1
```

Check that compilation reports success before continuing. Click **Generate
Bitstream**, program the new implementation `arty_top.bit`, reopen serial
monitoring if needed, and press RESET. The first line now contains Hello.

Changing the memory file requires resetting synthesis so the new firmware
gets included. Merely programming the earlier bitstream keeps the earlier
message. The existing simulation checks the original startup text; adjust
that expectation if you change the firmware message and rerun simulation.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Vivado reports no valid license | Resolve the license in Vivado's license manager before opening/programming the target |
| FPGA not detected | USB data cable, USB power, and Vivado cable drivers |
| Bitstream/device mismatch | Choose the 100T bitstream; the Desktop `ibex_imp1.bit` is for 35T |
| No serial port | Confirm the board is connected; inspect `/dev/serial/by-id/` |
| Serial permission denied | Check the device's group with `ls -l /dev/ttyUSB1` and your user's groups with `id`; the inspected host device uses `plugdev` |
| `screen is terminating` | Enter the command on one line without a trailing backslash; check `screen -ls` and resume an existing detached UART session |
| LEDs cycle but serial is blank | Select FTDI UART interface `if01`, use 115200/8N1/no flow control, then press RESET |
| Garbled text | Check 115200 baud and disable flow control |
| Only `tick` appears | Press RESET with the serial terminal already open to see the startup lines |
| All four LEDs stay on | Firmware test failure or CPU trap; check for `RAM or GPIO test: FAIL` and confirm the correct memory image was included |

Checked board connections: clock E3, reset C2, UART TX D10, LEDs H5/J5/T9/T10.
The wrapper converts the board's 100 MHz oscillator to a 50 MHz SoC clock.
