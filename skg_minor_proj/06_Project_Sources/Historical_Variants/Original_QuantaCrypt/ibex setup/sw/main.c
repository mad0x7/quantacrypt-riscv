#include "soc_regs.h"

static void uart_putc(char c) {
    while ((UART_STATUS & UART_BUSY) != 0u) {
        /* Wait until the transmitter can accept another byte. */
    }
    UART_TX = (uint8_t)c;
}

static void uart_puts(const char *text) {
    while (*text != '\0') {
        uart_putc(*text++);
    }
}

static void uart_put_u32(uint32_t value) {
    char digits[10];
    uint32_t count = 0u;

    /* do/while also prints a single digit when value is zero. */
    do {
        digits[count++] = (char)('0' + (value % 10u));
        value /= 10u;
    } while (value != 0u);

    while (count != 0u) {
        uart_putc(digits[--count]);
    }
}

int main(void) {
    /* Volatile operands keep the calculation observable at runtime. */
    volatile uint32_t a = 12u;
    volatile uint32_t b = 30u;
    uint32_t sum = a + b;

    uart_puts("\r\nHello from my C program on Ibex!\r\n");
    uart_put_u32(a);
    uart_puts(" + ");
    uart_put_u32(b);
    uart_puts(" = ");
    uart_put_u32(sum);
    uart_puts("\r\n");

    GPIO_OUT = 1u;
    uart_puts("Done. Press RESET to run again.\r\n");

    while (1) {
        /* Stay here until the board is reset. */
    }
}