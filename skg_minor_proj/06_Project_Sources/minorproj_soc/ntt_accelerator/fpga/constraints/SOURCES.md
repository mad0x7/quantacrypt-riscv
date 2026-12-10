# Arty A7-100T constraint provenance

Checked on 15 November 2026. The user selected **Digilent Arty A7-100T**.

- [Digilent Arty A7-100 master XDC](https://github.com/Digilent/digilent-xdc/blob/master/Arty-A7-100-Master.xdc) identifies the Rev. D/E oscillator, UART, reset, and LED package pins used here.
- [Digilent E.0 board definition](https://github.com/Digilent/vivado-boards/blob/master/new/board_files/arty-a7-100/E.0/1.0/board.xml) gives Vivado part `xc7a100tcsg324-1`.
- [Digilent E.2 schematic](https://digilent.com/reference/_media/programmable-logic/arty-a7/arty-a7-e2-sch.pdf) documents the board wiring and voltage rails. See the USB-UART and FPGA-bank sheets.
- [Digilent reference-manual entry](https://digilent.com/reference/programmable-logic/arty-a7/reference-manual) is the board's operating reference. The page itself returned HTTP 403 during preparation; pin/device verification used the accessible official files above.

| Top-level signal | FPGA pin | Meaning |
| --- | --- | --- |
| `clk100_i` | E3 | 100 MHz oscillator |
| `reset_ni` | C2 | Red RESET button / CK_RST, active low |
| `uart_rx_i` | A9 | FTDI transmits; FPGA receives |
| `uart_tx_o` | D10 | FPGA transmits; FTDI receives |
| `led_o[0..3]` | H5, J5, T9, T10 | Four individual user LEDs |

All selected I/O use LVCMOS33. The XDC contains only the pins used by this
design. Do not import the complete master file with unrelated pins enabled.
The board's names `uart_txd_in` and `uart_rxd_out` are from the USB bridge's
perspective; reversing them would break communication.

If opening the serial port holds the design in reset, inspect JP2, which can
connect the USB bridge's modem-control output to CK_RST. With board power off,
remove that reset-link jumper for this demo; leave the power-selection jumper
set as required for USB power. The red RESET button remains connected to C2.
