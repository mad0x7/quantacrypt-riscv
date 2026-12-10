# Digilent Arty A7-100T Rev. D/E. Verified against Digilent's master XDC
# and E.2 schematic on 2026-11-15; see SOURCES.md. FPGA: xc7a100tcsg324-1.
# Names describe direction AT THE FPGA: FTDI TXD -> FPGA RX on A9.
set_property -dict {PACKAGE_PIN E3 IOSTANDARD LVCMOS33} [get_ports clk100_i]
create_clock -name clk100 -period 10.000 [get_ports clk100_i]

set_property -dict {PACKAGE_PIN C2 IOSTANDARD LVCMOS33} [get_ports reset_ni]
set_property -dict {PACKAGE_PIN A9 IOSTANDARD LVCMOS33} [get_ports uart_rx_i]
set_property -dict {PACKAGE_PIN D10 IOSTANDARD LVCMOS33} [get_ports uart_tx_o]
set_property -dict {PACKAGE_PIN H5 IOSTANDARD LVCMOS33} [get_ports {led_o[0]}]
set_property -dict {PACKAGE_PIN J5 IOSTANDARD LVCMOS33} [get_ports {led_o[1]}]
set_property -dict {PACKAGE_PIN T9 IOSTANDARD LVCMOS33} [get_ports {led_o[2]}]
set_property -dict {PACKAGE_PIN T10 IOSTANDARD LVCMOS33} [get_ports {led_o[3]}]
set_property SLEW SLOW [get_ports {uart_tx_o led_o[*]}]
set_property DRIVE 8 [get_ports {uart_tx_o led_o[*]}]

# 3.3 V configuration bank supply. No configuration flash is used by this flow.
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]

# MMCM generated clocks are derived automatically from the 100 MHz input.
# The UART receiver synchronizes its unrelated external input. Exclude only
# the incoming asynchronous path; KEEP the synchronizer's FF-to-FF path timed.
set rx_first_d [get_pins -hier -filter {NAME =~ */rx_meta_q_reg/D}]
if {[llength $rx_first_d] != 1} {
    error "Expected exactly one UART rx_meta_q first-stage D pin; inspect RTL hierarchy."
}
set_false_path -from [get_ports uart_rx_i] -to $rx_first_d

# External reset asserts asynchronously. MMCM LOCKED also asserts the reset
# synchronizer asynchronously. Its output releases on clk25 edges, and the
# downstream reset recovery/removal paths remain timed.
set_false_path -from [get_ports reset_ni]
set reset_sync_cells [get_cells -hier -filter {NAME =~ */release_q_reg*}]
set mmcm_locked [get_pins -hier -filter {NAME =~ */u_mmcm/LOCKED}]
if {[llength $reset_sync_cells] != 3 || [llength $mmcm_locked] != 1} {
    error "Expected three reset synchronizer cells and one MMCM LOCKED pin."
}
# Cell endpoints avoid assuming a mapped CLR pin name during synthesis.
# Only paths originating at LOCKED are excepted; FF-to-FF paths stay timed.
set_false_path -from $mmcm_locked -to $reset_sync_cells

# UART TX is sampled by an unrelated UART receiver; LEDs have no external
# capture clock. These are explicit asynchronous board-interface exceptions,
# not exceptions on the NTT datapath. No synchronous I/O delay is invented.
set_false_path -to [get_ports {uart_tx_o led_o[*]}]
