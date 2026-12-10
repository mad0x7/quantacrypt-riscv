# Cryptographic algorithms in QuantaCrypt besides ML-DSA-44

Four C implementations run on Ibex. **SHA-256** checks whether the staged firmware matches its manifest. **ECDSA P-256** authenticates that manifest as the classical half of hybrid boot. **HMAC-SHA-256** checks the protected record and its metadata. **AES-128-CTR** recovers the record after it passes HMAC. The board’s NTT accelerator serves the separate ML-DSA-44 check. [December integration sources](../../06_Project_Sources/minorproj_soc/docs/sources.md) · [Firmware and record formats](../../06_Project_Sources/minorproj_soc/docs/architecture.md)

[Project map](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md) · [Firmware guide](firmware.md) · [Full SoC walkthrough](soc-working-guide.md)

## SHA-256 checks the firmware bytes

A hash maps any supported message length to a **32-byte digest**. SHA-256 pads the input to a whole number of 512-bit blocks, with the original message length in the padding. Each block expands into a schedule and drives 64 compression rounds updating the running state. The hash can take a stream of input chunks and produces the same digest as a single call on those bytes. [FIPS 180-4](https://doi.org/10.6028/NIST.FIPS.180-4) · [Round and padding walkthrough, §§2.1–2.2](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md)

On the host, the image builder calculates the digest of the padded RISC-V application and includes it in the signed 56-byte manifest. On the board, the loader hashes the **candidate already copied into RAM**, including its padding. A match binds the bytes that would run to the digest listed in the manifest. The signatures then establish who authorized that digest and the manifest’s metadata. A mismatch gives `REJECT DIGEST`. The same SHA-256 primitive separately hashes the manifest for ECDSA and is used inside HMAC. [Secure work log, §§5–7](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md) · [SHA-256 use and tests, §§2.3–2.4](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md)

## ECDSA P-256 authenticates the manifest

ECDSA is a public-key signature algorithm. P-256 is the selected elliptic curve. The build machine signs with the private key, and the ROM contains the corresponding trusted public key. In verification, the implementation checks signature and key validity, then uses the public curve point, two signature scalars and the message digest to check the signature equation. [FIPS 186-5](https://doi.org/10.6028/NIST.FIPS.186-5) · [ECDSA walkthrough, §§3.1–3.5](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md)

QuantaCrypt passes `SHA256(manifest)` to P-256 verification in the C loader. The ECDSA signature is **64 bytes** stored as 32 bytes of `r` followed by 32 bytes of `s`, each big-endian. The builder converts OpenSSL’s encoded output into that format. The ECDSA and ML-DSA checks both bind the same 56-byte manifest. The latter uses the manifest bytes directly through its pure ML-DSA-44 API. **Both** verdicts are required by profile `3`. A valid firmware digest can therefore still be rejected by either signature check. [Manifest format](../../06_Project_Sources/minorproj_soc/docs/architecture.md#verified-firmware-format) · [Pinned P-256 backend](../../06_Project_Sources/minorproj_soc/docs/sources.md)

## HMAC-SHA-256 authenticates the stored record

HMAC is a message authentication code (MAC). The sender and the reader share a MAC key. HMAC normalizes that key to the hash block size. The inner SHA-256 call hashes the inner-padded key and the message, and the outer call hashes the outer-padded key and the inner digest. The receiver computes the tag on the same bytes and checks it. This supplies keyed integrity for the encrypted record and its interpretation. [HMAC reference and rationale, §§4.1–4.2](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md) · [RFC 4231 test vectors](https://www.rfc-editor.org/rfc/rfc4231)

The exact MAC input is **36-byte record header followed by ciphertext**. The header covers record ID, sequence, ciphertext length and the 16-byte AES initial counter, along with magic and format. The loader checks bounds, verifies the entire **32-byte tag** from the bounded copy, and takes the rejection path if the tag fails. Alignment padding is outside the authenticated data and carries no meaning. HMAC uses its own key, and the AES key is separate. [Record format](../../06_Project_Sources/minorproj_soc/docs/architecture.md#authenticated-storage-format) · [HMAC on the target, §§4.3–4.5](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md)

## AES-128-CTR recovers the ciphertext after HMAC

AES-128 uses a 128-bit key and encrypts 16-byte blocks. Counter mode (CTR) applies AES to the current counter to create a block of keystream, then XORs the keystream with the data. Encryption and decryption use the same XOR operation. Each new block uses the next 128-bit big-endian counter. The C implementation handles partial blocks and checks for counter wrap. In a production use of CTR, the key must be secret and the counter blocks must be unique under that key. [AES standard](https://doi.org/10.6028/NIST.FIPS.197-upd1) · [CTR specification](https://doi.org/10.6028/NIST.SP.800-38A) · [AES/CTR walkthrough, §5](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md)

The host encrypts the demo data, computes the tag over header and ciphertext, and packages both in flash. The loader checks HMAC first and decrypts only the authenticated bytes. After recovering the record into RAM it publishes the length. The payload independently compares that length and each plaintext byte with the expected record. The demo uses public storage keys. Production confidentiality would require real key provisioning, counter management and a storage replay policy. [Secure work log, §§5–7 and 11](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md)

## Keep the firmware and record paths straight

```text
Firmware   padded image → SHA-256 → digest in signed manifest
           manifest → ECDSA P-256 check AND ML-DSA-44 check

Record     header + ciphertext → verify HMAC-SHA-256 tag
           authenticated ciphertext → AES-128-CTR → plaintext in handoff RAM
```

The first path establishes which code the ROM can approve. The second protects data the approved application expects to receive. A record rejection blocks this demonstrator’s boot even if both signatures were valid. Those are two different acceptance conditions enforced before handoff. [Integrated boot and storage](../../06_Project_Sources/minorproj_soc/docs/architecture.md) · [Three-case simulation](../../06_Project_Sources/minorproj_soc/docs/2026-12-07-secure-boot-work-log.md#what-the-three-case-screenshot-shows)

## What was implemented and tested

| Layer | Evidence |
| --- | --- |
| References and production of fixtures | The teammate wrote educational Python references and bare-metal C implementations. The integration supplied shared C headers and the real pinned `p256-m` backend. OpenSSL and standard Python libraries generated or checked independent data for the final host and boot tests. [Cryptography work report](../../06_Project_Sources/minorproj_soc/docs/teammate_work_report.md) · [Provenance](../../06_Project_Sources/minorproj_soc/docs/sources.md) |
| Component checking | The independent host check compared 64 cases each for SHA-256, HMAC and AES-CTR, and eight signed plus eight modified P-256 digests. Known vectors and boundary cases included SHA streaming/padding, HMAC long keys and bad tags, AES partial blocks and overflow, and P-256 invalid inputs. The teammate’s separate Ibex RTL self-test passed. [Component verification, §3](../../06_Project_Sources/minorproj_soc/docs/teammate_work_report.md) |
| Secure integration | Four host crypto test groups passed in the integrated source tree. The secure RTL suite then checked the algorithms in the boot chain, with positive and negative firmware and record inputs. The valid physical-board result was reported by the team after the December build report. [Secure verification](../../06_Project_Sources/minorproj_soc/docs/verification.md) · [Board validation status](../Reading_Material/QUANTACRYPT_PROJECT_MAP.md#board-validation) |

Read the original algorithm reference for full equations, API signatures, examples and test commands. Its integration plan records the earlier component work. The secure architecture and work log describe the later implemented interfaces and policy. [Algorithm reference](../../06_Project_Sources/minorproj_soc/docs/algorithm_reference.md) · [Secure architecture](../../06_Project_Sources/minorproj_soc/docs/architecture.md)
