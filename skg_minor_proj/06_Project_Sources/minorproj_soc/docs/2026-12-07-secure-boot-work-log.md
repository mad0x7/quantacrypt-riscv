# QuantaCrypt-RISC-V: Secure Boot SoC Work Log

**Date:** 7 December 2026  
**Project:** `~/Desktop/minorproj_soc`  
**Scope:** Source review, design decisions, RTL and firmware integration, and functional verification. The Vivado work is intentionally excluded.

## What we accomplished

We turned the existing **Ibex + NTT accelerator prototype** and the teammate’s **four separate cryptography implementations** into one working secure-boot demonstration. On reset, the simulated Ibex starts in trusted boot ROM. It loads a candidate program from a simulated external flash chip, checks its SHA-256 digest, and verifies **both** an ECDSA P-256 signature and an ML-DSA-44 signature. ML-DSA uses the existing NTT hardware. Before launching the program, the ROM also verifies an encrypted storage record with HMAC-SHA-256 and decrypts it with AES-128-CTR. The verified program runs and checks the recovered data itself.

**Result:** Four host crypto test groups passed. The existing NTT and Ibex regressions passed. The new integrated RTL test passed **13 cases: two successful handoffs and eleven expected rejections**. This demonstrates a complete end-to-end boot flow for the project’s demo policy in simulation. It does not establish that the design has been validated on a physical board or qualified for production security.

### Reading guide

| Sections | What you will understand |
| --- | --- |
| 1–2 | What we started with, what was missing, and how we organized and preserved the sources. |
| 3–4 | What hardware changed and why the different algorithms run where they do. |
| 5–7 | How we built the files, what flash contains, and exactly what happens from reset to handoff. |
| 8–10 | How we tested it, what every case means, and how to reproduce or present the result. |
| 11–12 | What the result establishes, what it does not, and where to look next in the source. |

## 1. Reviewed and preserved the starting point

We began with two sources of local project work. `~/Desktop/fpga_preparation` contained the working Ibex and BRAM-based NTT integration, the ML-DSA-44 library, prototype startup and UART code, and the existing test infrastructure. We reviewed its prototype targets, SoC source and memory map, build configuration, firmware driver, and prior simulation evidence. `~/Desktop/Encryption_algo` contained the teammate’s SHA-256, ECDSA P-256, AES-128-CTR, and HMAC-SHA-256 implementations in C and Python. We also checked the [team GitHub algorithm reference at its recorded revision](https://github.com/mad0x7/quantacrypt-riscv/tree/f1886781b98ef2cc62dfa3193139a621d54cb161/algorithms).

The earlier prototype was useful because Ibex already communicated with the NTT accelerator through **memory-mapped I/O (MMIO)**: the CPU reads and writes device registers at fixed addresses. The old Ibex and NTT tests showed that these blocks could compute and communicate. The old prototype could also run ML-DSA demonstrations from its initialized RAM. But that RAM was writable and executable from the start. There was no verified path that read an external image, established who signed it, and prevented execution until the result was accepted. The teammate’s algorithms were not connected to that path either. Simply copying their C files into the folder would not have made a secure-boot SoC.

We kept the original folders intact. The new project contains a separate copy of the sources. The shared SoC RTL can still select the old bring-up behavior with `SECURE_BOOT=0`; the new secure simulation selects `SECURE_BOOT=1`. We reused the Ibex CPU, BRAM NTT datapath, NTT MMIO protocol and driver rather than introducing a second implementation. This made it possible to rerun the older tests in the new project and check that the new work did not break the starting point. Earlier standalone results are background evidence, not results for the new SoC.

## 2. Filled the missing dependencies and organized the project

The teammate package did not include its shared C API, the wipe helper, or the implementation behind its ECDSA wrapper. The public repository supplied matching reference material but did not supply those missing C pieces.

1. We added [`qc_crypto.h`](../encryption_algorithms/include/qc_crypto.h) with the function signatures, SHA and HMAC contexts, and fixed sizes used by all four C algorithms. This gives the host test and the Ibex build the same interface.
2. We added [`wipe.h`](../encryption_algorithms/include/wipe.h), a small helper that writes through a `volatile` pointer. The crypto code uses it where it requests explicit clearing; the boot code also uses it to clear the storage handoff buffer. This is not a guarantee that every temporary value or register is erased.
3. We kept the teammate’s P-256 wrapper and supplied the real [`p256-m` implementation](https://github.com/mpg/p256-m/tree/e1666b82853b24c221e1e24fc125fc84b1e5a989), pinned to `e1666b82853b24c221e1e24fc125fc84b1e5a989`. The teammate’s exact original pin could not be confirmed. We recorded and tested the revision that we actually used, with its upstream license files. The boot firmware links the verification functions it needs; signing stays on the host. There is no make-believe implementation that accepts signatures.
4. We archived one copy of Ibex at commit `af456e25575013668ab56725268126f6b0feca35` and kept its dependency files, notices, and a checksum inventory. The baseline checks this archive instead of requiring the original Ibex Git checkout at a fixed path.
5. We separated maintained sources from generated files and captured test evidence. See [source provenance](sources.md) and the [license notices](../LICENSE) for what came from each upstream project.

| Project directory | Purpose |
| --- | --- |
| `ibex_setup/third_party/ibex/` | Pinned CPU and its source dependencies. |
| `ntt_accelerator/` | Original accelerator, optimized BRAM variant, register interface, and tests. |
| `mldsa44_ibex/mldsa44_ibex/` | Existing ML-DSA-44 library and reference vectors. |
| `soc_prototype/rtl/` and `soc_prototype/sw/` | Shared SoC interconnect and startup, new guard/SPI modules, and preserved UART/NTT driver. |
| `encryption_algorithms/` | The four C implementations, Python references, shared headers, `p256-m`, and host tests. |
| `software/boot/` and `software/payload/` | New trusted loader and the separate program that it verifies and launches. |
| `tools/` and `simulation/` | Host-side firmware/package builders, source assembly for simulation, and testbenches. |
| `build/` and `results/` | `build/` contains regenerable files and the latest runtime logs. `results/` contains recorded evidence from the integration run. |

## 3. Extended the SoC hardware

Ibex is the 32-bit RISC-V CPU. In this configuration it uses the RV32IMC instruction set and sends separate requests for **instruction fetches** and **data accesses**. Distinguishing those two types of access is the key security change: the ROM must be able to load bytes into RAM without giving the CPU permission to run them.

```text
                 Trusted boot ROM: code + public verification keys
                             ^  instructions and data
                             |
     Simulated flash <--> SPI reader <--> Ibex interconnect <--> Ibex CPU
          (data)                              |                    |
                                              |                    +-- Runs boot C code
                                              |                        and verified payload
                                              +-- UART / status LEDs
                                              +-- NTT MMIO bridge --> BRAM NTT
                                              |
                                              +-- Boot guard --> RAM
                                                    |            +-- Candidate image
                                                    |            +-- Record handoff buffer
                                                    |            +-- Scratch and stack
                                                    +-- Controls where fetches and writes may go
```

### 3.1 Boot ROM and memory decoding

The secure configuration of [`ibex_ntt_soc.sv`](../soc_prototype/rtl/ibex_ntt_soc.sv) gives Ibex a 64 KiB **read-only** region at address zero. Reset starts at `0x00000080`, in that region. The ROM contents are loaded from `boot.mem` in simulation. The RAM region moves to `0x20000000` in secure mode. The old prototype mode remains separate and preserves its original RAM map.

The instruction path checks whether a fetch targets the ROM or an allowed part of RAM. The data path separates ROM reads, RAM accesses and MMIO. ROM writes and invalid accesses are rejected instead of silently aliasing another region. The design has no DMA controller that can write around the CPU’s protected RAM path.

| CPU address | Region or register | Why it exists |
| --- | --- | --- |
| `0x00000000–0x0000ffff` | 64 KiB boot ROM | Reset vectors, trusted startup code, crypto code, and provisioned verification keys. |
| `0x20000000–0x2000ffff` | First 64 KiB of RAM | Candidate image staging area; only the accepted image length can become executable. |
| `0x20010000` | Record output in RAM | 32-bit length followed by up to 256 authenticated plaintext bytes. Never an executable region. |
| `0x20011000–0x2003ffff` | Boot work area and stack | Data and stack; not executable. Stack top is `0x20040000`, the end of RAM. |
| `0x80000000` | GPIO | Displays success (`0010`) or reject/failure (`1111`) on the four LED outputs. |
| `0x80001000`, `0x80001004` | UART TX and status | Prints boot stages, rejection reasons, and payload status at 115200 8N1. |
| `0x80002000–0x80002fff` | Existing NTT MMIO window | CPU transfers polynomial coefficients and learns when the accelerator is ready. |
| `0x80003000`, `0x80003004`, `0x80003008` | SPI command, status, result | Requests a read at a flash offset, polls busy, and retrieves four bytes. |
| `0x80004000` | Boot commit/status | Opens one validated RAM range for execution until the next reset. |

CPU addresses in this table are **not** flash offsets. For example, the firmware package starts at flash offset `0x800000`, but the verified payload runs from CPU RAM address `0x20000000`.

### 3.2 Read-only SPI flash path

We added [`spi_flash_read.sv`](../soc_prototype/rtl/spi_flash_read.sv). The firmware writes a 24-bit flash address to the command register. The controller asserts chip select, sends the SPI read opcode `0x03` followed by the address, receives four bytes, and presents them as a 32-bit word. The first byte is placed in the low eight bits. The software copies only as many bytes as it requested, so a final partial word does not write past the requested buffer.

SPI is the serial link to the external storage. The controller uses mode 0, with the clock low when idle. It takes four SoC clock cycles per SPI bit, corresponding to 6.25 MHz with a 25 MHz SoC clock. We added eight startup clock pulses while chip select is deasserted; these are not commands to the flash. Firmware waits for the controller to become ready and uses bounded busy polling. This controller has no erase or program command. The tests supply the flash contents from the host, through a model connected to the serial pins.

### 3.3 One-shot boot guard

We added [`boot_guard.sv`](../soc_prototype/rtl/boot_guard.sv) to enforce the ROM’s decision in hardware. The guard does **not** compute a hash or verify a signature. The ROM does that. The guard restricts what may execute and when:

- **On reset:** no instruction may be fetched from RAM. The CPU starts in ROM even if RAM retained bytes from a previous good run.
- **While loading:** the ROM can write the candidate to RAM as data. Reading or loading those bytes cannot make them executable.
- **At approval:** the ROM writes a full-word image length to the commit register. A valid length is in `4..65536` and a multiple of four. The guard latches the length once.
- **After approval:** only the image range starting at `0x20000000` and ending just before `0x20000000 + length` is executable in RAM. That same range rejects data writes; the rest of RAM stays non-executable. A second write cannot expand the range.
- **At the next reset:** the lock closes and the previous length is discarded, whether or not RAM still contains the old image.

This protects the exact RAM copy that was checked. The CPU does not jump into flash and then execute potentially different bytes from the ones it verified. The boot ROM remains available for exception handling.

## 4. Integrated the cryptography as firmware and hardware

The term “four encryption algorithms” was convenient for discussing the folder, but technically they have different jobs: one is a hash, one is a signature scheme, one is a message authentication code, and only AES-CTR encrypts and decrypts data. All four teammate C implementations run as instructions on Ibex. Their Python versions remain reference implementations for understanding and tests; they are not hardware modules.

| Algorithm | What it does | How we connected it |
| --- | --- | --- |
| [SHA-256](../encryption_algorithms/sha256/README.md) | Compresses input in 512-bit blocks to a fixed 32-byte digest. A change to the input is expected to change the digest. A digest alone does not identify a trusted signer. | Hashes the padded image **after** copying it to RAM. The same SHA implementation supplies ECDSA’s manifest hash and the underlying hash primitive for HMAC. |
| [ECDSA P-256](../encryption_algorithms/ecdsa_p256/README.md) | Uses elliptic-curve arithmetic to check that the provided signature matches the message and the trusted public key. It does not encrypt firmware. | Hashes the 56-byte manifest with SHA-256, then checks the two 32-byte signature scalars using `p256-m`. The public key is the 64-byte `x || y` representation built into ROM. |
| [ML-DSA-44](../mldsa44_ibex/mldsa44_ibex/README.md) | A post-quantum signature scheme using polynomial arithmetic. It is a second, independent authentication requirement. | Verifies the **same 56-byte manifest** with pure ML-DSA and an empty context. The trusted public key is 1,312 bytes and the signature is 2,420 bytes. Only the required polynomial transforms are accelerated. |
| [HMAC-SHA-256](../encryption_algorithms/hmac_sha256/README.md) | Uses a separate key and an inner/outer SHA-256 computation to authenticate data. It detects changes but does not hide the data. | Checks the full 32-byte tag over the storage header and ciphertext, including record identity, sequence, length, and AES counter. If the tag fails, AES is not called. |
| [AES-128-CTR](../encryption_algorithms/aes128_ctr/README.md) | Encrypts successive counter blocks with AES-128 and XORs the resulting stream with the input. The same operation decrypts ciphertext. CTR by itself does not detect tampering. | Decrypts the record only after HMAC succeeds. The input counter is 16 bytes; its increment is big-endian. The C implementation supports a partial last block and rejects counter overflow before writing output. |

### How ML-DSA uses NTT

NTT means **number-theoretic transform**. It is a transform over modular integers, useful for representing a polynomial in a form that makes multiplication easier. It is not a signature scheme and does not decide whether boot succeeds. Our NTT operates on 256 coefficients modulo `8,380,417`, with hardware coefficient buffers and modular arithmetic.

1. The boot code selects NTT dispatch **mode 2**, enabling forward and inverse offload. [`ntt_dispatch.c`](../soc_prototype/sw/ntt_dispatch.c) routes the transform calls to the shared driver. For comparison, the older regression also tests mode 0 (software) and mode 1 (forward offload only).
2. [`board_ntt.c`](../soc_prototype/sw/board_ntt.c) converts input coefficients to the representation the accelerator expects. It writes 256 coefficient pairs to the MMIO registers and starts the requested direction. The second input share is zero in this demo. That is not a claim that the boot verification has side-channel masking.
3. The driver polls the hardware, reads both output streams through the existing bridge, recombines coefficients modulo the field prime, and applies the scaling expected by the ML-DSA software for inverse output. It returns those coefficients to the library. Timeout or protocol failure does not allow a successful boot.
4. The rest of ML-DSA, including parsing, SHAKE hashing, pointwise arithmetic, and the final signature decision, stays in C. A reported `MLDSA OK` is the CPU verifier accepting the signature. The `NTT_STATS` line shows that the hardware-backed path actually ran: `0x9` forward calls and `0x4` inverse calls in the tested valid boot.

## 5. Built two separate RV32 programs and their test data

`make build` runs [`tools/build_secure.py`](../tools/build_secure.py). The build has two different outputs because the **loader** is trusted at reset and the **payload** is the program it must authenticate:

1. **Prepare the test keys.** If their local files do not exist, the host uses OpenSSL to generate a demo P-256 key pair and a demo ML-DSA-44 key pair. It extracts the public verification keys and puts them into the generated `provisioned.h` for the ROM build. The signature private keys are used on the development machine only; they are not embedded in the ROM. The AES and MAC keys are separate, fixed **public demo values**, not real device secrets.
2. **Build the untrusted-until-verified payload.** [`software/payload/link.ld`](../software/payload/link.ld) places its entry at `0x20000000` and checks that the demo has no writable globals. GNU RISC-V GCC generates a bare-metal RV32 ELF, not a Linux program. The build extracts raw bytes and pads them to a multiple of four for the loader. The observed payload binary was **201 bytes before padding** and **204 bytes when hashed and signed via the manifest**.
3. **Build the trusted ROM program.** [`software/boot/link.ld`](../software/boot/link.ld) places vectors and code in ROM; it reserves writable data, scratch, and stack in RAM. Assembly startup from [`start.S`](../soc_prototype/sw/start.S) sets the stack and trap entry, restores initialized data, and clears uninitialized globals before calling C. The boot ELF links the ROM code, four crypto implementations, the P-256 backend, ML-DSA, and the reused UART/NTT driver. The recorded image initialized **25,312 bytes of the 65,536-byte ROM**. The build zero-pads the rest and serializes the words to `boot.mem`.
4. **Create the signed firmware package.** The host hashes the padded payload, includes that digest in a canonical manifest, then signs the manifest twice using OpenSSL. ECDSA signatures produced by OpenSSL are converted from their DER encoding to fixed-width `r || s` for the firmware. The ML-DSA signature is stored as its raw fixed-size byte string. Both signatures authenticate the expected payload digest and the control fields in the manifest.
5. **Create the encrypted record.** The host encrypts a known test string with AES-128-CTR and computes HMAC-SHA-256 over its header and ciphertext, with the separate MAC key. Using OpenSSL for encryption and Python’s standard HMAC implementation on the host gives the Ibex code independently generated input, not data produced only by the same C implementation being tested.
6. **Create valid and rejection fixtures.** The builder outputs a correct flash image, variants with deliberate changes to one part, and authentic signed images with the wrong version or policy. Each file represents the data area beginning at flash offset `0x800000`. Flash contents are padded so that the storage record starts at the fixed relative position for `0x820000`.

`boot.elf` and `payload.elf` retain symbols for debugging. The `.map` files show where the linker placed code and data. `boot.mem` holds the trusted ROM, `flash-slot.bin` is the good flash data image, and `build/firmware/flash/` holds the named test cases. Keep a ROM and its flash data from the **same build**: the ROM trusts the corresponding public keys. The script records hashes of the main artifacts in the [firmware build log](../results/firmware-build.log). A fresh key or signing run can change hashes and small details of the cycle counts without changing the required behavior.

## 6. Defined the exact bytes that are authenticated

### 6.1 Firmware package at flash offset `0x800000`

The **manifest** is a 56-byte description of the image. It does not contain a software entry pointer or a public key from flash. Both signers bind the same manifest, which includes the digest of the entire padded payload. All multi-byte manifest integers are little-endian.

| Offset from package start | Size | Contents |
| --- | ---: | --- |
| `0` | 4 | Magic bytes `QCB1`. |
| `4` | 4 | Format version `1`. |
| `8` | 4 | Profile `3`: require **both** signatures. |
| `12` | 4 | Image version. The ROM rejects anything below `2`. |
| `16` | 4 | Padded image length: `4..65536` bytes, word-aligned. |
| `20` | 4 | Reserved; must be zero. |
| `24` | 32 | SHA-256 digest of the exact padded image. The manifest ends here. |
| `56` | 64 | ECDSA signature of the manifest using SHA-256. The `r` and `s` scalars are big-endian. |
| `120` | 2,420 | Pure ML-DSA-44 signature of the manifest, with empty context. |
| `2540` | Manifest length field’s value | Padded payload bytes, copied to `0x20000000` in RAM. |

Why use both a digest and signatures? The digest checks **whether the copied bytes match the description**. The signatures check **whether the description, including the expected digest, was authorized**. The two roles are not interchangeable. A digest match alone is insufficient to run the payload. The ROM also fixes the allowed profile and minimum version, so flash data cannot choose an easier signing policy or an older version below the ROM floor.

### 6.2 Storage record at flash offset `0x820000`

The header is 36 bytes: `QCR1` magic (4 bytes); four little-endian 32-bit fields for format (`1`), record ID (`1`), a nonzero sequence value, and ciphertext length (`1..256`); then the 16-byte AES counter. The variable-length ciphertext follows immediately. The 32-byte HMAC tag follows at the next four-byte boundary. Alignment padding is not interpreted and is not included in the authenticated data.

```text
record = [ 36-byte header ][ ciphertext ][ alignment padding ][ 32-byte tag ]
HMAC input = header || ciphertext
AES input  = ciphertext, using the counter taken from the authenticated header
```

The ROM checks the record’s bounds and reads the header and ciphertext into a local buffer before using them. It authenticates that exact buffer and only then decrypts into the output buffer; it publishes the output length after decryption succeeds. The order matters: CTR provides secrecy with proper keys and counters, but it does not provide integrity. The HMAC covers the counter and metadata as well as the ciphertext. The demo requires a valid record for boot, so a firmware image with two valid signatures still must not run if storage verification fails.

## 7. Followed the actual boot sequence in code

The main control flow is in [`software/boot/main.c`](../software/boot/main.c). Here is the order that a successful boot follows, with its failure paths:

1. **Reset into ROM.** The hardware lock starts closed. The CPU’s assembly startup sets its machine-mode state and prepares writable memory. The ROM’s C entry clears the entire record handoff buffer, then prints `SECURE BOOT`.
2. **Read the manifest.** The ROM requests the 56 bytes from the flash reader. A read that cannot finish produces `REJECT FLASH`. A bad magic, format version, reserved word, or image length produces `REJECT FORMAT`. Length is checked before using it to copy the image.
3. **Enforce ROM policy.** A profile other than hybrid `3` produces `REJECT POLICY`. A version below the built-in floor produces `REJECT ROLLBACK`. This checks the claimed policy fields before the expensive signature operations; accepted fields must still pass both signatures later.
4. **Load signatures and payload.** The CPU reads the fixed-size signatures and copies the candidate into the first part of RAM. Instruction fetch from that candidate remains forbidden.
5. **Verify the copied bytes.** The CPU computes SHA-256 over that RAM copy, including its padding. On mismatch it prints `REJECT DIGEST`. A match prints `SHA256 OK` and proceeds, but still does not open the lock.
6. **Verify both signatures.** The ECDSA check prints `ECDSA OK` on success or rejects with `ECDSA`. The ML-DSA check uses the NTT accelerator as explained above and prints `MLDSA OK` or rejects with `MLDSA`. After ML-DSA succeeds, the ROM prints the accelerator counters. There is no path where success of only the first signature permits boot.
7. **Authenticate, then decrypt storage.** The ROM reads the record, validates its format and bounds, verifies the full HMAC tag, and decrypts only if authentic. It prints `HMAC AND AES OK` on success. Record parsing, authentication or decryption failure produces `REJECT STORAGE`; the test checks that the plaintext output region is still cleared.
8. **Commit and hand off.** Only after the checks above does the ROM print `HANDOFF` and write the verified length to the hardware commit register. It issues a RISC-V I/O and instruction fence, then transfers control to `0x20000000`. On the verified boot path the demo payload does not return to the ROM.
9. **Prove that the verified program actually runs.** [`software/payload/main.c`](../software/payload/main.c) reads the reported record length and compares every expected plaintext byte with the test string. Only a match produces `PAYLOAD PASS` and LED pattern `0010`. Thus `PAYLOAD PASS` is more than the loader saying “the signatures verified.” It comes from the program that was loaded, authorized, launched, and able to read the recovered data.

When the ROM rejects, it prints the particular reason, uses the error LED pattern `1111`, and stops instead of running the payload. The simulation treats an unexpected stop, an incorrect output, a timeout, or an opened gate during a negative case as failure rather than accepting any printed string containing `PASS`.

## 8. Built and tested in layers

We used native GCC and Python for algorithm tests, Icarus Verilog for standalone RTL benches, GNU RISC-V GCC 14.2 for the actual Ibex firmware, and Verilator 5.032 for the complete SoC. OpenSSL 3.5.5 supplied host signing and encryption. FuseSoC 2.4.3 and Edalize 0.6.8 assemble the source dependencies for simulation; their versions are in [`requirements.txt`](../requirements.txt). We checked that the project-local setup could be installed when the package registry was reachable. We used the existing workstation installation for the recorded main runs.

| Layer | What we ran | Observed result and how to interpret it |
| --- | --- | --- |
| Environment | `make setup` | The pinned tools installed into a project-local Python environment. [Setup log](../results/setup.log) |
| Crypto on the host | `make test-crypto` | Four groups passed. We loaded the compiled C shared library from Python and compared C and the Python references to test vectors and independent results. This catches algorithm issues before connecting the CPU and peripherals. [Crypto log](../results/crypto.log) |
| Boot guard alone | `make test-guard` | The bench checked reset lock, misaligned and oversized lengths, a valid one-shot commit, the exact fetch/write boundary, second-commit rejection, and re-lock. [Guard and NTT log](../results/ntt-guard.log) |
| NTT alone | `make test-ntt` | 12 Python reference tests, modular arithmetic checks, 33 complete standalone RTL transforms, and 17,466 checked MMIO responses passed. Forward/inverse results, protocol and zeroization were checked. [Guard and NTT log](../results/ntt-guard.log) |
| Preserved Ibex/NTT prototype | `make test-baseline` | The bridge bench checked 10,551 responses. The original ML-DSA comparison ran software-only, forward-only, and forward-plus-inverse modes; both boots passed. This verifies that the baseline remained usable. [Build and bridge](../results/baseline-build.log), [baseline simulation](../results/baseline-sim.log) |
| New firmware artifacts | `make build` | The separate ROM and payload cross-compiled and linked within their assigned regions. The builder produced the signed package, encrypted record and rejection inputs. [Firmware build](../results/firmware-build.log) |
| Whole secure SoC | `make sim` | The real Ibex and NTT RTL booted against the pin-level flash model. All 13 expected outcomes passed. A separate short format-rejection run also exercised optional waveform capture. [Case transcript](../results/secure-boot.log), [full RTL log](../results/secure-rtl.log) |

Within the four host crypto groups, we tested the following specific behaviors:

- **SHA-256:** empty input, padding/block boundaries, different sizes and split input updates. We checked results against Python `hashlib`.
- **HMAC:** an RFC 4231 known tag, boundary and long keys, split updates, and rejection of changed messages and tags. We compared against the standard Python `hmac` implementation.
- **AES-CTR:** the NIST four-block known vector, partial blocks, in-place encryption/decryption, agreement with OpenSSL and counter-wrap rejection without changing the output buffer on failure.
- **ECDSA:** acceptance of the RFC 6979 `sample` signature and rejection of a wrong digest, altered or zero signature, and an invalid public point. These test the wrapper and the newly supplied P-256 backend, not merely the ability to compile them. The SoC also independently verifies signatures generated by OpenSSL for the actual manifest.

### What the complete RTL testbench does

[`secure_soc.core`](../secure_soc.core) defines the source graph. [`tools/build_rtl.py`](../tools/build_rtl.py) finds the dependency tool’s generated build directory, places the matching `boot.mem` there, and runs the simulator build with the selected cases. The build directory is generated, not a second manually maintained version of the hardware. [`secure_sim_top.sv`](../simulation/secure_sim_top.sv) chooses secure mode and exposes the simulated flash pins, UART, LEDs, boot lock, and an observation of the record buffer for checking.

[`sim_main.cpp`](../simulation/sim_main.cpp) clocks and resets this RTL. Its flash model decodes the opcode and address from the SPI pins and sends bytes back, just as the firmware expects from storage. The UART receiver reconstructs serial bytes. It does **not** write `PAYLOAD PASS` on behalf of the CPU or use a software shortcut for the NTT. It recognizes an expected UART transcript, LED state, and boot lock state. For every negative case it monitors that execution never unlocks, checks that handoff was not reached, and checks the **entire** 260-byte record output is zero. The testbench reuses the SoC model across resets, so a failure after a good boot exercises clearing stale plaintext as well as rejecting changed data.

## 9. Read every result from the integrated run

The following is the ordered matrix from the saved [full-suite case transcript](../results/secure-boot.log). Each row passed **because it produced the expected behavior**, not because every case booted.

| # | Fixture | What it checks | Observed verdict |
| ---: | --- | --- | --- |
| 1 | `valid.bin` | Correct firmware, both signatures, and an intact encrypted record. | `PAYLOAD PASS` |
| 2 | `storage.bin` | Changed ciphertext; firmware is still correctly signed. Runs after a good boot to check stale data is cleared. | `REJECT STORAGE` |
| 3 | `valid.bin` | Correct boot again on the same simulated SoC after reset and rejection. | `PAYLOAD PASS` |
| 4 | `digest.bin` | Changed byte in the padded payload with the original signed manifest. | `REJECT DIGEST` |
| 5 | `format.bin` | Bad manifest magic. | `REJECT FORMAT` |
| 6 | `length.bin` | Image length outside the allowed RAM staging range. | `REJECT FORMAT` |
| 7 | `ecdsa.bin` | Changed ECDSA signature; the payload hash still matches. | `REJECT ECDSA` |
| 8 | `mldsa.bin` | Changed ML-DSA signature; the payload hash and ECDSA still pass. | `REJECT MLDSA` |
| 9 | `rollback.bin` | Authentic test signatures with image version below the ROM floor. | `REJECT ROLLBACK` |
| 10 | `policy.bin` | Signed manifest requesting a profile other than the ROM’s hybrid policy. | `REJECT POLICY` |
| 11 | `counter.bin` | Changed AES counter in the authenticated record header. | `REJECT STORAGE` |
| 12 | `tag.bin` | Changed HMAC tag, despite a valid firmware image. | `REJECT STORAGE` |
| 13 | `record-length.bin` | Invalid storage length; the ROM does not accept an out-of-bounds record. | `REJECT STORAGE` |

### What the three-case screenshot shows

The later Desktop run selects only `valid storage digest`. That shorter run is saved in the local [`build/sim/run.log`](../build/sim/run.log) until another run replaces it. It does **not** show the full 13-case matrix; use the saved results for that claim.

- The first case prints `SHA256 OK`, `ECDSA OK`, `MLDSA OK`, `NTT_STATS`, `HMAC AND AES OK`, `HANDOFF`, and `PAYLOAD PASS`. This is the complete good boot.
- The second case prints the successful firmware checks and then `REJECT STORAGE`, with no `HANDOFF`. It demonstrates that correctly signed firmware does not bypass the record check.
- The third case prints `REJECT DIGEST` before either signature succeeds or storage is considered. It demonstrates that the executed bytes must match what the manifest binds.
- Each ends with `PASS after … clocks`. The screenshot’s three counts are **68,864,627**, **68,792,511**, and **767,134** simulated clocks. These are counts to the observed test verdict, including startup, I/O, computation and UART. They are not elapsed time on a physical board, a device frequency measurement, or proof of NTT speedup. The separate full run uses a separately built set of artifacts and does not have to report identical counts.

`REJECT` is a firmware decision. `PASS` is the independent testbench saying that this was the right decision. A presentation title that captures both is **“QuantaCrypt Secure Boot SoC — Valid Boot and Tamper Rejection in RTL Simulation.”**

## 10. Reproduce the work without a board

On this workstation, use the existing FuseSoC installation if present:

```bash
cd "$HOME/Desktop/minorproj_soc"
export FUSESOC="$HOME/riscv-project/ibex/.venv311/bin/fusesoc"
make test-crypto test-guard test-ntt
CASES='valid storage digest' make sim
```

On another machine, install the system prerequisites listed in the [root README](../README.md) and use `make setup` instead of the workstation-specific `export FUSESOC=...`. With a working environment, the full suite is:

```bash
make test-baseline
make sim
```

`make test` runs the host tests, guard, NTT, baseline and full secure simulation in one command. A `CASES=...` override selects a subset, so omit it when you want the full 13-case test. The first simulator build may take longer than subsequent runs. `make build` is already a dependency of `make sim`.

For visual inspection of signals, run `CASES=format WAVE=1 make sim`. The short case makes the file easier to inspect in GTKWave. The trace is normally `build/sim/local_quantacrypt_secure_soc_1.0/sim-verilator/secure.fst`. Start with `spi_cs_no`, `spi_sck_o`, `spi_mosi_o`, `spi_miso_i`, `boot_unlocked_o`, `uart_tx_o` and `led_o`. For a format rejection, the flash is read and the UART emits a verdict without the lock opening. A whole boot trace can be much larger. See the [simulation guide](../simulation/README.md) and [presentation checklist](presentation_tests.md).

## 11. What the work proves, and where its limits are

**Verified:** The preserved processor and accelerator are usable together; the new ROM program executes on Ibex; the host-built flash packages interoperate with the Ibex implementations; both signature checks are individually enforced in hybrid mode; the copied image is what runs; and the record is accepted, decrypted, and recovered only on the successful test path. The testbench verified reset lock, rejection, and no plaintext output for the cases listed. This was a source/firmware integration and RTL simulation result, not a physical hardware result.

**Design assumptions and limits:** The demonstration assumes a trusted ROM and trusted hardware configuration. The fixed version floor is not a persistent update counter: it rejects versions below the floor, not every possible replay of an older still-permitted image. The record check authenticates the sequence field but does not store or advance a replay counter. The storage controller is read-only and does not implement a secure write or update protocol. The AES and HMAC demo keys and sample data are not production secrets. The pre-authorized payload runs in machine mode; the guard is not a key vault or a general isolation mechanism. This work does not claim side-channel resistance, fault-injection resistance, or certification.

**Presentation wording:** “We integrated a hybrid secure-boot demo on Ibex and the existing NTT accelerator. The full design passed RTL simulation with two verified handoffs and eleven expected rejections. Algorithm, accelerator, and baseline tests also passed.”

## 12. Where to look when you want to follow the implementation

Start with [`software/boot/main.c`](../software/boot/main.c) to see the checks in order, then follow [`format.h`](../software/boot/format.h) to the memory and flash constants. Read [`ibex_ntt_soc.sv`](../soc_prototype/rtl/ibex_ntt_soc.sv), [`boot_guard.sv`](../soc_prototype/rtl/boot_guard.sv), and [`spi_flash_read.sv`](../soc_prototype/rtl/spi_flash_read.sv) to see how firmware accesses are enforced in hardware. Follow [`board_ntt.c`](../soc_prototype/sw/board_ntt.c) for the CPU-to-accelerator transfer, [`build_secure.py`](../tools/build_secure.py) for the signing and packaging steps, and [`sim_main.cpp`](../simulation/sim_main.cpp) for the test verdicts. Compare those against the [test transcript](../results/secure-boot.log) and [verification report](verification.md). The [architecture document](architecture.md) gives the compact technical reference and the [root README](../README.md) explains how the project is laid out.
