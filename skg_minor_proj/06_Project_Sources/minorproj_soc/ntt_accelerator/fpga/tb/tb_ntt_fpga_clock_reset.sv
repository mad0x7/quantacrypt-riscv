`timescale 1ns/1ps
module tb_ntt_fpga_clock_reset;
  logic clk100 = 0, reset_n = 0;
  wire uart_tx;
  wire [3:0] leds;
  integer release_edges = 0, clock_checks = 0;
  time previous_rise = 0;
  always #5 clk100 = ~clk100;
  ntt_fpga_top dut (.clk100_i(clk100), .reset_ni(reset_n),
    .uart_rx_i(1'b1), .uart_tx_o(uart_tx), .led_o(leds));
  always @(negedge dut.u_clock_reset.reset_source_n) begin
    release_edges = 0;
    previous_rise = 0;
  end
  always @(posedge dut.clk25) begin
    if (dut.u_clock_reset.reset_source_n) begin
      release_edges = release_edges + 1;
      if (previous_rise != 0 && $time - previous_rise != 40)
        $fatal(1, "Incorrect fabric clock period: got=%0t expected=40ns", $time - previous_rise);
      previous_rise = $time;
      clock_checks = clock_checks + 1;
      #1;
      if ((release_edges < 3 && dut.rst25_n !== 1'b0) ||
          (release_edges >= 3 && dut.rst25_n !== 1'b1))
        $fatal(1, "Reset release must take three fabric edges: edges=%0d rst25_n=%b release_q=%b locked=%b",
               release_edges, dut.rst25_n, dut.u_clock_reset.release_q, dut.u_clock_reset.locked);
    end
  end
  initial begin
    repeat (10_000) @(posedge clk100);
    $fatal(1, "tb_ntt_fpga_clock_reset global timeout: rst25_n=%b release_q=%b locked=%b clk25=%b edges=%0d",
           dut.rst25_n, dut.u_clock_reset.release_q, dut.u_clock_reset.locked, dut.clk25, release_edges);
  end
  initial begin
    $display("INFO tb_ntt_fpga_clock_reset: starting clock/reset wiring regression");
    $fflush();
    repeat (10) @(negedge clk100);
    // This minimal primitive model does not implement the FPGA's configuration
    // GSR. A reset held low from time zero can have no simulated falling edge,
    // and the MMCM holds its output clock stopped while its reset is asserted.
    // Start that clock, then check reset while LOCKED is still low. The first
    // fabric edges initialize the resettable RTL before any reset release.
    reset_n = 1;
    repeat (2) @(posedge dut.clk25);
    #1;
    if (dut.u_clock_reset.locked !== 1'b0 || dut.rst25_n !== 1'b0 ||
        leds !== 4'b0000 || uart_tx !== 1'b1)
      $fatal(1, "Startup before lock did not hold reset/outputs idle: locked=%b rst25_n=%b release_q=%b leds=%b uart_tx=%b",
             dut.u_clock_reset.locked, dut.rst25_n, dut.u_clock_reset.release_q, leds, uart_tx);
    @(posedge dut.rst25_n);
    repeat (260) @(negedge dut.clk25);
    if (dut.u_bridge.u_mmio.in_ready !== 1'b1)
      $fatal(1, "Core did not complete startup scrub: in_ready=%b rst25_n=%b locked=%b",
             dut.u_bridge.u_mmio.in_ready, dut.rst25_n, dut.u_clock_reset.locked);
    #3; force dut.u_clock_reset.locked = 1'b0;
    #1;
    if (dut.rst25_n !== 1'b0 || leds !== 4'b0000 || uart_tx !== 1'b1)
      $fatal(1, "Lock loss did not assert reset asynchronously: rst25_n=%b release_q=%b leds=%b uart_tx=%b",
             dut.rst25_n, dut.u_clock_reset.release_q, leds, uart_tx);
    repeat (4) @(negedge dut.clk25);
    release dut.u_clock_reset.locked;
    @(posedge dut.rst25_n);
    repeat (5) @(negedge dut.clk25);
    #3; reset_n = 0;
    #1;
    if (dut.rst25_n !== 1'b0 || leds !== 4'b0000 || uart_tx !== 1'b1)
      $fatal(1, "External reset did not assert asynchronously: rst25_n=%b release_q=%b leds=%b uart_tx=%b",
             dut.rst25_n, dut.u_clock_reset.release_q, leds, uart_tx);
    repeat (5) @(negedge clk100);
    reset_n = 1;
    @(posedge dut.rst25_n);
    repeat (5) @(negedge dut.clk25);
    $display("PASS tb_ntt_fpga_clock_reset: %0d clock periods, startup/reset/lock-loss wiring (simplified primitives only)", clock_checks);
    $finish;
  end
endmodule
