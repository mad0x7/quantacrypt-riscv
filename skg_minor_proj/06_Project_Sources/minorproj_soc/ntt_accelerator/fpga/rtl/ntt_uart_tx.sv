`timescale 1ns/1ps
// A byte is accepted on valid_i && ready_o; ready returns after the full stop bit.
module ntt_uart_tx #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer BAUD = 115_200
) (
  input  logic       clk_i,
  input  logic       rst_ni,
  input  logic       valid_i,
  input  logic [7:0] data_i,
  output logic       ready_o,
  output logic       tx_o
);
  localparam integer CLKS_PER_BIT = (CLK_HZ + BAUD / 2) / BAUD;
  localparam integer COUNT_W = $clog2(CLKS_PER_BIT + 1);
  localparam logic [COUNT_W-1:0] FULL_COUNT = COUNT_W'(CLKS_PER_BIT - 1);
  logic active_q;
  logic [COUNT_W-1:0] count_q;
  logic [3:0] bit_q;
  logic [9:0] frame_q;
  assign ready_o = !active_q;
  assign tx_o = active_q ? frame_q[bit_q] : 1'b1;

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      active_q <= 1'b0;
      count_q <= '0;
      bit_q <= '0;
      frame_q <= '1;
    end else if (!active_q) begin
      if (valid_i) begin
        frame_q <= {1'b1, data_i, 1'b0};
        bit_q <= '0;
        count_q <= FULL_COUNT;
        active_q <= 1'b1;
      end
    end else if (count_q != 0) count_q <= count_q - 1'b1;
    else if (bit_q == 4'd9) begin
      active_q <= 1'b0;
      bit_q <= '0;
    end else begin
      bit_q <= bit_q + 1'b1;
      count_q <= FULL_COUNT;
    end
  end
endmodule
