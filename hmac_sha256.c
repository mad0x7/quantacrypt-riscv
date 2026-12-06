#include "qc_crypto.h"
#include "wipe.h"

void qc_hmac_sha256_init(qc_hmac_sha256_ctx *ctx, const uint8_t *key, size_t key_length) {
  uint8_t pad[QC_SHA256_BLOCK_BYTES] = {0};
  if (key_length > sizeof pad) {
    qc_sha256(key, key_length, pad);
  } else {
    for (size_t index = 0; index < key_length; ++index) pad[index] = key[index];
  }
  qc_sha256_init(&ctx->inner);
  qc_sha256_init(&ctx->outer);
  for (size_t index = 0; index < sizeof pad; ++index) pad[index] ^= 0x36u;
  qc_sha256_update(&ctx->inner, pad, sizeof pad);
  for (size_t index = 0; index < sizeof pad; ++index) pad[index] ^= 0x36u ^ 0x5cu;
  qc_sha256_update(&ctx->outer, pad, sizeof pad);
  qc_wipe(pad, sizeof pad);
}

void qc_hmac_sha256_update(qc_hmac_sha256_ctx *ctx, const uint8_t *data, size_t length) {
  qc_sha256_update(&ctx->inner, data, length);
}

void qc_hmac_sha256_final(qc_hmac_sha256_ctx *ctx, uint8_t tag[QC_HMAC_SHA256_BYTES]) {
  uint8_t inner_digest[QC_SHA256_BYTES];
  qc_sha256_final(&ctx->inner, inner_digest);
  qc_sha256_update(&ctx->outer, inner_digest, sizeof inner_digest);
  qc_sha256_final(&ctx->outer, tag);
  qc_wipe(inner_digest, sizeof inner_digest);
}

void qc_hmac_sha256(const uint8_t *key, size_t key_length, const uint8_t *data,
                   size_t length, uint8_t tag[QC_HMAC_SHA256_BYTES]) {
  qc_hmac_sha256_ctx ctx;
  qc_hmac_sha256_init(&ctx, key, key_length);
  qc_hmac_sha256_update(&ctx, data, length);
  qc_hmac_sha256_final(&ctx, tag);
}

bool qc_hmac_sha256_verify(const uint8_t *key, size_t key_length, const uint8_t *data,
                           size_t length, const uint8_t tag[QC_HMAC_SHA256_BYTES]) {
  uint8_t expected[QC_HMAC_SHA256_BYTES];
  uint32_t difference = 0;
  qc_hmac_sha256(key, key_length, data, length, expected);
  for (size_t index = 0; index < sizeof expected; ++index) difference |= expected[index] ^ tag[index];
  qc_wipe(expected, sizeof expected);
  return difference == 0;
}
