
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, hmac

# AES-128 secret key: 16 bytes = 128 bits
key = bytes.fromhex("00112233445566778899aabbccddeeff")

# 16-byte counter initialization value for CTR mode
nonce = bytes.fromhex("0102030405060708090a0b0c0d0e0f10")

# Example firmware data
plaintext = b"RISC-V secure boot firmware"

# Separate key for HMAC integrity protection (demo only)
mac_key = bytes.fromhex("ffeeddccbbaa99887766554433221100")

# ---------------- ENCRYPTION ----------------

encryptor = Cipher(
    algorithms.AES(key),
    modes.CTR(nonce)
).encryptor()

ciphertext = encryptor.update(plaintext) + encryptor.finalize()

# ---------------- INTEGRITY PROTECTION ----------------

h = hmac.HMAC(mac_key, hashes.SHA256())
h.update(nonce + ciphertext)
tag = h.finalize()

# ---------------- DECRYPTION ----------------

decryptor = Cipher(
    algorithms.AES(key),
    modes.CTR(nonce)
).decryptor()

decrypted = decryptor.update(ciphertext) + decryptor.finalize()

# ---------------- DISPLAY RESULTS ----------------

print("AES-128-CTR SECURE STORAGE DEMO")
print("Plaintext        :", plaintext.decode())
print("AES-128 Key (hex):", key.hex())
print("Nonce (hex)      :", nonce.hex())
print("Ciphertext (hex) :", ciphertext.hex())
print("HMAC-SHA-256     :", tag.hex())
print("Decrypted text   :", decrypted.decode())

print(
    "Verification     :",
    "SUCCESS" if decrypted == plaintext else "FAILED"
)
