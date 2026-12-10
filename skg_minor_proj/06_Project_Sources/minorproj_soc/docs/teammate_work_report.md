# QuantaCrypt RISC-V: classical cryptography and storage work report

**Workstream:** Chirag Khanna — Python references, bare-metal C, FPGA algorithm
checks, and team secure-boot/storage integration. **Date:** 6 December 2026.

## 1. Scope and starting point

The submitted synopsis specifies a configurable RISC-V secure-boot chain and
protected external storage. The mid-term evaluation identifies the Arty A7
target, Ibex simulation, a proposed NTT accelerator, and the AES/HMAC storage
approach. The synopsis lists Zynq in its early equipment table; this work uses
the **Arty A7-100T** build in the current team repository. The PDFs describe the
project scope and planned milestones, not proof that this firmware ran.

The repository baseline (`aa52118`) already packages an Ibex minimal SoC, the
ML-DSA-44 baseline and the NTT accelerator. Its bring-up verification is
separate from this component. This work adds `algo_work/` only; it does not
modify those components or add ML-DSA code.

## 2. Delivered

| Algorithm | Educational reference | RV32 C and project use |
| --- | --- | --- |
| [SHA-256](../encryption_algorithms/sha256/README.md) | Explicit padding, schedule, round equations and digest | One-shot and streaming hash for firmware prehash and HMAC |
| [ECDSA P-256](../encryption_algorithms/ecdsa_p256/README.md) | Affine arithmetic and signature verification; optional library-backed host signing demo | Message/digest verification using pinned `p256-m`; classical firmware authentication |
| [AES-128-CTR](../encryption_algorithms/aes128_ctr/README.md) | Field-derived S-box, key expansion, AES rounds and CTR | One-shot encrypt/decrypt with 128-bit big-endian counter, in-place use, partial blocks and wrap rejection |
| [HMAC-SHA-256](../encryption_algorithms/hmac_sha256/README.md) | Key normalization, two SHA-256 calls, full-tag comparison | Streaming/one-shot HMAC and tag verification for authenticated storage |

The C API, byte formats and limits are linked from [the package README](../README.md).
The C implementation uses fixed-size arrays, a small startup-compatible
`memcpy`/`memset` shim and no hosted C library, allocation, OS services, or
private-key operations in the FPGA image. The software crypto code reuses the
team linker script, startup assembly, GPIO and UART map rather than changing
the RTL. A common C self-test is built for both host and Ibex so the tests are
not silently changed between platforms.

## 3. Evidence and reproducibility

| Check | Evidence |
| --- | --- |
| Host Python demos and `make test` | All four demos and all Python test groups pass; C reports PASS for each algorithm and the chained storage check. |
| Independent host comparison (`make test-oracle`) | C and Python match independent library results for 64 SHA-256, 64 HMAC, and 64 AES-CTR cases. Both verify 8 independently signed P-256 digests and reject all 8 modified digests. |
| Standards-based vectors | SHA-256 empty, `abc` and 56-byte message; NIST four-block CTR example; RFC 4231 HMAC cases 1 and 6; RFC 6979 P-256/SHA-256 `sample`. |
| Negative and boundary tests | SHA padding boundaries and chunked updates; wrong HMAC message/tag and long key; AES partial blocks, in-place use and non-destructive overflow rejection; ECDSA altered message/signature and invalid public key. |
| Composition smoke test | Separate AES/MAC keys, authenticate `counter || ciphertext` before decrypting; ciphertext and counter tampering both rejected without releasing plaintext. This fixture has fixed sizes and is not a storage format. |
| Bare-metal firmware | xPack GNU RISC-V GCC 15.2.0 targets `rv32imc_zicsr` with the `ilp32` ABI. The little-endian ELF32 starts at `0x80`; 10,604 initialized bytes fit in the board's 64 KiB RAM with the linker-reserved 4 KiB stack. The MEM file has 16,384 words. |
| Ibex RTL execution (`make simulate`) | **PASS**: all four algorithms, storage tamper rejection, exact UART transcript and `0101` LED result. FuseSoC 2.4.3, Edalize 0.6.8 and Verilator 5.046 used the team's pinned Ibex revision. Completion took 182,700,587 simulated clocks including UART; this is not FPGA timing or a per-algorithm benchmark. |
| Vivado design preparation | FuseSoC setup accepted the crypto `.mem` for the repository's existing `arty_top` synthesis target. Vivado was unavailable here; no crypto bitstream or timing result is claimed. |
| Physical Arty A7-100T | **Pending.** No board UART, LED, timing, or resource result is claimed. |

Run from the repository root:

```sh
make -C algo_work test
make -C algo_work test-oracle
make -C algo_work firmware
make -C algo_work simulate
make -C algo_work bitstream
```

The last three commands require a RISC-V toolchain; setup and tool versions are
in the [README](../README.md). The oracle requires the host `cryptography`
package. Do not infer an FPGA result from a host pass, a compiled ELF or a
successful Vivado project setup. A board pass requires programming the **crypto**
bitstream and capturing its serial output after reset.

The first RTL runs cleared SHA-256, HMAC and AES before hitting a simulation
timeout in the P-256 arithmetic. The verified build uses `-O2` and the vendor's
32×32-to-64-bit multiply path on Ibex RV32MFast. This is a performance change
for public-data verification; it is not a physical side-channel result.

## 4. FPGA session checklist

1. Confirm Arty A7-100T, load the toolchain and Vivado environments, and build
   the crypto bitstream using the README commands. Keep its Git revision and
   synthesis/implementation reports.
2. Program the `.bit`; set UART to 115200 8N1, no flow control; press RESET.
   Check every algorithm line, the storage tamper line, and `ALL CRYPTO TESTS
   PASSED`. Check LED bit pattern `0101`; all four LEDs on is failure/trap.
3. Capture the transcript, exact board, toolchain version, bitstream identifier
   and whether a second reset reproduces the result. If measuring performance,
   time each algorithm separately from UART and report input size, clocks and
   build options; this test is not a throughput benchmark.

## 5. Team integration still to do

**Verified boot:** Choose the container encoding before connecting the crypto
functions. Specify canonical signed metadata, payload bounds, version,
algorithm/profile IDs and key selection. Allow classical-only, post-quantum-only,
or hybrid based on trusted policy. For hybrid, reject if **either** required
verification fails. Reuse the ECDSA digest API when hashing chunks and pass the
correct canonical message and context to the team's ML-DSA verifier. Reject
untrusted downgrade, replay of old firmware where rollback protection applies,
and changes between verification and execution. Define a persistent rollback
counter and root-of-trust key provisioning explicitly. The NTT is an acceleration
step for ML-DSA, not a substitute for signature verification.

**Encrypted QSPI records:** Decide how encryption and MAC keys are established,
how counter ranges are kept unique across resets, and what the authenticated
record bytes are. Bound lengths before allocating or reading; authenticate a
stable copy of metadata/counter/ciphertext before releasing plaintext. Add
negative tests for wrong keys, sector/counter modification, malformed lengths,
valid old records, tag truncation, and interrupted writes.

**Prototype boundary:** No QSPI parser, signed container, key store, rollback
state, physical tamper resistance, algorithm certification or side-channel
assessment is included. All test keys and images are public. Keep the
educational crypto and demonstrator distinct from any production-security claim.
