# How QuantaCrypt uses the Ibex RISC-V core

Ibex is the processor that executes our C and assembly firmware inside the FPGA. RISC-V defines the instructions the compiler emits. Ibex implements those instructions in SystemVerilog. The surrounding system-on-chip (SoC) supplies the memory and peripherals required for the program to do anything observable. The project reused the open-source lowRISC core pinned at `af456e25575013668ab56725268126f6b0feca35` and supplied its own memory map, bus decode, board wrapper and firmware. [Pinned dependency](../../06_Project_Sources/fpga_preparation/ibex_setup/dependencies.json) · [Secure integration provenance](../../06_Project_Sources/minorproj_soc/docs/sources.md)

[Project map](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md) · [Board guide](fpga-board.md) · [Full SoC walkthrough](soc-working-guide.md)

## CPU configuration and toolchain

The core is a 32-bit **RV32IMC** configuration. `I` is the base integer instruction set, `M` adds integer multiply/divide, and `C` adds compressed instructions. Machine control and status registers (CSRs) support startup, trap handling and counters. The SoC instantiates an FPGA register file, the fast multiplier option and no instruction cache. RISC-V code still runs at the clock provided by the selected board wrapper. The prototype and secure linker/build documents specify a bare-metal `rv32imc_zicsr` target and `ilp32` ABI, where integer, long and pointer types use 32 bits. [Minimal SoC RTL](../../06_Project_Sources/minorproj_soc/ibex_setup/rtl/ibex_minimal_soc.sv) · [Prototype configuration](../../06_Project_Sources/fpga_preparation/soc_prototype/config.json) · [Secure build and tool setup](../fpga_run2/README.md#setup-and-build)

Here is the path from C to an observable result. The linker assigns addresses, the board or simulator presents the bytes at those addresses, and Ibex performs loads and stores while executing the instructions.

```text
C + startup assembly → cross-compiler/linker → RISC-V ELF
    → initialized memory image or signed payload bytes
    → Ibex instruction fetch → instruction execution
    → load/store to memory or an MMIO register → UART, LED or device action
```

An ELF contains program segments and metadata useful to the linker and debugger. The memory image represents what the simulated RAM or FPGA-initialized memory contains. The CPU fetches the resulting instruction bytes at its reset entry. Both the minimal SoC and the secure loader start at byte address `0x80`, with that address backed by different memories in the different SoCs. [Minimal linker script](../../06_Project_Sources/fpga_preparation/ibex_setup/sw/link.ld) · [Firmware build tool](../../06_Project_Sources/minorproj_soc/ibex_setup/tools/build_firmware.py) · [Secure firmware build log, §5](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)

## Three ways Ibex was used

| Stage | Reset and memory | Ibex’s job | Evidence |
| --- | --- | --- | --- |
| Standalone bring-up | At 50 MHz it starts at `0x80` in a 64 KiB initialized RAM mapped from zero. RAM contains vectors, instructions, writable data and a 4 KiB reserved stack. | Run a deliberately small C program. Check initialized data, zeroed BSS, RAM reads/writes including byte and halfword stores, GPIO readback, and UART output. | The Verilator regression checked two boots with retained RAM, UART framing and GPIO patterns. The November board run confirmed the text output. [Bring-up verification](../../06_Project_Sources/minorproj_soc/ibex_setup/docs/VERIFICATION.md) · [Board work record](../../04_Standalone_Tests/Ibex_UART_and_Custom_C/WORK_RECORD_2026-11-16.md) |
| RAM-loaded Ibex + BRAM NTT prototype | At 25 MHz it boots at `0x80` from a 256 KiB program RAM, still based at zero. The top 128 KiB is reserved for stack. | Run native RISC-V firmware for the CPU-driven NTT exercise and ML-DSA-44 key generation, signing and verification. Dispatch transforms in software, forward offload, or both-direction offload. | CPU NTT exercised all 24 independent cases and recovery. The matched comparison used two resets of the same RTL model and a final stack high-water estimate of 52,536 bytes. [Prototype implementation](../../06_Project_Sources/minorproj_soc/soc_prototype/docs/IMPLEMENTATION.md) · [Simulation results](../../06_Project_Sources/fpga_preparation/soc_prototype/docs/SIMULATION_RESULTS.md) |
| Secure SoC | At 25 MHz it fetches from a 64 KiB boot ROM. Separate 256 KiB working RAM starts at `0x20000000`. The hardware initially blocks instruction fetches there. | Run the ROM startup, read flash, enforce format/version policy, perform ECDSA and ML-DSA verification, authenticate and decrypt the record, then commit and jump to the approved RAM image. | The complete SoC passed its 13-case RTL suite. The later board session passed with valid firmware. [Secure architecture](../../06_Project_Sources/minorproj_soc/docs/architecture.md) · [Secure verification](../../06_Project_Sources/minorproj_soc/docs/verification.md) · [Board status](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md#board-validation) |

The first ML-DSA-44 software ELF was linked for Ibex Simple System with entry `0x00100080`. The minimal board had a different RAM size, reset entry and UART/GPIO mapping. The integrated application was rebuilt with the board linker layout and a replacement platform layer. The prototype startup restores initialized `.data`, clears zero-initialized `.bss`, installs trap handling, enables counters and paints its reserved stack to estimate maximum use. These steps make repeated runs meaningful when a CPU reset leaves RAM bytes in place. [Initial ML-DSA artifact](../../06_Project_Sources/minorproj_soc/mldsa44_ibex/mldsa44_ibex/docs/VALIDATION.md#rv32-artifact) · [Prototype linker](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/link.ld) · [Startup](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/start.S) · [Platform code](../../06_Project_Sources/minorproj_soc/soc_prototype/sw/board_platform.c)

## Instruction fetch and data access

Ibex presents two interfaces to the SoC. The **instruction port** asks for bytes of code at the program counter. The **data port** carries address, read/write, store data and byte enables for a load or store. The SoC decodes each address to choose a destination. A request can wait for **grant**. After acceptance, **response valid** marks the returned word or store completion, and an **error** marks a failed access. The design accepts one outstanding transaction per port and uses clocked response staging. [Prototype interconnect](../../06_Project_Sources/minorproj_soc/soc_prototype/rtl/ibex_ntt_soc.sv) · [Secure hardware contract](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map)

Selected addresses are useful for following a trace. Memory-mapped I/O (MMIO) means that an ordinary CPU load or store to one of these addresses talks to a peripheral register.

| Address in the CPU’s space | Meaning |
| --- | --- |
| `0x00000080` | Reset entry on the three board SoCs. The minimal and prototype builds obtain the first instruction from initialized RAM. The secure build obtains it from ROM. |
| `0x20000000` | Secure SoC candidate image base and fixed handoff entry. |
| `0x80000000` | GPIO LED register. |
| `0x80001000` / `0x80001004` | UART transmit byte / busy status. |
| `0x80002000–0x80002fff` | NTT register window in the integrated and secure SoCs. |
| `0x80003000–0x80003008` | Secure SPI command, status and returned data registers. |
| `0x80004000` | Secure boot-commit and status register. |

[Prototype address contract](../../06_Project_Sources/minorproj_soc/soc_prototype/docs/IMPLEMENTATION.md#frozen-hardware-and-firmware-configuration-t1) · [Secure memory map](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map)

### Trace one UART byte

Firmware reads the busy flag at `0x80001004` until the transmitter is ready. It stores a byte through the TX register at `0x80001000`. The decoder passes that transaction to the UART, which shifts the byte to the board pin connected to the USB serial bridge. That chain explains why seeing `tick` in the original terminal simultaneously exercises the CPU instructions, bus address decode, TX peripheral, board pin and serial connection. [Minimal C program](../../06_Project_Sources/fpga_preparation/ibex_setup/sw/main.c) · [UART transmitter](../../06_Project_Sources/fpga_preparation/ibex_setup/rtl/uart_tx.sv) · [Board pins](../../06_Project_Sources/minorproj_soc/ibex_setup/docs/HARDWARE.md#board-pins)

### Trace one NTT access

For an NTT register store, the full physical address selects the 4 KiB window. The bridge accepts the request once, passes the low 12-bit offset, word data and byte strobes to the NTT register wrapper, then aligns its registered reply with the CPU’s response-valid signal. A partial word write or invalid register order returns an error. The local Ibex exception probes observed load and store access faults `mcause=5` and `mcause=7` for their intentional error cases. [Ibex bridge RTL](../../06_Project_Sources/fpga_preparation/soc_prototype/rtl/ibex_ntt_bridge.sv) · [MMIO contract](../../04_Standalone_Tests/NTT_Standalone/docs/MMIO.md) · [Prototype verification](../../06_Project_Sources/fpga_preparation/soc_prototype/docs/VERIFICATION.md)

The C dispatch chooses mode 0 for software forward/inverse, mode 1 for hardware forward and software inverse, or mode 2 for both hardware directions. The board driver converts signed coefficients to the hardware representation, writes the coefficient pairs, requests the transformation, polls with bounded waits, reads and reconstructs outputs and corrects the inverse-domain scaling. Signature-level logic stays in C. During the secure demo a valid verification exercised 9 forward and 4 inverse offloads in simulation. [Dispatch](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/ntt_dispatch.c) · [Driver](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/board_ntt.c) · [Secure verification](../../06_Project_Sources/minorproj_soc/docs/verification.md)

## Read the source in this order

1. Read the board top for clock, reset and pin connections, then the minimal SoC for the CPU instance and address decode. [Board top](../../06_Project_Sources/minorproj_soc/ibex_setup/rtl/arty_top.sv) · [Minimal SoC](../../06_Project_Sources/minorproj_soc/ibex_setup/rtl/ibex_minimal_soc.sv)
2. Match the linker entry to the assembly reset code. Follow one call to the GPIO or UART from C and locate the same address in the RTL decode. [Minimal linker](../../06_Project_Sources/fpga_preparation/ibex_setup/sw/link.ld) · [Assembly startup](../../06_Project_Sources/fpga_preparation/ibex_setup/sw/start.S) · [Register definitions](../../06_Project_Sources/minorproj_soc/ibex_setup/sw/soc_regs.h)
3. Follow a forward or inverse call from the C comparison through dispatch, board driver, bridge and MMIO. Read each boundary’s inputs and outputs before opening the core’s arithmetic. [Comparison firmware](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/demo_main.c) · [NTT architecture guide](ntt-architecture.md)
4. For the secure source path, locate `software/boot/main.c`, the SPI and boot-guard RTL, and the payload in the integrated tree documented on the teammate’s laptop. The shared export provides their architecture and verification records. [Secure work log, §12](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [Firmware guide](firmware.md)
