#include <stdint.h>
#include "board.h"
#include "format.h"

static void print(const char *message) {
  while (*message) {
    while (*(volatile uint32_t *)(uintptr_t)BOARD_UART_STATUS & 1u) { }
    *(volatile uint32_t *)(uintptr_t)BOARD_UART_TX = (uint8_t)*message++;
  }
  while (*(volatile uint32_t *)(uintptr_t)BOARD_UART_STATUS & 1u) { }
}

__attribute__((section(".text.entry"), noreturn)) void payload_entry(void) {
  static const unsigned char expected[] = "QuantaCrypt authenticated record";
  const volatile struct qc_record_output *record =
      (const volatile struct qc_record_output *)(uintptr_t)QC_RECORD_RAM;
  unsigned diff = record->length ^ (sizeof expected - 1);
  for (unsigned index = 0; index < sizeof expected - 1; ++index) {
    diff |= record->bytes[index] ^ expected[index];
  }
  print(diff ? "PAYLOAD FAIL\r\n" : "CORRECT FIRMWARE Booted\r\n");
  *(volatile uint32_t *)(uintptr_t)BOARD_GPIO = diff ? 15 : 2;
  for (;;) __asm__ volatile("wfi");
}
