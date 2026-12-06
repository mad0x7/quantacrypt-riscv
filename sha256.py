"""SHA-256 from its compression equations; hashlib is only a demo oracle."""

INITIAL = (0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
           0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19)
ROUND_CONSTANTS = (
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
)
MASK = (1 << 32) - 1


def rotr(value: int, bits: int) -> int:
    return ((value >> bits) | (value << (32 - bits))) & MASK


def pad(message: bytes) -> bytes:
    zeros = (55 - len(message)) % 64
    return message + b"\x80" + bytes(zeros) + (8 * len(message)).to_bytes(8, "big")


def compress(state: tuple[int, ...], block: bytes) -> tuple[int, ...]:
    schedule = [int.from_bytes(block[offset:offset + 4], "big") for offset in range(0, 64, 4)]
    for index in range(16, 64):
        older, newer = schedule[index - 15], schedule[index - 2]
        sigma0 = rotr(older, 7) ^ rotr(older, 18) ^ (older >> 3)
        sigma1 = rotr(newer, 17) ^ rotr(newer, 19) ^ (newer >> 10)
        schedule.append((schedule[index - 16] + sigma0 + schedule[index - 7] + sigma1) & MASK)

    working = list(state)
    for constant, word in zip(ROUND_CONSTANTS, schedule):
        first, second, third, fourth, fifth, sixth, seventh, eighth = working
        big_sigma1 = rotr(fifth, 6) ^ rotr(fifth, 11) ^ rotr(fifth, 25)
        choose = (fifth & sixth) ^ (~fifth & seventh)
        temp1 = eighth + big_sigma1 + choose + constant + word
        big_sigma0 = rotr(first, 2) ^ rotr(first, 13) ^ rotr(first, 22)
        majority = (first & second) ^ (first & third) ^ (second & third)
        temp2 = big_sigma0 + majority
        working = [(temp1 + temp2) & MASK, first, second, third,
                   (fourth + temp1) & MASK, fifth, sixth, seventh]
    return tuple((previous + current) & MASK for previous, current in zip(state, working))


def sha256(message: bytes) -> bytes:
    state = INITIAL
    padded = pad(message)
    for offset in range(0, len(padded), 64):
        state = compress(state, padded[offset:offset + 64])
    return b"".join(word.to_bytes(4, "big") for word in state)


if __name__ == "__main__":
    import argparse
    import hashlib

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", nargs="?", default="abc", help="message as UTF-8 text")
    data = parser.parse_args().message.encode()
    digest = sha256(data)
    print(f"Padded message: {pad(data).hex()}\nSHA-256:        {digest.hex()}")
    if digest != hashlib.sha256(data).digest():
        raise SystemExit("SHA-256 FAIL: hashlib disagreed")
    print("SHA-256 PASS: agrees with hashlib")
