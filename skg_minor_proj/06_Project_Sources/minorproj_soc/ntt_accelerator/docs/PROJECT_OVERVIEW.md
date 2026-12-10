# ML-DSA NTT accelerator: project description

## Short explanation for a general audience

This project builds a hardware circuit for a repeated mathematical operation
used in post-quantum digital signatures: the Number Theoretic Transform (NTT).
The circuit takes a polynomial with 256 coefficients, computes its forward
or inverse transform, and returns the result. It is written in SystemVerilog
and has a prepared FPGA demonstration for the Digilent Arty A7-100T. A PC can
send inputs over USB-UART and compare every returned coefficient with an
independent software reference.

## Technical description you can reuse

The project implements a 256-point forward and normalized inverse NTT over
the field with modulus `8380417`, using primitive 512th root `1753`. These
parameters are used by ML-DSA polynomial arithmetic. The datapath accepts
two canonical 23-bit additive shares per coefficient and transforms each
share through separate coefficient storage and arithmetic lanes. Each lane
uses a four-stage modular multiplier, with fixed shift/add reduction rather
than general division. A finite-state controller executes the butterflies
on a fixed public schedule, taking 6,144 computation clocks for forward NTT
and 7,680 for inverse NTT including normalization. A generic MMIO wrapper
and a UART bridge provide PC access. Functional correctness and protocol
behavior have been checked with independent Python oracles, a pinned
Dilithium C reference, and SystemVerilog simulations. FPGA synthesis,
timing/resource measurements, and physical board verification remain to be
completed according to the recorded preparation status.

## Purpose and place in the larger project

ML-DSA uses polynomial operations as part of digital signature generation and
verification. The NTT represents a polynomial by its evaluations at selected
field points. That representation supports polynomial multiplication through
pointwise products followed by an inverse transform.

The larger project aims to offload these transforms from an Ibex RISC-V
processor into a hardware peripheral. The present implementation provides
the NTT component and a standalone PC-controlled demonstration. Integrating
it into an Ibex SoC requires a bus adapter, address decoding, firmware, and
correct software arithmetic conventions.

## Mathematical contract

| Property | Value/behavior |
| --- | --- |
| Polynomial size | 256 coefficients |
| Modulus | `q = 8380417` |
| Primitive 512th root | `1753` |
| Coefficient/share range | Unsigned canonical integers `0..8380416` |
| Share relation | `a[i] = (share0[i] + share1[i]) mod q` |
| Forward input order | Natural coefficient order |
| Forward output order | Bit-reversed odd-root evaluation order |
| Inverse normalization | Multiply by `256^-1 mod q = 8347681` |
| Numerical representation | Standard residues |
| Roundtrip | `INTT(NTT(a)) = a` |
| Polynomial ring | `Z_q[X] / (X^256 + 1)` |

The hardware exposes forward and inverse transform commands. Pointwise
multiplication is demonstrated in reference/test compositions; it has no
additional accelerator command. The same transform parameters apply to
ML-DSA-44, ML-DSA-65, and ML-DSA-87.

## Architecture

```text
PC: Python input, UART client, independent reference check
                         |
                 USB-UART connection
                         |
FPGA: UART RX/TX and packet-to-MMIO bridge
                         |
              Generic 32-bit MMIO registers
                         |
         Shared controller and public twiddle ROM
                  /                    \
        Share 0 coefficient       Share 1 coefficient
        storage + arithmetic      storage + arithmetic
                  \                    /
                   Separate output shares
```

The controller and twiddle sequence are public. Each share has its own
coefficient array, operand registers, and modular multiplier state. The core
returns shares separately. The demonstration's ordinary PC/UART/MMIO path
serializes both shares and permits recombination for public test checks.

The core uses READ, ISSUE, and WAIT phases for each butterfly. Forward NTT
uses stage lengths 128 down to 1. Inverse NTT uses lengths 1 up to 128, the
reverse negative-twiddle sequence, and a final normalization pass. Each lane
performs 1,024 butterflies per transform, while both lanes run simultaneously.

## Main implementation files

| File | Responsibility |
| --- | --- |
| [ntt_pkg.sv](../rtl/ntt_pkg.sv) | Canonical modular addition/subtraction and bounded product reduction |
| [ntt_modmul.sv](../rtl/ntt_modmul.sv) | Four-stage pipelined modular multiplication |
| [ntt_twiddle_rom.sv](../rtl/ntt_twiddle_rom.sv) | Generated transform constants |
| [ntt_accelerator.sv](../rtl/ntt_accelerator.sv) | Streaming interface, controller, two share memories, and cleanup |
| [ntt_mmio.sv](../rtl/ntt_mmio.sv) | Register interface and ordered coefficient transfers |
| [ntt_fpga_top.sv](../fpga/rtl/ntt_fpga_top.sv) | Clock/reset, UART wrapper, and LEDs for the board |
| [ntt_uart_bridge.sv](../fpga/rtl/ntt_uart_bridge.sv) | Validated UART packets converted into MMIO requests |
| [ntt_fpga.py](../fpga/host/ntt_fpga.py) | PC transactions and hardware result comparison |
| [reference_model.py](../tools/reference_model.py) | Butterfly models and independent mathematical oracles |
| [ntt_accelerator.h](../sw/ntt_accelerator.h) | Generic C polling driver for future CPU integration |

The FPGA flow targets **Arty A7-100T**, part **xc7a100tcsg324-1**. A real MMCM
and clock buffers derive a 25 MHz target fabric clock from the board's
100 MHz oscillator. Reset releases synchronously after clock lock. Board
pins, electrical standards, and timing exceptions are defined in the XDC.

## One complete operation

1. Reset or ZEROIZE clears transient state and starts a 256-cycle memory scrub.
2. The caller waits for input-ready and loads exactly 256 coefficient pairs.
3. START is accepted after the full input polynomial is loaded; its mode is latched.
4. The controller computes both share transforms and produces a completion pulse.
5. The caller reads 256 output pairs. Valid outputs remain stable under backpressure.
6. Consumed entries are cleared and a complete scrub occurs before the next input.

MMIO stages input share 0, then commits the pair on the share 1 write. Output
share 0 must be read before share 1; the latter read consumes the pair. UART
uses checked fixed-length packets and one outstanding command at a time.

## Verification results

The recorded component checks passed in Icarus Verilog 12.0 and the associated
software tests. They include:

- Twelve reference tests, including a compiled pinned Dilithium C comparison.
- 24 independent forward/inverse vector cases and 33 complete core transforms.
- 17,123 multiplier results and 20,142 modular arithmetic checks in SV.
- 14,514 checked MMIO responses.
- 2,091 UART responses with 2,080 MMIO requests, including forward/inverse
  results checked separately for both lanes and protocol/error recovery.
- Thirteen production-baud UART byte checks and 276 clock/reset test periods.
- Eight offline PC-driver tests.

Tests cover boundary values, nontrivial share inputs, output ordering,
normalization, load gaps, backpressure, error handling, zeroization, and fixed
controller traces. Direct evaluation/interpolation and schoolbook polynomial
multiplication provide checks independent of the butterfly implementation.

The component passes are recorded across separate runs. The earlier failed
clock-test run is retained alongside its corrected passing subset. See
[FPGA_READINESS.md](FPGA_READINESS.md) and the linked machine-readable evidence
for the exact results and provenance.

## Performance and current status

| Metric | Recorded or calculated value |
| --- | --- |
| Forward computation | 6,144 simulated clocks |
| Inverse computation | 7,680 simulated clocks |
| Scrub | 256 clocks |
| Forward at the 25 MHz target | 245.76 us, calculated compute-only time |
| Inverse at the 25 MHz target | 307.20 us, calculated compute-only time |
| FPGA LUT/FF/DSP/BRAM use | Awaiting Vivado implementation results |
| Achieved FPGA clock/timing | Awaiting routed timing results |
| Speedup over Ibex software | Awaiting a matched software/hardware benchmark |
| Physical FPGA coefficient verification | Awaiting successful build/programming and host self-test |

Load, drain, scrub, and PC/USB-UART delays are additional to computation.
The multiplier can accept one input per clock, while the current controller
uses one butterfly per lane every six clocks. The memory structure has
multiple write accesses and asynchronous output reads; actual resource
mapping must be inspected after synthesis.

## Security scope and future integration

The core preserves additive shares, uses a fixed computation schedule for
canonical inputs, and implements deterministic digital zeroization. A secure
deployment also requires fresh cryptographic masks, protected producers and
consumers, implementation/layout inspection, and physical leakage evaluation.
The ordinary UART/MMIO/PC demonstration is intended for public test data.

The next integration steps are the Ibex bus/clock/reset connection, memory
mapping, firmware and ML-DSA call-site changes, complete-system correctness
checks, and measured performance. The upstream Dilithium inverse has an extra
Montgomery factor; software offload must account for it because this hardware
returns standard-domain normalized inverse results.

For implementation learning, follow [START_HERE.md](START_HERE.md) and
[CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md). For exact requirements and limits,
consult [README.md](../README.md), [MMIO.md](MMIO.md), and [SECURITY.md](SECURITY.md).
