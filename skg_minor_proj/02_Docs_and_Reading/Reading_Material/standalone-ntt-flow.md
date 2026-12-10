# Standalone NTT accelerator

![Architecture of the original standalone NTT accelerator on the Arty A7-100T](standalone-ntt-architecture.png)

*Figure 1. The host reaches the accelerator over USB-UART. The original FPGA design applies the same butterfly schedule to two independent coefficient lanes.*

## What the accelerator computes

The core performs a 256-point Number Theoretic Transform (NTT) or inverse NTT using arithmetic modulo **8,380,417**, the coefficient modulus used by ML-DSA-44. An input coefficient can be represented as two additive shares, with `a = (share0 + share1) mod q`. The core transforms each share independently and returns two output polynomials. The host can recombine them modulo `q` to check a public test vector.

## From the host to the core

1. **Send the operation over USB-UART.** The Python host client sends binary NTT1 packets. The FPGA's UART RX/TX and packet parser validate each packet, translate register reads and writes to 32-bit MMIO transactions, and send a reply. The board runs this logic from a 25 MHz fabric clock.
2. **Load 256 pairs.** The host first waits for input-ready. An `INPUT_SHARE0` write stages the first share, and the matching `INPUT_SHARE1` write commits the pair. The register wrapper drives the core's ready/valid interface and reports status. The core stores the shares in separate 256-word × 23-bit memories.
3. **Start and select the transform.** After the last pair, `START` latches forward or inverse mode. The FSM generates the coefficient addresses and twiddle index for each stage. The shared factor path supplies the public multiplier factor to both lanes, while each lane reads, computes, and writes back its own coefficients.
4. **Run the butterflies and normalize the inverse.** For a forward butterfly, each lane computes `t = ζ × b` and writes `a + t` and `a − t`. For an inverse butterfly it writes `a + b` and `(−ζ) × (a − b)`. All operations are modulo `q`. Each lane has its own four-stage modular multiplier and modular add/subtract logic. After the inverse stages, the core makes one scaling pass using `256⁻¹ mod q`.
5. **Read 256 output pairs and clear the core.** Completion coincides with the first valid pair. Read share 0 first, then share 1, which consumes that pair and advances the output index. After the last pair the core scrubs both memories. Reset or explicit `ZEROIZE` also starts a scrub. Wait for input-ready before loading another polynomial.

## Verification and scope

The board record reports **eight successful transforms** on the original standalone build. Original RTL regression measured **6,144 forward clocks** and **7,680 inverse clocks** from accepted START to the first valid output. UART transfers, host polling and the post-output scrub add time beyond that interval. [FPGA work record](../NTT_ACCELERATOR_WORK_REPORT.md) · [RTL verification](../../04_Standalone_Tests/NTT_Standalone/docs/VERIFICATION.md)

Separate share memories and arithmetic lanes are an RTL design property. The UART and MMIO front end carries both shares over shared interfaces. Physical resistance to side-channel leakage remains unverified. [Security scope](../../04_Standalone_Tests/NTT_Standalone/docs/SECURITY.md)

The later Ibex prototype uses the BRAM-compatible variant. It keeps the two-lane design and adds synchronous memory reads and output buffering. [BRAM variant](../../06_Project_Sources/minorproj_soc/ntt_accelerator/optimized/README.md)

## Design references

- [Streaming core RTL](../../06_Project_Sources/minorproj_soc/ntt_accelerator/rtl/ntt_accelerator.sv) · [Modular multiplier RTL](../../04_Standalone_Tests/NTT_Standalone/rtl/ntt_modmul.sv) · [FPGA top RTL](../../06_Project_Sources/minorproj_soc/ntt_accelerator/fpga/rtl/ntt_fpga_top.sv)
- [MMIO register map](../../04_Standalone_Tests/NTT_Standalone/docs/MMIO.md) · [NTT1 UART protocol](../../04_Standalone_Tests/NTT_Standalone/docs/FPGA_UART_PROTOCOL.md)
