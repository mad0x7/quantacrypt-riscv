`timescale 1ns/1ps
// Arty A7 oscillator: 100 MHz -> 1000 MHz MMCM VCO -> 25 MHz fabric clock.
module ntt_fpga_clock_reset (
  input  logic clk100_i,
  input  logic reset_ni,
  output wire  clk25_o,
  output wire  rst25_no
);
  wire feedback_raw, feedback_clock, clock_raw, locked;
  wire reset_source_n = reset_ni && locked;
  (* ASYNC_REG = "TRUE" *) logic [2:0] release_q;
  MMCME2_BASE #(
    .BANDWIDTH("OPTIMIZED"),
    .CLKFBOUT_MULT_F(10.0),
    .CLKIN1_PERIOD(10.0),
    .CLKOUT0_DIVIDE_F(40.0),
    .DIVCLK_DIVIDE(1),
    .STARTUP_WAIT("FALSE")
  ) u_mmcm (
    .CLKIN1(clk100_i), .CLKFBIN(feedback_clock),
    .CLKFBOUT(feedback_raw), .CLKFBOUTB(),
    .CLKOUT0(clock_raw), .CLKOUT0B(), .CLKOUT1(), .CLKOUT1B(),
    .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(),
    .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked),
    .PWRDWN(1'b0), .RST(!reset_ni)
  );
  BUFG u_feedback_buf (.I(feedback_raw), .O(feedback_clock));
  BUFG u_clock_buf (.I(clock_raw), .O(clk25_o));
  // Assert immediately on reset/loss of lock; release only on fabric edges.
  always_ff @(posedge clk25_o or negedge reset_source_n) begin
    if (!reset_source_n) release_q <= 3'b000;
    else release_q <= {release_q[1:0], 1'b1};
  end
  assign rst25_no = release_q[2];
endmodule
