# Start here: learn and explain the NTT accelerator

This page is the reading roadmap for `ntt_accelerator`. The project already
has detailed documentation; use the sequence below to connect the mathematics,
SystemVerilog, verification, and FPGA workflow.

For a description you can share with a supervisor, teammate, or examiner, use
[PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md). For the current evidence and FPGA
status, use [FPGA_READINESS.md](FPGA_READINESS.md).

## 1. Get the complete picture

Read [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md), then the opening and
"Numerical interface" sections of [README.md](../README.md).

Learn these five facts first:

1. This circuit computes a forward or inverse NTT on one polynomial of 256 coefficients.
2. The arithmetic is modulo `q = 8380417` and uses standard residues.
3. Every coefficient arrives as two additive shares; both lanes transform independently.
4. The PC demonstration uses UART to access a register interface around the core.
5. Simulation checks passed; FPGA synthesis, timing, and physical board results
   still need to be recorded in the available preparation evidence.

**Checkpoint:** Explain the input, computation, and output without naming an
RTL file. Then explain where this accelerator would fit in an Ibex/ML-DSA system.

## 2. Understand the mathematics

Read sections **3 and 4** of
[FPGA_LEARNING_GUIDE.md](FPGA_LEARNING_GUIDE.md): "What the NTT computes" and
"Reading the existing RTL." Pay particular attention to the worked butterfly,
output ordering, two shares, and fixed modular reduction stages.

Open [tools/reference_model.py](../tools/reference_model.py) beside the guide.
Read `ntt()` and `intt()` first, then `ntt_direct()` and `intt_direct()`.
The first pair models the butterfly algorithm. The second pair checks the
mathematical result through a different method.

The executable explanation also demonstrates the arithmetic. From the
`ntt_accelerator` folder, with a real Python 3 installation:

```powershell
python .\tools\explain_accelerator.py --demo --clock-mhz 25
```

On Linux/WSL, the equivalent is:

```sh
python3 tools/explain_accelerator.py --demo --clock-mhz 25
```

This is a software learning demonstration. It does not start the FPGA.

**Checkpoint:** Work one forward butterfly by hand. Explain why adding the
two transformed shares reconstructs the transformed polynomial. Explain why
the inverse must multiply by `256^-1 mod q`.

## 3. Follow the source code

Read [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) with the named source files open.
Use this order:

```text
reference_model.py       mathematical algorithm and independent checks
        |
ntt_pkg.sv               modular add/subtract/reduction
        |
ntt_modmul.sv            four registered arithmetic stages
        |
ntt_twiddle_rom.sv       public transform constants
        |
ntt_accelerator.sv       memories, butterfly controller, streaming interface
        |
ntt_mmio.sv              register requests and coefficient access order
        |
FPGA clock/UART/top      board startup and PC connection
        |
ntt_fpga.py              PC transactions and result comparison
```

For each module, identify its inputs, outputs, state, and the edge on which
it accepts an operation. Follow one transaction from reset through input,
START, computation, output, and cleanup.

**Checkpoint:** Draw the controller states from memory. Explain the
difference between the multiplier accepting one input per clock and this
controller performing one butterfly every six clocks.

## 4. Learn how data gets into and out of the circuit

Read sections **5 and 6** of the learning guide, then
[MMIO.md](MMIO.md) and [FPGA_UART_PROTOCOL.md](FPGA_UART_PROTOCOL.md).
Inspect `staged_share0`, `input_pending`, and `output_share0_seen` in
[ntt_mmio.sv](../rtl/ntt_mmio.sv).

There are three interfaces to distinguish:

| Interface | What it carries | Where to study it |
| --- | --- | --- |
| Core ready/valid signals | Coefficient pairs and operation control | Core README protocol and `ntt_accelerator.sv` |
| Generic MMIO | 32-bit register reads/writes | `MMIO.md` and `ntt_mmio.sv` |
| UART packets | Serial requests that become MMIO operations | `FPGA_UART_PROTOCOL.md`, bridge RTL, and Python host |

**Checkpoint:** Write down the register sequence for one coefficient.
Explain why reading output share 1 twice is unsafe and why a lost serial
response cannot simply be retried.

## 5. Understand verification and the claims you can make

Read [VERIFICATION.md](VERIFICATION.md), then
[FPGA_READINESS.md](FPGA_READINESS.md) for the newer UART/clock tests.
Read section **11** of the learning guide to understand the verification layers.

Inspect the testbenches in this order:

- [tb_modmul.sv](../tb/tb_modmul.sv): arithmetic and pipeline behavior.
- [tb_ntt_accelerator.sv](../tb/tb_ntt_accelerator.sv): complete transforms,
  separate-share results, fixed control traces, and protocol behavior.
- [tb_mmio.sv](../tb/tb_mmio.sv): register operations and recovery.
- [tb_ntt_uart_bridge.sv](../fpga/tb/tb_ntt_uart_bridge.sv): actual serial pins
  driving the real MMIO/core in simulation.
- [tb_ntt_uart_phy.sv](../fpga/tb/tb_ntt_uart_phy.sv) and
  [tb_ntt_fpga_clock_reset.sv](../fpga/tb/tb_ntt_fpga_clock_reset.sv): baud timing
  and startup/reset wiring.

Then read [SECURITY.md](SECURITY.md). Explain the distinction between
preserving additive shares in the core and establishing resistance to
physical power/EM leakage in a complete implementation.

**Checkpoint:** Explain why a roundtrip test alone is insufficient. Identify
which results came from RTL simulation and which require a physical FPGA.

## 6. Build and demonstrate the FPGA version

Read sections **1–2 and 7–10** of the learning guide for board components,
clock/reset, XDC constraints, Vivado stages, resources, and performance.
Follow [FPGA_QUICKSTART.md](FPGA_QUICKSTART.md) when running the actual commands.
Use [BUILD_NOTES.md](../fpga/BUILD_NOTES.md) and
[RTL_NOTES.md](../fpga/RTL_NOTES.md) when inspecting the scripts and wrapper.

**Checkpoint:** Explain what synthesis produces, what placement/routing adds,
and what a `.bit` file does. Read a timing report and distinguish compute
cycles from time spent transferring coefficients over USB-UART.

## 7. Prepare to explain it to someone else

Use the short and technical descriptions in PROJECT_OVERVIEW. Then explain
one diagram and one worked butterfly. Finish with the recorded verification
results, current limitations, and the next Ibex integration milestone.

Try answering these without reading:

1. Why use an NTT for polynomial arithmetic?
2. What exactly does this hardware accelerate?
3. Why are there two share lanes?
4. Why is modular multiplication pipelined?
5. How are the twiddle constants selected?
6. How does the controller know the transform is complete?
7. How does the PC load and read a polynomial?
8. How was correctness checked independently?
9. What has been measured, and what remains to be measured?
10. What needs to be added for an Ibex-driven ML-DSA system?

## Reference map

| Document | Use it for |
| --- | --- |
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | Shareable project explanation and technical summary |
| [README.md](../README.md) | Parameters, source inventory, interface contract, verification commands |
| [FPGA_LEARNING_GUIDE.md](FPGA_LEARNING_GUIDE.md) | Detailed mathematical, RTL, and FPGA concepts |
| [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) | Following implementation symbols and one transform through the source |
| [MMIO.md](MMIO.md) | Register addresses, bits, legal access order, and error behavior |
| [FPGA_UART_PROTOCOL.md](FPGA_UART_PROTOCOL.md) | Exact request/response bytes and communication recovery |
| [FPGA_QUICKSTART.md](FPGA_QUICKSTART.md) | Board prerequisites and executable lab steps |
| [BUILD_NOTES.md](../fpga/BUILD_NOTES.md) | Vivado scripts, reports, build status, and JTAG behavior |
| [RTL_NOTES.md](../fpga/RTL_NOTES.md) | Board wrapper, UART timing, LEDs, and wrapper tests |
| [VERIFICATION.md](VERIFICATION.md) | Original arithmetic/core/MMIO test evidence |
| [FPGA_READINESS.md](FPGA_READINESS.md) | Combined verification evidence and remaining hardware work |
| [SECURITY.md](SECURITY.md) | Share boundary, zeroization, masking assumptions, and evaluation limits |

Work through the checkpoints in order. Keep the reference documents nearby
when a particular signal, register, or tool report needs a precise answer.
