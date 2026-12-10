# HMAC-SHA-256

HMAC is keyed authentication, not encryption. It normalizes the key to one 64-byte SHA-256 block (first hashing keys longer than 64 bytes), then computes `SHA256((K ⊕ opad) || SHA256((K ⊕ ipad) || message))`. The C API provides streaming and one-shot functions, returns a 32-byte tag and compares all 32 bytes when verifying. The record format never accepts truncated tags.

Ibex verifies the exact bounded record header plus ciphertext with a key separate from AES. Only a passing record is decrypted; an unauthenticated counter, metadata or ciphertext does not reach AES. `make test-crypto` checks RFC 4231, long and boundary keys, streaming and negative message/tag tests against Python's `hmac`. Run `CASES='storage counter tag' make sim` for the respective SoC rejection cases. The original Python fixture runs with `PYTHONPATH=encryption_algorithms/sha256/python python3 encryption_algorithms/hmac_sha256/python/hmac_sha256.py`.
