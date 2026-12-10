#ifndef PROTOTYPE_BOARD_H
#define PROTOTYPE_BOARD_H
#include <stdint.h>
#define BOARD_CLOCK_HZ 25000000u
#define BOARD_RAM_BYTES 0x40000u
#define BOARD_GPIO 0x80000000u
#define BOARD_UART_TX 0x80001000u
#define BOARD_UART_STATUS 0x80001004u
#define BOARD_NTT 0x80002000u
#define BOARD_POLL_LIMIT 200000u
void board_set_mode(unsigned mode);
unsigned board_get_mode(void);
void board_sw_ntt(int32_t a[256]);
void board_sw_invntt(int32_t a[256]);
void board_transform(int32_t a[256], int inverse);
uint32_t board_canonical(int32_t x);
void board_print_stack(void);
void board_print_ntt_stats(void);
void board_reset_ntt_stats(void);
int board_ntt_selftest(void);
#endif
