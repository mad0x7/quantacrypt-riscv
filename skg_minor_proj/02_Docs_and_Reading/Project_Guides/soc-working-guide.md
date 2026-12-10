# QuantaCrypt secure SoC from power-on to payload

Start with the problem. The board can read a program from external flash, but being readable tells the processor nothing about its author or whether it was changed. QuantaCrypt starts with a small trusted program, checks the candidate before allowing it to run, and checks the encrypted data that the application will use. The valid application is a separate program that confirms it received the right data. [Project objectives](../../01_Reports_and_Presentations/04_Proposal_Synopsis_and_Roadmap/synopsis_final.pdf) · [Implemented architecture](../../06_Project_Sources/minorproj_soc/docs/architecture.md)

[Project map](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md) · [FPGA board](fpga-board.md) · [Ibex](ibex.md) · [NTT architecture](ntt-architecture.md) · [Cryptographic algorithms](cryptographic-algorithms.md) · [Firmware](firmware.md)

## The pieces in plain language

| Term | What it means on this board |
| --- | --- |
| FPGA | A chip whose digital circuit is configured after manufacturing. Vivado’s bitstream sets up the processor, memories, connections and peripherals inside it. |
| Ibex and SoC | Ibex is the RISC-V CPU. The **system-on-chip**, or SoC, is the CPU together with its memory, bus, NTT, flash interface and output devices. |
| Firmware | Machine instructions that Ibex executes. The boot loader and the checked application are distinct firmware programs. |
| Boot ROM | The first memory Ibex reads after reset. It contains the loader and trusted verification information. |
| BRAM | Built-in FPGA memory. The runtime uses it for the candidate program, variables and stack. Other BRAM blocks implement the boot ROM and coefficient banks. |
| External flash | Storage on the board that retains bytes through power-off. The secure loader reads the candidate program and protected record from two flash offsets. |
| Memory-mapped I/O (MMIO) | Addresses that control a peripheral. A CPU store to the UART address sends a character. Stores to the NTT register window hand coefficients and commands to the accelerator. |
| Manifest and signatures | The manifest describes the firmware and includes a digest of its bytes. The signatures authenticate that description using the two keys trusted by the loader. |
| Execution guard | Hardware that keeps candidate RAM from supplying instructions before a valid commit and makes the approved image read-only until reset. |

## Current hardware map

```mermaid
flowchart LR
    Flash["External QSPI flash<br/>Signed QCB1 application and QCR1 record"]
    Host["PC terminal"]
    subgraph FPGA["Arty A7-100T · secure_arty_top · 25 MHz fabric"]
        Clock["100 MHz oscillator<br/>MMCM and synchronized reset"]
        CPU["Ibex RV32IMC<br/>Runs boot loader, then payload"]
        Bus["Instruction and data decode"]
        ROM["64 KiB boot ROM<br/>Loader and trusted keys"]
        Guard["One-shot boot commit<br/>Instruction fetch and write guard"]
        RAM["256 KiB system BRAM<br/>Candidate, record handoff, workspace"]
        SPI["Read-only SPI reader<br/>STARTUPE2 flash-clock path"]
        NTT["Ibex MMIO bridge → two-bank NTT<br/>Forward and inverse transforms"]
        Out["UART TX and GPIO LEDs"]
        Clock --> CPU
        CPU <--> Bus
        Bus --> ROM
        Bus --> Guard
        Guard <--> RAM
        Bus <--> SPI
        Bus <--> NTT
        Bus --> Out
    end
    SPI <--> Flash
    Out -->|"UART text"| Host
```

The diagram describes the December secure configuration, with ROM-resident hybrid policy and a read-only flash data path. The earlier whole-SoC reference illustration shows the system as originally proposed. Its selectable profiles and protected rollback state belong to that proposal. [Earlier architecture image](../presentation_architecture/secure-boot-soc-architecture.png) · [Secure Vivado schematic](../../01_Reports_and_Presentations/05_Technical_Reports_and_References/schematic.pdf) · [Implemented memory and device contract](../../06_Project_Sources/minorproj_soc/docs/architecture.md)

## Before pressing reset

The development machine builds the trusted loader into `boot.mem`, which Vivado uses to initialize the on-chip ROM. The machine separately builds the application, pads it to a whole number of 32-bit words, hashes it, creates the manifest and signs that manifest with both demo signing keys. It also encrypts and authenticates the protected record. The secure bitstream establishes the circuit and trusted ROM. The external data slot supplies the bytes that circuit will later check. They have to come from the matching build. [Firmware build record, §§5–6](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [Board loading and flash layout](fpga-board.md#from-source-to-a-board-run)

## Follow one valid boot

1. **The FPGA starts the circuit.** When booting from its programmed configuration flash, the FPGA first loads the circuit configuration. The secure wrapper uses its 100 MHz board clock to generate a 25 MHz fabric clock. It releases reset after startup, clock lock and synchronization. The guard starts locked, so the CPU has no permission to fetch instructions from the candidate area. [Clock and reset contract](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map)
2. **Ibex executes the loader.** The first instruction at `0x80` comes from the on-chip boot ROM. Startup prepares stack, traps and writable memory. The loader clears the record handoff area every time, so a newly rejected boot cannot leave the previous program’s plaintext looking available. The loader reports `SECURE BOOT` on UART. [Boot startup and sequence, §7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)
3. **The loader reads the candidate’s description.** Ibex asks the SPI reader for bytes from external flash offset `0x800000`. It checks the manifest’s magic, format, reserved field and length, then the required hybrid profile and version floor. The version floor is `2`. These early checks keep malformed or out-of-policy input out of the remainder of the boot path. The signed fields still have to pass authentication. [Firmware manifest](../../06_Project_Sources/minorproj_soc/docs/architecture.md#verified-firmware-format)
4. **The loader stages the program in RAM.** The loader reads the fixed-size signatures and copies the candidate bytes to CPU address `0x20000000`. The CPU can write the candidate into RAM through its data bus. The instruction path is held closed. The loader hashes the exact copy in RAM and compares it with the manifest’s expected SHA-256 digest. A match gives `SHA256 OK`. [Staging and digest, §7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)
5. **The loader checks who authorized those bytes.** It verifies ECDSA P-256 and ML-DSA-44 over the manifest, so the signed data binds the expected hash, version, length and profile. One signature alone is insufficient for this policy. During the ML-DSA calculation the C code sends polynomials to the NTT over MMIO, waits, reads their transformed coefficients, and completes the decision on Ibex. The secure model’s valid case reported 9 forward and 4 inverse NTT calls. [Crypto roles](cryptographic-algorithms.md) · [Secure verification](../../06_Project_Sources/minorproj_soc/docs/verification.md)
6. **The loader checks the data the application needs.** It reads the record at flash offset `0x820000`, bounds-checks the length and verifies HMAC-SHA-256 over the header and encrypted bytes. Once HMAC succeeds, it uses AES-128-CTR to decrypt the record into a handoff area at `0x20010000` and publishes the record length. This gives `HMAC AND AES OK`. [Storage format and order](../../06_Project_Sources/minorproj_soc/docs/architecture.md#authenticated-storage-format)
7. **The loader grants execution to the checked copy.** When all checks pass it prints `HANDOFF`, writes the checked length to the boot-commit register, and executes I/O and instruction fences before jumping to `0x20000000`. The guard now allows instruction fetches from just those approved bytes and prevents stores to them. A fresh reset locks them again. [Guard behavior](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map) · [Handoff sequence, §7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)
8. **The application proves it was launched.** The payload reads the recovered length and compares every expected byte. It prints `PAYLOAD PASS` and sets the success LEDs if the check succeeds. That line comes from the loaded application itself. UART and GPIO give the user a way to see its result. [Payload behavior, §7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)

### Read the successful simulation transcript

```text
SECURE BOOT
SHA256 OK
ECDSA OK
MLDSA OK
NTT_STATS …
HMAC AND AES OK
HANDOFF
PAYLOAD PASS
```

The first seven lines describe the loader’s decisions and offload activity. The last line comes from the released application. The test harness records its own verdict outside this sequence, after checking the observed behavior. [Three-case simulation screenshot](../../05_Images_and_Videos/03_Lab_Photos_and_Shared_Images/WhatsApp%20Image%202026-12-07%20at%2011.53.36%20AM.jpeg) · [Transcript explanation](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md#what-the-three-case-screenshot-shows)

## Follow three ways it rejects

| Deliberate test input | Where the boot stops | Why this tests a distinct behavior |
| --- | --- | --- |
| The payload differs from the bytes described in its manifest. | After hashing the candidate in RAM, the loader prints `REJECT DIGEST`. | It checks the integrity of the bytes that are about to become executable. |
| A well-formed test image carries a version below `2` and was signed by the authorized test signers. | The early policy check prints `REJECT ROLLBACK`. | An older release can be authentic. The version rule is a separate acceptance condition. |
| The firmware checks pass but the protected record has changed. | Storage processing prints `REJECT STORAGE` before handoff. | The record needs its own authentication. A valid application signature says nothing about the record’s bytes. |

For each rejected case the expected visible result is the rejection reason and failure LED pattern `1111`, with no application handoff. In RTL simulation the harness also checks that the guard never opened and that no plaintext was left in the record handoff area. The full matrix includes malformed fields and both separate signature failures. [Full 13-case matrix](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md#9-read-every-result-from-the-integrated-run) · [Guard and system verification](../../06_Project_Sources/minorproj_soc/docs/verification.md)

## Put the stages together

The original Ibex board test showed that the CPU, RAM, GPIO and UART could run a tiny program. The standalone NTT board test showed that the arithmetic and its serial interface could transform real vectors. The next SoC connected those parts so that Ibex could use the accelerator directly. The final SoC added trusted ROM, external flash loading and the guard, then used the existing CPU/NTT path while verifying the application. This is why the original program, prototype benchmark, full secure RTL suite and board boot each answer a different question. [Project progression](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md#how-the-designs-evolved)

The complete secure RTL test matrix passed. Vivado routed the secure design and generated the bitstream. The team later successfully flashed the FPGA and observed a valid-firmware pass. The tampered-image and signed below-floor board results are the remaining physical rejection evidence. The version rule demonstrates a fixed threshold, and the trusted configuration and public demo storage keys define the scope of this prototype. [Vivado work report](../../01_Reports_and_Presentations/01_Project_Reports/QuantaCrypt-SoC-Work-Report-2026-12-07.docx) · [Board status and comparison](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md#board-validation) · [Security assumptions](firmware.md#security-assumptions-and-possible-weaknesses)
