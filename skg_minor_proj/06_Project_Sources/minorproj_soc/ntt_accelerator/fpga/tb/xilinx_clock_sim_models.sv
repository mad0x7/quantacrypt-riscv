`timescale 1ns/1ps
// SIMULATION ONLY. Minimal wiring model, not AMD UNISIM or an MMCM timing model.
// Never include this file in synthesis. The hardware uses real Xilinx primitives.
module BUFG(input wire I, output wire O);
  assign O = I;
endmodule

module MMCME2_BASE #(
  parameter BANDWIDTH = "OPTIMIZED",
  parameter real CLKFBOUT_MULT_F = 10.0,
  parameter real CLKIN1_PERIOD = 10.0,
  parameter real CLKOUT0_DIVIDE_F = 40.0,
  parameter integer DIVCLK_DIVIDE = 1,
  parameter STARTUP_WAIT = "FALSE"
) (
  input wire CLKIN1, CLKFBIN, PWRDWN, RST,
  output wire CLKFBOUT, CLKFBOUTB,
  output reg CLKOUT0,
  output wire CLKOUT0B, CLKOUT1, CLKOUT1B, CLKOUT2, CLKOUT2B,
  output wire CLKOUT3, CLKOUT3B, CLKOUT4, CLKOUT5, CLKOUT6,
  output reg LOCKED
);
  integer divider, lock_cycles;
  assign CLKFBOUT = CLKIN1;
  assign CLKFBOUTB = !CLKFBOUT;
  assign CLKOUT0B = !CLKOUT0;
  assign {CLKOUT1, CLKOUT1B, CLKOUT2, CLKOUT2B, CLKOUT3, CLKOUT3B,
          CLKOUT4, CLKOUT5, CLKOUT6} = 9'b0;
  always @(posedge CLKIN1 or posedge RST or posedge PWRDWN) begin
    if (RST || PWRDWN) begin
      divider <= 0; lock_cycles <= 0; CLKOUT0 <= 0; LOCKED <= 0;
    end else begin
      if (divider == 1) begin divider <= 0; CLKOUT0 <= !CLKOUT0; end
      else divider <= divider + 1;
      if (lock_cycles < 16) lock_cycles <= lock_cycles + 1;
      else LOCKED <= 1;
    end
  end
  initial begin
    if (CLKFBOUT_MULT_F != 10.0 || CLKOUT0_DIVIDE_F != 40.0 ||
        CLKIN1_PERIOD != 10.0 || DIVCLK_DIVIDE != 1)
      $fatal(1, "Simplified MMCM model only supports the selected 100MHz -> 25MHz configuration");
  end
endmodule
