#ifndef QC_CRYPTO_H
#define QC_CRYPTO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define QC_SHA256_BLOCK_BYTES 64u
#define QC_SHA256_BYTES 32u
#define QC_P256_RAW_BYTES 64u
#define QC_HMAC_SHA256_BYTES 32u

typedef struct {
  uint32_t state[8];
  uint64_t total_bytes;
  uint8_t block[QC_SHA256_BLOCK_BYTES];
} qc_sha256_ctx;

typedef struct {
  qc_sha256_ctx inner;
  qc_sha256_ctx outer;
} qc_hmac_sha256_ctx;

void qc_sha256_init(qc_sha256_ctx *ctx);
void qc_sha256_update(qc_sha256_ctx *ctx, const uint8_t *data, size_t length);
void qc_sha256_final(qc_sha256_ctx *ctx, uint8_t digest[QC_SHA256_BYTES]);
void qc_sha256(const uint8_t *data, size_t length, uint8_t digest[QC_SHA256_BYTES]);
void qc_hmac_sha256_init(qc_hmac_sha256_ctx *ctx, const uint8_t *key, size_t key_length);
void qc_hmac_sha256_update(qc_hmac_sha256_ctx *ctx, const uint8_t *data, size_t length);
void qc_hmac_sha256_final(qc_hmac_sha256_ctx *ctx, uint8_t tag[QC_HMAC_SHA256_BYTES]);
void qc_hmac_sha256(const uint8_t *key, size_t key_length, const uint8_t *data,
                    size_t length, uint8_t tag[QC_HMAC_SHA256_BYTES]);
bool qc_hmac_sha256_verify(const uint8_t *key, size_t key_length, const uint8_t *data,
                           size_t length, const uint8_t tag[QC_HMAC_SHA256_BYTES]);
bool qc_ecdsa_p256_verify_digest(const uint8_t public_key[QC_P256_RAW_BYTES],
                                const uint8_t signature[QC_P256_RAW_BYTES],
                                const uint8_t digest[QC_SHA256_BYTES]);
bool qc_ecdsa_p256_verify(const uint8_t public_key[QC_P256_RAW_BYTES],
                         const uint8_t signature[QC_P256_RAW_BYTES],
                         const uint8_t *message, size_t length);
bool qc_aes128_ctr(const uint8_t key[16], const uint8_t initial_counter[16],
                   const uint8_t *input, uint8_t *output, size_t length);

#endif
