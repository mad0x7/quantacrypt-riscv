module arty_clock_reset (
  input logic clk100_i,
  input logic enable_i,
  output logic clk_o,
  output logic rst_no
);
  logic clk_fb_raw, clk_fb, clk_raw, locked;
  MMCME2_BASE #(
    .CLKIN1_PERIOD (10.0), .DIVCLK_DIVIDE (1),
    .CLKFBOUT_MULT_F (8.0), .CLKOUT0_DIVIDE_F (32.0)
  ) u_mmcm (
    .CLKIN1 (clk100_i), .CLKFBIN (clk_fb), .CLKFBOUT (clk_fb_raw),
    .CLKOUT0 (clk_raw), .LOCKED (locked), .PWRDWN (1'b0), .RST (1'b0)
  );
  BUFG u_feedback_buf (.I(clk_fb_raw), .O(clk_fb));
  BUFG u_clock_buf (.I(clk_raw), .O(clk_o));

  wire async_rst_n = enable_i && locked;
  (* ASYNC_REG = "TRUE" *) logic [2:0] rst_sync;
  always_ff @(posedge clk_o or negedge async_rst_n) begin
    if (!async_rst_n) rst_sync <= 3'b0;
    else rst_sync <= {rst_sync[1:0], 1'b1};
  end
  assign rst_no = rst_sync[2];
endmodule
