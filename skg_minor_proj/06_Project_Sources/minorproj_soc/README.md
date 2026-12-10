# QuantaCrypt-RISC-V

QuantaCrypt is an Arty A7-100T SoC that checks firmware from external SPI flash **before executing it**. It also reads one encrypted, authenticated storage record. Ibex runs the boot and crypto code, while the existing BRAM-based number-theoretic transform (NTT) accelerator speeds up polynomial operations inside ML-DSA-44.

## Problem and goals

Firmware in writable flash cannot be trusted just because a processor can read it. This project demonstrates a RISC-V boot chain that rejects malformed, modified, or below-floor firmware and requires both a classical and a post-quantum signature. It also demonstrates why encrypting stored data is not enough: the loader authenticates the stored ciphertext and its metadata before it decrypts or hands the data to the application.

The hardware/software split retains the known Ibex and NTT implementations, uses a small amount of new enforcement hardware, and keeps the four teammate algorithms replaceable at their C interfaces. The independent Python models are for tests and education, not FPGA synthesis.

## How it works

Ibex is a small open-source 32-bit RISC-V core. This design uses **RV32IMC**, machine CSRs, FPGA register file, fast multiplier, and no instruction cache. On reset it fetches from the on-chip boot ROM. The ROM reads the flash through the SoC's memory-mapped SPI controller, bounds-checks and copies the candidate to RAM, verifies the digest and **both** signatures, validates the storage record, and writes a one-shot boot register. That register makes just the verified image range executable and stops writes to it until reset. The CPU then jumps to the image in RAM, not to mutable flash.

```mermaid
flowchart TB
  subgraph Board[Arty A7-100T]
    Clock[100 MHz board input and reset] --> MMCM[25 MHz clock and reset synchronizer]
    subgraph FPGA[Fabric]
      MMCM --> CPU[Ibex RV32IMC]
      CPU <--> Bus[Instruction and data interconnect]
      Bus <--> ROM[64 KiB boot ROM and trusted public keys]
      Bus <--> Guard[Reset-locked execute and write guard]
      Guard <--> RAM[256 KiB RAM: image, record, work, stack]
      Bus <--> NTT[Existing MMIO bridge and BRAM NTT]
      Bus <--> SPI[Read-only SPI controller / STARTUPE2]
      Bus --> Out[UART and GPIO LEDs]
      ROM --- Auth[SHA-256, ECDSA P-256, ML-DSA-44: Ibex firmware]
      ROM --- Storage[HMAC-SHA-256, AES-128-CTR: Ibex firmware]
      Auth -. ML-DSA transforms .-> NTT
    end
    SPI <--> Flash[QSPI flash in single-lane mode: bitstream, signed image, encrypted record]
  end
```

| Algorithm | Role in the integrated build |
| --- | --- |
| [SHA-256](encryption_algorithms/sha256/README.md) | Hash the copied image; also supplies the ECDSA prehash and the HMAC primitive. A hash alone is not authentication. |
| [ECDSA P-256](encryption_algorithms/ecdsa_p256/README.md) | Verify a classical signature over the manifest with the ROM's public key, using `p256-m`. |
| [ML-DSA-44](mldsa44_ibex/mldsa44_ibex/README.md) | Verify a post-quantum signature over the same manifest, using the existing forward/inverse NTT driver. |
| [HMAC-SHA-256](encryption_algorithms/hmac_sha256/README.md) | Verify the full tag over record metadata, counter, and ciphertext using a separate MAC key. |
| [AES-128-CTR](encryption_algorithms/aes128_ctr/README.md) | Decrypt a record only after its HMAC passes. CTR provides confidentiality, not integrity. |

The [architecture and formats](docs/architecture.md) document the memory map, the bus, both flash formats, and the trust boundary.

## Project layout

```text
minorproj_soc/
├── README.md, LICENSE, Makefile, requirements.txt
├── docs/                     Architecture, upstream provenance and verification
├── ibex_setup/               Pinned Ibex source and preserved standalone bring-up
│   └── third_party/ibex/     One archived upstream tree including FuseSoC dependencies
├── soc_prototype/            Shared interconnect and startup, preserved prototype tests
│   ├── rtl/                  SoC, bridge, boot guard, SPI, and clock/reset
│   └── sw/                   RAM startup, UART and NTT driver/dispatch
├── ntt_accelerator/          Shared NTT IP, BRAM variant, drivers and regressions
├── mldsa44_ibex/             ML-DSA-44 library, upstream notices and ACVP vectors
├── encryption_algorithms/   Four C implementations and Python references, host tests
├── software/                Secure boot ROM and separate signed demo payload
├── simulation/              RTL harness, pin-level flash model, and guard testbench
├── vivado/                  Arty top, flash XDC, GUI project, route/bitstream scripts
├── tools/                   ROM and fixture builder, FuseSoC export and runner
├── results/                 Verification evidence from the integration run
├── secure_soc.core          Final SoC build graph
└── build/                   Generated locally: ELFs, init file, fixtures, sim, Vivado
```

## Setup and build

Use Linux or WSL in a path **without spaces**. Install Python 3.10+ with `venv`/`pip`, GNU Make, native GCC/G++ with C++17 support, GNU coreutils, and a GNU RISC-V cross compiler with **RV32IMC ILP32 multilib**. Use OpenSSL **3.5+** with ML-DSA-44 enabled (`openssl list -signature-algorithms`). Use Verilator, Icarus Verilog and `vvp` for the RTL tests; GTKWave is optional. For FPGA builds, have Vivado with Artix-7 support and a license that permits it to launch. The board and USB cable are needed only for hardware validation.

From the project root:

```sh
make setup                             # installs Python build dependencies into .venv
make build                             # produces build/firmware/boot.mem and flash-slot.bin
make test-crypto                       # native C vs. standards vectors and Python/OpenSSL
make sim                               # full boot and rejection matrix, no FPGA needed
make test                              # adds boot guard, standalone NTT and baseline SoC
```

If FuseSoC and Edalize are already installed together, skip `make setup` and run `make sim FUSESOC=/path/to/fusesoc`. `RISCV_PREFIX` selects the compiler family for `make build` (defaults to `riscv64-unknown-elf-`). The preserved baseline locates `riscv32-unknown-elf-gcc` or `riscv64-unknown-elf-gcc` on `PATH`. `make -B build` regenerates all demo artifacts; keep the ROM and data from the same build together. Programmer inputs, generated private **test** keys, logs and intermediate build products are not source files. Do not use the demo key material in another project.

## Expected simulation results

The valid fixture prints `SHA256 OK`, `ECDSA OK`, `MLDSA OK`, forward/inverse `NTT_STATS`, `HMAC AND AES OK`, `HANDOFF`, and `CORRECT FIRMWARE Booted`. The payload checks the decrypted record itself. UART reports the image version from the manifest and the ROM minimum before deciding whether to load and hash the payload. An older image ends with `ROLLBACK detected. Firmware rejected`; a digest mismatch ends with `Manipulated firmware rejected`. Rejected fixtures stay locked and publish no plaintext. The bench checks reset using the same retained RAM. See the [simulation guide](simulation/README.md) for case selection and waveform capture, and the [verification report](docs/verification.md) for recorded results.

## Vivado GUI and board

To check the four classical algorithms on Ibex without secure boot or a flash
write, use the [standalone FPGA self-test](encryption_algorithms/README.md#standalone-fpga-self-test).

Create an empty RTL project for `xc7a100tcsg324-1` in Vivado. In the Vivado Tcl Console enter `source {/home/shaunak08/Desktop/minorproj_soc/vivado/add_sources.tcl}` to use the preprepared source list and ROM. The design top is **`secure_arty_top`**, not the older `prototype_arty_top`. Open Elaborated Design, run synthesis and implementation, and check the RAM, clocks, timing and DRC reports before Generate Bitstream. `make vivado-files` regenerates the input inventory, `make vivado-project` is an optional project creator, and `make bitstream` checks timing before writing a `.bit`.

The [Vivado and FPGA guide](vivado/README.md) explains the project setup, what to inspect at each step, how to combine a routed bitstream with `flash-slot.bin`, and how to test programming, reset, UART and LEDs on the board.

## Status and limitations

The secure-boot demonstration passes RTL simulation. The December 8, 2026 Vivado GUI build also met routed timing at 25 MHz, generated a bitstream, and ran three cases on the Arty A7-100T: valid boot, modified-payload rejection, and rollback rejection. See the [December 8 work log](docs/README-2026-12-08-secure-boot.md) for the firmware changes, actual board captures, FPGA reports, and replay steps. For the presentation, see the [test checklist](docs/presentation_tests.md).

The design assumes the FPGA configuration and ROM are trusted. The fixed version floor is not a persistent update counter. Storage uses public demo keys and one predefined record read from flash; there is no replay-safe writer, secure provisioning, production key vault, or privilege isolation for the verified M-mode program. The flash model is not a board timing or power-up model. Future work includes bitstream trust/protection, board characterization, key rotation, persistent anti-rollback and replay-safe secure updates. See the [trust boundary](docs/architecture.md#trust-boundary).

The [project comparison and future scope](docs/project-comparison-and-future-scope.md) separates our measured gains from differences in design scope and outlines how to validate the next milestones.

## References and acknowledgements

The design builds on lowRISC Ibex, the team's BRAM NTT/ML-DSA prototype, Chirag Khanna's algorithm work, and Manuel Pégourié-Gonnard's `p256-m`. See [sources and standards](docs/sources.md), [the upstream team repository](https://github.com/mad0x7/quantacrypt-riscv), and the [license notices](LICENSE).
