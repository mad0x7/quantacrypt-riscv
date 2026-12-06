#include "qc_crypto.h"
#include "p256-m.h"

bool qc_ecdsa_p256_verify_digest(const uint8_t public_key[QC_P256_RAW_BYTES],
                                const uint8_t signature[QC_P256_RAW_BYTES],
                                const uint8_t digest[QC_SHA256_BYTES]) {
  return p256_ecdsa_verify(signature, public_key, digest, QC_SHA256_BYTES) == P256_SUCCESS;
}

bool qc_ecdsa_p256_verify(const uint8_t public_key[QC_P256_RAW_BYTES],
                         const uint8_t signature[QC_P256_RAW_BYTES],
                         const uint8_t *message, size_t length) {
  uint8_t digest[QC_SHA256_BYTES];
  qc_sha256(message, length, digest);
  return qc_ecdsa_p256_verify_digest(public_key, signature, digest);
}
