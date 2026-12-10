# SHA-256

SHA-256 is an unkeyed 256-bit digest function, not encryption. It appends a one bit, zero padding and a 64-bit length, then processes 512-bit blocks with a 64-round schedule, rotations and 32-bit modular additions. `qc_sha256` maps a byte buffer and length to 32 digest bytes; `init/update/final` lets the caller feed chunks. SHA length must be under `2^64` bits; boot inputs here are at most 64 KiB.

Ibex uses this C implementation to hash the RAM image before signature verification. ECDSA hashes the manifest with it, and HMAC uses the same compression function. There is no SHA peripheral. `make test-crypto` compares native C and Python against `hashlib`, including empty input, block and padding boundaries, and chunked updates. `python3 encryption_algorithms/sha256/python/sha256.py abc` prints the digest and standard-library agreement.
