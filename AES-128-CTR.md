# AES-128-CTR: confidentiality for data on external flash

## What it does

AES-128 takes a **16-byte key** and encrypts a **16-byte block**. CTR is a mode
that applies that encryption to a sequence of counter blocks to produce a
keystream. It XORs that keystream with data of any byte length. CTR provides
confidentiality if counter blocks never repeat under a key; it does not
authenticate the counter, ciphertext or recovered data. A changed ciphertext
bit changes the corresponding plaintext bit. Decryption with a wrong key
generally gives garbage, not an error.

## Inside the AES block function

AES treats the 16 state bytes as four columns of four bytes. The byte at row
`r`, column `c` is `state[4*c+r]`, regardless of host byte order. A byte in field
`GF(2^8)` represents a polynomial over binary coefficients; XOR adds them and
multiplication reduces modulo `x^8 + x^4 + x^3 + x + 1` (`0x11b`).

1. **Expand the key.** Copy the original four 32-bit words, then derive 40 more
   words. Each fresh word is the word four positions earlier XOR a transformed
   previous word. At every fourth word, rotate the previous word by one byte
   (`RotWord`), substitute all four bytes (`SubWord`), then XOR the round
   constant into its first byte. The constant starts at 1 and is multiplied by
   `02` in the field each time. The result is 11 round keys (176 bytes).
2. **Initial AddRoundKey.** XOR the counter block with round key zero.
3. **Rounds 1 through 9.** `SubBytes` replaces each byte using the AES S-box,
   derived from the field multiplicative inverse (zero maps to zero before the
   affine map) followed by the AES affine transform. `ShiftRows` rotates rows
   left by 0, 1, 2 and 3 bytes. `MixColumns` transforms each column with the rows
   `[02,03,01,01]`, `[01,02,03,01]`, `[01,01,02,03]`, `[03,01,01,02]` over the
   field. For example the first output byte is `02·a XOR 03·b XOR c XOR d`.
   `AddRoundKey` then XORs the appropriate expanded key into the state.
4. **Round 10.** Apply `SubBytes`, `ShiftRows` and `AddRoundKey`, without
   `MixColumns`. The 16 resulting bytes are the encrypted counter block, not
   yet the ciphertext of the caller's data.

The [Python script](../python/aes128_ctr.py) derives the S-box from these field
operations and uses direct matrix coefficients. [C](../src/aes128_ctr.c) uses
the equivalent fixed S-box and computes multiplication by `02` with `xtime`.
Its `MixColumns` parity identity avoids repeating the same field multiplications.
The Python code makes the mathematics visible; the C code is a small RV32
functional implementation, not a side-channel-hardened AES library. Table
lookups and physical power/EM leakage need separate assessment.

## CTR mode and the API

```text
stream[i] = AES-128(K_enc, counter0 + i)
ciphertext[i] = plaintext[i] XOR stream[i][:len(plaintext[i])]
plaintext[i]  = ciphertext[i] XOR stream[i][:len(ciphertext[i])]
```

Both code paths treat the **complete** counter as a 128-bit big-endian
integer. Increment from the last byte and propagate carry left. For a 33-byte
record, consume three distinct counters and use only one byte of the final
block; there is no padding. The four-block SP 800-38A vector starts at
`f0f1…feff`, immediately exercising carry; its first ciphertext block is
`874d6191b620e3261bef6864990db6ce`.

`qc_aes128_ctr(key, counter, in, out, length)` is one-shot. Use disjoint buffers
or exactly the same buffer for in-place operation; partially overlapping buffers
are not supported. The function does not mutate the supplied counter or retain
streaming state. It rejects wrapping before touching `out`. For example the
all-`ff` counter can process one block but cannot process a seventeenth byte.
Passing 0 bytes succeeds and uses no counter. Restarting on a non-block-aligned
fragment as if it were a new message is incorrect; a streaming design must
preserve the current block and offset. The implementation cannot ensure that
separate calls, devices or boots use disjoint counter ranges.

## Project role and integration checks

Store ciphertext plus the initial counter and authenticated metadata in QSPI.
Use a key independent of the HMAC key. A persistent allocator or another
well-defined nonce/key strategy must prevent any overlap across records, resets,
interrupted writes and key domains. The consumer authenticates the counter,
ciphertext, lengths and relevant metadata with [HMAC](HMAC-SHA-256.md) before
decrypting or releasing plaintext. If ciphertext can change during a two-pass
read, verify a stable snapshot or design authenticated chunks with a bound
manifest. Firmware signing is a separate boot policy; encryption does not grant
permission to execute data.

The host and firmware tests cover the SP 800-38A known answer, same-buffer
decryption, a partial block, zero length, and rejection of wrapping without
modifying the output. The test chain checks that a changed counter or ciphertext
does not release plaintext. Run `python3 algo_work/python/aes128_ctr.py` for a
step through the first counter block. Test keys and counters are public fixtures.

References: [NIST FIPS 197](https://doi.org/10.6028/NIST.FIPS.197-upd1),
[NIST SP 800-38A, §6.5 and F.5](https://doi.org/10.6028/NIST.SP.800-38A).
