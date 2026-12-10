#include <stddef.h>
#include "platform.h"
#include "board.h"
#include "ntt_accelerator.h"

static void putchar_board(char c) {
  while (*(volatile uint32_t *)(uintptr_t)BOARD_UART_STATUS & 1u) { }
  *(volatile uint32_t *)(uintptr_t)BOARD_UART_TX = (uint8_t)c;
}
void demo_puts(const char *message) {
  while (*message) {
#ifdef QC_UART_CRLF
    if (*message == '\n') putchar_board('\r');
#endif
    putchar_board(*message++);
  }
}
void demo_hex32(uint32_t n) {
  static const char digits[] = "0123456789abcdef";
  for (int shift = 28; shift >= 0; shift -= 4) putchar_board(digits[(n >> shift) & 15]);
}
void demo_hex64(uint64_t n) {
  demo_puts("0x"); demo_hex32(n >> 32); demo_hex32(n);
}
uint64_t demo_cycles(void) {
  uint32_t h1, lo, h2;
  do {
    __asm__ volatile("csrr %0, mcycleh" : "=r"(h1) :: "memory");
    __asm__ volatile("csrr %0, mcycle" : "=r"(lo) :: "memory");
    __asm__ volatile("csrr %0, mcycleh" : "=r"(h2) :: "memory");
  } while (h1 != h2);
  return ((uint64_t)h2 << 32) | lo;
}
void *memcpy(void *restrict dst, const void *restrict src, size_t n) {
  unsigned char *d = dst; const unsigned char *s = src;
  for (size_t i = 0; i < n; ++i) d[i] = s[i];
  return dst;
}
void *memset(void *dst, int value, size_t n) {
  unsigned char *d = dst;
  for (size_t i = 0; i < n; ++i) d[i] = (unsigned char)value;
  return dst;
}
extern uint32_t __stack_bottom[], __stack_top[];
void board_print_stack(void) {
  uint32_t *p = __stack_bottom;
  while (p < __stack_top && *p == 0xa5a5a5a5u) ++p;
  demo_puts("STACK used_bytes="); demo_hex64((uintptr_t)__stack_top - (uintptr_t)p);
  demo_puts(" reserve_bytes=0x00020000\n");
  if (p == __stack_bottom) {
    demo_puts("FAIL: stack reached lower guard\n");
    *(volatile uint32_t *)(uintptr_t)BOARD_GPIO = 15;
    for (;;) __asm__ volatile("wfi");
  }
}
__attribute__((noreturn)) void ibex_finish(int status) {
  ntt_accel_zeroize(BOARD_NTT);
  /* Complete the final UART byte before the simulation observes completion. */
  while (*(volatile uint32_t *)(uintptr_t)BOARD_UART_STATUS & 1u) { }
  *(volatile uint32_t *)(uintptr_t)BOARD_GPIO = status ? 15 : 2;
  for (;;) __asm__ volatile("wfi");
}
__attribute__((noreturn)) void ibex_trap(uint32_t cause, uint32_t pc) {
#ifdef BOARD_EXPECT_BUS_ERROR
  if (cause == BOARD_EXPECT_BUS_ERROR) {
    demo_puts("PASS: expected CPU access exception cause=");demo_hex32(cause);
    demo_puts("\nALL TESTS PASSED\n");ibex_finish(0);
  }
#endif
  demo_puts("TRAP mcause=0x"); demo_hex32(cause);
  demo_puts(" mepc=0x"); demo_hex32(pc); demo_puts("\n");
  ibex_finish(1);
}
