#include "qc_crypto.h"
#include "soc_regs.h"

#define CYCLES_PER_US (SOC_CLOCK_HZ / 1000000u)

void *memset(void *destination, int value, size_t length) {
  uint8_t *bytes = destination;
  for (size_t index = 0; index < length; ++index) bytes[index] = (uint8_t)value;
  return destination;
}

static bool equal_bytes(const uint8_t *actual, const uint8_t *expected, size_t length) {
  for (size_t index = 0; index < length; ++index) {
    if (actual[index] != expected[index]) return false;
  }
  return true;
}

static void uart_putc(char value) {
  while ((UART_STATUS & UART_BUSY) != 0u) { }
  UART_TX = (uint8_t)value;
}

static void uart_puts(const char *text) {
  while (*text != '\0') uart_putc(*text++);
}

static void uart_u32(uint32_t value) {
  char digits[10];
  size_t used = 0;
  do {
    digits[used++] = (char)('0' + value % 10u);
    value /= 10u;
  } while (value != 0);
  while (used != 0) uart_putc(digits[--used]);
}

static uint32_t cycle_count(void) {
  uint32_t count;
  __asm__ volatile ("csrr %0, mcycle" : "=r"(count) :: "memory");
  return count;
}

static void measure(const char *operation, uint32_t cycles) {
  uint32_t hundredths = (cycles % CYCLES_PER_US) * 100u / CYCLES_PER_US;
  uart_puts("  MEASURE ");
  uart_puts(operation);
  uart_puts(": ");
  uart_u32(cycles);
  uart_puts(" cycles (");
  uart_u32(cycles / CYCLES_PER_US);
  uart_putc('.');
  if (hundredths < 10u) uart_putc('0');
  uart_u32(hundredths);
  uart_puts(" us)\r\n");
}

static void show_bytes(const char *name, const uint8_t *value, size_t length) {
  static const char digits[] = "0123456789abcdef";
  uart_puts("  VALUE ");
  uart_puts(name);
  uart_puts(": ");
  for (size_t index = 0; index < length; ++index) {
    uart_putc(digits[value[index] >> 4]);
    uart_putc(digits[value[index] & 0xfu]);
  }
  uart_puts("\r\n");
}

static bool report(const char *prefix, const char *name, bool passed) {
  uart_puts(prefix);
  uart_puts(name);
  uart_puts(passed ? ": PASS\r\n" : ": FAIL\r\n");
  return passed;
}

static bool test_aes128_ctr(void) {
  static const uint8_t key[16] = "\x2b\x7e\x15\x16\x28\xae\xd2\xa6\xab\xf7\x15\x88\x09\xcf\x4f\x3c";
  static const uint8_t counter[16] = "\xf0\xf1\xf2\xf3\xf4\xf5\xf6\xf7\xf8\xf9\xfa\xfb\xfc\xfd\xfe\xff";
  static const uint8_t plaintext[64] =
      "\x6b\xc1\xbe\xe2\x2e\x40\x9f\x96\xe9\x3d\x7e\x11\x73\x93\x17\x2a"
      "\xae\x2d\x8a\x57\x1e\x03\xac\x9c\x9e\xb7\x6f\xac\x45\xaf\x8e\x51"
      "\x30\xc8\x1c\x46\xa3\x5c\xe4\x11\xe5\xfb\xc1\x19\x1a\x0a\x52\xef"
      "\xf6\x9f\x24\x45\xdf\x4f\x9b\x17\xad\x2b\x41\x7b\xe6\x6c\x37\x10";
  static const uint8_t ciphertext[64] =
      "\x87\x4d\x61\x91\xb6\x20\xe3\x26\x1b\xef\x68\x64\x99\x0d\xb6\xce"
      "\x98\x06\xf6\x6b\x79\x70\xfd\xff\x86\x17\x18\x7b\xb9\xff\xfd\xff"
      "\x5a\xe4\xdf\x3e\xdb\xd5\xd3\x5e\x5b\x4f\x09\x02\x0d\xb0\x3e\xab"
      "\x1e\x03\x1d\xda\x2f\xbe\x03\xd1\x79\x21\x70\xa0\xf3\x00\x9c\xee";
  static const uint8_t last_counter[16] =
      "\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff";
  uint8_t output[sizeof plaintext] = {0};
  uint32_t begin = cycle_count();
  bool encrypted = qc_aes128_ctr(key, counter, plaintext, output, sizeof output);
  uint32_t elapsed = cycle_count() - begin;
  measure("AES encrypt 64 B", elapsed);
  show_bytes("Ciphertext block 1", output, 16);
  bool passed = report("  CHECK ", "NIST ciphertext (all 4 blocks)",
                       encrypted && equal_bytes(output, ciphertext, sizeof output));

  begin = cycle_count();
  bool decrypted = qc_aes128_ctr(key, counter, ciphertext, output, sizeof output);
  elapsed = cycle_count() - begin;
  measure("AES decrypt 64 B", elapsed);
  passed &= report("  CHECK ", "NIST plaintext (all 4 blocks)",
                   decrypted && equal_bytes(output, plaintext, sizeof output));

  for (size_t index = 0; index < sizeof output; ++index) output[index] = plaintext[index];
  bool partial = qc_aes128_ctr(key, counter, output, output, sizeof output - 1);
  passed &= report("  CHECK ", "In-place 63 B; last byte untouched",
                   partial && equal_bytes(output, ciphertext, sizeof output - 1) &&
                   output[sizeof output - 1] == plaintext[sizeof output - 1]);

  for (size_t index = 0; index < sizeof output; ++index) output[index] = plaintext[index];
  bool wrap = qc_aes128_ctr(key, last_counter, plaintext, output, 17);
  passed &= report("  CHECK ", "Counter wrap rejected; output unchanged",
                   !wrap && equal_bytes(output, plaintext, sizeof output));
  return passed;
}

static bool test_sha256(void) {
  static const uint8_t short_message[] = "abc";
  static const uint8_t boundary_message[] = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
  static const uint8_t short_digest[QC_SHA256_BYTES] =
      "\xba\x78\x16\xbf\x8f\x01\xcf\xea\x41\x41\x40\xde\x5d\xae\x22\x23"
      "\xb0\x03\x61\xa3\x96\x17\x7a\x9c\xb4\x10\xff\x61\xf2\x00\x15\xad";
  static const uint8_t boundary_digest[QC_SHA256_BYTES] =
      "\x24\x8d\x6a\x61\xd2\x06\x38\xb8\xe5\xc0\x26\x93\x0c\x3e\x60\x39"
      "\xa3\x3c\xe4\x59\x64\xff\x21\x67\xf6\xec\xed\xd4\x19\xdb\x06\xc1";
  uint8_t digest[QC_SHA256_BYTES] = {0};
  uint32_t begin = cycle_count();
  qc_sha256(short_message, sizeof short_message - 1, digest);
  uint32_t elapsed = cycle_count() - begin;
  measure("SHA-256 hash 3 B", elapsed);
  show_bytes("Digest of abc", digest, sizeof digest);
  bool passed = report("  CHECK ", "Known abc digest", equal_bytes(digest, short_digest, sizeof digest));

  qc_sha256_ctx ctx;
  begin = cycle_count();
  qc_sha256_init(&ctx);
  qc_sha256_update(&ctx, boundary_message, 13);
  qc_sha256_update(&ctx, boundary_message + 13, sizeof boundary_message - 1 - 13);
  qc_sha256_final(&ctx, digest);
  elapsed = cycle_count() - begin;
  measure("SHA-256 stream 56 B (13 + 43)", elapsed);
  passed &= report("  CHECK ", "Known digest at 56-byte padding boundary",
                   equal_bytes(digest, boundary_digest, sizeof digest));
  return passed;
}

static bool test_hmac_sha256(void) {
  static const uint8_t message[] = "Hi There";
  static const uint8_t long_key_message[] = "Test Using Larger Than Block-Size Key - Hash Key First";
  static const uint8_t expected[QC_HMAC_SHA256_BYTES] =
      "\xb0\x34\x4c\x61\xd8\xdb\x38\x53\x5c\xa8\xaf\xce\xaf\x0b\xf1\x2b"
      "\x88\x1d\xc2\x00\xc9\x83\x3d\xa7\x26\xe9\x37\x6c\x2e\x32\xcf\xf7";
  static const uint8_t long_key_expected[QC_HMAC_SHA256_BYTES] =
      "\x60\xe4\x31\x59\x1e\xe0\xb6\x7f\x0d\x8a\x26\xaa\xcb\xf5\xb7\x7f"
      "\x8e\x0b\xc6\x21\x37\x28\xc5\x14\x05\x46\x04\x0f\x0e\xe3\x7f\x54";
  uint8_t key[20], long_key[131], tag[QC_HMAC_SHA256_BYTES] = {0};
  for (size_t index = 0; index < sizeof key; ++index) key[index] = 0x0b;
  for (size_t index = 0; index < sizeof long_key; ++index) long_key[index] = 0xaa;
  uint32_t begin = cycle_count();
  qc_hmac_sha256(key, sizeof key, message, sizeof message - 1, tag);
  uint32_t elapsed = cycle_count() - begin;
  measure("HMAC tag 8 B (20 B key)", elapsed);
  show_bytes("RFC 4231 case 1 tag", tag, sizeof tag);
  bool passed = report("  CHECK ", "RFC 4231 case 1 tag", equal_bytes(tag, expected, sizeof tag));
  passed &= report("  CHECK ", "Known tag accepted",
                   qc_hmac_sha256_verify(key, sizeof key, message, sizeof message - 1, expected));
  for (size_t index = 0; index < sizeof tag; ++index) tag[index] = expected[index];
  tag[0] ^= 1u;
  passed &= report("  CHECK ", "Modified tag rejected",
                   !qc_hmac_sha256_verify(key, sizeof key, message, sizeof message - 1, tag));

  begin = cycle_count();
  qc_hmac_sha256(long_key, sizeof long_key, long_key_message, sizeof long_key_message - 1, tag);
  elapsed = cycle_count() - begin;
  measure("HMAC tag 54 B (131 B key)", elapsed);
  passed &= report("  CHECK ", "RFC 4231 case 6 long-key tag",
                   equal_bytes(tag, long_key_expected, sizeof tag));
  return passed;
}

static bool test_ecdsa_p256(void) {
  static const uint8_t public_key[QC_P256_RAW_BYTES] =
      "\x60\xfe\xd4\xba\x25\x5a\x9d\x31\xc9\x61\xeb\x74\xc6\x35\x6d\x68"
      "\xc0\x49\xb8\x92\x3b\x61\xfa\x6c\xe6\x69\x62\x2e\x60\xf2\x9f\xb6"
      "\x79\x03\xfe\x10\x08\xb8\xbc\x99\xa4\x1a\xe9\xe9\x56\x28\xbc\x64"
      "\xf2\xf1\xb2\x0c\x2d\x7e\x9f\x51\x77\xa3\xc2\x94\xd4\x46\x22\x99";
  static const uint8_t signature[QC_P256_RAW_BYTES] =
      "\xef\xd4\x8b\x2a\xac\xb6\xa8\xfd\x11\x40\xdd\x9c\xd4\x5e\x81\xd6"
      "\x9d\x2c\x87\x7b\x56\xaa\xf9\x91\xc3\x4d\x0e\xa8\x4e\xaf\x37\x16"
      "\xf7\xcb\x1c\x94\x2d\x65\x7c\x41\xd4\x36\xc7\xa1\xb6\xe2\x9f\x65"
      "\xf3\xe9\x00\xdb\xb9\xaf\xf4\x06\x4d\xc4\xab\x2f\x84\x3a\xcd\xa8";
  static const uint8_t invalid_signature[QC_P256_RAW_BYTES] = {0};
  uint8_t digest[QC_SHA256_BYTES] =
      "\xaf\x2b\xdb\xe1\xaa\x9b\x6e\xc1\xe2\xad\xe1\xd6\x94\xf4\x1f\xc7"
      "\x1a\x83\x1d\x02\x68\xe9\x89\x15\x62\x11\x3d\x8a\x62\xad\xd1\xbf";
  uint32_t begin = cycle_count();
  bool verified = qc_ecdsa_p256_verify_digest(public_key, signature, digest);
  uint32_t elapsed = cycle_count() - begin;
  measure("ECDSA verify 1 signature (precomputed 32 B digest)", elapsed);
  bool passed = report("  CHECK ", "RFC 6979 signature accepted", verified);
  passed &= report("  CHECK ", "Zero signature rejected",
                   !qc_ecdsa_p256_verify_digest(public_key, invalid_signature, digest));
  digest[0] ^= 1u;
  passed &= report("  CHECK ", "Modified digest rejected",
                   !qc_ecdsa_p256_verify_digest(public_key, signature, digest));
  return passed;
}

int main(void) {
  static const struct {
    const char *name;
    bool (*run)(void);
  } tests[] = {
    {"AES-128-CTR", test_aes128_ctr},
    {"SHA-256", test_sha256},
    {"HMAC-SHA-256", test_hmac_sha256},
    {"ECDSA P-256", test_ecdsa_p256},
  };
  const size_t test_count = sizeof tests / sizeof tests[0];
  const uint32_t mode = GPIO_SWITCHES;
  bool passed = mode <= test_count;
  uart_puts("CRYPTO BENCH START\r\nMODE: ");
  uart_puts(!passed ? "INVALID" : mode == 0 ? "ALL" : tests[mode - 1].name);
  uart_puts("\r\nCLOCK_HZ: ");
  uart_u32(SOC_CLOCK_HZ);
  uart_puts("\r\n");
  if (!passed) {
    uart_puts("Use SW2:SW1:SW0 from 000 through 100 and press RESET.\r\n");
  } else {
    for (size_t index = 0; index < test_count; ++index) {
      if (mode != 0 && mode != index + 1) continue;
      uart_puts("TEST ");
      uart_puts(tests[index].name);
      uart_puts("\r\n");
      passed &= report("RESULT ", tests[index].name, tests[index].run());
    }
  }
  uart_puts(passed ? "CRYPTO BENCH PASSED\r\n" : "CRYPTO BENCH FAILED\r\n");
  while ((UART_STATUS & UART_BUSY) != 0u) { }
  GPIO_OUT = passed ? 5u : 15u;
  return 0;
}
