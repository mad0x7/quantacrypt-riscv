#include "qc_crypto.h"
#include "wipe.h"

static const uint32_t round_constants[64] = {
  0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u, 0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
  0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u, 0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
  0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu, 0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
  0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u, 0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
  0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u, 0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
  0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u, 0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
  0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u, 0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
  0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u, 0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

static uint32_t rotate_right(uint32_t value, unsigned count) {
  return (value >> count) | (value << (32u - count));
}

static uint32_t read_be32(const uint8_t *bytes) {
  return (uint32_t)bytes[0] << 24 | (uint32_t)bytes[1] << 16 |
         (uint32_t)bytes[2] << 8 | (uint32_t)bytes[3];
}

static void compress(qc_sha256_ctx *ctx, const uint8_t *block) {
  uint32_t schedule[64];
  uint32_t work[8];
  for (unsigned word = 0; word < 16; ++word) schedule[word] = read_be32(block + 4u * word);
  for (unsigned word = 16; word < 64; ++word) {
    uint32_t near = schedule[word - 2];
    uint32_t far = schedule[word - 15];
    uint32_t sigma1 = rotate_right(near, 17) ^ rotate_right(near, 19) ^ (near >> 10);
    uint32_t sigma0 = rotate_right(far, 7) ^ rotate_right(far, 18) ^ (far >> 3);
    schedule[word] = sigma1 + schedule[word - 7] + sigma0 + schedule[word - 16];
  }
  for (unsigned index = 0; index < 8; ++index) work[index] = ctx->state[index];
  for (unsigned round = 0; round < 64; ++round) {
    uint32_t first = work[0];
    uint32_t fifth = work[4];
    uint32_t sum1 = rotate_right(fifth, 6) ^ rotate_right(fifth, 11) ^ rotate_right(fifth, 25);
    uint32_t choose = (fifth & work[5]) ^ (~fifth & work[6]);
    uint32_t temp1 = work[7] + sum1 + choose + round_constants[round] + schedule[round];
    uint32_t sum0 = rotate_right(first, 2) ^ rotate_right(first, 13) ^ rotate_right(first, 22);
    uint32_t majority = (first & work[1]) ^ (first & work[2]) ^ (work[1] & work[2]);
    for (unsigned index = 7; index != 0; --index) work[index] = work[index - 1];
    work[4] += temp1;
    work[0] = temp1 + sum0 + majority;
  }
  for (unsigned index = 0; index < 8; ++index) ctx->state[index] += work[index];
  qc_wipe(schedule, sizeof schedule);
  qc_wipe(work, sizeof work);
}

void qc_sha256_init(qc_sha256_ctx *ctx) {
  static const uint32_t initial[8] = {
    0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
    0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u
  };
  for (unsigned index = 0; index < 8; ++index) ctx->state[index] = initial[index];
  ctx->total_bytes = 0;
}

void qc_sha256_update(qc_sha256_ctx *ctx, const uint8_t *data, size_t length) {
  size_t used = (size_t)ctx->total_bytes & 63u;
  ctx->total_bytes += length;
  while (length != 0) {
    if (used == 0 && length >= QC_SHA256_BLOCK_BYTES) {
      compress(ctx, data);
      data += QC_SHA256_BLOCK_BYTES;
      length -= QC_SHA256_BLOCK_BYTES;
    } else {
      ctx->block[used++] = *data++;
      --length;
      if (used == QC_SHA256_BLOCK_BYTES) {
        compress(ctx, ctx->block);
        used = 0;
      }
    }
  }
}

void qc_sha256_final(qc_sha256_ctx *ctx, uint8_t digest[QC_SHA256_BYTES]) {
  uint64_t bit_length = ctx->total_bytes << 3;
  size_t used = (size_t)ctx->total_bytes & 63u;
  ctx->block[used++] = 0x80;
  if (used > 56) {
    while (used < QC_SHA256_BLOCK_BYTES) ctx->block[used++] = 0;
    compress(ctx, ctx->block);
    used = 0;
  }
  while (used < 56) ctx->block[used++] = 0;
  for (size_t index = QC_SHA256_BLOCK_BYTES; index > 56; --index) {
    ctx->block[index - 1] = (uint8_t)bit_length;
    bit_length >>= 8;
  }
  compress(ctx, ctx->block);
  for (unsigned index = 0; index < 8; ++index) {
    uint32_t word = ctx->state[index];
    digest[4 * index] = (uint8_t)(word >> 24);
    digest[4 * index + 1] = (uint8_t)(word >> 16);
    digest[4 * index + 2] = (uint8_t)(word >> 8);
    digest[4 * index + 3] = (uint8_t)word;
  }
  qc_wipe(ctx, sizeof *ctx);
}

void qc_sha256(const uint8_t *data, size_t length, uint8_t digest[QC_SHA256_BYTES]) {
  qc_sha256_ctx ctx;
  qc_sha256_init(&ctx);
  qc_sha256_update(&ctx, data, length);
  qc_sha256_final(&ctx, digest);
}
