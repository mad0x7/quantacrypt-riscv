# HMAC-SHA-256: authenticity for encrypted flash records

## What it does

HMAC generates a tag from a shared secret and message. A reader with the same
secret recomputes the tag; a mismatch means reject. An unkeyed SHA-256 hash
cannot substitute for HMAC, and `SHA256(key || message)` is not the HMAC
construction. HMAC does not encrypt. Unlike firmware signatures, any party
holding the verification secret can also create valid tags. Use it for
symmetric storage authentication, not as a replacement for the classical or
post-quantum boot signature.

## Inner and outer hash

For SHA-256 the hash compression block size `B` is 64 bytes and the digest
length `L` is 32 bytes. Normalize the key into a 64-byte `K0`:

1. If the key is longer than 64 bytes, hash it first; use the raw 32-byte digest.
   If it is exactly 64 bytes, use it unchanged. For a shorter value, retain all
   its bytes. Pad whichever value results with zeros on the right to 64 bytes.
2. Form the **inner** pad as `K0 XOR (0x36 repeated 64 times)` and compute
   `inner = SHA256(inner_pad || message)`.
3. Form the **outer** pad as `K0 XOR (0x5c repeated 64 times)` and compute
   `tag = SHA256(outer_pad || inner)`.
4. Fix the protocol's tag size at 32 bytes, check the received length before
   comparison, then compare all bytes without an early exit on a mismatch.
   Failed authentication must never result in use or release of the data.

RFC 4231 case 1 uses 20 repetitions of `0x0b` as the key and ASCII `Hi There`
as its 8-byte message. The expected tag starts `b0344c61` and ends `2e32cff7`.
Case 6 uses a 131-byte key and tests the long-key normalization branch. Tag and
hash values are **raw bytes**, not the twice-as-long ASCII representations
shown in debug output. Do not log field keys or derived pad/chaining state.

## Code walkthrough and contract

- [Python](../python/hmac_sha256.py) uses the educational SHA-256 for both
  hashes and `hmac.compare_digest` for checking the full tag. The separate
  oracle tests cross-check with `hmac.digest`. Run
  `python3 algo_work/python/hmac_sha256.py` to see the known tag and tamper check.
- [C](../src/hmac_sha256.c) seeds two streaming SHA-256 contexts with the pads.
  `qc_hmac_sha256_update()` feeds only the inner context. `final()` feeds the
  32-byte inner result into the outer context and returns the full tag. The
  context is consumed and its working state cleared. The one-shot `verify()`
  ORs the XOR differences over all 32 bytes. It does not accept a length or
  validate that the supplied tag buffer is large enough; the caller must
  validate external buffer sizes. The fixed-work comparison does not establish
  constant-time behavior of the entire firmware on a physical FPGA.

```c
qc_hmac_sha256_ctx mac;
uint8_t tag[QC_HMAC_SHA256_BYTES];
qc_hmac_sha256_init(&mac, auth_key, auth_key_length);
qc_hmac_sha256_update(&mac, authenticated_header, header_length);
qc_hmac_sha256_update(&mac, ciphertext, ciphertext_length);
qc_hmac_sha256_final(&mac, tag);
```

A streaming **reader** can build the same expected tag, but must use a
fixed-work full-tag comparison before using the ciphertext. For contiguous
encoded bytes, call `qc_hmac_sha256_verify` instead. The library accepts empty
or short test keys for algorithm coverage; deployed secrets must be generated
or derived with appropriate entropy, independent of the encryption key. RAM
clearing of working buffers is not a full key-erasure or access-control design.

## Project role and remaining integration

Combine it with [AES-128-CTR](AES-128-CTR.md) using **encrypt-then-MAC**. A future
record definition should authenticate a domain/version, algorithm and key IDs,
record identity, lengths, initial counter and ciphertext with a canonical
encoding; unambiguous encoding prevents different field tuples from having the
same bytes. Parse and bound untrusted lengths before reading, and don't decrypt
until the full tag passes. A tag is not freshness: protect version/counter
state or another anti-replay mechanism if old valid records must be refused.

The shared C self-test uses a fixed-length `counter || ciphertext` fixture and
separate public AES and MAC test keys. It verifies correct decryption, rejects
tampering of both fields, and checks that the plaintext buffer stays unchanged
on rejection. It does **not** define a deployed QSPI format or key storage.

References: [RFC 2104, §2](https://datatracker.ietf.org/doc/html/rfc2104#section-2),
[RFC 4231, §§4.2 and 4.7](https://datatracker.ietf.org/doc/html/rfc4231),
[NIST FIPS 180-4](https://doi.org/10.6028/NIST.FIPS.180-4).
