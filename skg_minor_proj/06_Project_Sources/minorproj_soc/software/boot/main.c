#include "board.h"
#include "format.h"
#include "mldsa44.h"
#include "platform.h"
#include "provisioned.h"
#include "qc_crypto.h"
#include "wipe.h"

extern void ibex_finish(int status) __attribute__((noreturn));

static uint32_t load_le32(const uint8_t *bytes) {
  return (uint32_t)bytes[0] | (uint32_t)bytes[1] << 8 |
         (uint32_t)bytes[2] << 16 | (uint32_t)bytes[3] << 24;
}

static volatile uint32_t *reg32(uintptr_t address) {
  return (volatile uint32_t *)address;
}

static bool flash_read(uint32_t offset, uint8_t *bytes, size_t length) {
  unsigned ready = 1024;
  while (*reg32(QC_FLASH_STATUS) && --ready) { }
  if (!ready) return false;
  for (size_t index = 0; index < length; offset += 4) {
    *reg32(QC_FLASH_COMMAND) = offset;
    unsigned wait = 1024;
    while (*reg32(QC_FLASH_STATUS) && --wait) { }
    if (!wait) return false;
    uint32_t word = *reg32(QC_FLASH_DATA);
    for (unsigned byte = 0; byte < 4 && index < length; ++byte, ++index) {
      bytes[index] = (uint8_t)word;
      word >>= 8;
    }
  }
  return true;
}

static bool bytes_equal(const uint8_t *left, const uint8_t *right, size_t length) {
  unsigned diff = 0;
  for (size_t index = 0; index < length; ++index) diff |= left[index] ^ right[index];
  return diff == 0;
}

static bool load_record(struct qc_record_output *output) {
  uint8_t record[QC_RECORD_METADATA + QC_RECORD_LIMIT];
  uint8_t tag[QC_HMAC_SHA256_BYTES];
  if (!flash_read(QC_STORAGE_SLOT, record, QC_RECORD_METADATA)) return false;
  uint32_t length = load_le32(record + 16);
  if (!bytes_equal(record, (const uint8_t *)"QCR1", 4) || load_le32(record + 4) != 1 ||
      load_le32(record + 8) != QC_RECORD_ID || load_le32(record + 12) == 0 ||
      length == 0 || length > QC_RECORD_LIMIT) return false;
  size_t authenticated = QC_RECORD_METADATA + length;
  uint32_t tag_offset = (uint32_t)((authenticated + 3) & ~(size_t)3);
  if (!flash_read(QC_STORAGE_SLOT + QC_RECORD_METADATA, record + QC_RECORD_METADATA, length) ||
      !flash_read(QC_STORAGE_SLOT + tag_offset, tag, sizeof tag) ||
      !qc_hmac_sha256_verify(mac_key, sizeof mac_key, record, authenticated, tag) ||
      !qc_aes128_ctr(aes_key, record + 20, record + QC_RECORD_METADATA, output->bytes, length)) {
    return false;
  }
  output->length = length;
  return true;
}

static void reject(const char *reason) __attribute__((noreturn));
static void reject(const char *reason) {
  demo_puts("REJECT ");
  demo_puts(reason);
  demo_puts("\n");
  ibex_finish(1);
}

static void print_decimal(uint32_t value) {
  char digits[sizeof "4294967295"];
  size_t cursor = sizeof digits - 1;
  digits[cursor] = '\0';
  do {
    digits[--cursor] = (char)('0' + value % 10u);
    value /= 10u;
  } while (value != 0);
  demo_puts(digits + cursor);
}

int main(void) {
  uint8_t manifest[QC_MANIFEST_SIZE], ecdsa[QC_P256_RAW_BYTES];
  static uint8_t mldsa[MLDSA44_SIGNATURE_BYTES];
  uint8_t digest[QC_SHA256_BYTES];
  struct qc_record_output *record = (struct qc_record_output *)(uintptr_t)QC_RECORD_RAM;
  uint8_t *image = (uint8_t *)(uintptr_t)QC_RAM_BASE;
  qc_wipe(record, sizeof *record);
  demo_puts("SECURE BOOT\n");
  demo_puts("Reading firmware manifest from SPI flash\n");
  if (!flash_read(QC_BOOT_SLOT, manifest, sizeof manifest)) reject("FLASH");
  uint32_t length = load_le32(manifest + 16);
  if (!bytes_equal(manifest, (const uint8_t *)"QCB1", 4) || load_le32(manifest + 4) != 1 ||
      load_le32(manifest + 20) != 0 || length < 4 || length > QC_IMAGE_LIMIT || length % 4) {
    reject("FORMAT");
  }
  if (load_le32(manifest + 8) != QC_PROFILE_HYBRID) reject("POLICY");
  uint32_t version = load_le32(manifest + 12);
  demo_puts("Checking firmware version: image=");
  print_decimal(version);
  demo_puts(", minimum=");
  print_decimal(QC_VERSION_FLOOR);
  demo_puts("\n");
  if (version < QC_VERSION_FLOOR) {
    demo_puts("Image version is below the minimum\n");
    demo_puts("ROLLBACK detected. Firmware rejected\n");
    ibex_finish(1);
  }
  demo_puts("Version check passed\n");
  demo_puts("Reading firmware payload: ");
  print_decimal(length);
  demo_puts(" bytes\n");
  uint32_t cursor = QC_BOOT_SLOT + sizeof manifest;
  if (!flash_read(cursor, ecdsa, sizeof ecdsa) ||
      !flash_read(cursor + sizeof ecdsa, mldsa, sizeof mldsa) ||
      !flash_read(cursor + sizeof ecdsa + sizeof mldsa, image, length)) reject("FLASH");
  demo_puts("Checking payload SHA-256\n");
  qc_sha256(image, length, digest);
  if (!bytes_equal(digest, manifest + 24, sizeof digest)) {
    demo_puts("SHA-256 mismatch\n");
    demo_puts("Manipulated firmware rejected\n");
    ibex_finish(1);
  }
  demo_puts("SHA256 OK\n");
  if (!qc_ecdsa_p256_verify(ecdsa_public_key, ecdsa, manifest, sizeof manifest)) reject("ECDSA");
  demo_puts("ECDSA OK\n");
  board_set_mode(2);
  board_reset_ntt_stats();
  if (mldsa44_verify(mldsa, sizeof mldsa, manifest, sizeof manifest, NULL, 0, mldsa_public_key)) {
    reject("MLDSA");
  }
  demo_puts("MLDSA OK\n");
  board_print_ntt_stats();
  if (!load_record(record)) reject("STORAGE");
  demo_puts("HMAC AND AES OK\n");
  demo_puts("HANDOFF\n");
  *reg32(QC_BOOT_COMMIT) = length;
  __asm__ volatile("fence iorw, iorw\n\tfence.i" ::: "memory");
  ((void (*)(void))(uintptr_t)QC_RAM_BASE)();
  reject("RETURN");
}
