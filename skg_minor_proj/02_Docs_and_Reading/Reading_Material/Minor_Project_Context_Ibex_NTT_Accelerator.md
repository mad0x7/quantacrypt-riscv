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

\[
\text{NTT latency} = \text{number of clock cycles required}
\]

### End-to-end performance

Include:

\[
T_{accelerated}
=
T_{data\ transfer}
+
T_{setup}
+
T_{NTT}
+
T_{result\ transfer}
\]

### Speedup

\[
\text{Speedup}
=
\frac{T_{software}}
{T_{accelerated}}
\]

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
