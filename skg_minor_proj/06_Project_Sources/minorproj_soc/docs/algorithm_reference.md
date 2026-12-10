# Cryptographic Algorithms Used in the QuantaCrypt RISC-V Project

**Project:** QuantaCrypt RISC-V --- secure boot and protected external
storage\
**Workstream:** Python reference implementations, bare-metal RV32 C
implementations, FPGA algorithm checks, and team integration\
**Date:** 6 December 2026

------------------------------------------------------------------------

## 1. Why do we need cryptographic algorithms in this project?

Our project is based on a RISC-V system using the Ibex processor. Its
goal is to build a secure-boot chain and support protected data storage
in external QSPI flash. The system must be able to answer two different
security questions:

1.  **Can the processor trust the firmware it is about to execute?**
2.  **Can the system trust data that it reads back from external flash,
    and can that data be kept confidential?**

These are different requirements, so one algorithm cannot do everything.

-   **Firmware authenticity** is provided by a digital signature. The
    boot process checks a signature using a trusted public key before
    accepting firmware.
-   **Data integrity and authenticity for stored records** are provided
    by a keyed message authentication code (MAC). The system checks the
    tag before using stored data.
-   **Data confidentiality** is provided by encryption. It prevents
    someone who only has access to the stored ciphertext from directly
    reading the plaintext.
-   **Hashing** provides a fixed-size digest of data. It is a building
    block for digital signatures and MACs, but a plain hash by itself
    does not authenticate data.

### 1.1 Where the algorithms fit

  -------------------------------------------------------------------------
  Algorithm               Main function           Role in this project
  ----------------------- ----------------------- -------------------------
  SHA-256                 Hashing                 Creates a 256-bit digest
                                                  of firmware or other
                                                  data; also forms the hash
                                                  primitive used by
                                                  HMAC-SHA-256.

  ECDSA P-256             Digital signature       Classical
                          verification            firmware-authentication
                                                  option: Ibex verifies
                                                  firmware using a trusted
                                                  public key.

  HMAC-SHA-256            Message authentication  Authenticates encrypted
                                                  QSPI records so modified
                                                  data is rejected before
                                                  use.

  AES-128-CTR             Symmetric encryption    Encrypts and decrypts
                                                  data stored in external
                                                  flash, providing
                                                  confidentiality.
  -------------------------------------------------------------------------

The project also has a post-quantum signature workstream based on
**ML-DSA-44**. ECDSA P-256 is the classical signature profile; it is not
a replacement for ML-DSA-44. In a hybrid boot policy, both required
signature checks must pass. The NTT accelerator is intended to
accelerate ML-DSA-related computation; it does not replace signature
verification.

### 1.2 Two separate security paths

**Firmware secure-boot path**

1.  The trusted build host signs the firmware's canonical bytes.
2.  The firmware image and signature are made available to the boot
    process.
3.  Ibex uses a trusted public key to verify the signature.
4.  The boot process accepts the image only if the required verification
    policy succeeds.

SHA-256 supplies the digest for the classical ECDSA P-256 profile.
ML-DSA-44 has its own verification interface and internal hashing
requirements; SHA-256 must not be substituted for ML-DSA's SHAKE/Keccak
processing.

**External-flash storage path**

1.  Data is encrypted using AES-128-CTR.
2.  The system stores the ciphertext, initial counter, and authenticated
    metadata in QSPI.
3.  HMAC-SHA-256 authenticates the relevant record fields, including the
    counter and ciphertext.
4.  When reading, the system checks the HMAC tag first.
5.  Only after successful authentication may the system decrypt and
    release the plaintext.

This is an **encrypt-then-MAC** design. The AES encryption key and HMAC
key must be independent. Encryption alone does not detect tampering, and
a MAC alone does not hide the data.

------------------------------------------------------------------------

## 2. SHA-256 --- Hashing and digest generation

### 2.1 What SHA-256 does

SHA-256 takes an input byte string of any supported length and produces
a fixed-size **256-bit (32-byte) digest**.

It is deterministic: the same input always produces the same digest. It
is also keyless. SHA-256 does not encrypt data and does not, by itself,
prove who created the data. If an attacker can replace both a firmware
image and its untrusted digest, the attacker can simply calculate a new
digest for the replacement image.

A digest becomes useful for authentication when it is: - checked as part
of a digital signature under a trusted public key, or - used inside a
keyed construction such as HMAC.

### 2.2 How SHA-256 works

SHA-256 processes the message in 512-bit (64-byte) blocks. Each block is
converted into sixteen 32-bit words and expanded into a schedule of 64
words. The algorithm maintains eight 32-bit state words and performs 64
rounds of compression for each block.

#### Step 1: Padding

1.  Append the byte `0x80` to the message.
2.  Append zero bytes until the message length is 56 modulo 64.
3.  Append the original message length in bits as an unsigned 64-bit
    big-endian integer.

The padding ensures that the final input length is a multiple of 64
bytes. A 55-byte input fits the delimiter and length in its last block;
a 56-byte input needs another block. Even an empty message produces one
compression block.

For the message `abc`, the first 32-bit word is `61626380`, and the
final word contains the bit length `00000018` (24 bits).

#### Step 2: Parse and expand the message schedule

Each 64-byte block is parsed as sixteen big-endian 32-bit words. These
are expanded to 64 words using:

``` text
W[t] = W[t−16] + σ0(W[t−15]) + W[t−7] + σ1(W[t−2])
```

for `16 ≤ t ≤ 63`, where:

``` text
σ0(x) = ROTR7(x) XOR ROTR18(x) XOR SHR3(x)
σ1(x) = ROTR17(x) XOR ROTR19(x) XOR SHR10(x)
```

`ROTR` rotates bits to the right, while `SHR` shifts bits right and
fills the vacated positions with zeros.

#### Step 3: Perform the 64 compression rounds

The eight working words `a` through `h` are initialized from the current
chaining state. For each of the 64 rounds, the algorithm computes:

``` text
Σ0(a) = ROTR2(a) XOR ROTR13(a) XOR ROTR22(a)
Σ1(e) = ROTR6(e) XOR ROTR11(e) XOR ROTR25(e)

Ch(e,f,g)  = (e AND f) XOR ((NOT e) AND g)
Maj(a,b,c) = (a AND b) XOR (a AND c) XOR (b AND c)

T1 = h + Σ1(e) + Ch(e,f,g) + K[t] + W[t]
T2 = Σ0(a) + Maj(a,b,c)

(a,b,c,d,e,f,g,h) = (T1+T2,a,b,c,d+T1,e,f,g)
```

All additions wrap modulo `2^32`. `Ch` chooses bits from `f` or `g`
according to the corresponding bit of `e`; `Maj` computes the majority
bit of its three inputs. `K[t]` is taken from the fixed SHA-256
round-constant table.

#### Step 4: Feed forward and produce the digest

After the 64 rounds, the working words are added to the previous
chaining state, word by word. The result becomes the state for the next
message block. After the final block, the eight 32-bit words are
serialized in order, with four big-endian bytes per word. The result is
the 32-byte SHA-256 digest.

### 2.3 How it is used in our project

-   **ECDSA P-256:** SHA-256 hashes the exact firmware message for the
    classical signature profile. The verifier can receive the message
    and hash it, or receive an already-computed digest.
-   **HMAC-SHA-256:** SHA-256 is used twice in the HMAC construction:
    once for the inner hash and once for the outer hash.
-   **Firmware chunks:** The streaming interface can hash data in
    chunks, which is useful when firmware is read from storage in
    pieces.

The exact bytes that are signed must be defined by the
firmware/container format. Hashing a native C structure is not a
portable interchange format because structure padding and endianness can
vary. When hashing data from QSPI, the system must ensure it verifies
the same bytes that will actually execute and prevent modification
between verification and execution.

SHA-256 does **not** replace ML-DSA's internal SHAKE/Keccak processing.

### 2.4 Implementation and tests

-   The Python reference makes the padding, compression, and digest
    steps visible. It uses a mask to make 32-bit arithmetic explicit
    because Python integers do not overflow naturally.
-   The C/RV32 implementation provides `qc_sha256()` for a one-shot hash
    and `init/update/final` functions for streaming input. It uses no
    heap allocation.
-   Known-answer tests include the empty message, `abc`
    (`ba7816bf…f20015ad`), and a 56-byte message that requires two
    padded blocks.
-   Tests also cover padding boundaries, multi-block messages, chunked
    updates, and binary input.

**Important limitation:** SHA-256 alone is not an authenticity
mechanism. It must be combined with a trusted signature or a keyed
authentication construction.

------------------------------------------------------------------------

## 3. ECDSA P-256 --- Classical firmware signature verification

### 3.1 What ECDSA P-256 does

P-256 (`secp256r1`) is the elliptic curve; ECDSA is the
digital-signature scheme that uses it.

A trusted build host signs the firmware's canonical bytes using a
private key. The Ibex boot process verifies the signature using the
corresponding trusted public key. The private key is not required for
verification and must not be placed in the Ibex firmware image.

A valid signature establishes that the exact verified bytes were signed
by the holder of the corresponding private key, assuming the public key
is trusted. ECDSA does not encrypt firmware and does not by itself
prevent rollback to an older, correctly signed image.

ECDSA P-256 is the project's **classical** signature option. It is
distinct from the post-quantum ML-DSA-44 signature algorithm.

### 3.2 P-256 curve basics

Points on the curve satisfy:

``` text
y² = x³ − 3x + b  (mod p)
```

The curve includes a point at infinity, `O`. `G` is the standardized
generator, `p` is the field prime, and `n` is the order of `G`.

An important distinction: - Point coordinates and slopes are calculated
modulo **p**. - Private scalars, signature components, and ECDSA
inverses are calculated modulo **n**.

P-256 has cofactor 1, so a finite valid point on the curve belongs to
the required group.

### 3.3 How signing works

The signing operation is performed by a trusted signing environment, not
by the Ibex verifier.

1.  The signer chooses a private scalar `d` such that `1 ≤ d < n`.
2.  It derives the public key: `Q = dG`.
3.  For this profile, it hashes the exact message using SHA-256 and
    interprets the 32-byte digest as the big-endian integer `z`.
4.  The signer obtains a secret per-signature scalar `k` in `[1,n−1]`
    using an approved generation method.
5.  It computes `R = kG`, then `r = R.x mod n` and
    `s = k⁻¹(z + rd) mod n`.
6.  If `r` or `s` is zero, the signing method retries.

The nonce `k` must never be reused or leaked across distinct digests
because that can expose the private key. The project uses a maintained
signer and does not implement its own signing-nonce routine or put
private signing keys in the FPGA image.

### 3.4 How signature verification works

The verifier performs the following steps:

1.  Decode the public key `Q = X || Y` and signature `(r,s)`.
2.  Check that `Q` is a finite, in-range point on the curve.
3.  Check that `r` and `s` are both in `[1,n−1]`.
4.  Hash the message using SHA-256, unless the caller has already
    supplied the digest.
5.  Calculate:

``` text
w  = s⁻¹ mod n
u1 = z w mod n
u2 = r w mod n
R' = u1G + u2Q
```

6.  Reject if `R'` is the point at infinity.
7.  Accept only if `R'.x mod n == r`.

For a valid signature, `R' = (z + rd)s⁻¹G = kG`, which is why the final
comparison succeeds.

### 3.5 Elliptic-curve point arithmetic

For two distinct finite points, affine point addition uses:

``` text
slope = (y₂ − y₁) / (x₂ − x₁) mod p
x₃ = slope² − x₁ − x₂ mod p
y₃ = slope(x₁ − x₃) − y₁ mod p
```

Point doubling uses:

``` text
slope = (3x₁² − 3) / (2y₁) mod p
```

Opposite points add to the point at infinity `O`. The Python reference
implements scalar multiplication using binary double-and-add, with
`None` representing `O`.

The Python arithmetic is a readable model of public-data verification,
not constant-time private-key arithmetic. The C backend `p256-m` uses
eight 32-bit limbs, Montgomery modular arithmetic, and its own point
routines.

### 3.6 Data format and C API

  -----------------------------------------------------------------------
  Item                                Format
  ----------------------------------- -----------------------------------
  Public key                          64 bytes: big-endian 32-byte `X`,
                                      followed by 32-byte `Y`; no `04`
                                      prefix

  Signature                           64 bytes: big-endian 32-byte `r`,
                                      followed by 32-byte `s`, including
                                      leading zeros

  Digest                              32 raw bytes containing the SHA-256
                                      digest; not hexadecimal text
  -----------------------------------------------------------------------

An ASN.1 DER signature is variable-length. It must be parsed and
converted on the host rather than converted by stripping a fixed number
of bytes.

The C interface provides:

-   `qc_ecdsa_p256_verify(key, sig, bytes, length)` --- hashes the
    message itself and verifies the signature.
-   `qc_ecdsa_p256_verify_digest(key, sig, digest)` --- verifies a
    digest that has already been computed. Do not hash that digest
    again.

The caller must check external buffer lengths before passing data to C.
The verifier does not impose an additional low-`s` canonicalization
rule; if the container format requires one, it must be specified and
implemented consistently.

### 3.7 How it is used in secure boot

The boot process must select a trusted public key according to policy.
It must not accept an arbitrary public key supplied by an attacker. The
container format must define signed algorithm/profile and version
metadata, and the boot process must reject failed verification, stale
versions, and profile mismatches.

If the system uses a hybrid policy requiring both ECDSA and ML-DSA,
**both verifications must pass**. The boot process must also protect
rollback state and prevent replacement of executable bytes after
verification.

The self-test does not implement the full system-level controls above;
it uses public test material.

### 3.8 Implementation and tests

-   The Python example demonstrates the curve arithmetic and
    verification process. An optional host-signing demonstration uses
    the `cryptography` package.
-   The C implementation uses the vendored `p256-m` backend. The wrapper
    returns success only when the backend reports `P256_SUCCESS`.
-   Tests use the RFC 6979 P-256/SHA-256 `sample` vector.
-   Independent host-oracle tests verify eight independently signed
    digests and reject all eight modified digests.
-   Negative tests cover altered messages, altered signatures, and
    invalid public keys.

**Important limitation:** A successful ECDSA check authenticates the
exact signed bytes under the configured key. It does not provide
confidentiality or anti-rollback protection by itself.

------------------------------------------------------------------------

## 4. HMAC-SHA-256 --- Authentication of encrypted flash records

### 4.1 What HMAC does

HMAC (Hash-based Message Authentication Code) uses a shared secret key
and a message to generate a fixed-size authentication tag.

A reader with the same secret key recomputes the tag. If the received
tag does not match, the record must be rejected. HMAC provides message
authenticity and integrity for parties that share the key; it does not
encrypt the message.

An unkeyed SHA-256 hash cannot replace HMAC. Likewise,
`SHA256(key || message)` is not the HMAC construction.

Unlike a firmware digital signature, any party that holds the HMAC
verification secret can also create valid tags. HMAC is therefore
appropriate for symmetric storage authentication, not as a replacement
for the classical or post-quantum firmware signature.

### 4.2 How HMAC-SHA-256 works

For SHA-256: - Compression block size `B` = 64 bytes. - Digest length
`L` = 32 bytes.

HMAC first normalizes the key into a 64-byte value called `K0`.

#### Step 1: Normalize the key

-   If the key is longer than 64 bytes, hash it first and use the
    resulting raw 32-byte digest.
-   If it is exactly 64 bytes, use it unchanged.
-   If it is shorter, retain its bytes.
-   Pad the resulting value with zero bytes on the right until it is 64
    bytes.

#### Step 2: Calculate the inner hash

XOR `K0` with 64 repetitions of byte `0x36` to form the inner pad:

``` text
inner_pad = K0 XOR (0x36 repeated 64 times)
inner = SHA256(inner_pad || message)
```

#### Step 3: Calculate the outer hash

XOR `K0` with 64 repetitions of byte `0x5c` to form the outer pad:

``` text
outer_pad = K0 XOR (0x5c repeated 64 times)
tag = SHA256(outer_pad || inner)
```

The final HMAC-SHA-256 tag is 32 bytes.

#### Step 4: Verify the tag

The protocol fixes the tag size at 32 bytes. The receiver must check the
received tag length before comparing it. It should compare all tag bytes
without exiting early on a mismatch. If authentication fails, the data
must not be used or released.

The tag and hash values are raw bytes. A hexadecimal representation used
for debug output is only a display format. Field keys and derived
pad/chaining state must not be logged.

### 4.3 How it is used in our project

HMAC-SHA-256 authenticates records stored in external QSPI flash. A
future record format should authenticate a canonical encoding of fields
such as:

-   domain and format version,
-   algorithm and key identifiers,
-   record identity,
-   lengths,
-   initial AES counter,
-   ciphertext.

A canonical, unambiguous encoding ensures that different field
combinations cannot accidentally produce the same byte sequence.

The reader must parse and bound untrusted lengths before reading the
record, calculate the expected tag, and compare the full tag before
decrypting or releasing plaintext. A tag does not prove freshness: if
old valid records must be refused, the system needs protected
version/counter state or another anti-replay mechanism.

### 4.4 C implementation and API

The Python implementation uses the educational SHA-256 implementation
for both hash passes and `hmac.compare_digest` for tag checking. Oracle
tests compare its output with the host `hmac.digest` implementation.

The C implementation seeds two streaming SHA-256 contexts with the inner
and outer pads:

``` c
qc_hmac_sha256_ctx mac;
uint8_t tag[QC_HMAC_SHA256_BYTES];

qc_hmac_sha256_init(&mac, auth_key, auth_key_length);
qc_hmac_sha256_update(&mac, authenticated_header, header_length);
qc_hmac_sha256_update(&mac, ciphertext, ciphertext_length);
qc_hmac_sha256_final(&mac, tag);
```

`qc_hmac_sha256_update()` feeds data into the inner hash. `final()`
feeds the 32-byte inner result into the outer hash and returns the full
tag. The context is consumed and its working state is cleared.

The one-shot verification function compares all 32 bytes using an
accumulated XOR difference. It does not accept a tag-length parameter or
validate that the supplied tag buffer is large enough, so the caller
must validate external buffer sizes.

The fixed-work comparison does not prove that the entire firmware
behaves in constant time on a physical FPGA. Clearing working buffers is
also not a complete key-erasure or access-control design.

### 4.5 Tests and limitations

-   RFC 4231 case 1 uses a 20-byte key consisting of `0x0b` repeated and
    the message `Hi There`. Its expected tag starts with `b0344c61` and
    ends with `2e32cff7`.
-   RFC 4231 case 6 exercises normalization of a 131-byte key.
-   Tests cover wrong messages, wrong tags, long keys, and the storage
    composition check.
-   The storage test uses separate public AES and MAC test keys and
    authenticates a fixed-length `counter || ciphertext` fixture. It
    checks that changes to the counter or ciphertext are rejected and
    that plaintext remains unchanged on rejection.

**Important limitation:** The test fixture is not a deployed QSPI record
format. Key establishment, key storage, record layout, persistent
anti-replay state, and interrupted-write handling remain integration
work.

------------------------------------------------------------------------

## 5. AES-128-CTR --- Confidentiality for data in external flash

### 5.1 What AES-128-CTR does

AES-128 is a symmetric block cipher. It takes: - a 16-byte (128-bit)
key, and - a 16-byte input block,

and produces a 16-byte encrypted output block.

CTR (Counter) mode uses AES to encrypt a sequence of counter blocks and
produces a keystream. That keystream is XORed with the plaintext to
produce ciphertext. The same operation, XOR with the same keystream,
decrypts the ciphertext.

CTR mode supports data of any byte length and does not require padding.
However, counter blocks must never repeat under the same key. CTR
provides confidentiality, but it does **not** authenticate the counter,
ciphertext, or recovered data. If a ciphertext bit changes, the
corresponding plaintext bit changes. Decrypting with the wrong key
generally produces garbage rather than an error.

### 5.2 Inside the AES block function

AES treats the 16 state bytes as four columns of four bytes. The byte at
row `r`, column `c` is:

``` text
state[4*c+r]
```

This byte layout is independent of host byte order.

A byte in the finite field `GF(2^8)` represents a polynomial with binary
coefficients. XOR performs addition, and multiplication is reduced
modulo:

``` text
x^8 + x^4 + x^3 + x + 1   (0x11b)
```

AES-128 encryption uses an initial key addition, nine full rounds, and a
final round without `MixColumns`.

#### Step 1: Expand the key

The original 128-bit key is copied into four 32-bit words. Forty more
words are derived to form eleven round keys, for a total of 176 bytes.

For each new word, the word four positions earlier is XORed with a
transformed previous word. At every fourth word: 1. `RotWord` rotates
the previous word by one byte. 2. `SubWord` substitutes all four bytes
using the AES S-box. 3. A round constant is XORed into the first byte.

The round constant starts at 1 and is multiplied by `02` in the field
for each subsequent value.

#### Step 2: Initial AddRoundKey

The 16-byte input block (in CTR mode, the counter block) is XORed with
round key zero.

#### Step 3: Rounds 1 through 9

Each of these rounds applies four operations:

1.  **SubBytes:** Replace each byte using the AES S-box. The S-box is
    derived from the multiplicative inverse in `GF(2^8)` (with zero
    mapped to zero before the affine transform), followed by the AES
    affine transform.
2.  **ShiftRows:** Rotate rows left by 0, 1, 2, and 3 bytes
    respectively.
3.  **MixColumns:** Transform each column using the field coefficients:

``` text
[02, 03, 01, 01]
[01, 02, 03, 01]
[01, 01, 02, 03]
[03, 01, 01, 02]
```

For example, the first output byte is:

``` text
02·a XOR 03·b XOR c XOR d
```

4.  **AddRoundKey:** XOR the appropriate expanded round key into the
    state.

#### Step 4: Round 10

The final round applies `SubBytes`, `ShiftRows`, and `AddRoundKey`. It
does not apply `MixColumns`.

The resulting 16 bytes are the encrypted counter block. In CTR mode,
this is a keystream block; it is not directly the ciphertext of the
caller's data.

### 5.3 How CTR mode works

For each block, AES encrypts the next counter value. The resulting
keystream is XORed with the input:

``` text
stream[i]      = AES-128(K_enc, counter0 + i)
ciphertext[i]  = plaintext[i] XOR stream[i][:len(plaintext[i])]
plaintext[i]   = ciphertext[i] XOR stream[i][:len(ciphertext[i])]
```

The implementation treats the complete counter as a 128-bit big-endian
integer. It increments from the last byte and propagates carry to the
left.

For a 33-byte record, the implementation uses three distinct counter
blocks and consumes only one byte from the final block. There is no
padding.

The four-block NIST SP 800-38A test vector starts at `f0f1…feff`,
exercising counter carry. Its first ciphertext block is:

``` text
874d6191b620e3261bef6864990db6ce
```

### 5.4 C API and behavior

The one-shot function is:

``` c
qc_aes128_ctr(key, counter, in, out, length)
```

Its behavior and constraints are:

-   It supports disjoint input/output buffers or exactly the same buffer
    for in-place operation.
-   Partially overlapping buffers are not supported.
-   It does not mutate the supplied counter or retain streaming state.
-   It rejects counter wrapping before touching the output buffer.
-   A zero-byte request succeeds and uses no counter.
-   The all-`ff` counter can process one block but cannot process a
    seventeenth byte.
-   Restarting a new one-shot call on a non-block-aligned fragment as if
    it were a new message is incorrect. A streaming design must preserve
    the current keystream block and byte offset.
-   The implementation cannot coordinate counter allocation across
    separate calls, devices, or boots.

### 5.5 How it is used in our project

AES-128-CTR encrypts data before it is stored in external QSPI flash.
The stored record should include the ciphertext, initial counter, and
authenticated metadata.

A persistent allocator or another well-defined nonce/key strategy must
prevent counter-range overlap across records, resets, interrupted
writes, and key domains. Reusing a counter block under the same AES key
compromises CTR confidentiality.

The consumer must authenticate the counter, ciphertext, lengths, and
relevant metadata with HMAC before decrypting or releasing plaintext. If
the ciphertext can change between a verification pass and a decryption
pass, the system must verify a stable snapshot or use authenticated
chunks with a bound manifest.

Firmware signing is a separate boot policy. Encrypting data does not
grant permission to execute it.

### 5.6 Implementation and tests

-   The Python reference derives the S-box from the field operations and
    uses direct matrix coefficients, making the AES mathematics visible.
-   The C implementation uses a fixed S-box and computes multiplication
    by `02` with `xtime`. Its `MixColumns` parity identity avoids
    repeating the same field multiplications.
-   The C implementation is a small RV32 functional implementation, not
    a side-channel-hardened AES library. Table lookups and physical
    power/electromagnetic leakage require separate assessment.
-   Tests cover the NIST SP 800-38A known-answer vector, same-buffer
    decryption, partial blocks, zero length, and rejection of counter
    wrapping without modifying output.
-   The composition test checks that a changed counter or ciphertext
    does not release plaintext.

**Important limitation:** AES-128-CTR alone does not detect tampering.
It must be combined with authentication, and counter uniqueness must be
guaranteed by the surrounding storage design.

------------------------------------------------------------------------

## 6. How the algorithms work together

The four algorithms have complementary roles.

### 6.1 Firmware authentication

``` text
Firmware bytes
     |
     v
  SHA-256
     |
     v
  Digest
     |
     v
ECDSA P-256 signature verification <--- Trusted public key
     |
     v
Accept or reject according to boot policy
```

This is the classical firmware-authentication path. A post-quantum or
hybrid policy additionally invokes ML-DSA-44 verification according to
the trusted boot configuration. In hybrid mode, if both algorithms are
required, failure of either one must cause rejection.

### 6.2 Protected QSPI storage

``` text
Plaintext
    |
    v
AES-128-CTR encryption <--- Independent encryption key + unique counter range
    |
    v
Ciphertext + counter + authenticated metadata
    |
    v
HMAC-SHA-256 <--- Independent authentication key
    |
    v
Store authenticated record in QSPI

Read path:
QSPI record
    |
    v
Check bounds and calculate/verify HMAC
    |
    +---- Tag mismatch ---> Reject; do not release plaintext
    |
    v
AES-128-CTR decryption
    |
    v
Release plaintext only after successful authentication
```

### 6.3 Why the algorithms cannot replace one another

  -----------------------------------------------------------------------
  Algorithm               What it provides        What it does not
                                                  provide
  ----------------------- ----------------------- -----------------------
  SHA-256                 Fixed-size digest       Encryption, identity,
                                                  or authentication on
                                                  its own

  ECDSA P-256             Public-key signature    Confidentiality or
                          verification            rollback protection by
                                                  itself

  HMAC-SHA-256            Shared-key message      Encryption, public
                          authentication          verifiability, or
                                                  freshness by itself

  AES-128-CTR             Confidentiality         Authentication or
                                                  tamper detection
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 7. Project implementation and verification status

The algorithm work adds the `algo_work/` component to the team's
existing repository. It does not modify the existing Ibex, ML-DSA-44
baseline, or NTT accelerator components. The software crypto code reuses
the team's linker script, startup assembly, GPIO, and UART map rather
than changing the RTL.

The C API, byte formats, limits, and build instructions are documented
in the package README. The C implementation uses fixed-size arrays and a
small startup-compatible `memcpy`/`memset` shim. It does not require a
hosted C library, dynamic allocation, OS services, or private-key
operations in the FPGA image. A common C self-test is built for both
host and Ibex so the tests are not silently changed between platforms.

### 7.1 Verification evidence

  -----------------------------------------------------------------------
  Check                               Reported result
  ----------------------------------- -----------------------------------
  Host Python demonstrations and      All four demonstrations and Python
  `make test`                         test groups pass; C reports PASS
                                      for each algorithm and the chained
                                      storage check.

  Independent host comparison         C and Python match independent
  (`make test-oracle`)                library results for 64 SHA-256, 64
                                      HMAC, and 64 AES-CTR cases. Both
                                      verify 8 independently signed P-256
                                      digests and reject all 8 modified
                                      digests.

  Standards-based vectors             SHA-256 empty, `abc`, and 56-byte
                                      message; NIST four-block CTR
                                      example; RFC 4231 HMAC cases 1 and
                                      6; RFC 6979 P-256/SHA-256 `sample`.

  Negative and boundary tests         SHA padding boundaries and chunked
                                      updates; wrong HMAC message/tag and
                                      long key; AES partial blocks,
                                      in-place use, and non-destructive
                                      overflow rejection; ECDSA altered
                                      message/signature and invalid
                                      public key.

  Composition smoke test              Separate AES/MAC keys; authenticate
                                      `counter || ciphertext` before
                                      decrypting; counter and ciphertext
                                      tampering are rejected without
                                      releasing plaintext. This is a
                                      fixed-size test fixture, not a
                                      deployed storage format.

  Bare-metal firmware                 xPack GNU RISC-V GCC 15.2.0 targets
                                      `rv32imc_zicsr` with the `ilp32`
                                      ABI. The little-endian ELF32 starts
                                      at `0x80`; 10,604 initialized bytes
                                      fit in the board's 64 KiB RAM with
                                      a linker-reserved 4 KiB stack. The
                                      MEM file has 16,384 words.

  Ibex RTL execution                  PASS: all four algorithms, storage
  (`make simulate`)                   tamper rejection, exact UART
                                      transcript, and `0101` LED result.
                                      FuseSoC 2.4.3, Edalize 0.6.8, and
                                      Verilator 5.046 used the team's
                                      pinned Ibex revision. Completion
                                      took 182,700,587 simulated clocks
                                      including UART; this is not FPGA
                                      timing or a per-algorithm
                                      benchmark.

  Vivado design preparation           FuseSoC setup accepted the crypto
                                      `.mem` for the repository's
                                      existing `arty_top` synthesis
                                      target. Vivado was unavailable for
                                      this reported run; no crypto
                                      bitstream or timing result is
                                      claimed.

  Physical Arty A7-100T               Pending. No board UART, LED,
                                      timing, or resource result is
                                      claimed.
  -----------------------------------------------------------------------

### 7.2 Reproduction commands

Run these commands from the repository root:

``` sh
make -C algo_work test
make -C algo_work test-oracle
make -C algo_work firmware
make -C algo_work simulate
make -C algo_work bitstream
```

The firmware, simulation, and bitstream commands require a RISC-V
toolchain. The oracle test requires the host `cryptography` package.
Tool versions and setup instructions are in the package README.

A successful host test, compiled ELF, or Vivado project setup must not
be reported as an FPGA board result. A physical board pass requires
programming the crypto bitstream and capturing serial output after
reset.

### 7.3 FPGA board validation checklist

1.  Confirm the Arty A7-100T target and load the toolchain and Vivado
    environments.
2.  Build the crypto bitstream using the package README commands.
    Preserve the Git revision and synthesis/implementation reports.
3.  Program the `.bit` file.
4.  Configure UART to **115200 baud, 8 data bits, no parity, 1 stop bit
    (8N1)** with no flow control.
5.  Press RESET and check every algorithm result line, the
    storage-tamper result, and `ALL CRYPTO TESTS PASSED`.
6.  Check the LED bit pattern `0101`; all four LEDs on indicates
    failure/trap.
7.  Capture the transcript, exact board, toolchain version, bitstream
    identifier, and whether a second reset reproduces the result.
8.  If measuring performance, time each algorithm separately from UART
    activity and report input size, clocks, and build options. The
    current simulation completion count is not a throughput benchmark.

------------------------------------------------------------------------

## 8. Remaining integration work and limitations

The algorithm demonstrations and Ibex RTL self-test do not constitute a
complete secure-boot or protected-storage product. The following
system-level tasks remain.

### 8.1 Verified boot integration

-   Choose and document the firmware/container encoding before
    connecting the crypto functions.
-   Specify canonical signed metadata, payload bounds, version,
    algorithm/profile identifiers, and key selection.
-   Define whether classical-only, post-quantum-only, or hybrid
    verification is allowed by trusted policy.
-   In hybrid mode, reject the image if either required verification
    fails.
-   Pass the correct canonical message and context to the ML-DSA
    verifier; do not assume the ECDSA SHA-256 prehash interface is also
    the ML-DSA interface.
-   Reject untrusted downgrade attempts and replay of old firmware where
    rollback protection applies.
-   Define persistent rollback state and root-of-trust key provisioning.
-   Prevent replacement of executable bytes after verification and
    before execution.
-   Treat the NTT as an ML-DSA acceleration component, not as a
    substitute for signature verification.

### 8.2 Encrypted QSPI record integration

-   Decide how encryption and MAC keys are established and stored.
-   Ensure counter ranges remain unique across resets and records.
-   Define the exact authenticated record bytes and their canonical
    encoding.
-   Bound lengths before allocating memory or reading external data.
-   Authenticate a stable copy of metadata, counter, and ciphertext
    before releasing plaintext.
-   Add negative tests for wrong keys, sector/counter modification,
    malformed lengths, valid old records, tag truncation, and
    interrupted writes.

### 8.3 Prototype boundary

The reported work does not include: - a complete QSPI parser or deployed
record format, - a signed firmware container, - a production key store
or key-provisioning mechanism, - persistent rollback state, - physical
tamper resistance, - algorithm certification, - a side-channel
assessment, or - a physical Arty A7-100T crypto-board result.

All test keys and images are public fixtures. The educational crypto
implementations and demonstrator must be kept distinct from any
production-security claim.

------------------------------------------------------------------------

## 9. Quick revision: remember the purpose of each algorithm

-   **SHA-256:** Converts data into a 32-byte digest. It is a hash
    primitive, not encryption or authentication by itself.
-   **ECDSA P-256:** Verifies a digital signature using a trusted public
    key. It is the classical firmware-authentication option.
-   **HMAC-SHA-256:** Generates and verifies a keyed tag. It detects
    modification of stored records but does not encrypt them.
-   **AES-128-CTR:** Encrypts and decrypts data using AES-generated
    counter keystream. It provides confidentiality, but requires unique
    counter blocks and a separate authentication mechanism.

**In one sentence:** SHA-256 supplies hashing, ECDSA P-256 supplies
classical firmware signature verification, HMAC-SHA-256 authenticates
external-flash records, and AES-128-CTR encrypts those records for
confidentiality.
