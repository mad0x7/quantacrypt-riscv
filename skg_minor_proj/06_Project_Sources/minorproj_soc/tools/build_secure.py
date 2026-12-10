"""Build boot ROM and signed SPI fixtures using OpenSSL (demo keys only)."""
import hashlib
import hmac
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'soc_prototype/tools'))
from common import CORE, INCLUDE_FLAGS, array, run

OUT = ROOT / 'build/firmware'
CRYPTO = ROOT / 'encryption_algorithms'
P256 = CRYPTO / 'vendor/p256-m'
BOOT = ROOT / 'software/boot'
PAYLOAD = ROOT / 'software/payload'
PLATFORM = ROOT / 'soc_prototype/sw'
DEFINE = dict(re.findall(r'^#define (QC_\w+) (0x[0-9a-fA-F]+|[0-9]+)u$',
                         (BOOT / 'format.h').read_text(), flags=re.M))
AES_KEY = bytes.fromhex('ba3d469674c9684aa75cc9fc22591cd7')
MAC_KEY = hashlib.sha256(b'QuantaCrypt public demo record MAC key').digest()
IMAGE_LIMIT = int(DEFINE['QC_IMAGE_LIMIT'], 0)
SLOT = int(DEFINE['QC_BOOT_SLOT'], 0)
RECORD_OFFSET = int(DEFINE['QC_STORAGE_SLOT'], 0) - SLOT


def openssl(*args, data=None):
    return subprocess.run(['openssl', *map(str, args)], input=data,
                          stdout=subprocess.PIPE, check=True).stdout


def der_signature(der):
    if der[:1] != b'\x30' or der[1] != len(der) - 2:
        raise ValueError('Unexpected P-256 signature encoding')
    cursor = 2
    scalars = []
    for _ in range(2):
        if der[cursor] != 2:
            raise ValueError('Expected DER INTEGER')
        length = der[cursor + 1]
        value = int.from_bytes(der[cursor + 2:cursor + 2 + length], 'big', signed=True)
        scalars.append(value.to_bytes(32, 'big'))
        cursor += 2 + length
    if cursor != len(der):
        raise ValueError('Unexpected trailing signature bytes')
    return b''.join(scalars)


def public_key(pem, prefix, length):
    encoded = openssl('pkey', '-in', pem, '-pubout', '-outform', 'DER')
    if not encoded.startswith(prefix) or len(encoded) != len(prefix) + length:
        raise ValueError('Unexpected key encoding')
    return encoded[len(prefix):]


def compile_image(name, directory, sources, flags):
    prefix = os.environ.get('RISCV_PREFIX', 'riscv64-unknown-elf-')
    elf = OUT / f'{name}.elf'
    binary = OUT / f'{name}.bin'
    includes = [*INCLUDE_FLAGS, f'-I{OUT}', f'-I{BOOT}', f'-I{CRYPTO / "include"}', f'-I{P256}']
    run([prefix + 'gcc', *flags, *includes, '-nostdlib', '-nostartfiles',
         '-Wl,--gc-sections,--no-relax', f'-Wl,-Map,{elf.with_suffix(".map")}',
         '-T', directory / 'link.ld', *sources, '-lgcc', '-o', elf])
    run([prefix + 'objcopy', '-O', 'binary', elf, binary])
    run([prefix + 'size', elf])
    return binary.read_bytes()


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    keys = OUT / 'demo-keys'
    keys.mkdir(mode=0o700, exist_ok=True)
    os.umask(0o077)
    p256 = keys / 'p256.pem'
    mldsa = keys / 'mldsa.pem'
    for key, params in [(p256, ['-algorithm', 'EC', '-pkeyopt', 'ec_paramgen_curve:P-256']),
                        (mldsa, ['-algorithm', 'ML-DSA-44'])]:
        if not key.exists():
            temporary = key.with_suffix('.tmp')
            openssl('genpkey', *params, '-out', temporary)
            temporary.replace(key)
    p256_raw = public_key(p256, bytes.fromhex('3059301306072a8648ce3d020106082a8648ce3d03010703420004'), 64)
    mldsa_raw = public_key(mldsa, bytes.fromhex('30820532300b06096086480165030403110382052100'), 1312)
    (OUT / 'provisioned.h').write_text('#include <stdint.h>\n' +
        array('ecdsa_public_key', p256_raw) + array('mldsa_public_key', mldsa_raw) +
        array('aes_key', AES_KEY) + array('mac_key', MAC_KEY))
    flags = ['-std=c11', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-fwrapv',
             '-march=rv32imc_zicsr_zifencei', '-mabi=ilp32', '-mcmodel=medany',
             '-msmall-data-limit=0', '-ffreestanding', '-fno-builtin', '-ffunction-sections', '-fdata-sections']
    payload = compile_image('payload', PAYLOAD, [PAYLOAD / 'main.c'], flags)
    payload += bytes(-len(payload) % 4)
    if not 4 <= len(payload) <= IMAGE_LIMIT:
        raise ValueError('Invalid payload size')
    firmware = compile_image('boot', BOOT, [*CORE, PLATFORM / 'start.S', PLATFORM / 'board_platform.c',
        BOOT / 'main.c', *sorted(CRYPTO.glob('*/src/*.c')), P256 / 'p256-m.c'],
        flags + ['-DMLDSA44_IBEX', '-DDEFAULT_NTT_MODE=2', '-DMUL64_IS_CONSTANT_TIME', '-DQC_UART_CRLF'])
    if len(firmware) > 65536:
        raise ValueError('Boot firmware overflows ROM')
    rom = firmware.ljust(65536, b'\0')
    (OUT / 'boot.mem').write_text(''.join(f'{word:08x}\n' for word, in struct.iter_unpack('<I', rom)))

    def boot_package(version, profile):
        header = struct.pack('<4s5I32s', b'QCB1', 1, profile, version, len(payload), 0,
                             hashlib.sha256(payload).digest())
        assert len(header) == int(DEFINE['QC_MANIFEST_SIZE'], 0)
        manifest = OUT / 'signing-input.bin'
        manifest.write_bytes(header)
        classical = der_signature(openssl('dgst', '-sha256', '-sign', p256, manifest))
        pq = openssl('pkeyutl', '-sign', '-inkey', mldsa, '-rawin', '-in', manifest)
        if len(pq) != 2420:
            raise ValueError('Unexpected ML-DSA-44 signature length')
        return header + classical + pq + payload

    def record_package(counter):
        cleartext = b'QuantaCrypt authenticated record'
        metadata = struct.pack('<4s4I16s', b'QCR1', 1, 1, 1, len(cleartext), counter)
        assert len(metadata) == int(DEFINE['QC_RECORD_METADATA'], 0)
        ciphertext = openssl('enc', '-aes-128-ctr', '-K', AES_KEY.hex(), '-iv', counter.hex(), data=cleartext)
        body = metadata + ciphertext
        return body + bytes(-len(body) % 4) + hmac.digest(MAC_KEY, body, 'sha256')

    def changed(data, offset):
        return data[:offset] + bytes([data[offset] ^ 1]) + data[offset + 1:]

    packages = OUT / 'flash'
    packages.mkdir(exist_ok=True)
    version = int(DEFINE['QC_VERSION_FLOOR'], 0)
    profile = int(DEFINE['QC_PROFILE_HYBRID'], 0)
    valid = boot_package(version, profile)
    record = record_package(bytes.fromhex('d41de63ab08086290752cdde00000000'))
    cases = {
        'valid': (valid, record), 'digest': (changed(valid, len(valid) - 1), record),
        'format': (changed(valid, 0), record), 'length': (changed(valid, 19), record),
        'ecdsa': (changed(valid, 56), record), 'mldsa': (changed(valid, 120 + 100), record),
        'rollback': (boot_package(version - 1, profile), record),
        'policy': (boot_package(version, 1), record),
        'storage': (valid, changed(record, 36)), 'counter': (valid, changed(record, 20)),
        'tag': (valid, changed(record, len(record) - 1)),
        'record-length': (valid, changed(record, 19)),
    }
    for name, (image, storage) in cases.items():
        (packages / f'{name}.bin').write_bytes(image.ljust(RECORD_OFFSET, b'\xff') + storage)
    shutil.copyfile(packages / 'valid.bin', OUT / 'flash-slot.bin')
    print(f'ROM initialized: {len(firmware)} of 65536 bytes; signed payload: {len(payload)} bytes')
    print(f'Flash slot starts at 0x{SLOT:06x}, record at 0x{SLOT + RECORD_OFFSET:06x}')
    for artifact in ['boot.mem', 'flash-slot.bin', 'payload.elf']:
        print(hashlib.sha256((OUT / artifact).read_bytes()).hexdigest(), artifact)


if __name__ == '__main__':
    main()
