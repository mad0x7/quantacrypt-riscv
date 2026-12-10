module prototype_arty_top #(
  parameter MEM_FILE = "program.mem"
) (
  input  logic       CLK100MHZ,
  input  logic       ck_rst,
  output logic [3:0] led,
  output logic       uart_tx
);
  logic clk, rst_n;
  arty_clock_reset u_clock (.clk100_i(CLK100MHZ), .enable_i(ck_rst), .clk_o(clk), .rst_no(rst_n));

  ibex_ntt_soc #(.MEM_FILE(MEM_FILE)) u_soc (
    .clk_i (clk),
    .rst_ni (rst_n),
    .led_o (led),
    .uart_tx_o (uart_tx),
    .spi_cs_no (), .spi_sck_o (), .spi_mosi_o (), .spi_miso_i (1'b0), .boot_unlocked_o ()
  );
endmodule
