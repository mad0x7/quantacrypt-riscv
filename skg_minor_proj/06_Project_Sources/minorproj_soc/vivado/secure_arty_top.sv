module secure_arty_top #(
  parameter MEM_FILE = "boot.mem"
) (
  input  logic CLK100MHZ,
  input  logic ck_rst,
  output logic [3:0] led,
  output logic uart_tx,
  output logic flash_cs_n,
  output logic flash_mosi,
  input  logic flash_miso,
  output logic flash_wp_n,
  output logic flash_hold_n
);
  logic clock_25, rst_n, eos, flash_sck;
  arty_clock_reset u_clock (
    .clk100_i(CLK100MHZ), .enable_i(ck_rst && eos), .clk_o(clock_25), .rst_no(rst_n)
  );
  STARTUPE2 u_startup (
    .CFGCLK(), .CFGMCLK(), .EOS(eos), .PREQ(),
    .CLK(1'b0), .GSR(1'b0), .GTS(1'b0), .KEYCLEARB(1'b1), .PACK(1'b0),
    .USRCCLKO(flash_sck), .USRCCLKTS(!eos), .USRDONEO(1'b1), .USRDONETS(1'b1)
  );
  assign flash_wp_n = 1'b1;
  assign flash_hold_n = 1'b1;
  ibex_ntt_soc #(.MEM_FILE(MEM_FILE), .SECURE_BOOT(1'b1)) u_soc (
    .clk_i(clock_25), .rst_ni(rst_n), .led_o(led), .uart_tx_o(uart_tx),
    .spi_cs_no(flash_cs_n), .spi_sck_o(flash_sck), .spi_mosi_o(flash_mosi),
    .spi_miso_i(flash_miso), .boot_unlocked_o()
  );
endmodule
