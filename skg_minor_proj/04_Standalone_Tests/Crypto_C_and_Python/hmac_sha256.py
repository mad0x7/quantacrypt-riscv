"""HMAC constructed from the educational SHA-256 implementation."""

import hmac

from sha256 import sha256


def padded_key(key: bytes) -> bytes:
    return (sha256(key) if len(key) > 64 else key).ljust(64, b"\x00")


def hmac_sha256(key: bytes, message: bytes) -> bytes:
    block = padded_key(key)
    inner_pad = bytes(value ^ 0x36 for value in block)
    outer_pad = bytes(value ^ 0x5C for value in block)
    return sha256(outer_pad + sha256(inner_pad + message))


def verify(key: bytes, message: bytes, tag: bytes) -> bool:
    return len(tag) == 32 and hmac.compare_digest(hmac_sha256(key, message), tag)


if __name__ == "__main__":
    sample_key, sample_message = bytes([0x0B]) * 20, b"Hi There"
    expected = bytes.fromhex("b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7")
    tag = hmac_sha256(sample_key, sample_message)
    print(f"RFC 4231 case 1 tag: {tag.hex()}")
    if tag != expected or not verify(sample_key, sample_message, tag) or verify(sample_key, b"Changed", tag):
        raise SystemExit("HMAC-SHA-256 FAIL")
    print("HMAC-SHA-256 PASS: known tag accepted, modified message rejected")
