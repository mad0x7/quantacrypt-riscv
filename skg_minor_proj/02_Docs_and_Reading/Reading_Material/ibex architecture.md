# Copilot Chat

**Exported with:** [AI Chat Exporter](https://ace.covai.org)  
**Source:** GitHub  
**Date:** 2025-05-01T00:00:00.000Z  
**Link:** [https://github.com/copilot/c/893c588c-8303-4355-9c51-dae3ee0725f6](https://github.com/copilot/c/893c588c-8303-4355-9c51-dae3ee0725f6)  
**Description:** What this is Ibex is a configurable 32-bit RISC-V processor core written in SystemVerilog. It is intended for embedded systems and FPGA/ASIC integration, not as a complete computer by itself. The Ibex core exec...  
**Engine:** defuddle  

## Response:
## What this is

**Ibex is a configurable 32-bit RISC-V processor core written in SystemVerilog.** It is intended for embedded systems and FPGA/ASIC integration, not as a complete computer by itself. The Ibex core executes instructions, performs arithmetic, accesses instruction/data memory, handles interrupts and exceptions, and exposes interfaces through which you connect memories and peripherals such as your future NTT accelerator.

For your project, the most important distinction is:

```
Ibex core
    = CPU pipeline and execution logic

Ibex system
    = Ibex core + instruction memory + data memory + peripherals + FPGA integration
```

Your NTT accelerator will probably be added to the **Ibex system around the data-memory interface**, rather than by modifying the processor pipeline.

### Stack

*   **Hardware language:** SystemVerilog
*   **Processor:** 32-bit RISC-V RV32 core
*   **Supported extensions:** RV32I/RV32E, M, C/Zc, and configurable B extensions
*   **Simulation/build framework:** FuseSoC, Verilator, VCS, and related tools
*   **Verification:** SystemVerilog assertions, UVM, C++/DPI testbenches, RISC-V compliance tests, and formal verification
*   **Synthesis:** Yosys and OpenSTA, with optional Nix-based environment

* * *

## How it's organized

At the repository level, the important structure is:

```
rtl/
  ibex_top.sv              External top-level wrapper
  ibex_core.sv             Main processor core
  ibex_pkg.sv              Shared types, constants, opcodes, states
  ibex_if_stage.sv         Instruction fetch and PC management
  ibex_id_stage.sv         Instruction decode, control, hazards
  ibex_controller.sv       Main control FSM, stalls, exceptions, interrupts
  ibex_ex_block.sv         ALU, branch calculation, multiplier/divider
  ibex_alu.sv              Integer ALU
  ibex_multdiv_fast.sv     Fast multiplier and divider
  ibex_multdiv_slow.sv     Area-oriented mult/div implementation
  ibex_load_store_unit.sv  Load/store operations and data alignment
  ibex_wb_stage.sv         Optional writeback stage
  ibex_register_file_*.sv  Alternative register-file implementations
  ibex_cs_registers.sv     Control/status registers
  ibex_csr.sv              CSR interface and storage
  ibex_pmp.sv              Physical Memory Protection
  ibex_icache.sv           Optional instruction cache
  ibex_prefetch_buffer.sv  Instruction prefetching when no cache is used
  ibex_compressed_decoder.sv
                           RISC-V compressed instruction expansion
  ibex_debug*.sv           Debug-related logic
  ibex_tracer*.sv          Instruction tracing

examples/
  simple_system/           Small simulated Ibex-based computer
  sw/                      Software and benchmark programs

dv/
  uvm/                     UVM-based verification environment
  verilator/               Verilator testbenches
  cosim/                   Co-simulation
  formal/                  Formal verification
  riscv_compliance/       RISC-V architectural compliance tests
  cs_registers/            C++/DPI CSR testbench

formal/
  Formal properties and verification setup

doc/
  User manual, architecture documentation, reference material

syn/
  Yosys/OpenSTA synthesis and timing flow

util/
  Configuration and build helper scripts

*.core
  FuseSoC core descriptions and source-file lists

ibex_configs.yaml
  Named processor configurations such as small, maxperf, and opentitan
```

### How it fits together

The processor datapath is organized around the instruction-fetch path, instruction decode/control path, execution units, load/store unit, register file, and optional writeback stage:

```
┌─────────────────────┐
              │  Instruction Memory │
              └──────────┬──────────┘
                         │
                         ▼
                 ┌───────────────┐
                 │ IF Stage      │
                 │ ibex_if_stage │
                 └──────┬────────┘
                        │
                 IF/ID pipeline
                        │
                        ▼
                 ┌───────────────┐
                 │ ID Stage      │
                 │ ibex_id_stage │
                 └───┬─────┬─────┘
                     │     │
       ┌─────────────┘     └──────────────┐
       ▼                                  ▼
┌───────────────┐                  ┌─────────────┐
│ Register File │                  │ Controller  │
└──────┬────────┘                  └─────────────┘
       │
       ▼
┌───────────────┐
│ EX Block      │
│ ALU           │
│ Branch ALU    │
│ Mult/Div      │
└──────┬────────┘
       │
       ├─────────────────────┐
       ▼                     ▼
┌───────────────┐     ┌───────────────┐
│ Writeback     │     │ Load/Store    │
│ Stage         │     │ Unit          │
└───────────────┘     └──────┬────────┘
                              │
                              ▼
                        Data Memory
                        / Peripherals
```

* * *

## 1\. ibex\_top.sv: the system-facing wrapper

The outermost standard Ibex module is `ibex_top`.

It is responsible for:

*   Exposing the processor's external ports.
*   Selecting configuration parameters.
*   Instantiating `ibex_core`.
*   Instantiating the register file.
*   Instantiating instruction-cache RAMs when enabled.
*   Connecting memory integrity/ECC signals.
*   Handling clock gating.
*   Handling optional secure lockstep execution.
*   Connecting debug, interrupt, scrambling, and formal interfaces.

The important connection is:

These are the interfaces that allow Ibex to communicate with:

*   instruction ROM/RAM,
*   data RAM,
*   memory-mapped peripherals,
*   and eventually your NTT accelerator.

The core does **not** directly know whether an address belongs to RAM, UART, timer, or NTT hardware. An external address decoder/interconnect determines that.

* * *

## 2\. ibex\_core.sv: the processor itself

`ibex_core` is the main CPU datapath. It connects the following major blocks:

*   instruction fetch stage,
*   instruction decode stage,
*   execution block,
*   load/store unit,
*   CSR logic,
*   interrupt/debug control,
*   register file interface,
*   optional instruction cache,
*   optional writeback stage.

The core has a configurable pipeline. In the basic configuration, it behaves approximately as a **two-stage processor**:

```
Instruction Fetch
        │
        ▼
Instruction Decode / Execute
```

When `WritebackStage` is enabled, an additional writeback stage is used:

```
Instruction Fetch
        │
        ▼
Instruction Decode / Execute
        │
        ▼
Writeback
```

The configuration file describes this variation. For example:

*   `small`: RV32IMC-style configuration, no writeback stage, 3-cycle multiplier.
*   `maxperf`: additional branch-target ALU, writeback stage, single-cycle multiplier.
*   `opentitan`: cache, ECC, PMP, secure features, full bit manipulation, and performance counters.

* * *

## 3\. Instruction Fetch stage

File:

```
rtl/ibex_if_stage.sv
```

The instruction-fetch stage is responsible for obtaining the next instruction and deciding which program counter should be used.

Its responsibilities include:

1.  Generate instruction addresses.
2.  Request instructions from instruction memory.
3.  Receive instruction grants and responses.
4.  Handle sequential PC increments.
5.  Redirect the PC for:
    *   branches,
    *   jumps,
    *   exceptions,
    *   interrupts,
    *   debug entry,
    *   return from exception,
    *   return from debug.
6.  Buffer fetched instructions.
7.  Optionally access the instruction cache.
8.  Expand compressed RISC-V instructions.
9.  Detect instruction-fetch errors.
10.  Optionally perform branch prediction.
11.  Optionally insert dummy instructions for security hardening.

The PC selection logic includes paths such as:

```
PC_BOOT
PC_JUMP
PC_EXC
PC_ERET
PC_DRET
PC_BP
```

The typical instruction flow is:

```
PC
 │
 ▼
Instruction request
 │
 ▼
Instruction memory/cache/prefetch buffer
 │
 ▼
Fetched instruction
 │
 ▼
Compressed decoder
 │
 ▼
IF/ID pipeline registers
 │
 ▼
ID stage
```

When no instruction cache is enabled, Ibex normally uses `ibex_prefetch_buffer.sv`. When `ICache` is enabled, `ibex_icache.sv` is instantiated instead.

* * *

## 4\. Instruction Decode stage

File:

```
rtl/ibex_id_stage.sv
```

The ID stage is one of the most important files for understanding Ibex.

It performs:

*   instruction decoding,
*   immediate extraction,
*   register-file address generation,
*   operand selection,
*   ALU operation selection,
*   multiplier/divider control,
*   load/store control,
*   CSR instruction control,
*   branch and jump control,
*   pipeline stall generation,
*   hazard detection,
*   forwarding,
*   writeback control.

It instantiates the instruction decoder:

```
ibex_decoder.sv
```

The decoder examines the instruction opcode and produces control signals such as:

```
Instruction
    │
    ├── ALU operation
    ├── Source register addresses
    ├── Destination register address
    ├── Immediate type
    ├── Load/store request
    ├── Branch/jump request
    ├── CSR request
    └── Multiply/divide request
```

For example, a load instruction causes the ID stage to generate:

```
lsu_req_o
lsu_we_o       = 0
lsu_type_o     = byte/halfword/word
lsu_sign_ext_o
lsu_wdata_o
```

An arithmetic instruction generates:

```
alu_operator_ex_o
alu_operand_a_ex_o
alu_operand_b_ex_o
```

A multiply instruction generates:

```
mult_en_ex_o
multdiv_operator_ex_o
multdiv_operand_a_ex_o
multdiv_operand_b_ex_o
```

The ID stage also determines whether an instruction must stall. For example:

*   a load waiting for memory,
*   a multi-cycle division,
*   a multi-cycle multiplication,
*   a taken branch without a branch-target ALU,
*   a writeback dependency,
*   an outstanding memory transaction.

* * *

## 5\. Main controller

File:

```
rtl/ibex_controller.sv
```

The controller is the central control FSM of the processor.

The main states defined in `ibex_pkg.sv` include:

```
RESET
BOOT_SET
WAIT_SLEEP
SLEEP
FIRST_FETCH
DECODE
FLUSH
IRQ_TAKEN
DBG_TAKEN_IF
DBG_TAKEN_ID
```

The controller decides:

*   whether instruction fetching is enabled,
*   whether the pipeline must stall,
*   whether the ID stage must be flushed,
*   whether the PC must change,
*   whether an exception is being taken,
*   whether an interrupt is being accepted,
*   whether debug mode should be entered,
*   whether the processor should sleep after `WFI`,
*   which CSR state must be saved or restored.

A simplified control sequence is:

```
RESET
  │
  ▼
BOOT_SET
  │
  ▼
FIRST_FETCH
  │
  ▼
DECODE
  │
  ├── normal instruction ──────► execute
  │
  ├── branch/jump ─────────────► change PC
  │
  ├── exception ────────────────► FLUSH → exception handler
  │
  ├── interrupt ────────────────► IRQ_TAKEN
  │
  ├── debug request ────────────► debug handler
  │
  └── WFI ──────────────────────► SLEEP
```

This is important for your accelerator because a memory-mapped NTT operation may cause the processor to stall while waiting for a result. The accelerator should therefore expose a clean request/response behavior so the load/store unit and controller can handle it normally.

* * *

## 6\. Execution block

File:

```
rtl/ibex_ex_block.sv
```

The execution block hosts:

*   the main ALU,
*   the branch comparison logic,
*   the branch-target calculation,
*   the multiplier/divider unit.

The ALU itself is in:

```
rtl/ibex_alu.sv
```

The ALU handles operations such as:

```
ADD / SUB
AND / OR / XOR
SLL / SRL / SRA
comparisons
minimum/maximum
bit manipulation
carry-less multiplication
bit extraction and setting
```

The execution block selects either the ALU result or multiplier/divider result:

```
result_ex_o = multdiv_sel ? multdiv_result : alu_result;
```

Branch decisions are generated from the ALU comparison output:

```
branch_decision_o = alu_cmp_result;
```

The branch target may be calculated either through the normal ALU or through a dedicated branch-target ALU, depending on configuration.

* * *

## 7\. Multiplier and divider

The multiplier/divider implementation is configurable.

Main files:

```
rtl/ibex_multdiv_fast.sv
rtl/ibex_multdiv_slow.sv
```

The available modes are defined in `ibex_pkg.sv`:

```
RV32MNone
RV32MSlow
RV32MFast
RV32MSingleCycle
```

Conceptually:

```
RV32MFast:
    Uses a 16×16 multiplier kernel
    Multiplies over multiple cycles

RV32MSingleCycle:
    Uses several multiplier structures
    Completes normal MUL in one cycle
    MULH may require an additional cycle

RV32MSlow:
    More area-oriented implementation
```

The execution block selects the correct implementation using a generate block:

```
if (RV32M == RV32MSlow)
    instantiate ibex_multdiv_slow
else if (RV32M == RV32MFast ||
         RV32M == RV32MSingleCycle)
    instantiate ibex_multdiv_fast
```

This configurability is useful when comparing performance and FPGA resource usage.

* * *

## 8\. Register file

The register file stores the RISC-V integer registers `x0` through `x31`.

Ibex provides multiple implementations:

```
rtl/ibex_register_file_ff.sv
rtl/ibex_register_file_fpga.sv
rtl/ibex_register_file_latch.sv
```

The choice is controlled by:

```
RegFileFF
RegFileFPGA
RegFileLatch
```

The register file has:

```
Two read ports
One write port
```

This allows an instruction such as:

```
add x5, x1, x2
```

to read `x1` and `x2` simultaneously and write the result to `x5`.

Register `x0` is normally hardwired to zero.

For FPGA work, `RegFileFPGA` may be useful if the implementation maps more efficiently to FPGA resources. For simulation, the flip-flop register file is straightforward.

The current repository also includes CHERIoT-related capability storage when the corresponding base ISA is enabled. That functionality is not needed for your initial NTT integration, so you can initially study the normal RV32I/RV32IM path.

* * *

## 9\. Load/store unit

File:

```
rtl/ibex_load_store_unit.sv
```

The load/store unit is the path through which software accesses data memory and memory-mapped peripherals.

It handles:

*   loads,
*   stores,
*   byte/halfword/word accesses,
*   sign extension,
*   byte enables,
*   address alignment,
*   misaligned accesses,
*   memory responses,
*   bus errors,
*   PMP errors,
*   memory ECC errors,
*   capability accesses in CHERIoT mode.

For a normal store, the ID stage produces a request. The LSU then generates signals such as:

```
data_req_o
data_we_o
data_be_o
data_addr_o
data_wdata_o
```

The external system returns:

```
data_gnt_i
data_rvalid_i
data_rdata_i
data_err_i
```

The main data handshake is approximately:

```
Ibex                         External system
────                         ───────────────
data_req_o       ─────────► Request
data_addr_o      ─────────► Address
data_we_o        ─────────► Read/write
data_be_o        ─────────► Byte enables
data_wdata_o     ─────────► Write data

data_gnt_i       ◄───────── Request accepted
data_rvalid_i    ◄───────── Response valid
data_rdata_i     ◄───────── Read data
data_err_i       ◄───────── Error
```

This is the most relevant interface for your NTT accelerator.

* * *

## 10\. Control/status registers

Important files include:

```
rtl/ibex_csr.sv
rtl/ibex_cs_registers.sv
rtl/ibex_counter.sv
```

These implement processor state such as:

*   `mstatus`,
*   `mie`,
*   `mip`,
*   `mtvec`,
*   `mepc`,
*   `mcause`,
*   `mtval`,
*   `mcycle`,
*   `minstret`,
*   performance counters,
*   debug CSRs,
*   PMP CSRs.

The CSR subsystem allows firmware to:

*   enable interrupts,
*   configure trap handlers,
*   read cycle counters,
*   read instruction-retirement counters,
*   configure PMP,
*   control debug behavior.

For your performance evaluation, the counters are particularly useful:

```
mcycle
minstret
```

You can use them to compare:

```
Software NTT on Ibex
vs.
Memory-mapped hardware NTT accelerator
```

* * *

## 11\. Instruction and data interfaces

The core has separate instruction and data interfaces.

## Instruction side

```
instr_req_o
instr_gnt_i
instr_rvalid_i
instr_addr_o
instr_rdata_i
instr_err_i
```

This is used for instruction fetches.

## Data side

```
data_req_o
data_gnt_i
data_rvalid_i
data_we_o
data_be_o
data_addr_o
data_wdata_o
data_rdata_i
data_err_i
```

This is used for:

*   normal loads/stores,
*   stack accesses,
*   memory-mapped I/O,
*   accelerator register accesses.

Ibex does not itself contain a general-purpose system bus fabric. The surrounding system must decode addresses and route requests.

A conceptual system-level connection is:

```
data_addr_o
                    │
                    ▼
             ┌─────────────┐
             │ Address     │
             │ Decoder     │
             └──────┬──────┘
                    │
   ┌────────────────┼────────────────┐
   ▼                ▼                ▼
Data RAM         Timer/UART       NTT Accelerator
```

For your project, the NTT accelerator can appear as a memory-mapped peripheral:

```
0x4000_0000  NTT control/status
0x4000_0004  Input coefficient address/data
0x4000_0008  Output coefficient address/data
0x4000_000C  Start/status
```

The actual addresses are yours to define in the surrounding FPGA system.

* * *

## 12\. The Simple System

The repository's `examples/simple_system` directory shows how a complete small system is built around Ibex.

It contains:

```
Ibex core
Single instruction/data memory
ASCII output peripheral
Simulator halt peripheral
Machine timer
Bare-metal software framework
```

The simple system is not an FPGA system, but it is very useful for learning the integration model:

```
Ibex
  │
  ├── instruction/data memory
  ├── ASCII output peripheral
  ├── halt peripheral
  └── timer peripheral
```

The documented memory map includes:

```
0x20000       ASCII output
0x20008       Simulation halt
0x30000       mtime
0x30008       mtimecmp
0x100000      Main instruction/data memory
```

This is conceptually the same type of integration you need for the NTT accelerator: software performs loads and stores to a known address range, and the system routes those accesses to hardware.

* * *

## 13\. Configuration system

File:

```
ibex_configs.yaml
```

Ibex is not a single fixed processor. It is generated from parameters.

Important parameters include:

```
BaseIsa
RV32E
RV32M
RV32B
RV32ZC
RegFile
BranchTargetALU
WritebackStage
ICache
ICacheECC
BranchPredictor
DbgTriggerEn
SecureIbex
PMPEnable
PMPNumRegions
MHPMCounterNum
MHPMCounterWidth
```

For your first NTT prototype, a simple configuration is preferable:

```
BaseIsa       = RV32I
RV32M        = RV32MFast
RV32B        = RV32BNone
RV32ZC       = RV32Zca
ICache       = 0
SecureIbex   = 0
PMPEnable    = 0
WritebackStage= 0 or 1
```

The `small` configuration is a good starting point because it avoids unnecessary complexity. Later, you can compare it with `maxperf` when measuring accelerator performance.

* * *

## 14\. A complete instruction example

Consider this pseudo-firmware operation:

```
NTT_CTRL = NTT_START;
```

The hardware flow is:

```
1. Compiler translates the C statement to a store instruction.

2. Ibex fetches the store instruction:
       ibex_if_stage

3. Ibex decodes it:
       ibex_id_stage
       ibex_decoder

4. The source register containing NTT_CTRL's address is read:
       register file

5. The ALU calculates the peripheral address:
       ibex_ex_block
       ibex_alu

6. The LSU creates a data request:
       ibex_load_store_unit

7. The external address decoder sees the NTT address.

8. The decoder routes the write to the NTT accelerator.

9. The accelerator records START.

10. Ibex continues, or later polls the NTT STATUS register.

11. When STATUS.DONE is set, firmware reads output data.
```

This means the NTT accelerator does not need to understand RISC-V instructions. It only needs to understand the external memory-mapped transaction interface.

* * *

## 15\. Where your NTT accelerator belongs

The clean initial architecture is:

```
┌───────────────┐
          │ Ibex Core     │
          └──────┬────────┘
                 │
          Data memory interface
                 │
                 ▼
          ┌───────────────┐
          │ Address       │
          │ Decoder       │
          └───┬───────────┘
              │
   ┌──────────┴──────────┐
   ▼                     ▼
Data RAM          NTT Accelerator
```

The NTT accelerator itself can contain:

```
ntt_accelerator.sv
  ├── ntt_controller.sv
  ├── coefficient_memory.sv
  ├── twiddle_rom.sv
  ├── butterfly.sv
  ├── modular_adder.sv
  ├── modular_subtractor.sv
  └── modular_multiplier.sv
```

Initially, your accelerator can use:

*   local coefficient memory,
*   a simple one-request-at-a-time register interface,
*   polling instead of interrupts,
*   a single butterfly datapath,
*   a simple FSM.

That matches the project's recommended priority:

```
Correctness → Integration → Optimization
```

You should avoid modifying `ibex_core.sv` or adding a custom RISC-V instruction during the first prototype.

* * *

## How to run it

The simplest learning path is to build and run the Simple System.

From the repository root:

```
pip3 install -U -r python-requirements.txt
```

Build a small Ibex Simple System:

```
fusesoc --cores-root=. run --target=sim --setup --build \
  lowrisc:ibex:ibex_simple_system \
  $(util/ibex_config.py small fusesoc_opts)
```

Build the example software:

```
make -C examples/sw/simple_system/hello_test
```

Run the simulator:

```
./build/lowrisc_ibex_ibex_simple_system_0/sim-verilator/Vibex_simple_system \
  --meminit=ram,examples/sw/simple_system/hello_test/hello_test.elf
```

To generate an execution waveform:

```
./build/lowrisc_ibex_ibex_simple_system_0/sim-verilator/Vibex_simple_system \
  -t \
  --meminit=ram,examples/sw/simple_system/hello_test/hello_test.elf
```

The resulting trace can be inspected with GTKWave.

For your project, this Simple System is useful because you can first understand:

```
C firmware
   ↓
RISC-V load/store instructions
   ↓
Ibex data interface
   ↓
Memory-mapped peripheral
```

Before integrating the NTT, you could add a very simple test peripheral, such as:

```
write input value
write START
read STATUS
read output value
```

Once this works, replace the test peripheral with your modular arithmetic or NTT hardware.

## Try asking

*   “Explain the complete instruction flow through `ibex_if_stage.sv`, `ibex_id_stage.sv`, and `ibex_ex_block.sv` using one example instruction.”
*   “Explain the Ibex data-memory handshake and show exactly where I should connect a memory-mapped NTT accelerator.”
*   “Walk me through the `examples/simple_system` source files and how a peripheral is implemented.”

