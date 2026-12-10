#include "board.h"
#include "platform.h"
int main(void) {
  demo_puts("Checking CPU-visible NTT access exception\n");
#if BOARD_EXPECT_BUS_ERROR == 5
  volatile uint32_t value=*(volatile uint32_t *)(uintptr_t)(BOARD_NTT+0xffc);
  (void)value;
#else
  *(volatile uint8_t *)(uintptr_t)BOARD_NTT=1; // peripheral rejects partial strobes
#endif
  demo_puts("FAIL: expected CPU access exception was absent\n");
  return 1;
}
