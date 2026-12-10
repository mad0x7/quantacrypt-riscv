# AES-128 in counter mode

AES uses a 128-bit block, 128-bit key and 10 substitution, permutation and key-mixing rounds. CTR encrypts successive 128-bit counter values and XORs the resulting stream with plaintext or ciphertext. The IV/counter is 16 bytes, interpreted as one big-endian counter. `qc_aes128_ctr` handles partial final blocks and exact in-place operation, and rejects wrap before writing output. CTR must never reuse a counter block with the same key and does not authenticate data.

Ibex runs the C function only after HMAC authenticates the record metadata, IV and ciphertext; the plain output is consumed by the signed payload. There is no AES accelerator. The fixed demo fixture is not a nonce management scheme. `make test-crypto` checks the NIST four-block vector, partial blocks, round trips, in-place buffers, OpenSSL agreement and wrap rejection. `python3 encryption_algorithms/aes128_ctr/python/aes128_ctr.py` runs the educational first-block vector.
