# What the ML-DSA-44 demo program does

This beginner guide follows [examples/demo.c](../examples/demo.c). For the algorithm inside each function, continue to [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md).

As of your 22 November 2026 update, this ML-DSA program has not been tested on your FPGA. Stored host/reference tests and the RISC-V cross-build are described in [VALIDATION.md](VALIDATION.md).

## 1. Purpose

The program demonstrates a digital signature: generate a private/public key pair, sign a message with the private key, and verify it with the public key. It then modifies the message and signature to check that verification rejects them.

ML-DSA is a signature algorithm. Its operation here is authentication and integrity; the message is not encrypted by signing it.

All cryptographic calculations currently run in software, including NTT, inverse NTT, polynomial multiplication, and SHAKE. There are no NTT-accelerator MMIO calls in this demo. Its first FPGA role will be to establish the software baseline for the later accelerated comparison.

## 2. Buffers and fixed test inputs

The program declares these main buffers:

| Buffer | Size | What it holds |
| --- | ---: | --- |
| `pk` | 1,312 bytes | Public verification key |
| `sk` | 2,560 bytes | Expanded private signing key |
| `signature` | 2,420 bytes | Detached signature |
| `seed` | 32 bytes | Key-generation seed |
| `rnd` | 32 bytes | Signing randomness input |
| `message` | Fixed test text | Message to sign |
| `context` | `minor-project` | Context bound into the signature |

The buffers are `static` so they do not add to the signing call's stack. The algorithm still has large temporary working arrays inside its functions.

The seed is filled with byte values 0 through 31. The signing randomness is filled with 0xa0 through 0xbf. They are fixed test values chosen for reproducibility, not secure deployment randomness. This is a call to the supplied-randomness signing API; the fixed input does not make it a call to the separate deterministic-signing API.

The same program can build for the host or for Ibex. Its platform helpers select the appropriate output and cycle-counter behavior.

## 3. Execution in order

### Step A: print the introduction

The demo announces the algorithm, fixed test seed/randomness, and key/signature sizes.

### Step B: generate keys

```c
mldsa44_keypair_from_seed(pk, sk, seed);
```

This derives a public/private key pair from the seed. The public key goes into `pk` and the private key into `sk`. A nonzero return code makes the demo fail.

### Step C: sign the message

```c
mldsa44_sign(signature, &signature_len,
             message, message_len, context, context_len, rnd, sk);
```

This signs the message and context using the private key and supplied randomness. The output signature is stored separately from the message. The demo checks both the return code and the expected signature length.

Internally, signing can try several candidate values before one meets ML-DSA's acceptance bounds. These rejection attempts cause signing latency to vary across inputs/randomness.

### Step D: verify the original signature

```c
mldsa44_verify(signature, signature_len,
               message, message_len, context, context_len, pk);
```

Verification uses the public key. It should accept the original message/signature combination. It does not need the private key.

### Step E: modify the message

The demo flips one bit in `message[0]`, verifies again, and expects rejection. It restores the original message afterward.

### Step F: modify the signature

The demo flips one bit in `signature[0]`, verifies again against the restored message, and expects rejection.

These are basic tampering checks. More extensive malformed-input and reference-vector coverage lives in the test suite. The demo itself does not execute all 115 NIST cases.

### Step G: clear selected buffers and finish

On success, it clears the private-key and seed buffers, prints `ALL TESTS PASSED`, and returns. This is caller-buffer clearing; it does not establish complete clearing of all internal temporary stack memory.

If an earlier check fails, `fail()` prints a `FAIL:` message, clears the private-key buffer, and returns a failure result.

## 4. Expected successful output

The main PASS lines are:

```text
PASS: key generation
PASS: signing
PASS: valid signature accepted
PASS: modified message rejected
PASS: modified signature rejected
ALL TESTS PASSED
```

The Ibex build also prints hexadecimal cycle counts for successful keygen, signing, and verification. Their values must come from the run; there are no established board values yet.

## 5. What the cycle counts include

The demo reads the cycle counter before and after each of the three main cryptographic calls. Printing happens afterward, outside the measured interval. The counter helper handles the RV32 low-word rollover by reading high/low/high.

The intervals include the operation's software work and small call/counter overheads. They do not include fetching real entropy: this demonstration supplies its fixed seed/randomness beforehand. The negative tampering checks do not have separate cycle reports in the current demo.

On the host, the platform's cycle helper returns zero and the Ibex cycle-printing block is disabled. Native PASS output therefore establishes functional behavior, not Ibex timing.

## 6. Why the current board needs a port

The supplied platform layer targets Ibex Simple System:

| Setting | Supplied ML-DSA platform | Current board work record |
| --- | --- | --- |
| RAM base | `0x00100000` | Firmware layout starts at zero, entry `0x80` |
| RAM capacity | Default 1 MiB in linker | 64 KiB |
| Stack reservation | 128 KiB | 4 KiB |
| Output | Simple System register `0x00020000` | UART TX `0x80001000`, busy `0x80001004` |
| Completion | Simple System runtime/halt mechanism | Must match the board's runtime |

The code can reuse the cryptographic library, but startup, memory layout, output, and completion must match the actual SoC. Ordinary console output cannot simply write the old Simple System output address on the board.

The stored build needs 22,505 bytes of code/static data. Signing's individual frame is another 50,720 bytes before nested calls. That exceeds 64 KiB already. See [the project memory guide](../../../PROJECT_LEARNING_GAPS.md) for allocating more CPU RAM from existing FPGA BRAM and checking stack usage.

The source package is currently nested under `mldsa44_ibex/mldsa44_ibex`; previously generated outputs are under the outer `mldsa44_ibex/build`. Check actual paths before following older copied build/load examples. This guide does not claim the existing prebuilt image is ready to program into the current board.

## 7. What changes for the accelerated version?

Keep a selectable software baseline. After the CPU-to-NTT interface works, replace selected polynomial-transform calls with a driver that loads data, starts the NTT, waits, and reads results.

Forward NTT is the simplest first replacement. Signed/lazy software coefficients need canonicalization for the hardware interface. The inverse also needs explicit handling of the Montgomery scaling used by the reference. See the [NTT numerical interface](../../../ntt_accelerator/README.md).

Compare correctness first, then total call latency including conversions, transfers, and control. Compare complete keygen/sign/verify time as well. Only those measurements establish the speedup seen by the application.

## 8. Reading order

1. Read this guide beside [demo.c](../examples/demo.c).
2. Open [the public API header](../include/mldsa44.h) for sizes and return codes.
3. Read [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) for the cryptographic functions.
4. Read [VALIDATION.md](VALIDATION.md) for existing tests and memory results.
5. Read [PROJECT_LEARNING_GAPS.md](../../../PROJECT_LEARNING_GAPS.md) for FPGA resources, BRAM, and latency measurement.
