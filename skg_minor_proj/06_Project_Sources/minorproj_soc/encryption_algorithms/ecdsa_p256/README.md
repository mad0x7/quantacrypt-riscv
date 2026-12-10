# ECDSA over NIST P-256

ECDSA authenticates firmware classically; it does not hide bytes. On the curve `y² = x³ − 3x + b (mod p)`, verification checks the public point and scalar bounds, computes `w = s⁻¹ mod n`, obtains `R = (hash·w)G + (r·w)Q`, and checks its non-infinite x-coordinate reduced modulo `n` against `r`. The field prime `p` and generator order `n` are not interchangeable.

`qc_ecdsa_p256_verify` accepts a message and SHA-256 hashes it once; `qc_ecdsa_p256_verify_digest` accepts the 32-byte digest directly. Both accept exactly 64-byte raw public key `x || y` and signature `r || s`, with 32-byte big-endian components. OpenSSL signs the manifest off-device; the build converts DER to raw. Ibex runs the teammate wrapper against pinned `p256-m`, with no on-device signing. Hybrid policy also requires ML-DSA-44, even if ECDSA passes.

Run `make test-crypto` for the RFC 6979 `sample` fixture and rejection of altered digests, altered/zero signatures and an invalid public point. Run `CASES='valid ecdsa' make sim` for actual Ibex verification and reject behavior. To run the educational model: `PYTHONPATH=encryption_algorithms/sha256/python python3 encryption_algorithms/ecdsa_p256/python/ecdsa_p256.py`.
