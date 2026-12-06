"""Educational AES-128 block encryption and big-endian CTR mode."""


def gf_multiply(left: int, right: int) -> int:
    product = 0
    for _ in range(8):
        if right & 1:
            product ^= left
        left = ((left << 1) ^ (0x11B if left & 0x80 else 0)) & 0xFF
        right >>= 1
    return product


def substitute(value: int) -> int:
    """Invert in GF(2^8), then apply the AES affine map."""
    inverse = 1
    power = value
    for bit in range(8):
        if 254 & (1 << bit):
            inverse = gf_multiply(inverse, power)
        power = gf_multiply(power, power)
    result = inverse ^ 0x63
    for shift in range(1, 5):
        result ^= ((inverse << shift) | (inverse >> (8 - shift))) & 0xFF
    return result


SBOX = tuple(substitute(value) for value in range(256))


def expand_key(key: bytes) -> list[bytes]:
    if len(key) != 16:
        raise ValueError("AES-128 requires exactly 16 key bytes")
    expanded = bytearray(key)
    round_constant = 1
    for offset in range(16, 176, 4):
        word = expanded[-4:]
        if offset % 16 == 0:
            word = bytearray(SBOX[value] for value in word[1:] + word[:1])
            word[0] ^= round_constant
            round_constant = gf_multiply(round_constant, 2)
        expanded.extend(value ^ previous for value, previous in zip(word, expanded[offset - 16:offset - 12]))
    return [bytes(expanded[offset:offset + 16]) for offset in range(0, 176, 16)]


def mix_columns(state: list[int]) -> None:
    for offset in range(0, 16, 4):
        column = state[offset:offset + 4]
        for row in range(4):
            first, second, third, fourth = (column[(row + index) % 4] for index in range(4))
            state[offset + row] = gf_multiply(first, 2) ^ gf_multiply(second, 3) ^ third ^ fourth


def encrypt_block(block: bytes, round_keys: list[bytes]) -> bytes:
    if len(block) != 16:
        raise ValueError("AES requires exactly 16 block bytes")
    state = [left ^ right for left, right in zip(block, round_keys[0])]
    for round_index, round_key in enumerate(round_keys[1:], start=1):
        substituted = [SBOX[value] for value in state]
        state = [substituted[4 * ((column + row) % 4) + row]
                 for column in range(4) for row in range(4)]
        if round_index != 10:
            mix_columns(state)
        state = [left ^ right for left, right in zip(state, round_key)]
    return bytes(state)


def aes128_ctr(key: bytes, initial_counter: bytes, data: bytes) -> bytes:
    """Encrypt or decrypt one buffer; do not reuse any key/counter pair."""
    if len(initial_counter) != 16:
        raise ValueError("the counter must be exactly 16 bytes")
    counter = int.from_bytes(initial_counter, "big")
    blocks = (len(data) + 15) // 16
    if counter + blocks > 1 << 128:
        raise ValueError("counter would wrap")
    keys = expand_key(key)
    output = bytearray()
    for block_index in range(blocks):
        stream = encrypt_block((counter + block_index).to_bytes(16, "big"), keys)
        block = data[16 * block_index:16 * (block_index + 1)]
        output.extend(value ^ mask for value, mask in zip(block, stream))
    return bytes(output)


if __name__ == "__main__":
    key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    counter = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
    plaintext = bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")
    expected = bytes.fromhex("874d6191b620e3261bef6864990db6ce")
    ciphertext = aes128_ctr(key, counter, plaintext)
    print(f"Counter:    {counter.hex()}\nCiphertext: {ciphertext.hex()}")
    if ciphertext != expected or aes128_ctr(key, counter, ciphertext) != plaintext:
        raise SystemExit("AES-128-CTR FAIL")
    print("AES-128-CTR PASS: NIST first block and round trip")
