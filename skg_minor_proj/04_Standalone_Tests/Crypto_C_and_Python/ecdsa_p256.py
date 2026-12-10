"""Trace SHA-256/ECDSA P-256 verification with public affine arithmetic."""

from sha256 import sha256

P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
A = P - 3
B = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
     0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)
Point = tuple[int, int] | None

SAMPLE_PUBLIC_KEY = bytes.fromhex(
    "60fed4ba255a9d31c961eb74c6356d68c049b8923b61fa6ce669622e60f29fb6"
    "7903fe1008b8bc99a41ae9e95628bc64f2f1b20c2d7e9f5177a3c294d4462299"
)
SAMPLE_SIGNATURE = bytes.fromhex(
    "efd48b2aacb6a8fd1140dd9cd45e81d69d2c877b56aaf991c34d0ea84eaf3716"
    "f7cb1c942d657c41d436c7a1b6e29f65f3e900dbb9aff4064dc4ab2f843acda8"
)


def on_curve(point: tuple[int, int]) -> bool:
    coord_x, coord_y = point
    return 0 <= coord_x < P and 0 <= coord_y < P and (coord_y**2 - coord_x**3 - A * coord_x - B) % P == 0


def point_add(left: Point, right: Point) -> Point:
    if left is None:
        return right
    if right is None:
        return left
    left_x, left_y = left
    right_x, right_y = right
    if left_x == right_x:
        if (left_y + right_y) % P == 0:
            return None
        slope = (3 * left_x**2 + A) * pow(2 * left_y, -1, P) % P
    else:
        slope = (right_y - left_y) * pow((right_x - left_x) % P, -1, P) % P
    out_x = (slope**2 - left_x - right_x) % P
    return out_x, (slope * (left_x - out_x) - left_y) % P


def scalar_multiply(scalar: int, point: Point) -> Point:
    if scalar < 0:
        raise ValueError("scalar must be non-negative")
    result = None
    while scalar:
        if scalar & 1:
            result = point_add(result, point)
        point = point_add(point, point)
        scalar >>= 1
    return result


def decode_pair(data: bytes) -> tuple[int, int]:
    return int.from_bytes(data[:32], "big"), int.from_bytes(data[32:], "big")


def verification_point(public_key: bytes, signature: bytes, digest: bytes) -> Point:
    """Return u1*G + u2*Q, or None for an invalid input/infinity."""
    if len(public_key) != 64 or len(signature) != 64 or len(digest) != 32:
        return None
    point = decode_pair(public_key)
    sig_r, sig_s = decode_pair(signature)
    if not on_curve(point) or not (1 <= sig_r < N and 1 <= sig_s < N):
        return None
    inverse = pow(sig_s, -1, N)
    u1 = int.from_bytes(digest, "big") * inverse % N
    u2 = sig_r * inverse % N
    return point_add(scalar_multiply(u1, G), scalar_multiply(u2, point))


def verify_digest(public_key: bytes, signature: bytes, digest: bytes) -> bool:
    point = verification_point(public_key, signature, digest)
    return point is not None and point[0] % N == decode_pair(signature)[0]


def verify(public_key: bytes, signature: bytes, message: bytes) -> bool:
    return verify_digest(public_key, signature, sha256(message))


def host_signing_demo(message: bytes) -> None:
    try:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec, utils
    except ImportError as error:
        raise SystemExit("--host-sign requires the optional cryptography package") from error

    signer = ec.generate_private_key(ec.SECP256R1())
    coords = signer.public_key().public_numbers()
    der_signature = signer.sign(message, ec.ECDSA(hashes.SHA256()))
    sig_r, sig_s = utils.decode_dss_signature(der_signature)
    key = coords.x.to_bytes(32, "big") + coords.y.to_bytes(32, "big")
    signature = sig_r.to_bytes(32, "big") + sig_s.to_bytes(32, "big")
    if not verify(key, signature, message) or verify(key, signature, message + b"!"):
        raise SystemExit("ECDSA host signing demo FAIL")
    print(f"New public X || Y: {key.hex()}\nNew signature:     {signature.hex()}")
    print("Host signing PASS: ephemeral key, no private material printed or saved")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-sign", action="store_true", help="also generate and verify a host signature")
    arguments = parser.parse_args()
    digest = sha256(b"sample")
    point = verification_point(SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, digest)
    print(f"SHA-256(sample): {digest.hex()}")
    if point is not None:
        print(f"Calculated r:    {point[0] % N:064x}")
    if not verify_digest(SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, digest) or verify(SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, b"changed"):
        raise SystemExit("ECDSA P-256 FAIL")
    print("ECDSA P-256 PASS: RFC 6979 signature accepted, modified message rejected")
    if arguments.host_sign:
        host_signing_demo(b"sample")
