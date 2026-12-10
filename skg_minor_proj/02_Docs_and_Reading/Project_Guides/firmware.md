# QuantaCrypt firmware, memory and verification

The final design runs two separately built bare-metal RISC-V programs. The **boot loader** starts from trusted ROM and decides whether the candidate may run. The **demo payload** arrives as signed data in flash and executes from RAM after approval. Earlier firmware brought up the CPU and measured ML-DSA operation modes from initialized RAM. That progression matters when identifying which build a result belongs to. [Bring-up firmware](../../06_Project_Sources/fpga_preparation/ibex_setup/sw/main.c) · [Prototype firmware](../../06_Project_Sources/fpga_preparation/soc_prototype/sw/demo_main.c) · [December build and boot, §§5–7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)

[Project map](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md) · [Full SoC walkthrough](soc-working-guide.md) · [Crypto algorithms](cryptographic-algorithms.md) · [FPGA board procedure](fpga-board.md)

## What we built

| Program or host component | Contents and responsibility |
| --- | --- |
| Initial bring-up image | Startup assembly, linker map, RAM and GPIO tests, UART output and LED activity. The generated memory image initializes RAM when its FPGA configuration is loaded. |
| Ibex + NTT prototype images | A board runtime and register driver, independent transform self-test, ML-DSA-44 reference and offload modes, a matched comparison, and selected known-answer/error-probe programs. |
| Trusted ROM loader | Startup and trap handling, flash reader, manifest/record parsing, policy checks, four C crypto implementations, ML-DSA-44 verification with the NTT driver, trusted verification keys, and the handoff sequence. The documented build initialized **25,312 bytes** of the 64 KiB ROM. |
| Demo payload | A separate RV32 executable with entry at `0x20000000`. It checks the recovered record length and plaintext, then reports success through UART and GPIO. Its documented raw program was **201 bytes**, padded to **204 bytes** for the package. |
| Host builder and test fixtures | Cross-compiles and links the two programs, emits the ROM initialization, signs canonical firmware metadata with the two demo signing keys, makes the encrypted/authenticated record and prepares positive and negative test data. Signing private keys stay with the build machine. |

[Minimal project and build](../../06_Project_Sources/fpga_preparation/ibex_setup/README.md) · [Prototype image descriptions](../../06_Project_Sources/fpga_preparation/soc_prototype/README.md) · [Loader and payload build record, §5](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [Exact Desktop build, §2.3](../../01_Reports_and_Presentations/01_Project_Reports/QuantaCrypt-SoC-Work-Report-2026-12-07.docx)

The **ELF** and link map identify program sections and entry points. The **`boot.mem`** file initializes ROM when Vivado builds the **`secure_arty_top.bit`** configuration. The matching **`flash-slot.bin`** contains the signed firmware package and protected record that the loader reads later. The intended combined programming image places that slot and the configuration at their assigned flash offsets. Verification depends on pairing a slot with the ROM whose keys it was built for. [Artifact identities and flash plan, §§10–11](../../01_Reports_and_Presentations/01_Project_Reports/QuantaCrypt-SoC-Work-Report-2026-12-07.docx)

## Where the bytes live

| Memory | Address or offset | What the firmware uses it for |
| --- | --- | --- |
| On-chip boot ROM, 64 KiB | CPU addresses `0x00000000–0x0000ffff`. Reset starts at `0x80`. | Stores trusted reset, trap and loader code and the configured verification material. Its CPU mapping is read-only. The FPGA memory blocks that implement it are initialized by the configuration. |
| On-chip system BRAM, 256 KiB | CPU addresses `0x20000000–0x2003ffff`. | First 64 KiB stages the candidate. The guard allows the loader to write there and initially blocks execution. The approved bytes become executable and write-protected after commit. |
| Record handoff and scratch within system BRAM | Record handoff at `0x20010000`. Scratch and stack at `0x20011000–0x2003ffff`. | The handoff starts with a 4-byte length followed by up to 256 plaintext bytes. The loader clears the whole 260-byte area at boot and publishes the length last. Scratch and stack stay non-executable. |
| Two coefficient BRAM banks | Accessed through the NTT’s MMIO register window at `0x80002000`. | Hold intermediate coefficients for both transform shares. The CPU driver exchanges words through registers. The core scrubs its banks before reuse. |
| External nonvolatile QSPI flash | Intended configuration at flash offset `0x000000`, firmware package at `0x800000`, protected record at `0x820000`. | Holds bytes through power-off. ROM draws four-byte reads through the FPGA’s read-only SPI peripheral. These offsets belong to the flash chip. The CPU uses SPI MMIO at `0x80003000` and polls its status register to get those bytes. |

The December memory report accounts for 64 BRAM tiles for system RAM, 16 for the ROM and two for the NTT, totaling 82 of 135. **ROM** describes the read-only CPU interface for those bytes. **BRAM** describes the physical memory resources implementing the ROM and other memories inside the FPGA. [Secure memory map](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map) · [BRAM breakdown, §8](../../01_Reports_and_Presentations/01_Project_Reports/QuantaCrypt-SoC-Work-Report-2026-12-07.docx)

## What we authenticate

- The firmware slot starts with a 56-byte `QCB1` manifest. It defines format `1`, mandatory hybrid profile `3`, image version, bounded word-aligned length, zero reserved field and SHA-256 of the full padded image. The rest is a fixed-width ECDSA signature, a pure ML-DSA-44 signature and the image bytes. Both signatures bind the same manifest. The loader gets its public keys and entry address from the trusted configuration. [Exact offsets and encoding](../../06_Project_Sources/minorproj_soc/docs/architecture.md#verified-firmware-format)
- A `QCR1` record has a 36-byte header with format, ID, sequence, ciphertext length and AES counter, followed by ciphertext and the aligned 32-byte HMAC tag. The MAC covers the header and ciphertext. Verification uses the bounded RAM copy, then AES decrypts the same ciphertext. The demo requires this authenticated record before it can hand off to the payload. [Exact record layout](../../06_Project_Sources/minorproj_soc/docs/architecture.md#authenticated-storage-format) · [Crypto guides](cryptographic-algorithms.md)

## How the loader verifies before execution

1. At reset, the guard is locked. The loader’s assembly initializes its runtime. C clears the old record handoff area, then reads the manifest. Structural checks check the allowed lengths before they are used for staging or record handling.
2. It checks the declared profile and compares the declared version to the ROM floor of **2**. An in-policy field must still be authenticated by the two signatures before it can lead to handoff.
3. It copies the application into the first part of RAM and hashes the **exact staged padded bytes**. This keeps the approved bytes tied to the digest that actually matches. It checks ECDSA P-256 and ML-DSA-44 against the trusted public keys. The code and its expected digest are linked by the signed manifest.
4. It validates the bounded record, authenticates its header and ciphertext, decrypts after verification and publishes the plaintext length.
5. Only then does the loader perform a one-shot full-word commit at `0x80004000` with the verified length, issue the I/O and instruction fences, and transfer control to the fixed RAM entry. The hardware checks the commit range and protects that range against writes. Reset removes permission, including when RAM retains its contents. The separate payload proves handoff by comparing the recovered record and printing `PAYLOAD PASS`.

[Boot sequence and reject paths, §7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [Hardware guard contract](../../06_Project_Sources/minorproj_soc/docs/architecture.md#hardware-and-address-map)

## Verification evidence

| Check | What the evidence establishes |
| --- | --- |
| Firmware build and format | Cross-compiled loader and payload fit their assigned regions. Host crypto tests use standards vectors and independently generated data. |
| Guard and execution control | RTL tests exercise invalid commit lengths, single commit, exact instruction/data boundaries, write protection and reset re-lock. |
| Full boot with real CPU RTL and modeled flash | The harness decodes UART, observes LEDs and watches gate and record state. The 13-case matrix includes two successful handoffs and 11 expected rejections. Every rejected simulated boot left the gate closed and the 260-byte record area zero. |
| Tampering and rollback | The altered-payload fixture reached `REJECT DIGEST`. Separate cases rejected ECDSA and ML-DSA signature changes. The intentionally signed old-version fixture reached `REJECT ROLLBACK`. This tests a fixed ROM minimum. |
| Physical acceptance | The team has successfully flashed and tested valid firmware. Physical results for the tampered firmware and signed below-floor cases are pending in the shared record. |

[Secure verification](../../06_Project_Sources/minorproj_soc/docs/verification.md) · [Detailed test matrix, §9](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [Board status](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md#board-validation)

## Security assumptions and possible weaknesses

| Surface | What the demo provides and where the trust boundary sits |
| --- | --- |
| Configuration and ROM integrity | The trust chain starts with an authentic FPGA configuration and the loader it installs. The firmware signatures cover the application manifest. Authentication of the configuration itself would require a separate configuration trust mechanism. |
| Signing and storage keys | The two verification public keys are part of the ROM image. Valid signatures authorize what the release process signed. The demo’s AES and HMAC keys are public test material. Deployed confidentiality and authentication would need securely provisioned keys and managed signing infrastructure. |
| Firmware rollback | The ROM rejects version numbers below 2. The threshold is fixed for the build, so a still-permitted, authenticated older release can satisfy the policy. Persistent anti-rollback would require protected monotonic state that advances with accepted updates. |
| Record replay and CTR counters | The HMAC binds the sequence number and initial counter. The reader checks a nonzero sequence and keeps no remembered high-water value, so a previously authentic record can still be valid. Production CTR needs unique counter ranges under each AES key. |
| Trusted payload and runtime privileges | The verified program runs in machine mode. The guard limits execution and writes around the image, while trusted software can still access the resources exposed to it. The design has no independent application sandbox or protected key vault. |
| Parsing and availability | Fixed fields and bounded lengths reduce the parsing surface. Bad format, read failure and damaged data take a fail-closed path. Losing the required record can keep even correctly signed firmware from booting. Recovery/update policy is a separate design question. |
| Physical faults and leakage | Reset behavior and BRAM command timing were exercised in RTL and routed DRC. The share datapaths and those regressions provide functional evidence. Physical leakage, fault tolerance, and board-wide timing or power qualification need their own evidence to support such claims. |

[Secure architecture trust boundary](../../06_Project_Sources/minorproj_soc/docs/architecture.md#trust-boundary) · [Work-log limits, §11](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [NTT security scope](../../04_Standalone_Tests/NTT_Standalone/docs/SECURITY.md)

For the source walkthrough, use `tools/build_secure.py` for packaging, `software/boot/format.h` and `software/boot/main.c` for policy and bounds, `boot_guard.sv` and `spi_flash_read.sv` for enforcement and input, `software/payload/main.c` for the end check and `simulation/sim_main.cpp` for the test assertions. The December work log locates these files in the teammate’s integrated tree. [Secure source reading order, §12](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)
