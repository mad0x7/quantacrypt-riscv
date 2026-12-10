#define LED (*(volatile unsigned int *)0x80000000)
int main(void) {
    unsigned i = 0;
    while (1) LED = (i++ >> 22) & 0xF;   // visible binary counter on the 4 LEDs
}








