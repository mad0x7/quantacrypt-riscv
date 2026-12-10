`timescale 1ns/1ps
module ntt_fpga_top (
  input  logic       clk100_i,
  input  logic       reset_ni,
  input  logic       uart_rx_i,
  output logic       uart_tx_o,
  output logic [3:0] led_o
);
  wire clk25, rst25_n;
  logic [23:0] heartbeat_count_q;
  logic heartbeat_q;
  ntt_fpga_clock_reset u_clock_reset (
    .clk100_i(clk100_i), .reset_ni(reset_ni),
    .clk25_o(clk25), .rst25_no(rst25_n)
  );
  always_ff @(posedge clk25 or negedge rst25_n) begin
    if (!rst25_n) begin
      heartbeat_count_q <= 24'b0;
      heartbeat_q <= 1'b0;
    end else if (heartbeat_count_q == 24'd12_499_999) begin
      heartbeat_count_q <= 24'b0;
      heartbeat_q <= !heartbeat_q;
    end else heartbeat_count_q <= heartbeat_count_q + 1'b1;
  end
  assign led_o[0] = heartbeat_q;
  ntt_uart_bridge u_bridge (
    .clk_i(clk25), .rst_ni(rst25_n), .uart_rx_i(uart_rx_i),
    .uart_tx_o(uart_tx_o), .activity_o(led_o[1]),
    .done_o(led_o[2]), .error_o(led_o[3])
  );
endmodule
