"""Native C plus educational Python references, with independent oracles."""
import ctypes as ct
import hashlib
import hmac
from pathlib import Path
import random
import subprocess
import sys
import unittest

CRYPTO = Path(__file__).resolve().parents[1]
ROOT = CRYPTO.parent
for path in CRYPTO.glob('*/python'):
    sys.path.insert(0, str(path))
from aes128_ctr import aes128_ctr
from ecdsa_p256 import SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, verify_digest
from hmac_sha256 import hmac_sha256
from sha256 import sha256

LIB = ct.CDLL(str(ROOT / 'build/host/crypto.so'))
PTR, SIZE = ct.c_void_p, ct.c_size_t


class ShaContext(ct.Structure):
    _fields_ = [('state', ct.c_uint32 * 8), ('total_bytes', ct.c_uint64), ('block', ct.c_uint8 * 64)]


class HmacContext(ct.Structure):
    _fields_ = [('inner', ShaContext), ('outer', ShaContext)]


def binding(name, result, *args):
    function = getattr(LIB, 'qc_' + name)
    function.restype, function.argtypes = result, args
    return function


SHA = binding('sha256', None, PTR, SIZE, PTR)
SHA_INIT = binding('sha256_init', None, PTR)
SHA_UPDATE = binding('sha256_update', None, PTR, PTR, SIZE)
SHA_FINAL = binding('sha256_final', None, PTR, PTR)
HMAC = binding('hmac_sha256', None, PTR, SIZE, PTR, SIZE, PTR)
HMAC_INIT = binding('hmac_sha256_init', None, PTR, PTR, SIZE)
HMAC_UPDATE = binding('hmac_sha256_update', None, PTR, PTR, SIZE)
HMAC_FINAL = binding('hmac_sha256_final', None, PTR, PTR)
HMAC_VERIFY = binding('hmac_sha256_verify', ct.c_bool, PTR, SIZE, PTR, SIZE, PTR)
AES = binding('aes128_ctr', ct.c_bool, PTR, PTR, PTR, PTR, SIZE)
ECDSA = binding('ecdsa_p256_verify_digest', ct.c_bool, PTR, PTR, PTR)


class CryptoTests(unittest.TestCase):
    def test_sha256(self):
        rng = random.Random(256)
        for length in [0, 1, 55, 56, 57, 63, 64, 65, 119, 120, 127, 128, 1000]:
            with self.subTest(length=length):
                data = rng.randbytes(length)
                expected = hashlib.sha256(data).digest()
                output = ct.create_string_buffer(32)
                SHA(data, length, output)
                self.assertEqual(output.raw, expected)
                self.assertEqual(sha256(data), expected)
                ctx = ShaContext()
                SHA_INIT(ct.byref(ctx))
                for start in range(0, length, 13):
                    piece = data[start:start + 13]
                    SHA_UPDATE(ct.byref(ctx), piece, len(piece))
                SHA_FINAL(ct.byref(ctx), output)
                self.assertEqual(output.raw, expected)

    def test_hmac_sha256(self):
        data = b'Hi There'
        for key_length in [0, 20, 63, 64, 65, 131]:
            with self.subTest(key_length=key_length):
                key = b'\x0b' * key_length
                tag = hmac.digest(key, data, 'sha256')
                if key_length == 20:
                    self.assertEqual(tag.hex(), 'b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7')
                self.assertEqual(hmac_sha256(key, data), tag)
                output = ct.create_string_buffer(32)
                HMAC(key, key_length, data, len(data), output)
                self.assertEqual(output.raw, tag)
                ctx = HmacContext()
                HMAC_INIT(ct.byref(ctx), key, key_length)
                HMAC_UPDATE(ct.byref(ctx), data[:2], 2)
                HMAC_UPDATE(ct.byref(ctx), data[2:], len(data) - 2)
                HMAC_FINAL(ct.byref(ctx), output)
                self.assertEqual(output.raw, tag)
                self.assertTrue(HMAC_VERIFY(key, key_length, data, len(data), tag))
                self.assertFalse(HMAC_VERIFY(key, key_length, data + b'!', len(data) + 1, tag))
                self.assertFalse(HMAC_VERIFY(key, key_length, data, len(data), tag[:-1] + bytes([tag[-1] ^ 1])))

    def test_aes128_ctr(self):
        key = bytes.fromhex('2b7e151628aed2a6abf7158809cf4f3c')
        counter = bytes.fromhex('f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff')
        data = bytes.fromhex('6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51'
                             '30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710')
        known = bytes.fromhex('874d6191b620e3261bef6864990db6ce9806f66b7970fdff8617187bb9fffdff'
                              '5ae4df3edbd5d35e5b4f09020db03eab1e031dda2fbe03d1792170a0f3009cee')
        for length in [0, 1, 15, 16, 17, 63, 64]:
            with self.subTest(length=length):
                buffer = ct.create_string_buffer(data[:length], length)
                self.assertTrue(AES(key, counter, buffer, buffer, length))
                self.assertEqual(buffer.raw, known[:length])
                self.assertEqual(aes128_ctr(key, counter, data[:length]), known[:length])
                self.assertTrue(AES(key, counter, buffer, buffer, length))
                self.assertEqual(buffer.raw, data[:length])
        for length in [39, 256, 1027]:
            data = random.Random(length).randbytes(length)
            expected = subprocess.check_output(['openssl', 'enc', '-aes-128-ctr', '-K', key.hex(),
                                                '-iv', counter.hex()], input=data)
            output = ct.create_string_buffer(length)
            self.assertTrue(AES(key, counter, data, output, length))
            self.assertEqual(output.raw, expected)
        last = bytes([255]) * 16
        output = ct.create_string_buffer(b'X' * 17, 17)
        self.assertTrue(AES(key, last, bytes(16), output, 16))
        before = output.raw
        self.assertFalse(AES(key, last, bytes(17), output, 17))
        self.assertEqual(output.raw, before)
        with self.assertRaises(ValueError):
            aes128_ctr(key, last, bytes(17))

    def test_ecdsa_p256(self):
        digest = hashlib.sha256(b'sample').digest()
        changed_signature = bytes([SAMPLE_SIGNATURE[0] ^ 1]) + SAMPLE_SIGNATURE[1:]
        checks = [(SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, digest, True),
                  (SAMPLE_PUBLIC_KEY, SAMPLE_SIGNATURE, hashlib.sha256(b'changed').digest(), False),
                  (SAMPLE_PUBLIC_KEY, changed_signature, digest, False),
                  (SAMPLE_PUBLIC_KEY, bytes(64), digest, False),
                  (bytes(64), SAMPLE_SIGNATURE, digest, False)]
        for key, sig, value, expected in checks:
            self.assertEqual(ECDSA(key, sig, value), expected)
            self.assertEqual(verify_digest(key, sig, value), expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
