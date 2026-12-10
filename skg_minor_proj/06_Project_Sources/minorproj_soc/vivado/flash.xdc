# Arty A7 configuration flash in single-lane mode. SCK is the dedicated CCLK.
set_property -dict {PACKAGE_PIN L13 IOSTANDARD LVCMOS33} [get_ports flash_cs_n]
set_property -dict {PACKAGE_PIN K17 IOSTANDARD LVCMOS33} [get_ports flash_mosi]
set_property -dict {PACKAGE_PIN K18 IOSTANDARD LVCMOS33} [get_ports flash_miso]
set_property -dict {PACKAGE_PIN L14 IOSTANDARD LVCMOS33} [get_ports flash_wp_n]
set_property -dict {PACKAGE_PIN M14 IOSTANDARD LVCMOS33} [get_ports flash_hold_n]
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 1 [current_design]
# Internal path budgets for the 160 ns SPI period, not a flash datasheet claim.
set_max_delay -datapath_only -from [get_ports flash_miso] 15.000
set_max_delay -datapath_only -from [get_cells -hier -filter {NAME =~ *u_flash/active_q_reg*}] -to [get_ports flash_cs_n] 15.000
set_max_delay -datapath_only -from [get_cells -hier -filter {NAME =~ *u_flash/spi_mosi_o_reg*}] -to [get_ports flash_mosi] 15.000

