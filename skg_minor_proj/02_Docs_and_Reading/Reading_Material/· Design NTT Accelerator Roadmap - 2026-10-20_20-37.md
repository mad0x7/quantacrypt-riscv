# Branch · Design NTT Accelerator Roadmap

**Exported with:** [AI Chat Exporter](https://ace.covai.org)  
**Source:** ChatGPT  
**Date:** 20/10/2026, 8:38:00 pm  
**Link:** [https://chatgpt.com/g/g-p-6a991cae5df081919b1d2298732d15f0-minor-project/c/6ad77caa-eb70-83e8-a045-520d369c54f9](https://chatgpt.com/g/g-p-6a991cae5df081919b1d2298732d15f0-minor-project/c/6ad77caa-eb70-83e8-a045-520d369c54f9)  
**Model:** ChatGPT  
**Method:** API  

## Prompt:
[Ibex OpenTitan configuration Nightly Regression](https://ibex.reports.lowrisc.org/opentitan/latest/report.html) [image](https://ibex.reports.lowrisc.org/opentitan/latest/report.html) ([image](https://ibex.reports.lowrisc.org/opentitan/latest/summary.svg))

# Ibex RISC-V Core

Ibex is a production-quality open source 32-bit RISC-V CPU core written in SystemVerilog. The CPU core is heavily parametrizable and well suited for embedded control applications. Ibex is being extensively verified and has seen multiple tape-outs. Ibex supports the Integer (I) or Embedded (E), Integer Multiplication and Division (M), Compressed (C), and B (Bit Manipulation) extensions.

[image](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/doc/03_reference/images/blockdiagram.svg)

Ibex was initially developed as part of the [PULP platform](https://www.pulp-platform.org/) under the name ["Zero-riscy"](https://doi.org/10.1109/PATMOS.2017.8106976), and has been contributed to [lowRISC](https://www.lowrisc.org/) who maintains it and develops it further. It is under active development.

## Configuration

Ibex offers several configuration parameters to meet the needs of various application scenarios. The options include different choices for the architecture of the multiplier unit, as well as a range of performance and security features. The table below indicates performance, area and verification status for a few selected configurations. These are configurations on which lowRISC is focusing for performance evaluation and design verification (see [supported configs](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/ibex_configs.yaml)).

| Config                            | "micro" | "small"               | "maxperf"                                                 | "maxperf-pmp-bmfull"                                                       |
| :-------------------------------- | :------ | :-------------------- | :-------------------------------------------------------- | :------------------------------------------------------------------------- |
| Features                          | RV32EC  | RV32IMC, 3 cycle mult | RV32IMC, 1 cycle mult, Branch target ALU, Writeback stage | RV32IMCB, 1 cycle mult, Branch target ALU, Writeback stage, 16 PMP regions |
| Performance (CoreMark/MHz)        | 0.904   | 2.47                  | 3.13                                                      | 3.13                                                                       |
| Area - Yosys (kGE)                | 16.85   | 26.60                 | 32.48                                                     | 66.02                                                                      |
| Area - Commercial (estimated kGE) | \~15    | \~24                  | \~30                                                      | \~61                                                                       |
| Verification status               | Red     | Green                 | Green                                                     | Green                                                                      |

Notes:

- Performance numbers are based on CoreMark running on the Ibex Simple System [platform](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/examples/simple_system/README.md). Note that different ISAs (use of B and C extensions) give the best results for different configurations. See the [Benchmarks README](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/examples/sw/benchmarks/README.md) for more information.
- Yosys synthesis area numbers are based on the Ibex basic synthesis [flow](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/syn/README.md) using the latch-based register file.
- Commercial synthesis area numbers are a rough estimate of what might be achievable with a commercial synthesis flow and technology library.
- For comparison, the original "Zero-riscy" core yields an area of 23.14kGE using our Yosys synthesis flow.
- Verification status is a rough guide to the overall maturity of a particular configuration. Green indicates that verification is close to complete. Amber indicates that some verification has been performed, but the configuration is still experimental. Red indicates a configuration with minimal/no verification. Users must make their own assessment of verification readiness for any tapeout.
- The ratified v.1.0.0 RISC-V Bit-Manipulation Extension (Zba, Zbb, Zbc, Zbs) is supported, as well as the ratified Zbkb and Zbkx sub-extensions of the RISC-V Scalar Cryptography Extension. See [Standards Compliance](https://ibex-core.readthedocs.io/en/latest/01_overview/compliance.html) in the Ibex documentation for more information.

## Documentation

The Ibex user manual can be [read online at ReadTheDocs](https://ibex-core.readthedocs.io/en/latest/). It is also contained in the `doc` folder of this repository.

## Examples

The Ibex repository includes [Simple System](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/examples/simple_system/README.md). This is an intentionally simple integration of Ibex with a basic system that targets simulation. It is intended to provide an easy way to get bare metal binaries running on Ibex in simulation.

A more complete example can be found in the [Ibex Demo System repository](https://github.com/lowrisc/ibex-demo-system). In particular it includes a integration of the [PULP RISC-V debug module](https://github.com/pulp-platform/riscv-dbg). It targets the [Arty A7 FPGA board from Digilent](https://digilent.com/shop/arty-a7-artix-7-fpga-development-board/) and supports debugging via OpenOCD and GDB over USB (no external JTAG probe required). The Ibex Demo System is maintained by lowRISC but is not an official part of Ibex.

## Contributing

We highly appreciate community contributions. To ease our work of reviewing your contributions, please:

- Create your own fork to commit your changes and then open a Pull Request.
- Split large contributions into smaller commits addressing individual changes or bug fixes. Do not mix unrelated changes into the same commit!
- Write meaningful commit messages. For more information, please check out the [contribution guide](https://github.com/lowrisc/ibex/blob/master/CONTRIBUTING.md).
- If asked to modify your changes, do fixup your commits and rebase your branch to maintain a clean history.
- Sign our [contributors license agreement (CLA)](https://github.com/lowrisc/ibex/blob/master/CLA.md).

When contributing SystemVerilog source code, please try to be consistent and adhere to [our Verilog coding style guide](https://github.com/lowRISC/style-guides/blob/master/VerilogCodingStyle.md).

When contributing C or C++ source code, please try to adhere to [the OpenTitan C++ coding style guide](https://opentitan.org/book/doc/contributing/style_guides/c_cpp_coding_style.html). All C and C++ code should be formatted with clang-format before committing. Either run `clang-format -i filename.cc` or `git clang-format` on added files.

To get started, please check out the ["Good First Issue" list](https://github.com/lowrisc/ibex/issues?q=is%3Aissue+is%3Aopen+label%3A%22Good+First+Issue%22).

## Issues and Troubleshooting

If you find any problems or issues with Ibex or the documentation, please check out the [issue tracker](https://github.com/lowrisc/ibex/issues) and create a new issue if your problem is not yet tracked.

## Questions?

Do not hesitate to contact us, e.g., on our public [Ibex channel on Zulip](https://lowrisc.zulipchat.com/#narrow/stream/198227-ibex)!

## License

Unless otherwise noted, everything in this repository is covered by the Apache License, Version 2.0 (see LICENSE for full text).

## Credits

Many people have contributed to Ibex through the years. Please have a look at the [credits file](https://file+.vscode-resource.vscode-cdn.net/home/shaunak08/riscv-project/ibex/CREDITS.md) and the commit history for more information.

explain the key points of this page which will be useful to me for understanding the architecture, functioning and interfacing mechanism of ibex core with the ntt accelerator which i will design and implement with my pqc algo (for reducing the complexity)

also explain how and where do i start the designing of the accelerator what references should i take what basic mechanism should be implemented for the prototype and then what we can build on it in the future

## Response:
<details><summary>Thought Process</summary>

**Searched 3 websites**

</details>

<details><summary>Thought Process</summary>

Worked for 36s

</details>

# Designing an NTT Accelerator for Ibex RISC-V: A Roadmap for Your Post-Quantum Cryptography Project

Your idea is a very good direction for your minor project because it moves beyond simply implementing a post-quantum cryptographic algorithm in software. You would be designing a **hardware accelerator that works alongside a RISC-V processor to speed up the computationally expensive operations required by post-quantum cryptography (PQC).**

For your project, *A Post-Quantum-Ready and Crypto-Agile Secure Boot Architecture for RISC-V-Based FPGA Systems*, I recommend starting with a small, independently verifiable Number Theoretic Transform (NTT) accelerator, connecting it to Ibex through a memory-mapped interface, and then integrating it with a PQC implementation.

We should approach this in stages rather than trying to implement the complete cryptographic architecture immediately.

I'll explain:
1. What the important parts of the Ibex documentation mean.
2. How Ibex executes instructions and communicates with peripherals.
3. What an NTT is and why it matters for PQC.
4. How to design and interface your accelerator.
5. What references and tools you should use.
6. What to implement in your first prototype.
7. How to expand it into a research-quality project.

---

# 1. Understanding the Ibex documentation

The page you shared is the README for the Ibex RISC-V core. It contains several details that will influence your accelerator's design.

Let's concentrate on the parts relevant to your project.

## 1.1 What exactly is Ibex?

Ibex is a 32-bit RISC-V CPU core written in SystemVerilog and maintained by lowRISC.

Think of it as the processor inside your FPGA-based system.

Your system will eventually look something like this:

```text
                 FPGA SYSTEM
        ┌───────────────────────────┐
        │                           │
        │       Ibex RISC-V CPU     │
        │                           │
        │  Executes C/C++ firmware  │
        └─────────────┬─────────────┘
                      │
               System Interconnect
                      │
          ┌───────────┴───────────┐
          │                       │
          ▼                       ▼
   ┌──────────────┐       ┌────────────────┐
   │ Memory / ROM │       │ NTT Accelerator│
   │              │       │                │
   │ Firmware     │       │ NTT datapath   │
   │ Bootloader   │       │ Butterfly unit │
   │ Data         │       │ Twiddle factors│
   └──────────────┘       │ Control logic  │
                          └────────────────┘
```

This is a conceptual architecture, not a description of an existing Ibex configuration.

The processor runs the software, while the accelerator performs a computationally intensive operation in dedicated hardware.

For example, the processor might execute:

```c
ntt_start(input_address, output_address);
```

The accelerator then performs the NTT operation on the input coefficients.

The CPU can check whether the accelerator has finished and retrieve the output.

**The key idea is that you are not replacing Ibex. You are extending the system around Ibex with a specialized computational unit.**

This distinction matters because your work is an accelerator-integration project, not a CPU-design project.

## 1.2 Understanding the RV32IMC configuration

The documentation lists several configurations.

| Configuration | Main features | Relevance to your project |
|---|---|---|
| RV32EC | 32-bit integer operations, embedded-register option, compressed instructions | A smaller baseline, but less convenient if you want multiplication in software |
| RV32IMC | Integer instructions, multiplication/division, compressed instructions | A practical starting point |
| RV32IMC with performance features | Faster multiplier and additional pipeline features | Useful for performance comparisons |
| RV32IMCB | Adds the RISC-V bit-manipulation extension | Worth exploring later, but unnecessary for the first NTT prototype |

Your existing software build used:

```bash
ARCH=rv32imc_zicsr
```

This specifies the instruction-set architecture used by your compiler, including the Zicsr extension for control and status register instructions.

It is important to distinguish the compiler target from the actual hardware configuration. The compiler flags alone do not establish which parameters or extensions are enabled in the Ibex RTL you simulate or synthesize.

### Why does this matter for NTT?

An NTT implementation performs operations such as:

$$a' = (a+b)\bmod q$$

$$b' = (a-b)\bmod q$$

and, in a typical butterfly operation,

$$t = b\cdot \omega \bmod q$$

$$a' = a+t \pmod q$$

$$b' = a-t \pmod q$$

Here:

- $a$ and $b$ are polynomial coefficients.
- $q$ is the modulus.
- $\omega$ is a suitable root of unity or a precomputed twiddle factor.
- $t$ is the modular product.

A software implementation performs these operations through ordinary CPU instructions and software routines.

A hardware accelerator can implement the multiplication, modular reduction, addition and subtraction directly in dedicated datapaths.

This can reduce the number of processor instructions required for the NTT, potentially improving execution time and energy efficiency.

However, the actual improvement depends on the hardware design, memory transfers, interface overhead and the software baseline.

**My recommendation:** Keep your initial Ibex configuration unchanged while you develop the accelerator. This isolates the effect of the accelerator and makes performance comparisons easier.

---

## 1.3 What do the CoreMark/MHz and area numbers mean?

The README provides performance and area estimates for selected Ibex configurations.

Two metrics are especially relevant.

### CoreMark/MHz

CoreMark is a benchmark for measuring processor performance.

CoreMark/MHz indicates the benchmark score normalized by clock frequency.

It helps compare CPU configurations, but it does not directly measure NTT performance.

For your project, the more useful measurements will be:

- Number of cycles required for an NTT in software.
- Number of cycles required using the accelerator.
- Accelerator execution latency.
- Total system execution time, including data transfers and control.
- FPGA resource consumption.

### Area in kGE

The documentation reports area in thousands of gate equivalents, or kGE.

These numbers are synthesis estimates based on particular flows and assumptions. They are not directly comparable to the number of LUTs or flip-flops reported by Vivado for your FPGA.

For an FPGA-based project, record:

| Metric | What it tells you |
|---|---|
| LUTs | Combinational logic consumption |
| Flip-flops | Sequential logic consumption |
| BRAM | On-chip block memory consumption |
| DSP blocks | Use of dedicated arithmetic hardware |
| Maximum clock frequency | Timing performance |
| Execution cycles | Computational performance |
| Speedup | Improvement over the software baseline |

For example, if software requires $C_s$ cycles and hardware acceleration requires $C_h$ cycles, then:

$$\boxed{\text{Speedup}=\frac{C_s}{C_h}}$$

But be careful: $C_h$ should represent the complete accelerated operation if you want to claim end-to-end speedup. Include the command overhead and any input/output transfers that are not already included in your timing measurement.

---

## 1.4 What does the verification status mean?

The README identifies some configurations as green and others as red.

This refers to the verification maturity of those particular Ibex configurations.

It does **not** mean that your accelerator has been verified or that your complete secure-boot system is secure.

Your NTT accelerator will need its own verification.

You should eventually test:

1. Correct modular addition.
2. Correct modular subtraction.
3. Correct modular multiplication.
4. Correct butterfly operations.
5. Correct NTT output.
6. Correct behavior for boundary values.
7. Correct processor-to-accelerator communication.
8. Correct behavior when the accelerator is busy or receives an invalid command.

You should also verify the integration separately from the mathematical datapath.

For example, an accelerator might calculate every coefficient correctly when tested alone but fail when connected to Ibex because its control logic mishandles a busy signal or an address.

That is why we should develop the accelerator in independent stages.

---

## 1.5 What is the Simple System, and why did you start with it?

The Ibex repository contains a Simple System intended to run bare-metal software in simulation.

This is the environment you have already used to build and run the example program.

It provides a way to test software running on Ibex without immediately requiring a complete FPGA implementation.

Your current milestone—getting Ibex running and observing the simulation output—is important because you now have a baseline environment from which to develop.

However, there is an important distinction:

**Running the Simple System does not automatically mean that your accelerator can be connected to it.**

You will need to modify the system's RTL and memory map, or create an equivalent integration around the Ibex core.

The Simple System is a good starting point for simulation. Later, you can move to a more complete FPGA system.

The Ibex Demo System is another useful reference, particularly for understanding how an Ibex-based system is assembled for an FPGA.

For your immediate work, do not begin by modifying the processor pipeline. First understand how peripherals are connected to the processor's data interface.

# 2. How Ibex communicates with your NTT accelerator

This is the most important architectural concept for your project.

Before writing the accelerator, you need to understand how a processor communicates with a hardware peripheral.

There are several possible approaches, but I recommend starting with **memory-mapped I/O**.

## 2.1 What is a memory-mapped peripheral?

A processor accesses memory using addresses.

For example, a C program running on Ibex might write a value to a memory address:

```c
volatile unsigned int *reg = (volatile unsigned int *)0x40000000;
*reg = 1;
```

This writes the value `1` to address `0x40000000`, assuming that address is assigned to a writable peripheral register.

The address above is an illustrative example; it is not an existing NTT peripheral address in your Ibex system.

In a memory-mapped architecture, some addresses refer to RAM, while others refer to hardware peripherals.

For example:

| Address range | Possible function |
|---|---|
| `0x00100000` onward | Program/data memory in a particular system configuration |
| `0x20000` | ASCII output peripheral in the Ibex Simple System |
| `0x30000` onward | Timer registers in the Ibex Simple System |
| `0x40000000` onward | A possible address range for your future NTT accelerator |

The first three examples are based on the documented Simple System memory map, except that the program memory range depends on the specific configuration. The last is an address range we could assign to your accelerator. It is not part of the existing system.  ([GitHub](https://github.com/lowRISC/ibex/blob/master/examples/simple_system/README.md?plain=1&utm_source=chatgpt.com))

### How would this work?

Suppose you create an NTT accelerator with these registers:

| Register | Example offset | Purpose |
|---|---:|---|
| `CONTROL` | `0x00` | Start the accelerator |
| `STATUS` | `0x04` | Report whether the accelerator is busy or finished |
| `INPUT_ADDR` | `0x08` | Specify the input coefficient buffer address |
| `OUTPUT_ADDR` | `0x0C` | Specify the output coefficient buffer address |
| `LENGTH` | `0x10` | Specify the transform length |
| `ERROR` | `0x14` | Report invalid commands or execution errors |

These are proposed registers for your design, not registers provided by Ibex.

The accelerator would respond to writes and reads at its assigned addresses.

For example:

```text
Ibex executes a store instruction
              |
              v
     System memory interface
              |
              v
      Address decoder
              |
              v
    NTT accelerator registers
              |
              v
       NTT starts working
```

When the accelerator finishes, it sets its status register to indicate completion.

The processor can then read the output buffer.

**Important:** The CPU must not treat a register write as proof that the accelerator has completed. Completion must be explicitly signalled through a status register, interrupt or another defined mechanism.

## 2.2 The interface you should implement first

Your first accelerator does not need a complicated bus protocol.

You can implement a small, synchronous, memory-mapped peripheral that uses the existing system's data interface.

At a high level, its interface would have signals such as:

```systemverilog
module ntt_accelerator (
    input  logic        clk_i,
    input  logic        rst_ni,

    input  logic        req_i,
    input  logic        we_i,
    input  logic [31:0] addr_i,
    input  logic [31:0] wdata_i,

    output logic        gnt_o,
    output logic        rvalid_o,
    output logic [31:0] rdata_o
);
```

This is an illustrative interface, not a drop-in module for your current Ibex repository.

The exact ports must match the bus protocol used by the system you select. In particular, the signals above do not fully specify the timing and response behavior of an existing Ibex interface.

You should inspect the relevant interface definitions before implementing it.

### What does each signal do?

- `clk_i`: Clock driving the peripheral.
- `rst_ni`: Active-low reset.
- `req_i`: Indicates a transaction request.
- `we_i`: Indicates a write operation when asserted.
- `addr_i`: Address of the register being accessed.
- `wdata_i`: Data supplied by the processor.
- `gnt_o`: Indicates that the request has been accepted.
- `rvalid_o`: Indicates that read data is valid.
- `rdata_o`: Data returned to the processor.

The exact handshake depends on the bus protocol. You must ensure that requests, grants and responses follow the protocol's timing requirements.

### Where should you study this in the repository?

Start with the documented [Ibex integration guide](https://ibex-core.readthedocs.io/en/latest/) and [Ibex Simple System source](https://github.com/lowRISC/ibex/tree/master/examples/simple_system).

The Simple System is designed for simulation, while the [Ibex Demo System](https://github.com/lowRISC/ibex-demo-system) provides a more complete system with peripherals and FPGA support.  ([ibex-core.readthedocs.io](https://ibex-core.readthedocs.io/en/latest/02_user/examples.html?utm_source=chatgpt.com))

I recommend understanding the Simple System first, then studying the Demo System's memory bus and peripheral connections.

Do not begin by changing the Ibex CPU's internal pipeline or instruction decoder. You can build a useful accelerator without making those modifications.

---

# 3. Understanding the NTT: What exactly are you accelerating?

Now let's move from the processor architecture to the mathematics.

NTT stands for **Number Theoretic Transform**.

It is closely related to the Fast Fourier Transform (FFT), but instead of performing its calculations in complex or floating-point arithmetic, it performs them using modular integer arithmetic.

This makes it suitable for polynomial arithmetic in lattice-based post-quantum cryptography.

For your project, we should focus on ML-DSA, the standardized post-quantum digital signature scheme formerly known as CRYSTALS-Dilithium.

ML-DSA is standardized in NIST FIPS 204. Its polynomial arithmetic includes NTT operations, making it a relevant application for your proposed accelerator.

## 3.1 Why does ML-DSA need an NTT?

Consider two polynomials:

$$A(x)=a_0+a_1x+a_2x^2+\cdots$$

$$B(x)=b_0+b_1x+b_2x^2+\cdots$$

Multiplying these polynomials directly involves many coefficient multiplications and additions.

For example:

$$C(x)=A(x)B(x)$$

The coefficient of $x^2$ is:

$$c_2=a_0b_2+a_1b_1+a_2b_0$$

As the polynomial degree increases, the number of operations required for direct multiplication grows substantially.

The NTT allows suitable polynomial multiplication to be performed using a transform, pointwise multiplication, and an inverse transform.

The basic process is:

$$A(x)\xrightarrow{\mathrm{NTT}} \hat{A}$$

$$B(x)\xrightarrow{\mathrm{NTT}} \hat{B}$$

Then multiply the transformed coefficients:

$$\hat{C}_i=\hat{A}_i\hat{B}_i$$

Finally, transform back:

$$C(x)=\mathrm{NTT}^{-1}(\hat{C})$$

The exact mathematical details depend on the polynomial ring and transform convention.

**Important for ML-DSA:** Its NTT implementation is specialized for the ring used by the algorithm. You should not assume that an ordinary cyclic NTT with arbitrary roots of unity can replace the standardized transform.

Use the ML-DSA reference implementation as the mathematical reference for the final accelerator.

## 3.2 What is a butterfly operation?

The butterfly is one of the fundamental building blocks of an iterative NTT.

A simplified butterfly takes two inputs, $a$ and $b$, and a twiddle factor, $\omega$.

It calculates:

$$t=b\omega \bmod q$$

Then:

$$a'=a+t \pmod q$$

$$b'=a-t \pmod q$$

Here, $q$ is the modulus.

The butterfly performs three main arithmetic tasks:

1. Modular multiplication.
2. Modular addition.
3. Modular subtraction.

These are exactly the kinds of operations you can implement using digital logic.

### A hardware butterfly

```text
       a ------------------┬───────────────┐
                           │               │
       b ----┐             │               │
             v             │               │
       ┌────────────┐      │               │
       │ Modular    │      │               │
       │ Multiplier │      │               │
       └─────┬──────┘      │               │
             │             │               │
       Twiddle factor      │               │
             │             │               │
             v             v               v
           ┌─────────────────┐     ┌─────────────────┐
           │ Modular Addition│     │ Modular Subtract.│
           └────────┬────────┘     └────────┬────────┘
                    │                       │
                    v                       v
                   a'                      b'
```

This is a conceptual datapath. A practical implementation needs correctly ordered operands, twiddle-factor handling, modular-reduction logic, and suitable registers.

## 3.3 Why is the modular multiplier important?

Consider:

$$t=a\cdot b \bmod q$$

If $a$ and $b$ are 32-bit unsigned values, their full product can require up to 64 bits.

The hardware must therefore handle the intermediate product correctly before reducing it modulo $q$.

For ML-DSA, the modulus is:

$$\boxed{q=8380417}$$

A product of two canonical coefficients, each in the range $0$ to $q-1$, fits in 48 bits. You can verify this using:

$$(q-1)^2 < 2^{48}$$

This makes a 64-bit intermediate product sufficient for a straightforward implementation.

However, the exact implementation must follow the coefficient representation and reduction rules used by the selected algorithm.

There are several possible approaches to modular multiplication:

| Method | Principle | Suitability |
|---|---|---|
| Full multiplication followed by remainder | Calculate the product and reduce modulo $q$ | Good conceptual reference, but generic remainder hardware can be expensive |
| Montgomery multiplication | Use a special representation and efficient modular reduction | A useful optimization for cryptographic arithmetic |
| Barrett reduction | Approximate the quotient using precomputed constants, then correct the remainder | Another useful optimization |
| Specialized reduction | Exploit properties of a fixed modulus | Potentially efficient, but requires careful mathematical derivation |

For your first implementation, correctness is more important than optimization.

Start with a straightforward implementation that you can verify against a trusted reference. Once it works, investigate Montgomery reduction or the specific reduction method used by the ML-DSA implementation.

---

# 4. The most important design decision: What exactly will your accelerator accelerate?

You need to distinguish between three possible project scopes.

### Option A: Butterfly accelerator

Implement a hardware unit that calculates one butterfly operation.

The processor supplies the operands and twiddle factor and receives the results.

This is the smallest useful hardware prototype.

Advantages:
- Simple datapath.
- Easy to test.
- Good way to understand modular arithmetic in RTL.

Disadvantage:
- The processor must perform much of the NTT's iteration and data management.
- The interface overhead can reduce the performance benefit.

### Option B: Complete NTT accelerator

Implement the entire transform in hardware.

The processor supplies the input coefficients and starts the accelerator. Hardware control logic performs the required stages and writes the transformed coefficients to an output buffer.

Advantages:
- More substantial reduction in processor involvement.
- Clearer end-to-end performance comparison.
- A stronger basis for a research project.

Disadvantages:
- More complex control logic and coefficient storage.
- More demanding verification.
- Greater FPGA resource requirements.

### Option C: PQC coprocessor

Extend the accelerator to perform additional ML-DSA operations, potentially including polynomial multiplication and other operations used by the signature algorithm.

This could ultimately become a substantial hardware-software co-design project.

However, it should not be your starting point.

## My recommendation

Build a **complete NTT accelerator using a simple, memory-mapped interface**, but develop it incrementally.

Start with a small transform to verify the hardware structure, then adapt the design to the exact ML-DSA transform.

The distinction is important: a small transform is a learning prototype, not a valid implementation of ML-DSA.

For the final accelerator, use the standardized algorithm's parameters, transform ordering, coefficient representation and reduction rules.

---

# 5. Designing your first NTT accelerator

Let's establish a practical architecture before writing the code.

## 5.1 High-level architecture

I recommend the following design:

```text
                       FPGA
    ┌─────────────────────────────────────────┐
    │                                         │
    │            Ibex RISC-V Core             │
    │                                         │
    │      C firmware / ML-DSA software       │
    └───────────────────┬─────────────────────┘
                        │
                        │ Data bus
                        │
                ┌───────▼────────┐
                │ Address Decoder│
                └───────┬────────┘
                        │
                ┌───────▼────────┐
                │ NTT Controller │
                │                │
                │ Start / Busy   │
                │ Done / Error   │
                └───────┬────────┘
                        │
          ┌─────────────┼─────────────┐
          │             │             │
          ▼             ▼             ▼
    ┌──────────┐  ┌───────────┐ ┌──────────────┐
    │Coefficient│  │ Twiddle   │ │ Butterfly    │
    │ Memory    │  │ ROM       │ │ Datapath     │
    └──────────┘  └───────────┘ └──────┬───────┘
                                       │
                             ┌─────────▼─────────┐
                             │ Modular Arithmetic│
                             │                   │
                             │ Multiplier        │
                             │ Adder / Subtractor│
                             │ Reduction         │
                             └───────────────────┘
```

The controller manages the transform stages. The coefficient memory stores polynomial values, the twiddle ROM supplies precomputed constants, and the butterfly datapath performs the arithmetic.

This architecture is a proposed starting point, not an existing Ibex subsystem.

## 5.2 The modules you should design

Divide the project into six RTL modules.

| Module | Responsibility | Priority |
|---|---|---|
| `mod_add.sv` | Modular addition | First |
| `mod_sub.sv` | Modular subtraction | First |
| `mod_mul.sv` | Modular multiplication | First |
| `ntt_butterfly.sv` | Combines arithmetic units into a butterfly | Second |
| `ntt_controller.sv` | Controls addresses, stages and completion | Third |
| `ntt_accelerator.sv` | Integrates the datapath, memory and interface registers | Fourth |

You may eventually want separate modules for the twiddle ROM, coefficient memory and inverse transform.

Do not implement all these modules at once.

Test the arithmetic individually, then combine the units.

### Stage 1: Modular addition

Implement:

$$r=(a+b)\bmod q$$

For canonical inputs $0\leq a,b<q$, the sum is less than $2q$. A single conditional subtraction is sufficient:

$$s=a+b$$

$$r=
\begin{cases}
s-q,&s\geq q\\
s,&s<q
\end{cases}$$

Make sure the intermediate sum is wide enough to avoid overflow.

### Stage 2: Modular subtraction

Implement:

$$r=(a-b)\bmod q$$

For canonical inputs:

$$r=
\begin{cases}
a-b,&a\geq b\\
a-b+q,&a<b
\end{cases}$$

In RTL, be careful with unsigned arithmetic and intermediate widths. A subtraction must not silently wrap in a way that breaks the intended modular result.

### Stage 3: Modular multiplication

Implement:

$$r=(a\cdot b)\bmod q$$

Initially, you can use a wide intermediate product and a straightforward reduction method.

Later, replace the reduction logic with an optimized implementation.

### Stage 4: Butterfly

Connect the modular arithmetic units and verify the output against a software model.

### Stage 5: NTT controller

Implement the state machine that sequences the butterfly operations.

A simplified controller might have these states:

```text
IDLE
  |
  v
LOAD
  |
  v
COMPUTE
  |
  v
STORE
  |
  v
NEXT_BUTTERFLY
  |
  v
NEXT_STAGE
  |
  v
DONE
```

The exact sequence depends on the transform architecture and memory arrangement.

### Stage 6: Processor interface

Only after the NTT works independently should you connect it to Ibex.

This will make it much easier to distinguish arithmetic bugs from interface bugs.

---

# 6. How to connect the NTT accelerator to Ibex

Now let's make the interface design more concrete.

There are two main architectural choices for transferring data between the processor and accelerator.

## 6.1 Approach 1: Processor-managed data transfers

In this design, Ibex writes the input coefficients to the accelerator and reads the results back.

For a transform containing $N$ coefficients, the sequence might look like this:

```text
Ibex CPU
   |
   | Write input coefficient 0
   | Write input coefficient 1
   | ...
   | Write input coefficient N-1
   v
Accelerator input storage
   |
   | CPU writes START
   v
NTT accelerator performs transform
   |
   | STATUS = DONE
   v
Ibex CPU
   |
   | Read output coefficient 0
   | Read output coefficient 1
   | ...
   | Read output coefficient N-1
   v
Software continues
```

This is relatively easy to understand and implement.

However, for ML-DSA, which uses polynomials containing 256 coefficients, transferring each coefficient individually can introduce substantial overhead.

With 32-bit coefficient storage, a single polynomial occupies:

$$256\times4=1024\text{ bytes}$$

Therefore, reading and writing one polynomial involves at least 256 coefficient transfers in each direction if you use individual 32-bit accesses.

The total time will depend on the bus, memory arrangement and whether the accelerator can process data while transfers are occurring.

### When should you use this approach?

Use it for your first interface prototype.

You can initially test a small transform, verify register reads and writes, and confirm that the processor can start the accelerator and observe completion.

## 6.2 Approach 2: Shared memory and autonomous execution

This is the approach I would aim for in your final design.

Instead of sending every coefficient through individual peripheral registers, the processor places the polynomial in a memory buffer and tells the accelerator where it is located.

The accelerator then accesses the coefficients through a suitable memory interface.

```text
             Ibex CPU
                 |
                 | Configure input address
                 | Configure output address
                 | Start
                 v
         NTT control registers
                 |
                 v
          NTT controller
                 |
                 v
         Coefficient memory
                 |
                 v
           NTT datapath
                 |
                 v
          Output buffer
```

There are two ways to implement this architecture:

- **Shared or dual-port memory:** The processor and accelerator access a memory structure designed to support their required access patterns.
- **A separate accelerator memory interface:** The accelerator accesses system memory independently of the processor, requiring suitable interconnect and arbitration.

The second option can provide greater flexibility, but it requires more integration work.

For your first full NTT implementation, local coefficient memory inside the accelerator is a sensible compromise. The CPU loads the coefficients, starts the operation, and retrieves the result afterward.

Later, you can investigate a shared-memory or DMA-based architecture.

### Why this matters

Your performance objective should not be to minimize the NTT datapath's execution time in isolation.

You want to minimize the time required to perform the operation from the application's perspective.

A useful equation is:

$$T_{\text{accelerated}}
=
T_{\text{input}}
+
T_{\text{setup}}
+
T_{\text{compute}}
+
T_{\text{output}}$$

Compare this with the time required for the same mathematical operation in software.

This will tell you whether the accelerator actually benefits your PQC implementation.

---

# 7. Which references should you study?

You do not need to read the entire Ibex repository or every paper about hardware cryptography.

Start with a small set of authoritative references and use each for a specific purpose.

## Reference 1: Ibex documentation

**Link:** [Ibex official documentation](https://ibex-core.readthedocs.io/en/latest/)

Focus on:

- Core integration.
- Interfaces.
- Simple System.
- Configuration parameters.
- Verification.

The most important objective is to understand how the processor communicates with memory and peripherals.

You do not need to understand every internal pipeline signal before building your accelerator.

## Reference 2: Ibex Simple System

**Link:** [Ibex Simple System README](https://github.com/lowRISC/ibex/blob/master/examples/simple_system/README.md)

This is directly relevant because you have already built and simulated the Simple System.

Study its documented memory map and how it connects the CPU, memory and peripherals. The README also explains how to run a software binary and inspect simulation traces.  ([GitHub](https://github.com/lowRISC/ibex/blob/master/examples/simple_system/README.md?plain=1&utm_source=chatgpt.com))

Your first integration experiment should be a small peripheral connected to this system.

## Reference 3: Ibex Demo System

**Link:** [Ibex Demo System repository](https://github.com/lowRISC/ibex-demo-system)

This is a useful reference for a more complete Ibex-based system.

Study:

- `rtl/system/ibex_demo_system.sv`
- The associated core and memory-bus modules.
- Peripheral address decoding.
- RAM integration.
- FPGA build configuration.

The Demo System contains peripherals such as UART, GPIO, timers and SPI, and targets FPGA platforms including the Arty A7-35T.  ([GitHub](https://github.com/lowRISC/ibex-demo-system/blob/main/README.md?utm_source=chatgpt.com))

**What you should learn from it:** How to add a new hardware block to a system that already contains a working processor.

Do not copy its bus logic blindly. Check the exact protocol and interfaces in the version you are using.

## Reference 4: NIST FIPS 204

**Link:** [NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/204/final)

This is the primary standards reference for ML-DSA.

Use it to understand the algorithm you intend to accelerate.

Your hardware must implement the mathematical operations required by the standardized algorithm, not merely an arbitrary NTT that resembles it.

For your initial prototype, you do not need to understand every detail of ML-DSA signing and verification. Focus on the polynomial arithmetic and transform requirements.

## Reference 5: The CRYSTALS-Dilithium reference implementation

**Link:** [Official CRYSTALS-Dilithium repository](https://github.com/pq-crystals/dilithium)

Pay particular attention to these files:

| File | Why you should study it |
|---|---|
| `ref/ntt.c` | Forward NTT, inverse NTT and twiddle-factor sequence |
| `ref/reduce.c` | Modular reduction and Montgomery arithmetic |
| `ref/params.h` | Algorithm parameters |
| `ref/poly.c` | How the NTT is used in polynomial operations |
| `ref/polyvec.c` | Operations on vectors of polynomials |

The reference NTT uses a 256-coefficient transform, a sequence of precomputed twiddle factors, and Montgomery reduction. Its forward and inverse transforms also have specific input/output representation requirements.  ([GitHub](https://github.com/pq-crystals/dilithium/blob/master/ref/ntt.c?utm_source=chatgpt.com))

This is particularly useful because you can compare your hardware's results against the software implementation.

**Important distinction:** The original Dilithium implementation is an algorithm reference, not an FPGA accelerator design. You must translate its arithmetic and control behavior into hardware.

For a project intended to claim compliance with standardized ML-DSA, use the relevant FIPS 204 requirements and suitable standardized test vectors to validate the complete algorithm.

---

# 8. What should the first prototype actually implement?

Let's define a realistic minimum viable prototype.

I would divide it into three deliverables.

## Prototype A: An NTT butterfly unit

**Objective:** Demonstrate that you can implement the mathematical operations in RTL.

Implement:

- Modular addition.
- Modular subtraction.
- Modular multiplication.
- A butterfly datapath.
- A testbench that compares the hardware output with a software reference.

Initially, use a small, convenient modulus and a small transform.

For example, you could use a toy transform with eight coefficients.

This is useful for learning how butterfly stages work, how coefficients are stored and how the control logic sequences operations.

It is not ML-DSA-compatible yet.

### What should the testbench verify?

For the arithmetic units, test:

- Zero operands.
- Equal operands.
- Maximum canonical coefficients.
- Values close to the modulus.
- Results requiring modular reduction.
- Products that exercise the intermediate multiplication width.

For the butterfly, test several operand combinations and twiddle factors.

Then compare every result against a software model.

## Prototype B: A complete ML-DSA NTT

Once the butterfly works, replace the toy arithmetic configuration with the ML-DSA-specific implementation.

Your design now needs:

- 256 coefficients.
- The standardized modulus.
- Correct twiddle factors.
- Correct transform stage ordering.
- Appropriate modular reduction.
- Correct output ordering.
- A defined coefficient representation.
- A forward transform.
- An inverse transform.

The reference implementation is your main source for the exact transform behavior.  ([GitHub](https://github.com/pq-crystals/dilithium/blob/master/ref/ntt.c?utm_source=chatgpt.com))

At this stage, your RTL should be testable independently of Ibex.

A useful test is:

1. Generate an input polynomial.
2. Execute the software reference transform.
3. Execute the RTL transform in simulation.
4. Compare all 256 output coefficients.
5. Repeat with additional inputs and boundary cases.

Pay attention to whether the reference uses signed coefficients, Montgomery representation, or intermediate values that are not reduced to canonical residues after every operation.

A hardware implementation that assumes every intermediate coefficient lies between zero and $q-1$ can be mathematically incorrect even when its modular arithmetic unit is correct for canonical inputs.

## Prototype C: An Ibex-connected accelerator

After the standalone NTT passes its tests, connect it to Ibex.

Implement:

- Memory-mapped control registers.
- An input/output coefficient buffer.
- A start mechanism.
- A busy indication.
- A completion indication.
- Error handling.
- A C driver.
- A processor-based integration test.

Your first C program could conceptually follow this sequence:

```c
int main(void)
{
    load_test_polynomial();

    configure_ntt();

    start_ntt();

    while (!ntt_done()) {
        /* Wait for completion */
    }

    check_ntt_results();

    return 0;
}
```

These are illustrative function names; you will need to implement them in your own firmware.

The purpose of this program is to prove that Ibex can control the accelerator correctly.

Once that works, you can benchmark the software and hardware implementations using the same input data.

---

# 9. A practical development roadmap

Here is the order I recommend for your project.

| Phase | Work | Completion criterion |
|---|---|---|
| 1. Understand Ibex integration | Study Simple System, data interface and address decoding | Explain how a CPU load/store reaches a peripheral |
| 2. Learn modular arithmetic RTL | Implement modular add, subtract and multiply | Arithmetic testbenches pass |
| 3. Build a toy butterfly | Combine the arithmetic units | Results match the software model |
| 4. Build a toy NTT | Implement transform stages and control logic | Transform passes independent tests |
| 5. Implement ML-DSA NTT | Use the standardized parameters and reference behavior | Outputs match the software reference |
| 6. Add memory and control registers | Create the accelerator's processor-facing interface | Register reads/writes work in simulation |
| 7. Integrate with Ibex | Connect the accelerator to the Simple System | Firmware starts the NTT and retrieves correct results |
| 8. Benchmark | Compare software and hardware implementations | Produce reproducible cycle and resource measurements |
| 9. Integrate into PQC | Replace the relevant software NTT operation with the accelerator | ML-DSA arithmetic tests pass with the accelerator |
| 10. FPGA deployment | Synthesize and test the integrated design | Hardware operates correctly on the target board |

The most important rule is to complete and verify each phase before adding the next.

In particular, do not begin with the full ML-DSA implementation, the accelerator bus interface, and FPGA deployment simultaneously.

That would make debugging unnecessarily difficult.

---

# 10. How should you evaluate whether the accelerator is successful?

A good project needs more than a demonstration that the hardware produces correct results.

You should compare performance, resource consumption and integration overhead.

## 10.1 Software versus hardware performance

Run the same NTT using two implementations:

1. Software running on Ibex.
2. Your hardware accelerator controlled by Ibex.

Measure:

- Software execution cycles.
- Accelerator execution cycles.
- Total cycles, including the interface overhead.
- FPGA resource utilization.
- Maximum achievable clock frequency.

Calculate:

$$\text{Speedup}=
\frac{T_{\text{software}}}{T_{\text{accelerated}}}$$

If both implementations use the same clock frequency, you can calculate the speedup using their cycle counts instead.

If the clock frequencies differ, compare elapsed time rather than cycles alone.

## 10.2 Resource utilization

Record the following after synthesis:

| Metric | Purpose |
|---|---|
| LUTs | Measures logic utilization |
| Flip-flops | Measures storage in registers |
| BRAM | Measures block-memory usage |
| DSP blocks | Measures use of dedicated arithmetic resources |
| Maximum frequency | Indicates timing performance |
| Total latency | Measures the time to complete the operation |

An accelerator that is extremely fast but consumes most of the FPGA resources may not be the best design.

Your objective is to understand the trade-off between performance and hardware cost.

## 10.3 Investigate different architectures

After the initial implementation works, compare different accelerator designs.

For example:

**Design 1: One butterfly unit**

A single butterfly processes operations sequentially.

- Lower hardware cost.
- Simpler control.
- Potentially longer execution time.

**Design 2: Multiple butterfly units**

Several butterfly units operate in parallel.

- Potentially higher throughput.
- More arithmetic hardware.
- Greater memory-bandwidth and scheduling requirements.

**Design 3: Pipelined butterfly**

Arithmetic stages are pipelined to improve throughput.

- Potentially higher operating frequency.
- Additional registers and control logic.
- Possible latency and data-dependency complications.

You do not need to implement all three in your first project. One working accelerator and one meaningful optimization are sufficient to produce useful comparative results.

---

# 11. How does this fit into your post-quantum secure-boot project?

Your original project focuses on a crypto-agile secure-boot architecture for RISC-V-based FPGA systems.

The NTT accelerator can become a hardware component that improves the performance of the PQC implementation used by that architecture.

The overall system might eventually look like this:

```text
              FPGA-BASED SYSTEM
    ┌───────────────────────────────────┐
    │                                   │
    │          Ibex RISC-V CPU          │
    │                                   │
    │    Secure Boot Controller         │
    │    Firmware Verification          │
    │    Crypto-Agility Management      │
    │                                   │
    └───────────────┬───────────────────┘
                    │
             System Interconnect
                    │
       ┌────────────┼─────────────┐
       │            │             │
       ▼            ▼             ▼
  ┌─────────┐  ┌──────────┐ ┌──────────────┐
  │ Boot ROM│  │ Memory   │ │ NTT          │
  │         │  │          │ │ Accelerator  │
  └─────────┘  └──────────┘ └──────────────┘
                                    │
                                    ▼
                              ML-DSA NTT
                                    │
                                    ▼
                         PQC polynomial arithmetic
```

This is a conceptual system diagram. The exact placement of the verification logic and accelerator depends on your final firmware and hardware partitioning.

## A crucial distinction about ML-DSA

Your project should not claim that the NTT accelerator independently verifies a digital signature.

An NTT is an arithmetic component used by the larger cryptographic algorithm. It does not perform the complete signature-verification operation by itself.

The CPU and cryptographic software still need to perform the rest of the required algorithm unless you deliberately accelerate those operations as well.

Your first integration target should therefore be narrow:

**Accelerate the NTT operation used by the ML-DSA implementation while retaining the rest of the cryptographic implementation in software.**

This gives you a clean way to measure the accelerator's contribution.

You can later evaluate whether accelerating additional polynomial operations offers further benefits.

### How does this relate to crypto-agility?

Crypto-agility means that your system can support different cryptographic algorithms or configurations without requiring a complete redesign of the architecture.

Your accelerator could expose a well-defined interface for an NTT operation, while the software controls when and how it is used.

However, different cryptographic algorithms may use different moduli, transform sizes, arithmetic representations and transform conventions.

Therefore, a reusable NTT accelerator needs either configurable parameters or a clearly defined supported-configuration list.

Do not assume that a single hard-coded ML-DSA datapath will automatically accelerate other PQC algorithms.

For the initial prototype, I would support one precisely specified transform. Add configurability after you have verified that implementation.

---

# 12. What can you build in the future?

Once the basic NTT accelerator works, several meaningful extensions become possible.

### Extension 1: Inverse NTT acceleration

Implement the inverse transform, including the required scaling and modular arithmetic.

This allows you to accelerate a larger portion of the polynomial-multiplication process.

### Extension 2: Optimized modular multiplication

Replace a straightforward multiplication-and-reduction implementation with a carefully verified optimized design.

Compare the impact on latency, area and clock frequency.

### Extension 3: Parallel butterfly architecture

Introduce multiple butterfly units or a pipelined datapath.

Investigate the relationship between parallelism, resource consumption and performance.

### Extension 4: Hardware-software co-design

Optimize how coefficients are transferred between the CPU and accelerator.

For example, investigate local buffers, dual-port BRAM and a dedicated memory interface.

The goal is to reduce communication overhead as well as arithmetic latency.

### Extension 5: Complete ML-DSA integration

Integrate the accelerator into a software implementation of ML-DSA running on Ibex.

Validate the complete algorithm using suitable test vectors, then measure signing or verification performance where the target system and software implementation support it.

### Extension 6: Secure accelerator integration

Because your project concerns secure boot, the accelerator's interface should eventually be evaluated as part of the system's security design.

Consider:

- Whether untrusted software can access the accelerator.
- Whether commands can be issued while a previous operation is active.
- Whether reset leaves the accelerator in a safe state.
- Whether memory addresses and lengths are validated.
- Whether secret data is cleared when necessary.
- Whether the accelerator introduces data-dependent timing or other side channels.

These concerns become particularly important if the accelerator is used for secret-key operations.

**Correct arithmetic and functional verification do not, by themselves, establish cryptographic side-channel resistance or system-level security.**

---

# 13. My recommendation for your project specifically

Considering your current progress—you have Ibex running in simulation, have built the example software, and have inspected the execution using GTKWave—I would not restart the processor setup or immediately move to the FPGA.

You already have a useful software-development baseline.

I would proceed as follows.

**Step 1: Study the Ibex system interface.**

Inspect the Simple System RTL and identify how the processor's data interface reaches memory and peripherals.

Your immediate goal is to understand the address decoder and transaction protocol.

**Step 2: Create an independent NTT hardware module.**

Do not integrate it with Ibex yet.

Start with modular arithmetic and a small butterfly unit.

**Step 3: Verify the butterfly against software.**

Use a small testbench and a software reference.

Once the arithmetic is correct, implement a small complete transform.

**Step 4: Adapt the design to ML-DSA.**

Study the reference `ntt.c` and `reduce.c` implementations. Implement the exact required arithmetic and transform behavior.

**Step 5: Add the processor-facing interface.**

Implement control registers, coefficient storage and completion reporting.

**Step 6: Connect it to the Simple System.**

Write a small C program that loads test coefficients, starts the accelerator, waits for completion and checks the output.

**Step 7: Benchmark before optimizing.**

Measure the software baseline and accelerated implementation. Use those results to decide whether to optimize modular multiplication, memory transfers or parallelism first.

**Step 8: Integrate with your secure-boot architecture.**

Once the accelerator is reliable, integrate it into the ML-DSA software path and evaluate its effect on firmware authentication.

This gives you a progression from mathematics to RTL, from RTL to processor integration, and from processor integration to your complete cryptographic application.

---

## 14. Your first practical task

For now, I recommend that we **inspect the existing Ibex Simple System before writing any RTL**.

Open a terminal in your existing project directory:

```bash
cd ~/riscv-project/ibex
```

This command changes the current directory to your existing Ibex repository.

Then run:

```bash
grep -R -n -E "data_req|data_gnt|data_rvalid|data_rdata|data_wdata|data_addr" examples/simple_system/rtl
```

This searches the Simple System's RTL files for signals commonly associated with the processor's data interface.

- `grep` searches text in files.
- `-R` searches recursively through the directory.
- `-n` displays line numbers.
- `-E` enables extended regular expressions.
- The final argument specifies the directory to search.

The output should help us identify where data requests and responses are handled.

The signal names are search hints, not a guarantee that every interface signal uses exactly these names in your repository version.

**Run this command and share the output.** We can then identify the relevant module and examine how to connect a new peripheral without modifying Ibex's internal CPU architecture.

That is the right next step before designing the NTT accelerator's interface.

## Prompt:
a few doubts first:
1 do we have to make the firmware bootloader and data part too or we can take it up from somewhere as we have to just show that it must be secure,
2 This specifies the instruction-set architecture used by your compiler, including the Zicsr extension for control and status register instructions. what does it mean and whats the context
3 It is important to distinguish the compiler target from the actual hardware configuration. The compiler flags alone do not establish which parameters or extensions are enabled in the Ibex RTL you simulate or synthesize. explain this too

ahh now i see its somewhat similar going to the fft (the ntt concept) nice one baby

4 he Ibex Demo System is another useful reference, particularly for understanding how an Ibex-based system is assembled for an FPGA.
elaborate a bit more on this

5Ibex executes a store instruction
              |
              v
     System memory interface
              |
              v
      Address decoder
              |
              v
    NTT accelerator registers
              |
              v
       NTT starts working
explain this flow

ive read the response till before 3.3; we will continue tomorrow

## Response:
Haha yesss 😭❤️ Once you see the butterfly operations, NTT starts feeling much more familiar if you've studied FFT! The underlying idea of transforming a polynomial to make multiplication easier is similar, although NTT uses modular integer arithmetic rather than the usual complex-number arithmetic of FFT.

And good that you're clearing your doubts now instead of rushing into RTL. Understanding these concepts first will save you a lot of debugging later.

Let's go through your five questions in order. We'll stop before section 3.3, as you requested, and continue the rest tomorrow.

# 1. Do we have to build the firmware, bootloader and memory ourselves?

**No. You do not have to build the entire system from scratch.** We can reuse existing components and modify only what your project requires.

However, there is an important distinction between demonstrating an accelerator and demonstrating a secure-boot system.

Let's break down the system into its components.

### A. What can we reuse?

| Component | Can we reuse it? | Our approach |
|---|---|---|
| Ibex CPU | Yes | Use the existing Ibex RTL |
| Basic memory system | Yes | Use the existing Simple System initially |
| Boot ROM | Potentially | Reuse an existing implementation or create a minimal one if needed |
| Firmware | Yes | Write or adapt only the firmware needed for our demonstration |
| Bootloader | Yes, with modifications | Reuse an appropriate implementation or develop a minimal secure-boot flow |
| PQC software | Yes | Start from an existing ML-DSA implementation |
| NTT accelerator | No, this is our contribution | Design and implement it ourselves |
| Accelerator interface | No, this is our integration work | Connect it to Ibex |
| Secure-boot verification flow | Reusable in part | Adapt it to the target architecture and demonstrate its security properties |

Notice that we can reuse most of the infrastructure.

Our main engineering contribution would be the NTT accelerator, its integration with Ibex, and its evaluation within the intended cryptographic system.

### B. But what does "show that it must be secure" actually mean?

There are two different goals here.

**Goal 1: Demonstrate that the accelerator works.**

For this, we need:
- Ibex running in simulation.
- An input polynomial.
- Our NTT accelerator.
- A program that starts the accelerator.
- A way to verify the output.

We do not need a secure bootloader for this experiment.

**Goal 2: Demonstrate a secure-boot system using PQC.**

Here, the requirements are different.

A secure-boot system must establish trust before executing the firmware it is supposed to protect.

A simplified process looks like this:

```text
           System Reset
                |
                v
          Trusted Boot ROM
                |
                v
       Read Firmware Image
                |
                v
       Verify Digital Signature
                |
          ┌─────┴─────┐
          |           |
       Valid        Invalid
          |           |
          v           v
   Execute Image   Reject Image
```

For a PQC-based implementation, the signature verification could use ML-DSA.

The NTT accelerator could accelerate the polynomial arithmetic used by ML-DSA verification.

The important point is that **the accelerator helps perform the cryptographic computation; it does not itself establish trust in the firmware**.

The overall boot process must still enforce the correct verification policy.

### C. What should we do for our minor project?

I suggest dividing the work into two milestones.

**Milestone 1 — Accelerator development**

Reuse Ibex and its Simple System. Write a small test program, connect the accelerator, and measure its performance.

**Milestone 2 — Secure-boot integration**

Build on the working system. Reuse a suitable PQC implementation, integrate signature verification into the boot flow, and demonstrate that correctly signed firmware is accepted while modified or incorrectly signed firmware is rejected.

We should also distinguish between a functional demonstration and a complete security evaluation. For example, a software-controlled verification process is not automatically secure if untrusted software can bypass it.

We can develop the secure-boot mechanism without implementing an entire operating system, custom processor, or complex firmware ecosystem.

**My recommendation:** Do not build the bootloader first. Get the accelerator working, then integrate it into the cryptographic verification path.

That will keep the project manageable.

---

# 2. What does `ARCH=rv32imc_zicsr` mean?

Let's start with the context.

When we compile a C program for Ibex, the compiler needs to know which RISC-V instructions the target processor supports.

It cannot simply generate any instruction it wants.

For example, suppose your C program contains:

```c
int a = 10;
int b = 20;
int c = a + b;
```

The compiler translates this into machine instructions that the target processor can execute.

But what if the compiler wants to generate a multiplication instruction? What if it wants to use a compressed instruction to reduce code size?

It needs to know whether the target processor supports those instructions.

That is what the architecture setting helps specify.

## Breaking down `rv32imc_zicsr`

| Component | Meaning |
|---|---|
| `rv32` | The base architecture uses 32-bit integer registers and addresses |
| `i` | The standard integer instruction set |
| `m` | Integer multiplication and division instructions |
| `c` | Compressed instructions |
| `zicsr` | Instructions for accessing control and status registers |

Let's understand the last three, because they are particularly relevant to your project.

### A. `M` — Integer multiplication and division

This extension provides instructions for integer multiplication and division.

For example:

```c
int result = a * b;
```

The compiler may use the RISC-V `mul` instruction.

Without the M extension, the compiler would generally need to generate a sequence of other instructions or call a software routine to perform multiplication.

For your NTT application, this matters because polynomial arithmetic uses multiplication extensively.

However, the processor's M extension is not a dedicated NTT accelerator.

It provides general-purpose integer multiplication and division, not a specialized unit that automatically calculates:

$$a\cdot b \bmod q$$

A modular multiplication still requires the appropriate reduction operations.

Our accelerator can implement the entire modular multiplication as a specialized hardware operation.

### B. `C` — Compressed instructions

The C extension provides shorter, 16-bit encodings for certain instructions that would otherwise use 32-bit encodings.

This can reduce program size.

For an embedded processor running firmware from a limited memory, smaller instructions can be useful.

The important distinction is that compressed instructions change how certain instructions are encoded, not the fundamental mathematical result of those instructions.

### C. `Zicsr` — Control and status register instructions

This extension provides instructions for reading and writing special processor registers called **Control and Status Registers (CSRs)**.

These registers are not ordinary variables stored in RAM.

They hold information used to control the processor and monitor its state.

Examples include registers associated with:
- Processor status.
- Exception handling.
- Interrupt configuration.
- Exception and trap information.
- Performance counters, where implemented.

For example, RISC-V provides instructions such as:

```asm
csrrs
csrrw
csrrc
```

These are used to read and/or modify CSR values.

A CSR instruction can access a register that controls processor behavior, whereas an ordinary load instruction accesses memory.

Why is this relevant to us?

Because the compiler and runtime environment may need CSR instructions for operations involving processor status, exceptions or interrupt handling.

Your project may also eventually use interrupts to notify Ibex when the accelerator finishes. In that case, understanding interrupt-related CSRs becomes useful.

However, **Zicsr does not mean that your accelerator is connected to the processor's CSRs**.

Your NTT accelerator will normally have its own memory-mapped control registers. Those are different from the CPU's architectural CSRs.

### The key takeaway

`ARCH=rv32imc_zicsr` tells the compiler what instruction-set features it is allowed to assume when generating code.

It does not describe every component connected to the processor.

---

# 3. Why are compiler flags different from the actual Ibex hardware configuration?

This is a very important concept, so let's take it slowly.

Imagine you have two things:

1. A program that has been compiled for a particular processor architecture.
2. A physical or simulated processor that executes the program.

For the program to run correctly, the instructions generated by the compiler must be supported by the processor.

The compiler flags describe the **target instruction set**.

The Ibex RTL configuration determines the **hardware that actually exists**.

These should be compatible, but they are not the same thing.

## A simple example

Suppose you compile a program using:

```bash
-march=rv32imc_zicsr
```

This tells the compiler it can use the specified instruction-set features.

Now imagine the hardware configuration you are simulating does not implement one of the extensions that the compiler assumes is available.

The compiler may generate an instruction that the hardware cannot execute.

Depending on the instruction and system configuration, the result could be an illegal-instruction exception or another failure.

The reverse situation can also occur: the hardware may implement additional features, but the compiler does not use them because they were not enabled in its target configuration.

### Think of it like this

Imagine a software developer writing a program for a computer.

The developer says:

> My program requires a processor with multiplication support.

But the actual processor was built without that capability.

Changing the compiler setting does not physically add a multiplier to the processor.

Similarly, enabling an extension in the compiler does not add the corresponding hardware to Ibex.

## What determines the actual Ibex configuration?

Ibex is highly configurable.

Its RTL and configuration files determine which supported features are implemented.

For example, the configuration can specify choices related to:
- Supported instruction extensions.
- Multiplier implementation.
- Pipeline structure.
- Branch handling.
- Performance features.
- Protection mechanisms.

The README you shared lists configurations such as `small`, `maxperf`, and `maxperf-pmp-bmfull`.

These configurations differ in the hardware features they enable.

The `ibex_configs.yaml` file in your repository is one of the useful places to examine the supported configurations.

### How do we verify compatibility?

We should establish three things:

**First:** Which Ibex configuration is used by the simulation system?

**Second:** Which instruction-set extensions are enabled in that configuration?

**Third:** Which architecture and ABI options are used when compiling the firmware?

The compiler target should be compatible with the actual hardware.

You can inspect your build commands and the system configuration to determine these details.

One useful command for checking a compiled RISC-V ELF file, if the relevant tool is installed, is:

```bash
riscv32-unknown-elf-objdump -d program.elf
```

The exact tool prefix depends on your installed RISC-V toolchain.

This command disassembles the executable, allowing you to inspect the instructions generated by the compiler.

It does not, by itself, establish which instructions the configured Ibex hardware supports.

### How does this affect our NTT accelerator?

Initially, we should leave the CPU configuration unchanged.

We will compile the accelerator's C driver using the same compatible architecture settings as our existing firmware.

The accelerator's modular multiplication and butterfly operations will be implemented in separate hardware logic.

We do not need to add new CPU instructions to achieve hardware acceleration.

This is one of the reasons memory-mapped I/O is a sensible first approach.

---

# 4. What is the Ibex Demo System, and why should we study it?

You already have the Ibex Simple System running.

So why would we need the Demo System?

The answer is that **the CPU core is only one component of a complete computer system**.

Ibex executes instructions, but those instructions need access to memories, peripherals and other hardware resources.

The Simple System provides a deliberately small environment for simulation.

The Demo System shows how Ibex can be assembled into a more complete system suitable for an FPGA.

You can explore the repository here:

[Ibex Demo System on GitHub](https://github.com/lowRISC/ibex-demo-system)

## 4.1 Simple System versus Demo System

| Feature | Ibex Simple System | Ibex Demo System |
|---|---|---|
| Main purpose | Simple simulation and bare-metal software testing | More complete system integration and FPGA demonstration |
| Processor | Ibex | Ibex |
| Memory | Simple memory setup | More complete system memory integration |
| Peripherals | Basic simulation-oriented peripherals | A broader set of peripherals and system components |
| FPGA deployment | Not its main purpose | An important target |
| Best use for us | Initial development and debugging | Learning system integration and preparing for FPGA deployment |

The Demo System includes integration for components such as memory, UART, GPIO and timers, along with support for FPGA-based development.

The exact components and build targets depend on the repository version and supported platform.

## 4.2 What can we learn from it?

There are three particularly important concepts.

### A. How the CPU is connected to the system

The processor has interfaces for accessing memory and communicating with other components.

The surrounding system connects those interfaces to appropriate memories and peripherals.

We need to understand these connections because our accelerator will be another component in the system.

### B. How peripherals are integrated

Suppose the Demo System already contains a UART peripheral.

The CPU needs a way to:
1. Select the UART's address.
2. Send data to it.
3. Receive data from it.
4. Wait for the transaction to complete.

The system must route the transaction to the correct peripheral.

Your NTT accelerator will need a similar integration, except that it will perform a cryptographic computation rather than transmitting characters.

### C. How the system is deployed on an FPGA

In simulation, the tools can run the design and observe signals.

On an FPGA, the design must be synthesized into hardware resources and satisfy the board's clocking, reset and timing requirements.

The Demo System is useful because it provides an example of the surrounding system infrastructure that makes an Ibex-based design usable on actual hardware.

## 4.3 Should we switch to the Demo System now?

**Not yet.**

We should continue developing on the Simple System until the accelerator's functionality and interface are working.

Later, we can decide whether to integrate the accelerator into the Demo System or build another FPGA-oriented system.

Switching too early would introduce additional complexity unrelated to the NTT itself.

The Demo System is a reference for the next stage, not a prerequisite for the first prototype.

---

# 5. What exactly happens when Ibex executes a store instruction?

Now let's connect all these concepts.

Consider the following C code:

```c
volatile unsigned int *control =
    (volatile unsigned int *)0x40000000;

*control = 1;
```

Assume that we have configured the system so that address `0x40000000` corresponds to the NTT accelerator's control register.

This code tells the processor to write the value `1` to that address.

Let's follow what happens inside the system.

## Step 1: The compiler generates a store instruction

The C compiler translates the assignment into machine instructions.

Conceptually, it needs to:
1. Place the value `1` in a register.
2. Execute a store instruction that writes that value to the specified address.

RISC-V provides store instructions such as `sw`, which stores a 32-bit word.

The actual instruction sequence depends on how the compiler materializes the address.

## Step 2: Ibex executes the store

Ibex executes the generated instructions.

When it reaches the store instruction, the processor's load/store machinery initiates a data transaction.

The transaction contains information such as:
- The target address.
- The data to write.
- The fact that this is a write operation.

At this point, the processor is requesting a write to an address.

**It does not yet know whether that address represents ordinary memory or an accelerator.**

That decision is made by the surrounding system.

## Step 3: The system's data interface carries the request

The processor presents the transaction through its data interface.

The interface uses a request-and-response protocol to coordinate communication between the processor and the connected system.

The exact signals and timing depend on the interface implementation.

Conceptually:

```text
       Ibex CPU
           |
           | Address = 0x40000000
           | Write data = 1
           | Write request
           v
     System data interface
```

The interface carries the request to the surrounding system.

## Step 4: The address decoder identifies the destination

The system contains logic that determines which component is responsible for a particular address.

This logic is called an **address decoder**.

Imagine the system has the following hypothetical address map:

| Address range | Destination |
|---|---|
| `0x00000000`–`0x0000FFFF` | Boot ROM |
| `0x10000000`–`0x1000FFFF` | RAM |
| `0x40000000`–`0x4000001F` | NTT accelerator registers |

These ranges are illustrative. They are not the actual address map of your current Ibex system.

When the decoder receives the address `0x40000000`, it determines that the transaction belongs to the NTT accelerator.

Conceptually:

```text
                    Address
                       |
                       v
               ┌──────────────┐
               │ Address      │
               │ Decoder      │
               └──────┬───────┘
                      |
            0x40000000 belongs to
             the NTT address range
                      |
                      v
               NTT accelerator
```

This is how the system determines which peripheral should receive the request.

## Step 5: The accelerator receives the write

The accelerator contains control registers.

For example:

| Register | Offset | Function |
|---|---:|---|
| `CONTROL` | `0x00` | Start or configure an operation |
| `STATUS` | `0x04` | Report execution status |
| `LENGTH` | `0x08` | Configure transform length |

Suppose the base address is `0x40000000`.

Writing to the base address selects the `CONTROL` register.

The accelerator's register logic receives the write and checks which register is being addressed.

If the design defines writing a `1` to `CONTROL` as a start command, the accelerator can initiate its operation.

```text
Write address: 0x40000000
Write data:    1
        |
        v
  CONTROL register
        |
        v
 Start request accepted
        |
        v
 NTT controller begins
```

This behavior must be explicitly implemented in your RTL. The address and register names alone do not make the accelerator start.

## Step 6: The accelerator performs the NTT

Once the controller accepts the start command, it begins the configured computation.

Depending on your architecture, it may:
- Read coefficients from local memory.
- Retrieve twiddle factors.
- Execute butterfly operations.
- Advance through the transform stages.
- Write results to output storage.

During this time, the processor can either wait or perform other work.

For the first prototype, polling the status register is likely to be the simplest approach.

## Step 7: The processor checks for completion

After starting the operation, the C program might execute:

```c
while ((status_reg & 1U) == 0U) {
    /* Wait until the accelerator finishes */
}
```

Here, `status_reg` represents a pointer to the accelerator's status register.

This code assumes that bit zero indicates completion and that the accelerator clears and sets that bit according to a defined protocol.

Those semantics must be implemented in your design.

Once the operation completes, the processor can read the result.

### The complete flow

```text
 C program
    |
    v
 Compiler generates store instruction
    |
    v
 Ibex executes the instruction
    |
    v
 Processor data interface
    |
    v
 Address decoder
    |
    v
 NTT accelerator control register
    |
    v
 NTT controller starts
    |
    v
 Butterfly operations execute
    |
    v
 STATUS indicates completion
    |
    v
 Ibex reads the output
```

The key point is that **the processor does not need to understand the internal mathematics of the accelerator**.

It only needs to know how to configure it, start it, determine when it has finished, and retrieve the result.

That separation between the CPU and the specialized hardware is one of the main advantages of accelerator-based architectures.

---

## One final distinction to remember

You will encounter three different kinds of registers during this project:

| Register type | Example | Purpose |
|---|---|---|
| CPU general-purpose register | `a0`, `t0` | Holds values used by instructions |
| CPU control/status register | A CSR accessed using `csrrw` or `csrrs` | Controls or reports CPU state |
| Accelerator memory-mapped register | Your NTT `CONTROL` register | Configures and controls the accelerator |

These are different mechanisms.

Your initial NTT accelerator will use the third type: memory-mapped registers.

You do not need to modify the Ibex instruction set or add custom CPU instructions to get started.

---

That's a good stopping point for today. Tomorrow, we can continue from **section 3.3: the modular multiplier and butterfly datapath**, then move on to the actual NTT architecture and the first RTL modules.

For now, the three most important ideas to retain are:

1. **Reuse the existing Ibex system and cryptographic software wherever practical.** Build only the components your project needs.
2. **Compiler architecture flags describe the instructions software may use; the actual Ibex RTL determines what the processor implements.**
3. **A memory-mapped interface allows Ibex to control specialized hardware through ordinary load and store instructions.**

Once these three concepts are clear, the accelerator's architecture becomes much easier to reason about.

## Prompt:
uhm gimme the resources to learn about ml dsa (how it works what it requires and any other imp info maybe even a video about it) also where do i start with the ntt accelerator design gimme its reference too ( any book, pdf or youtube video that'll work)

## Response:
<details><summary>Thought Process</summary>

**Searched 24 websites**

</details>

<details><summary>Thought Process</summary>

Worked for a few seconds

</details>

Yep. Since you're at the **learning/design stage**, I would *not* dump 20 papers on you. There are a few resources that will give you the right foundation, and then we can move directly into RTL.

## 1. ML-DSA — learn these first

### 🥇 Start here: NIST FIPS 204

[NIST FIPS 204 — official ML-DSA standard](turn0search0)

This is the **authoritative reference**. Don't try to read the whole 100+ pages linearly.

For now, understand:

```text
ML-DSA
 │
 ├── Key Generation
 │
 ├── Signing
 │
 └── Verification
        │
        └── Polynomial / Matrix arithmetic
                │
                └── NTT
```

FIPS 204 defines three parameter sets:

- ML-DSA-44
- ML-DSA-65
- ML-DSA-87

and is based on the Module Learning With Errors framework.  ([NIST Publications](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.204.pdf?utm_source=chatgpt.com))

**For your project:** start with **ML-DSA-44**. It gives you the smallest parameter set and therefore a more manageable hardware/software prototype.

---

### 🥈 Much better for actually understanding the algorithm

[CRYSTALS-Dilithium Round 3 Specification — PDF](turn0search62)

This is the predecessor specification from the original Dilithium submission.

Why I want you to read this:

The NIST document tells you **what ML-DSA is required to do**.

The Dilithium specification makes the mathematical structure much easier to understand.

Focus specifically on:

- Polynomial ring
- Module-LWE
- Polynomial multiplication
- NTT
- Inverse NTT
- Montgomery representation/reduction
- Parameters
- How NTT is used in polynomial multiplication

The specification explicitly describes the NTT representation and the relationship

$$ab = NTT^{-1}(NTT(a)\cdot NTT(b))$$

which is exactly the part we're interested in accelerating.  ([PQ Crystals](https://pq-crystals.org/dilithium/data/dilithium-specification-round3.pdf?utm_source=chatgpt.com))

---

### 🥉 Then look at the actual reference implementation

[CRYSTALS-Dilithium reference implementation](https://github.com/pq-crystals/dilithium)

This one is **extremely important for you**.

Don't just read the algorithm description.

Look at:

```text
ref/
 ├── ntt.c
 ├── reduce.c
 ├── poly.c
 ├── polyvec.c
 └── params.h
```

In particular:

**`ntt.c`**

This tells us what the software NTT actually does.

**`reduce.c`**

This tells us how modular reduction is handled.

**`params.h`**

This gives the constants/parameters.

**`poly.c`**

This shows us where the NTT actually appears in polynomial operations.

This repository becomes our **software golden reference**.

Eventually our verification methodology will basically be:

```text
Dilithium reference C
          │
          │ input polynomial
          ▼
      Software NTT
          │
          │ expected output
          ▼
      ┌───────────┐
      │ Compare   │
      │           │
      │ RTL NTT   │
      └───────────┘
```

If every coefficient matches, we know our RTL is behaving correctly for that test.

---

# 2. ML-DSA videos / easier explanations

For the first learning pass, don't start with the NIST document.

Search YouTube for:

**"CRYSTALS Dilithium explained"**

and

**"ML-DSA Dilithium post quantum cryptography explained"**

I'd use a video to get the *big picture*, then use FIPS 204 and the reference implementation for technical details.

One useful current overview is the ML-DSA explanation from DigiCert:

[DigiCert — ML-DSA / Dilithium overview](turn0search9)

And NIST also has presentation material specifically about FIPS 204:

[NIST FIPS 204 presentation — ML-DSA](turn0search61)

That presentation is actually a nice bridge between **"I know what PQC is"** and **"I want to understand ML-DSA technically."**

---

# 3. The NTT side — where I want you to start

Here's the important part.

**Do NOT start by designing the Ibex-connected accelerator.**

First understand and implement:

$$\boxed{\text{NTT algorithm} \rightarrow \text{Butterfly} \rightarrow \text{RTL datapath}}$$

Then:

$$\boxed{\text{NTT datapath} \rightarrow \text{NTT controller}}$$

Then:

$$\boxed{\text{NTT accelerator} \rightarrow \text{Ibex interface}}$$

That order will save us a *lot* of pain.

---

# 4. Your first NTT reference

This is probably the best paper for you to start with:

[High-Performance Hardware Implementation of CRYSTALS-Dilithium — GMU FPGA implementation](turn1search0)

This is particularly valuable because it isn't just theoretical.

They provide:

- Verilog RTL
- Testbenches
- FPGA implementation
- NTT implementation
- Full Dilithium implementation
- KAT verification

Their repository has:

```text
rtl_src/
rtl_tb/
KAT/
dilithium-256/
```

and their NTT work specifically includes an **NTT-2x2 architecture**.  ([GitHub](https://github.com/GMUCERG/Dilithium?utm_source=chatgpt.com))

**This is one of the repositories I would absolutely keep open while designing ours.**

But don't copy it blindly.

Our first accelerator should be **much simpler**.

---

# 5. Best NTT architecture paper for understanding the hardware side

This one is very relevant:

[A Flexible and Parallel Hardware Accelerator for Forward and Inverse NTT — IEEE Access](turn1search6)

It discusses:

- Cooley-Tukey butterfly
- Gentleman-Sande butterfly
- Forward NTT
- Inverse NTT
- FPGA implementation
- Parallelism
- Area/performance trade-offs

This is useful because you'll start seeing that an NTT accelerator isn't just:

> "Put a butterfly in Verilog."

The real hardware-design problems are:

```text
             NTT
              │
      ┌───────┴────────┐
      │                │
 Arithmetic        Data movement
      │                │
 ┌────┴─────┐      ┌───┴────────┐
 │          │      │            │
Mul       Add/Sub  Memory      Addressing
 │          │      │            │
 └────┬─────┘      └────┬───────┘
      │                  │
      └────────┬─────────┘
               ▼
           Controller
```

In practice, **memory access and modular arithmetic are just as important as the butterfly itself.**

---

# 6. A very useful NTT paper specifically for FPGA

[FPGA Acceleration of Number Theoretic Transform — PDF](turn1search47)

This one is useful for understanding the hardware-design methodology.

It discusses things like:

- polynomial degree
- modulus width
- FPGA resources
- BRAM
- parallelism
- pipelining
- data communication between NTT stages

It also explains why you generally don't instantiate a separate butterfly for every operation: that can require too much hardware and I/O bandwidth. Instead, architectures often **reuse/fold** the hardware and process groups of coefficients.  ([NSF Public Access Repository](https://par.nsf.gov/servlets/purl/10339679?utm_source=chatgpt.com))

That's exactly the kind of tradeoff we'll eventually need to make in Vivado.

---

# 7. One paper I want you to keep for later

This is a more advanced/current example:

[High-Speed NTT Accelerator for CRYSTAL-Kyber and CRYSTAL-Dilithium](turn1search3)

It investigates:

- Radix-2 NTT
- Radix-4 NTT
- pipelining
- butterfly architecture
- dedicated DSP usage
- Kyber + Dilithium NTT

Don't start here.

Keep it as a **"what can we eventually achieve?"** reference.

---

# 8. And here's something REALLY relevant to your project

This paper caught my attention because it combines **NTT + RISC-V integration**:

[CRYPHTOR — Memory-Unified NTT-Based Hardware Accelerator for CRYSTALS Algorithms](turn1search4)

It describes an accelerator for Kyber and Dilithium and integrates it with **RISC-V-based SoCs**.

That's very close conceptually to what you're trying to do:

```text
       RISC-V CPU
           │
           │
           ▼
     PQC accelerator
           │
     ┌─────┴──────┐
     │            │
    NTT          INTT
     │            │
     └─────┬──────┘
           │
    Polynomial ops
```

The paper reports FPGA implementations and evaluates the speedup against software running on RISC-V processors.  ([IEEE Xplore](https://ieeexplore.ieee.org/document/10439161/?utm_source=chatgpt.com))

**This is probably one of the most useful research references for the eventual architecture of your project.**

---

# 9. So what should YOU actually read?

Don't try to read all of these simultaneously.

I'd give you this exact order:

### 📚 Learning order

**1. ML-DSA concept**

[NIST ML-DSA presentation](turn0search61)

Spend ~30–45 min.

Understand:

```text
Why PQC?
   ↓
Why lattice?
   ↓
What is ML-DSA?
   ↓
KeyGen / Sign / Verify
   ↓
Where does polynomial arithmetic appear?
   ↓
Where does NTT appear?
```

---

**2. ML-DSA actual specification**

[NIST FIPS 204](turn0search0)

Don't read every line.

Focus on the mathematical operations and parameters.

---

**3. Dilithium specification**

[Dilithium specification PDF](turn0search62)

This is where we start understanding the NTT mathematically.

---

**4. Reference C implementation**

[Dilithium GitHub repository](https://github.com/pq-crystals/dilithium)

Now actually trace:

```text
poly multiplication
       ↓
      NTT
       ↓
coefficient multiplication
       ↓
     INTT
```

---

**5. Hardware implementation**

[GMU Dilithium FPGA implementation](turn1search0)

Now look at how someone translated the mathematical algorithm into:

```text
Verilog
   ↓
Registers
   ↓
Memory
   ↓
Butterfly
   ↓
Controller
   ↓
FPGA
```

---

**6. RISC-V integration**

[CRYPHTOR RISC-V + NTT accelerator paper](turn1search4)

This becomes especially useful when we start integrating our accelerator with Ibex.

---

# 10. Where I want you to start designing

Not tomorrow with a giant `ntt_accelerator.sv`.

Start here:

```text
                  NTT
                   │
                   ▼
           ┌───────────────┐
           │   Butterfly   │
           └───────┬───────┘
                   │
          ┌────────┼────────┐
          ▼        ▼        ▼
       Mod Mul   Mod Add  Mod Sub
          │        │        │
          └────────┼────────┘
                   ▼
              NTT datapath
                   │
                   ▼
             NTT controller
                   │
                   ▼
             Local memory
                   │
                   ▼
         Memory-mapped interface
                   │
                   ▼
                Ibex
```

And the **very first hardware block** should be:

$$\boxed{\text{Modular Multiplication}}$$

alongside simple modular add/subtract.

Then:

$$\boxed{\text{Modular Arithmetic} \rightarrow \text{Butterfly}}$$

Then:

$$\boxed{\text{Butterfly} \rightarrow \text{8-point toy NTT}}$$

Then:

$$\boxed{\text{8-point NTT} \rightarrow \text{256-point ML-DSA NTT}}$$

Then finally:

$$\boxed{\text{ML-DSA NTT} \rightarrow \text{Ibex}}$$

That's the clean engineering path.

---

## One thing I want you to understand before touching RTL

You were absolutely right when you said **"it's similar to FFT."**

The mental model you should carry from FFT is:

```text
FFT                         NTT
────────────────────────────────────────
complex arithmetic          modular arithmetic
floating/complex values     integers mod q
twiddle factors             modular twiddle factors
butterfly                   butterfly
FFT stages                  NTT stages
O(N log N)                  O(N log N)
```

So if you already understand the FFT butterfly and its stage structure, **you have a very useful head start**.

The big things we need to learn are:

**modular arithmetic + NTT-specific twiddle factors + coefficient representation + memory/addressing.**

And those last two are where the ML-DSA-specific complexity enters.

### Your immediate study plan

For now, I would **not touch Vivado or write RTL yet**.

Spend the next session understanding this chain:

$$\boxed{
\text{ML-DSA}
\rightarrow
\text{Polynomial Ring}
\rightarrow
\text{Polynomial Multiplication}
\rightarrow
\text{NTT}
\rightarrow
\text{Butterfly}
\rightarrow
\text{Modular Multiplication}
}$$

Once you can explain that chain yourself, **then we design the RTL**.

And when we do, I'll take you from something as small as:

```text
a = 5
b = 7
q = ...
```

through a single butterfly in SystemVerilog, simulate it, inspect the waveform in GTKWave, and *then* build the 8-point → 256-point accelerator. That's a much better learning path than throwing a huge NTT module at you.

## Prompt:
gimme a project context file for my work (see we've divided the work my main work is to design and implement the ntt accelerator part, my team member 1's work is to understand ibex and how can the rpocessor be implemented on the fpga, also writing other algos in hdl and implementing them, my team mate 2's work is mainly running software simulations (python implementations) of the algos and studying its results at the end we'll integrate the whole system on the fpga and store the results)

## Response:
Absolutely. Since this is meant to be a **project context file** that you can keep alongside your work and use to give ChatGPT the project's structure and responsibilities, I'd make it concise but technically explicit.

:::writing{variant="document" id="58321" title="Minor Project — Project Context & Work Division"}
# Minor Project — Project Context & Work Division

## 1. Project Overview

We are developing a **RISC-V / Ibex-based FPGA system for post-quantum cryptography (PQC)**.

The overall goal is to study, implement, accelerate, and eventually integrate PQC algorithms on an FPGA-based system using the **Ibex RISC-V processor** as the main processor.

A major focus of the project is the **Number Theoretic Transform (NTT)**, which is a computationally intensive operation used in lattice-based PQC algorithms such as ML-DSA.

The final system will combine:

- Ibex RISC-V processor
- FPGA implementation
- PQC algorithms
- Hardware cryptographic accelerators
- Software/reference implementations
- NTT accelerator
- Other hardware modules/algorithms developed by the team
- Results collection and comparison

The final objective is to demonstrate the complete integrated system on an FPGA and evaluate its correctness and performance.

---

# 2. Overall System Concept

The intended high-level architecture is:

```text
                    FPGA SYSTEM
┌──────────────────────────────────────────────────────┐
│                                                      │
│                 Ibex RISC-V Core                    │
│                                                      │
│       Executes firmware / software algorithms        │
│                                                      │
└───────────────────────┬──────────────────────────────┘
                        │
                  System Interface
                        │
          ┌─────────────┼──────────────┐
          │             │              │
          ▼             ▼              ▼
     ┌─────────┐   ┌──────────┐   ┌──────────────┐
     │ Memory  │   │ Other    │   │ NTT          │
     │ / ROM   │   │ Hardware │   │ Accelerator  │
     │         │   │ Modules  │   │              │
     └─────────┘   └──────────┘   └──────────────┘
                                      │
                                      ▼
                              PQC Polynomial
                                  Arithmetic
```

The exact interconnect, memory architecture, peripheral mapping, and FPGA implementation will be determined during the integration phase.

---

# 3. Team Work Division

## Member 1 — Ibex / FPGA / HDL Integration

### Main responsibility

Understand the Ibex RISC-V processor and develop the FPGA-side system around it.

### Tasks

- Study the Ibex architecture and internal functioning.
- Understand:
  - RISC-V ISA
  - Ibex configurations
  - instruction execution
  - memory interface
  - load/store mechanism
  - memory-mapped peripherals
  - interrupts and/or polling where relevant
  - reset and clocking
- Study the Ibex Simple System.
- Study the Ibex Demo System and FPGA-oriented integration.
- Understand how Ibex can be synthesized and implemented on the target FPGA.
- Determine how the processor, memories, peripherals and accelerators should be interconnected.
- Investigate how additional HDL modules can be connected to Ibex.
- Implement other required cryptographic/PQC algorithms or hardware blocks in HDL where assigned.
- Handle FPGA-specific integration and implementation issues.
- Eventually integrate the NTT accelerator and other hardware modules into the complete FPGA system.

### Main output

A functioning Ibex-based FPGA system capable of communicating with the team's hardware accelerators and executing the required firmware.

---

# 4. Member 2 — Software / Python / Algorithm Analysis

### Main responsibility

Develop and run software/reference implementations of the cryptographic algorithms and analyze their behavior and results.

### Tasks

- Study the mathematical structure of the selected PQC algorithms.
- Implement or adapt Python/reference implementations of the algorithms.
- Run software simulations.
- Generate test inputs and test vectors.
- Verify algorithm outputs.
- Analyze:
  - correctness
  - execution behavior
  - intermediate values
  - computational complexity
  - performance
- Produce reference outputs that can later be used to verify HDL implementations.
- Compare software results with hardware simulation results.
- Help establish golden/reference test cases for the hardware modules.
- Analyze final FPGA results once the complete system is integrated.

### Main output

A reliable software/reference model and a set of expected results that can be used to verify the HDL implementations and final FPGA system.

---

# 5. My Main Responsibility — NTT Accelerator

## Primary objective

Design and implement a **hardware NTT accelerator** suitable for integration with the Ibex RISC-V processor and intended to accelerate the polynomial arithmetic used by the selected PQC algorithm(s), particularly ML-DSA.

The NTT accelerator is the main hardware-design contribution of my work.

---

# 6. NTT Accelerator Development Scope

The accelerator should be developed incrementally.

### Phase 1 — Mathematical understanding

Understand:

- Number Theoretic Transform
- Inverse NTT
- Polynomial multiplication
- NTT butterfly
- Twiddle factors
- Modular addition
- Modular subtraction
- Modular multiplication
- Modular reduction
- Montgomery/Barrett reduction where applicable
- NTT-specific coefficient representation

The mathematical/reference implementation must be understood before designing the final RTL.

---

### Phase 2 — Basic RTL arithmetic

Implement and verify individual arithmetic units:

```text
Modular Addition
       │
       ├──►
       │
Modular Subtraction
       │
       ├──►
       │
Modular Multiplication
```

Each unit must have an independent SystemVerilog testbench.

The testbench should compare RTL results against a trusted software/reference calculation.

---

### Phase 3 — NTT Butterfly

Combine the arithmetic units into an NTT butterfly.

Conceptually:

```text
              a
              │
              ├─────────────────────┐
              │                     │
              │                     │
              │              ┌──────▼──────┐
              │              │              │
              │              │ Modular      │
        b ────┼─────────────►│ Multiplication│
              │              │              │
        ω ────┘              └──────┬───────┘
                                     │
                                     ▼
                              t = bω mod q
                                     │
                     ┌───────────────┴───────────────┐
                     │                               │
                     ▼                               ▼
                 a + t mod q                   a - t mod q
                     │                               │
                     ▼                               ▼
                     a'                              b'
```

The exact butterfly formulation must follow the selected PQC algorithm's NTT specification/reference implementation.

---

### Phase 4 — Small NTT prototype

Before implementing the full ML-DSA NTT, implement a small transform such as an 8-point NTT.

Purpose:

- Understand NTT stages.
- Understand butterfly scheduling.
- Understand twiddle-factor storage.
- Understand coefficient memory.
- Develop the controller.
- Verify data movement.
- Debug RTL using simulation and GTKWave.

This is a **development prototype**, not the final ML-DSA transform.

---

### Phase 5 — Full ML-DSA NTT

Implement the NTT required by ML-DSA using the appropriate standardized/reference parameters.

The implementation must account for:

- Transform size
- Modulus
- Twiddle-factor sequence
- Transform ordering
- Modular reduction
- Coefficient representation
- Forward NTT
- Inverse NTT where required

The software/reference implementation will serve as the primary correctness reference.

---

# 7. Proposed NTT Accelerator Architecture

Initial conceptual architecture:

```text
                 Ibex
                   │
                   │ Memory-mapped control
                   │
                   ▼
          ┌─────────────────┐
          │ Accelerator     │
          │ Interface       │
          └────────┬────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ NTT Controller  │
          │                 │
          │ START           │
          │ BUSY            │
          │ DONE            │
          │ ERROR           │
          └────────┬────────┘
                   │
          ┌────────┴─────────┐
          │                  │
          ▼                  ▼
   Coefficient Memory   Twiddle ROM
          │                  │
          └────────┬─────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Butterfly Unit  │
          │                 │
          │ Mod Mul         │
          │ Mod Add         │
          │ Mod Sub         │
          └────────┬────────┘
                   │
                   ▼
             Output Memory
```

The first implementation may use local coefficient memory inside the accelerator.

More sophisticated memory architectures can be investigated later.

---

# 8. Ibex–NTT Interface

The initial accelerator should preferably be connected to Ibex through a **memory-mapped interface**.

The processor should be able to:

1. Configure the accelerator.
2. Provide/load input data.
3. Start the NTT.
4. Check whether the accelerator is busy/done.
5. Retrieve the output.
6. Detect errors if applicable.

Conceptually:

```text
C Firmware
    │
    ▼
Memory-mapped register write
    │
    ▼
Ibex load/store interface
    │
    ▼
Address decoder
    │
    ▼
NTT Accelerator
    │
    ▼
NTT computation
    │
    ▼
DONE
    │
    ▼
Ibex reads results
```

The exact bus protocol and signal-level interface must be determined from the Ibex system version being used.

The initial prototype should avoid custom RISC-V instructions unless there is a strong architectural reason to introduce them.

---

# 9. Verification Strategy

Verification should happen at multiple levels.

### Level 1 — Arithmetic verification

Test:

- Modular addition
- Modular subtraction
- Modular multiplication

### Level 2 — Butterfly verification

Compare hardware butterfly outputs against a software model.

### Level 3 — NTT verification

Compare the complete RTL NTT against the software/reference implementation.

### Level 4 — Ibex integration verification

Run firmware on Ibex that controls the accelerator.

Verify:

- Register accesses
- Start command
- Busy status
- Completion
- Data transfer
- Output correctness

### Level 5 — Complete PQC verification

Run the relevant PQC algorithm using the hardware accelerator.

Compare the final result against the software/reference implementation.

### Level 6 — FPGA verification

Run the integrated system on the FPGA and compare hardware results against known-good software/reference results.

---

# 10. Performance Evaluation

The NTT accelerator should be evaluated against a software implementation running on Ibex.

Important metrics:

### Correctness

Does the accelerator produce the same result as the reference implementation?

### Latency

Measure:

$$\text{NTT latency} = \text{number of clock cycles required}$$

### End-to-end performance

Include:

$$T_{accelerated}
=
T_{data\ transfer}
+
T_{setup}
+
T_{NTT}
+
T_{result\ transfer}$$

### Speedup

$$\text{Speedup}
=
\frac{T_{software}}
{T_{accelerated}}$$

### FPGA resources

Measure:

- LUTs
- Flip-flops
- BRAM
- DSPs
- Maximum clock frequency
- Power, if available/relevant

The goal is not simply maximum speed. The project should study the trade-off between **performance, hardware resources, and interface overhead**.

---

# 11. Important References

### ML-DSA

- NIST FIPS 204 — ML-DSA standard
- CRYSTALS-Dilithium specification
- CRYSTALS-Dilithium reference implementation

### Ibex

- Ibex documentation
- Ibex Simple System
- Ibex Demo System
- RISC-V ISA documentation

### NTT Hardware

- FPGA implementations of NTT
- Hardware implementations of CRYSTALS-Dilithium
- RISC-V + NTT accelerator research
- Papers on NTT butterfly architectures
- Papers on modular multiplication/reduction

These references should be used for different purposes:

```text
NIST / FIPS 204
      │
      ▼
Algorithm specification
      │
      ▼
Dilithium reference implementation
      │
      ▼
Software golden reference
      │
      ▼
NTT mathematical behavior
      │
      ▼
Hardware NTT papers
      │
      ▼
RTL architecture
      │
      ▼
Ibex documentation
      │
      ▼
Processor integration
      │
      ▼
Vivado / FPGA
      │
      ▼
Final system
```

---

# 12. Final Integration

At the end of the project, the three workstreams converge:

```text
                  MEMBER 1
              Ibex + FPGA System
                       │
                       │
                       ▼
                ┌──────────────┐
                │              │
                │     Ibex     │
                │              │
                └──────┬───────┘
                       │
                       │
             ┌─────────┴─────────┐
             │                   │
             ▼                   ▼
       Other HDL blocks    NTT Accelerator
             │                   │
             └─────────┬─────────┘
                       │
                       ▼
                  FPGA SYSTEM
                       │
                       │
                       ▼
                  Final Results


                  MEMBER 2
              Software / Python
                       │
                       ▼
               Reference Results
                       │
                       ▼
              Hardware Validation


                  MY WORK
              NTT Accelerator
                       │
                       ▼
             Hardware Acceleration
                       │
                       ▼
                PQC Algorithm
```

The final integration should allow us to compare:

```text
Software PQC
     vs
Ibex + Software PQC
     vs
Ibex + NTT Hardware Accelerator + PQC
```

and evaluate:

- correctness,
- execution time,
- cycle count,
- speedup,
- FPGA resource utilization,
- and potentially energy/power.

---

# 13. Current Priority

**My primary responsibility is NOT to redesign Ibex or implement the entire PQC system.**

My main responsibility is:

> **Design, implement, verify and integrate an NTT hardware accelerator that can be controlled by the Ibex RISC-V processor and can accelerate the NTT operations required by the selected PQC algorithm.**

The work should therefore proceed in this order:

```text
1. Understand ML-DSA
        ↓
2. Understand its polynomial arithmetic
        ↓
3. Understand NTT mathematically
        ↓
4. Study the software NTT reference
        ↓
5. Design modular arithmetic RTL
        ↓
6. Design butterfly
        ↓
7. Build small NTT prototype
        ↓
8. Implement ML-DSA NTT
        ↓
9. Verify against software
        ↓
10. Design Ibex interface
        ↓
11. Integrate with Ibex
        ↓
12. Benchmark
        ↓
13. Optimize
        ↓
14. Integrate into complete FPGA system
```

The project should prioritize **correctness first, integration second, optimization third**.

The first hardware prototype should be deliberately simple. Once it is verified, more advanced techniques such as parallel butterflies, pipelining, optimized modular reduction, improved memory architecture, DMA/shared memory, or additional PQC acceleration can be investigated.
:::

## Prompt:
make this in a docx form

## Response:
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

doc = Document()

# Margins
for section in doc.sections:
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

styles = doc.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"].font.size = Pt(10.5)

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("Minor Project — Project Context & Work Division")
r.bold = True
r.font.size = Pt(20)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Ibex RISC-V + FPGA + Post-Quantum Cryptography + NTT Accelerator")
r.italic = True
r.font.size = Pt(11)

def heading(text, level=1):
    doc.add_heading(text, level=level)

def bullet(text, level=0):
    style = "List Bullet" if level == 0 else "List Bullet 2"
    doc.add_paragraph(text, style=style)

def numbered(text):
    doc.add_paragraph(text, style="List Number")

def code(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(9)

heading("1. Project Overview", 1)
doc.add_paragraph(
    "We are developing a RISC-V / Ibex-based FPGA system for post-quantum cryptography (PQC). "
    "The overall goal is to study, implement, accelerate, and eventually integrate PQC algorithms "
    "on an FPGA-based system using the Ibex RISC-V processor as the main processor."
)
doc.add_paragraph(
    "A major focus of the project is the Number Theoretic Transform (NTT), which is a computationally "
    "intensive operation used in lattice-based PQC algorithms such as ML-DSA."
)
doc.add_paragraph("The final system will combine:")
for x in [
    "Ibex RISC-V processor",
    "FPGA implementation",
    "PQC algorithms",
    "Hardware cryptographic accelerators",
    "Software/reference implementations",
    "NTT accelerator",
    "Other hardware modules/algorithms developed by the team",
    "Results collection and comparison",
]:
    bullet(x)
doc.add_paragraph(
    "The final objective is to demonstrate the complete integrated system on an FPGA and evaluate its correctness and performance."
)

heading("2. Overall System Concept", 1)
code("""                    FPGA SYSTEM
┌──────────────────────────────────────────────────────┐
│                                                      │
│                 Ibex RISC-V Core                    │
│                                                      │
│       Executes firmware / software algorithms        │
│                                                      │
└───────────────────────┬──────────────────────────────┘
                        │
                  System Interface
                        │
          ┌─────────────┼──────────────┐
          │             │              │
          ▼             ▼              ▼
     ┌─────────┐   ┌──────────┐   ┌──────────────┐
     │ Memory  │   │ Other    │   │ NTT          │
     │ / ROM   │   │ Hardware │   │ Accelerator  │
     │         │   │ Modules  │   │              │
     └─────────┘   └──────────┘   └──────────────┘
                                      │
                                      ▼
                              PQC Polynomial
                                  Arithmetic""")

heading("3. Team Work Division", 1)
heading("Member 1 — Ibex / FPGA / HDL Integration", 2)
doc.add_paragraph("Main responsibility: Understand the Ibex RISC-V processor and develop the FPGA-side system around it.")
doc.add_paragraph("Tasks:")
for x in [
    "Study the Ibex architecture and internal functioning.",
    "Understand RISC-V ISA, Ibex configurations, instruction execution, memory interface, load/store mechanism, memory-mapped peripherals, interrupts and/or polling, reset and clocking.",
    "Study the Ibex Simple System.",
    "Study the Ibex Demo System and FPGA-oriented integration.",
    "Understand how Ibex can be synthesized and implemented on the target FPGA.",
    "Determine how the processor, memories, peripherals and accelerators should be interconnected.",
    "Investigate how additional HDL modules can be connected to Ibex.",
    "Implement other required cryptographic/PQC algorithms or hardware blocks in HDL where assigned.",
    "Handle FPGA-specific integration and implementation issues.",
    "Eventually integrate the NTT accelerator and other hardware modules into the complete FPGA system.",
]:
    bullet(x)
doc.add_paragraph("Main output: A functioning Ibex-based FPGA system capable of communicating with the team's hardware accelerators and executing the required firmware.")

heading("Member 2 — Software / Python / Algorithm Analysis", 2)
doc.add_paragraph("Main responsibility: Develop and run software/reference implementations of the cryptographic algorithms and analyze their behavior and results.")
doc.add_paragraph("Tasks:")
for x in [
    "Study the mathematical structure of the selected PQC algorithms.",
    "Implement or adapt Python/reference implementations of the algorithms.",
    "Run software simulations.",
    "Generate test inputs and test vectors.",
    "Verify algorithm outputs.",
    "Analyze correctness, execution behavior, intermediate values, computational complexity and performance.",
    "Produce reference outputs for verifying HDL implementations.",
    "Compare software results with hardware simulation results.",
    "Establish golden/reference test cases for hardware modules.",
    "Analyze final FPGA results once the complete system is integrated.",
]:
    bullet(x)
doc.add_paragraph("Main output: A reliable software/reference model and expected results for hardware verification and final-system analysis.")

heading("4. My Main Responsibility — NTT Accelerator", 1)
doc.add_paragraph(
    "Primary objective: Design and implement a hardware NTT accelerator suitable for integration with the Ibex RISC-V processor "
    "and intended to accelerate the polynomial arithmetic used by the selected PQC algorithm(s), particularly ML-DSA."
)
doc.add_paragraph(
    "The NTT accelerator is the main hardware-design contribution of my work."
)

heading("5. NTT Accelerator Development Scope", 1)
heading("Phase 1 — Mathematical understanding", 2)
for x in [
    "Number Theoretic Transform",
    "Inverse NTT",
    "Polynomial multiplication",
    "NTT butterfly",
    "Twiddle factors",
    "Modular addition",
    "Modular subtraction",
    "Modular multiplication",
    "Modular reduction",
    "Montgomery/Barrett reduction where applicable",
    "NTT-specific coefficient representation",
]:
    bullet(x)
doc.add_paragraph("The mathematical/reference implementation must be understood before designing the final RTL.")

heading("Phase 2 — Basic RTL arithmetic", 2)
doc.add_paragraph("Implement and verify individual arithmetic units:")
code("""Modular Addition
       │
       ├──►
       │
Modular Subtraction
       │
       ├──►
       │
Modular Multiplication""")
doc.add_paragraph("Each unit should have an independent SystemVerilog testbench and should be compared against a trusted software/reference calculation.")

heading("Phase 3 — NTT Butterfly", 2)
doc.add_paragraph("Combine the arithmetic units into an NTT butterfly. The exact butterfly formulation must follow the selected PQC algorithm's NTT specification/reference implementation.")
code("""              a
              │
              ├─────────────────────┐
              │                     │
              │              ┌──────▼──────┐
              │              │ Modular     │
        b ────┼─────────────►│ Multiplication
              │              │              │
        ω ────┘              └──────┬───────┘
                                     │
                                     ▼
                              t = bω mod q
                                     │
                     ┌───────────────┴───────────────┐
                     │                               │
                     ▼                               ▼
                 a + t mod q                   a - t mod q
                     │                               │
                     ▼                               ▼
                     a'                              b'""")

heading("Phase 4 — Small NTT prototype", 2)
doc.add_paragraph("Before implementing the full ML-DSA NTT, implement a small transform such as an 8-point NTT.")
doc.add_paragraph("Purpose:")
for x in [
    "Understand NTT stages.",
    "Understand butterfly scheduling.",
    "Understand twiddle-factor storage.",
    "Understand coefficient memory.",
    "Develop the controller.",
    "Verify data movement.",
    "Debug RTL using simulation and GTKWave.",
]:
    bullet(x)
doc.add_paragraph("This is a development prototype, not the final ML-DSA transform.")

heading("Phase 5 — Full ML-DSA NTT", 2)
doc.add_paragraph("Implement the NTT required by ML-DSA using the appropriate standardized/reference parameters.")
doc.add_paragraph("The implementation must account for:")
for x in [
    "Transform size",
    "Modulus",
    "Twiddle-factor sequence",
    "Transform ordering",
    "Modular reduction",
    "Coefficient representation",
    "Forward NTT",
    "Inverse NTT where required",
]:
    bullet(x)

heading("6. Proposed NTT Accelerator Architecture", 1)
code("""                 Ibex
                   │
                   │ Memory-mapped control
                   │
                   ▼
          ┌─────────────────┐
          │ Accelerator     │
          │ Interface       │
          └────────┬────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ NTT Controller  │
          │                 │
          │ START           │
          │ BUSY            │
          │ DONE            │
          │ ERROR           │
          └────────┬────────┘
                   │
          ┌────────┴─────────┐
          │                  │
          ▼                  ▼
   Coefficient Memory   Twiddle ROM
          │                  │
          └────────┬─────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Butterfly Unit  │
          │                 │
          │ Mod Mul         │
          │ Mod Add         │
          │ Mod Sub         │
          └────────┬────────┘
                   │
                   ▼
             Output Memory""")

heading("7. Ibex–NTT Interface", 1)
doc.add_paragraph(
    "The initial accelerator should preferably be connected to Ibex through a memory-mapped interface."
)
doc.add_paragraph("The processor should be able to:")
for x in [
    "Configure the accelerator.",
    "Provide/load input data.",
    "Start the NTT.",
    "Check whether the accelerator is busy/done.",
    "Retrieve the output.",
    "Detect errors if applicable.",
]:
    numbered(x)
code("""C Firmware
    │
    ▼
Memory-mapped register write
    │
    ▼
Ibex load/store interface
    │
    ▼
Address decoder
    │
    ▼
NTT Accelerator
    │
    ▼
NTT computation
    │
    ▼
DONE
    │
    ▼
Ibex reads results""")
doc.add_paragraph(
    "The exact bus protocol and signal-level interface must be determined from the Ibex system version being used. "
    "The initial prototype should avoid custom RISC-V instructions unless there is a strong architectural reason to introduce them."
)

heading("8. Verification Strategy", 1)
levels = [
    ("Level 1 — Arithmetic verification", ["Modular addition", "Modular subtraction", "Modular multiplication"]),
    ("Level 2 — Butterfly verification", ["Compare hardware butterfly outputs against a software model."]),
    ("Level 3 — NTT verification", ["Compare the complete RTL NTT against the software/reference implementation."]),
    ("Level 4 — Ibex integration verification", ["Register accesses", "Start command", "Busy status", "Completion", "Data transfer", "Output correctness"]),
    ("Level 5 — Complete PQC verification", ["Run the relevant PQC algorithm using the hardware accelerator.", "Compare final results against the software/reference implementation."]),
    ("Level 6 — FPGA verification", ["Run the integrated system on the FPGA and compare hardware results against known-good software/reference results."]),
]
for h, items in levels:
    heading(h, 2)
    for x in items:
        bullet(x)

heading("9. Performance Evaluation", 1)
doc.add_paragraph("The NTT accelerator should be evaluated against a software implementation running on Ibex.")
for label, text in [
    ("Correctness", "Does the accelerator produce the same result as the reference implementation?"),
    ("Latency", "NTT latency = number of clock cycles required."),
    ("End-to-end performance", "T_accelerated = T_data transfer + T_setup + T_NTT + T_result transfer."),
    ("Speedup", "Speedup = T_software / T_accelerated."),
    ("FPGA resources", "LUTs, Flip-flops, BRAM, DSPs, maximum clock frequency, and power if available/relevant."),
]:
    p = doc.add_paragraph()
    rr = p.add_run(label + ": ")
    rr.bold = True
    p.add_run(text)
doc.add_paragraph(
    "The goal is not simply maximum speed. The project should study the trade-off between performance, hardware resources, and interface overhead."
)

heading("10. Important References", 1)
doc.add_paragraph("ML-DSA")
for x in [
    "NIST FIPS 204 — ML-DSA standard",
    "CRYSTALS-Dilithium specification",
    "CRYSTALS-Dilithium reference implementation",
]:
    bullet(x)
doc.add_paragraph("Ibex")
for x in [
    "Ibex documentation",
    "Ibex Simple System",
    "Ibex Demo System",
    "RISC-V ISA documentation",
]:
    bullet(x)
doc.add_paragraph("NTT Hardware")
for x in [
    "FPGA implementations of NTT",
    "Hardware implementations of CRYSTALS-Dilithium",
    "RISC-V + NTT accelerator research",
    "Papers on NTT butterfly architectures",
    "Papers on modular multiplication/reduction",
]:
    bullet(x)
doc.add_paragraph("Reference flow:")
code("""NIST / FIPS 204
      │
      ▼
Algorithm specification
      │
      ▼
Dilithium reference implementation
      │
      ▼
Software golden reference
      │
      ▼
NTT mathematical behavior
      │
      ▼
Hardware NTT papers
      │
      ▼
RTL architecture
      │
      ▼
Ibex documentation
      │
      ▼
Processor integration
      │
      ▼
Vivado / FPGA
      │
      ▼
Final system""")

heading("11. Final Integration", 1)
code("""                  MEMBER 1
              Ibex + FPGA System
                       │
                       ▼
                ┌──────────────┐
                │     Ibex     │
                └──────┬───────┘
                       │
             ┌─────────┴─────────┐
             │                   │
             ▼                   ▼
       Other HDL blocks    NTT Accelerator
             │                   │
             └─────────┬─────────┘
                       │
                       ▼
                  FPGA SYSTEM
                       │
                       ▼
                  Final Results

                  MEMBER 2
              Software / Python
                       │
                       ▼
               Reference Results
                       │
                       ▼
              Hardware Validation

                  MY WORK
              NTT Accelerator
                       │
                       ▼
             Hardware Acceleration
                       │
                       ▼
                PQC Algorithm""")
doc.add_paragraph("The final integration should allow comparison of:")
for x in [
    "Software PQC",
    "Ibex + Software PQC",
    "Ibex + NTT Hardware Accelerator + PQC",
]:
    bullet(x)
doc.add_paragraph("Evaluate correctness, execution time, cycle count, speedup, FPGA resource utilization, and potentially energy/power.")

heading("12. Current Priority", 1)
doc.add_paragraph(
    "My primary responsibility is NOT to redesign Ibex or implement the entire PQC system. "
    "My main responsibility is to design, implement, verify and integrate an NTT hardware accelerator "
    "that can be controlled by the Ibex RISC-V processor and can accelerate the NTT operations required by the selected PQC algorithm."
)
doc.add_paragraph("Recommended development order:")
steps = [
    "Understand ML-DSA",
    "Understand its polynomial arithmetic",
    "Understand NTT mathematically",
    "Study the software NTT reference",
    "Design modular arithmetic RTL",
    "Design butterfly",
    "Build small NTT prototype",
    "Implement ML-DSA NTT",
    "Verify against software",
    "Design Ibex interface",
    "Integrate with Ibex",
    "Benchmark",
    "Optimize",
    "Integrate into complete FPGA system",
]
for s in steps:
    numbered(s)
doc.add_paragraph(
    "The project should prioritize correctness first, integration second, optimization third. "
    "The first hardware prototype should be deliberately simple. Once verified, more advanced techniques "
    "such as parallel butterflies, pipelining, optimized modular reduction, improved memory architecture, "
    "DMA/shared memory, or additional PQC acceleration can be investigated."
)

# Footer with page numbers
for section in doc.sections:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Minor Project — Ibex + PQC + NTT Accelerator")
    run.font.size = Pt(8)

path = "/mnt/data/Minor_Project_Context_Ibex_NTT_Accelerator.docx"
doc.save(path)
print(path)

/mnt/data/Minor_Project_Context_Ibex_NTT_Accelerator.docx

Done — I’ve converted the project context into a formatted DOCX.

[**Download the Project Context DOCX**](sandbox:/mnt/data/Minor_Project_Context_Ibex_NTT_Accelerator.docx)

## Prompt:
create a .md file

## Response:
import pypandoc

md_text = r"""# Minor Project — Project Context & Work Division

## 1. Project Overview

We are developing a **RISC-V / Ibex-based FPGA system for post-quantum cryptography (PQC)**.

The overall goal is to study, implement, accelerate, and eventually integrate PQC algorithms on an FPGA-based system using the **Ibex RISC-V processor** as the main processor.

A major focus of the project is the **Number Theoretic Transform (NTT)**, which is a computationally intensive operation used in lattice-based PQC algorithms such as ML-DSA.

The final system will combine:

- Ibex RISC-V processor
- FPGA implementation
- PQC algorithms
- Hardware cryptographic accelerators
- Software/reference implementations
- NTT accelerator
- Other hardware modules/algorithms developed by the team
- Results collection and comparison

The final objective is to demonstrate the complete integrated system on an FPGA and evaluate its correctness and performance.

---

## 2. Overall System Concept

```text
                    FPGA SYSTEM
┌──────────────────────────────────────────────────────┐
│                                                      │
│                 Ibex RISC-V Core                    │
│                                                      │
│       Executes firmware / software algorithms        │
│                                                      │
└───────────────────────┬──────────────────────────────┘
                        │
                  System Interface
                        │
          ┌─────────────┼──────────────┐
          │             │              │
          ▼             ▼              ▼
     ┌─────────┐   ┌──────────┐   ┌──────────────┐
     │ Memory  │   │ Other    │   │ NTT          │
     │ / ROM   │   │ Hardware │   │ Accelerator  │
     │         │   │ Modules  │   │              │
     └─────────┘   └──────────┘   └──────────────┘
                                      │
                                      ▼
                              PQC Polynomial
                                  Arithmetic
```

---

## 3. Team Work Division

### Member 1 — Ibex / FPGA / HDL Integration

**Main responsibility:** Understand the Ibex RISC-V processor and develop the FPGA-side system around it.

#### Tasks

- Study the Ibex architecture and internal functioning.
- Understand:
  - RISC-V ISA
  - Ibex configurations
  - instruction execution
  - memory interface
  - load/store mechanism
  - memory-mapped peripherals
  - interrupts and/or polling where relevant
  - reset and clocking
- Study the Ibex Simple System.
- Study the Ibex Demo System and FPGA-oriented integration.
- Understand how Ibex can be synthesized and implemented on the target FPGA.
- Determine how the processor, memories, peripherals and accelerators should be interconnected.
- Investigate how additional HDL modules can be connected to Ibex.
- Implement other required cryptographic/PQC algorithms or hardware blocks in HDL where assigned.
- Handle FPGA-specific integration and implementation issues.
- Eventually integrate the NTT accelerator and other hardware modules into the complete FPGA system.

**Main output:** A functioning Ibex-based FPGA system capable of communicating with the team's hardware accelerators and executing the required firmware.

---

### Member 2 — Software / Python / Algorithm Analysis

**Main responsibility:** Develop and run software/reference implementations of the cryptographic algorithms and analyze their behavior and results.

#### Tasks

- Study the mathematical structure of the selected PQC algorithms.
- Implement or adapt Python/reference implementations of the algorithms.
- Run software simulations.
- Generate test inputs and test vectors.
- Verify algorithm outputs.
- Analyze:
  - correctness
  - execution behavior
  - intermediate values
  - computational complexity
  - performance
- Produce reference outputs that can later be used to verify HDL implementations.
- Compare software results with hardware simulation results.
- Help establish golden/reference test cases for the hardware modules.
- Analyze final FPGA results once the complete system is integrated.

**Main output:** A reliable software/reference model and a set of expected results that can be used to verify the HDL implementations and final FPGA system.

---

## 4. My Main Responsibility — NTT Accelerator

### Primary objective

Design and implement a **hardware NTT accelerator** suitable for integration with the Ibex RISC-V processor and intended to accelerate the polynomial arithmetic used by the selected PQC algorithm(s), particularly ML-DSA.

The NTT accelerator is the main hardware-design contribution of my work.

---

## 5. NTT Accelerator Development Scope

### Phase 1 — Mathematical understanding

Understand:

- Number Theoretic Transform
- Inverse NTT
- Polynomial multiplication
- NTT butterfly
- Twiddle factors
- Modular addition
- Modular subtraction
- Modular multiplication
- Modular reduction
- Montgomery/Barrett reduction where applicable
- NTT-specific coefficient representation

The mathematical/reference implementation must be understood before designing the final RTL.

---

### Phase 2 — Basic RTL arithmetic

Implement and verify individual arithmetic units:

```text
Modular Addition
       │
       ├──►
       │
Modular Subtraction
       │
       ├──►
       │
Modular Multiplication
```

Each unit should have an independent SystemVerilog testbench.

The testbench should compare RTL results against a trusted software/reference calculation.

---

### Phase 3 — NTT Butterfly

Combine the arithmetic units into an NTT butterfly.

Conceptually:

```text
              a
              │
              ├─────────────────────┐
              │                     │
              │              ┌──────▼──────┐
              │              │ Modular     │
        b ────┼─────────────►│ Multiplication
              │              │              │
        ω ────┘              └──────┬───────┘
                                     │
                                     ▼
                              t = bω mod q
                                     │
                     ┌───────────────┴───────────────┐
                     │                               │
                     ▼                               ▼
                 a + t mod q                   a - t mod q
                     │                               │
                     ▼                               ▼
                     a'                              b'
```

The exact butterfly formulation must follow the selected PQC algorithm's NTT specification/reference implementation.

---

### Phase 4 — Small NTT prototype

Before implementing the full ML-DSA NTT, implement a small transform such as an **8-point NTT**.

#### Purpose

- Understand NTT stages.
- Understand butterfly scheduling.
- Understand twiddle-factor storage.
- Understand coefficient memory.
- Develop the controller.
- Verify data movement.
- Debug RTL using simulation and GTKWave.

This is a **development prototype**, not the final ML-DSA transform.

---

### Phase 5 — Full ML-DSA NTT

Implement the NTT required by ML-DSA using the appropriate standardized/reference parameters.

The implementation must account for:

- Transform size
- Modulus
- Twiddle-factor sequence
- Transform ordering
- Modular reduction
- Coefficient representation
- Forward NTT
- Inverse NTT where required

---

## 6. Proposed NTT Accelerator Architecture

```text
                 Ibex
                   │
                   │ Memory-mapped control
                   │
                   ▼
          ┌─────────────────┐
          │ Accelerator     │
          │ Interface       │
          └────────┬────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ NTT Controller  │
          │                 │
          │ START           │
          │ BUSY            │
          │ DONE            │
          │ ERROR           │
          └────────┬────────┘
                   │
          ┌────────┴─────────┐
          │                  │
          ▼                  ▼
   Coefficient Memory   Twiddle ROM
          │                  │
          └────────┬─────────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Butterfly Unit  │
          │                 │
          │ Mod Mul         │
          │ Mod Add         │
          │ Mod Sub         │
          └────────┬────────┘
                   │
                   ▼
             Output Memory
```

The first implementation may use local coefficient memory inside the accelerator.

More sophisticated memory architectures can be investigated later.

---

## 7. Ibex–NTT Interface

The initial accelerator should preferably be connected to Ibex through a **memory-mapped interface**.

The processor should be able to:

1. Configure the accelerator.
2. Provide/load input data.
3. Start the NTT.
4. Check whether the accelerator is busy/done.
5. Retrieve the output.
6. Detect errors if applicable.

Conceptually:

```text
C Firmware
    │
    ▼
Memory-mapped register write
    │
    ▼
Ibex load/store interface
    │
    ▼
Address decoder
    │
    ▼
NTT Accelerator
    │
    ▼
NTT computation
    │
    ▼
DONE
    │
    ▼
Ibex reads results
```

The exact bus protocol and signal-level interface must be determined from the Ibex system version being used.

The initial prototype should avoid custom RISC-V instructions unless there is a strong architectural reason to introduce them.

---

## 8. Verification Strategy

### Level 1 — Arithmetic verification

Test:

- Modular addition
- Modular subtraction
- Modular multiplication

### Level 2 — Butterfly verification

Compare hardware butterfly outputs against a software model.

### Level 3 — NTT verification

Compare the complete RTL NTT against the software/reference implementation.

### Level 4 — Ibex integration verification

Verify:

- Register accesses
- Start command
- Busy status
- Completion
- Data transfer
- Output correctness

### Level 5 — Complete PQC verification

Run the relevant PQC algorithm using the hardware accelerator.

Compare the final result against the software/reference implementation.

### Level 6 — FPGA verification

Run the integrated system on the FPGA and compare hardware results against known-good software/reference results.

---

## 9. Performance Evaluation

The NTT accelerator should be evaluated against a software implementation running on Ibex.

### Correctness

Does the accelerator produce the same result as the reference implementation?

### Latency

Measure:

$$\text{NTT latency} = \text{number of clock cycles required}$$

### End-to-end performance

Include:

$$T_{accelerated}
=
T_{data\ transfer}
+
T_{setup}
+
T_{NTT}
+
T_{result\ transfer}$$

### Speedup

$$\text{Speedup}
=
\frac{T_{software}}
{T_{accelerated}}$$

### FPGA resources

Measure:

- LUTs
- Flip-flops
- BRAM
- DSPs
- Maximum clock frequency
- Power, if available/relevant

The goal is not simply maximum speed. The project should study the trade-off between **performance, hardware resources, and interface overhead**.

---

## 10. Important References

### ML-DSA

- NIST FIPS 204 — ML-DSA standard
- CRYSTALS-Dilithium specification
- CRYSTALS-Dilithium reference implementation

### Ibex

- Ibex documentation
- Ibex Simple System
- Ibex Demo System
- RISC-V ISA documentation

### NTT Hardware

- FPGA implementations of NTT
- Hardware implementations of CRYSTALS-Dilithium
- RISC-V + NTT accelerator research
- Papers on NTT butterfly architectures
- Papers on modular multiplication/reduction

### Reference flow

```text
NIST / FIPS 204
      │
      ▼
Algorithm specification
      │
      ▼
Dilithium reference implementation
      │
      ▼
Software golden reference
      │
      ▼
NTT mathematical behavior
      │
      ▼
Hardware NTT papers
      │
      ▼
RTL architecture
      │
      ▼
Ibex documentation
      │
      ▼
Processor integration
      │
      ▼
Vivado / FPGA
      │
      ▼
Final system
```

---

## 11. Final Integration

At the end of the project, the three workstreams converge:

```text
                  MEMBER 1
              Ibex + FPGA System
                       │
                       ▼
                ┌──────────────┐
                │     Ibex     │
                └──────┬───────┘
                       │
             ┌─────────┴─────────┐
             │                   │
             ▼                   ▼
       Other HDL blocks    NTT Accelerator
             │                   │
             └─────────┬─────────┘
                       │
                       ▼
                  FPGA SYSTEM
                       │
                       ▼
                  Final Results


                  MEMBER 2
              Software / Python
                       │
                       ▼
               Reference Results
                       │
                       ▼
              Hardware Validation


                  MY WORK
              NTT Accelerator
                       │
                       ▼
             Hardware Acceleration
                       │
                       ▼
                PQC Algorithm
```

The final integration should allow comparison of:

```text
Software PQC
     vs
Ibex + Software PQC
     vs
Ibex + NTT Hardware Accelerator + PQC
```

Evaluate:

- correctness
- execution time
- cycle count
- speedup
- FPGA resource utilization
- potentially energy/power

---

## 12. Current Priority

**My primary responsibility is NOT to redesign Ibex or implement the entire PQC system.**

My main responsibility is:

> **Design, implement, verify and integrate an NTT hardware accelerator that can be controlled by the Ibex RISC-V processor and can accelerate the NTT operations required by the selected PQC algorithm.**

### Recommended development order

1. Understand ML-DSA
2. Understand its polynomial arithmetic
3. Understand NTT mathematically
4. Study the software NTT reference
5. Design modular arithmetic RTL
6. Design butterfly
7. Build small NTT prototype
8. Implement ML-DSA NTT
9. Verify against software
10. Design Ibex interface
11. Integrate with Ibex
12. Benchmark
13. Optimize
14. Integrate into complete FPGA system

The project should prioritize:

**Correctness → Integration → Optimization**

The first hardware prototype should be deliberately simple. Once it is verified, more advanced techniques such as parallel butterflies, pipelining, optimized modular reduction, improved memory architecture, DMA/shared memory, or additional PQC acceleration can be investigated.
"""

path = "/mnt/data/Minor_Project_Context_Ibex_NTT_Accelerator.md"
with open(path, "w", encoding="utf-8") as f:
    f.write(md_text)

print(path)

