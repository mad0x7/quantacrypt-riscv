# ECDSA P-256: classical firmware signature verification

## What it does

P-256 (`secp256r1`) is the curve; ECDSA is the signature scheme. A trusted build
host signs the firmware's canonical bytes with a private key. Ibex verifies using
a protected public key; verification needs no private key and no random number
generator. A valid signature establishes authenticity of those exact bytes under
the configured key. It neither hides the bytes nor prevents rollback by itself.
ECDSA is the classical profile, not the project's post-quantum signature.

## Curve arithmetic and the signing rule

Points satisfy `y² = x³ − 3x + b (mod p)`, with an additional point at infinity
`O`. `G` is the standardized generator, `p` the field prime, and `n` the order
of `G`. Point coordinates and slopes are reduced modulo **p**; private scalars,
signature components and ECDSA inverses use **n**. P-256 has cofactor 1, so a
finite, valid on-curve point belongs to the required group. All constants are
fixed in [the Python example](../python/ecdsa_p256.py) and the vendored C backend.

1. The signer chooses `1 ≤ d < n`, then derives `Q = dG`.
2. For this profile, hash the exact message using SHA-256 and interpret the
   resulting 32 bytes as the big-endian integer `z`. The digest matches the
   order's bit length, so no bits need to be truncated here.
3. The signer obtains a secret per-signature scalar `k` in `[1,n−1]` via an
   approved generation method. Compute `R = kG`, `r = R.x mod n` and
   `s = k⁻¹(z + rd) mod n`. If `r` or `s` is zero, retry as specified by the
   signing method. Never reuse or leak `k` across distinct digests: it can expose
   `d`. Use a maintained signer. The project does not write a signing nonce
   routine or put signing code or private keys in the Ibex image.

## Verification, step by step

1. Decode raw `Q = X || Y` and `(r,s)` as two fixed-width components each.
   Check that `Q` is a finite in-range point on the curve and that both
   `r` and `s` are in `[1,n−1]`.
2. Hash the message (or accept an already-computed SHA-256 digest once). Compute
   `w = s⁻¹ mod n`, `u1 = zw mod n`, `u2 = rw mod n`.
3. Compute `R' = u1G + u2Q`. Reject the point at infinity. Accept only if
   `R'.x mod n == r`. This works because `R' = (z + rd)s⁻¹G = kG` for a valid
   signature made by `d`. Rejecting an altered message, signature or key is
   required; don't infer success from a non-crashing call.

For two distinct finite points, affine addition uses
`slope = (y₂ − y₁)/(x₂ − x₁) mod p`; doubling uses
`slope = (3x₁² − 3)/(2y₁) mod p`. Then
`x₃ = slope² − x₁ − x₂`, `y₃ = slope(x₁ − x₃) − y₁` modulo `p`.
Opposite points sum to `O`. The Python `scalar_multiply` uses binary
double-and-add, with `None` representing `O`. This is a readable public-data
model, not constant-time private-key arithmetic. The C backend `p256-m` uses
eight 32-bit limbs, Montgomery modular arithmetic, and its own point routines;
the small wrapper returns `true` only when the backend returns `P256_SUCCESS`.

## Byte and API contract

| Item | Format |
| --- | --- |
| Public key | 64 bytes, big-endian 32-byte `X` followed by 32-byte `Y`; no `04` prefix |
| Signature | 64 bytes, big-endian 32-byte `r` followed by 32-byte `s`, including leading zeros |
| Digest | 32 bytes, ordinary SHA-256 digest, no hex encoding |

An ASN.1 DER signature is variable-length; parse and convert it on the host,
not by stripping a fixed number of bytes. The oracle test shows conversion using
`decode_dss_signature` and 32-byte encodings. Explicitly check lengths before
passing buffers to C; parameter array declarations do not check remote lengths.
The verifier does not enforce an extra low-`s` canonicalization rule. If the
container ever needs one, specify it in the format and implement it consistently.

- `qc_ecdsa_p256_verify(key, sig, bytes, length)` hashes the message itself.
- `qc_ecdsa_p256_verify_digest(key, sig, digest)` verifies a digest you already
  computed, for example from QSPI chunks. Don't hash the digest again.
- `python3 algo_work/python/ecdsa_p256.py` prints the digest and calculated `r`
  from the RFC 6979 P-256/SHA-256 `sample` vector. Add `--host-sign` with
  `cryptography` installed to create an ephemeral signing key on the host and
  verify its output in the Python reference. The host oracle also checks the
  C verifier against independently generated signatures and altered digests.

## Project use

Boot ROM chooses a trusted key by policy; it must not accept an arbitrary
attacker-supplied public key. Bounds-check the container, define signed
algorithm/profile and version metadata, and anchor the allowed profile outside
attacker influence. Reject a failed verification, a stale version or a profile
mismatch. Hybrid requires **both** ECDSA and ML-DSA verifications, not whichever
passes first. Protect the key, the FPGA configuration and rollback state, and
prevent post-verification replacement of the executable bytes. The self-test
does not implement any of those system-level controls and has only public test
material.

References: [NIST FIPS 186-5, §6](https://doi.org/10.6028/NIST.FIPS.186-5),
[NIST SP 800-186](https://doi.org/10.6028/NIST.SP.800-186),
[RFC 6979, Appendix A.2.5](https://datatracker.ietf.org/doc/html/rfc6979#appendix-A.2.5),
[vendored backend provenance](../vendor/p256-m/UPSTREAM.md).
