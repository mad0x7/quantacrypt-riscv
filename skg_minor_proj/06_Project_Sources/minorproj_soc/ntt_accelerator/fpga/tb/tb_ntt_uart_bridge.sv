`timescale 1ns/1ps
`include "vector_count.svh"
module tb_ntt_uart_bridge;
  // Scale only the UART divisor/gap timeout to keep full serial regression fast.
  // tb_ntt_uart_phy separately checks the production 25MHz / 115200 divider.
  localparam integer CPB = 16;
  localparam integer BIT_NS = CPB * 40;
  localparam integer GAP_LIMIT = CPB * 100;
  localparam integer WORDS = `NTT_VECTOR_COUNT * 256;
  logic clk = 1'b0, rst_n = 1'b0, host_tx = 1'b1;
  wire fpga_tx, activity, done, error;
  always #20 clk = ~clk;
  reg [22:0] inputs [0:WORDS-1];
  reg [22:0] expected [0:WORDS-1];
  integer checks = 0, mmio_edges = 0, expected_mmio_edges = 0;
  integer i, mode, base0, base1;
  reg [31:0] value, output0, output1, duplicate;

  ntt_uart_bridge #(.CLK_HZ(CPB * 115200), .BAUD(115200),
                    .PACKET_TIMEOUT_CYCLES(GAP_LIMIT)) dut (
    .clk_i(clk), .rst_ni(rst_n), .uart_rx_i(host_tx), .uart_tx_o(fpga_tx),
    .activity_o(activity), .done_o(done), .error_o(error)
  );
  always @(posedge clk) if (rst_n && dut.req_q) mmio_edges = mmio_edges + 1;

  // Each task has only one active invocation in this stop-and-wait BFM.
  // Keep storage static for Icarus 12 compatibility and copy received outputs
  // through a scalar, avoiding automatic fork contexts and unpacked-array copy-out.
  task send_byte(input logic [7:0] byte_value, input bit bad_stop);
    integer b;
    begin
      @(negedge clk); host_tx = 1'b0;
      repeat (CPB) @(negedge clk);
      for (b = 0; b < 8; b = b + 1) begin
        host_tx = byte_value[b];
        repeat (CPB) @(negedge clk);
      end
      host_tx = !bad_stop;
      repeat (CPB) @(negedge clk);
      host_tx = 1'b1;
    end
  endtask

  // Independent pin-level decoder; no DUT UART module is reused by this BFM.
  task receive_byte(output logic [7:0] byte_value);
    integer b;
    begin
      @(negedge fpga_tx);
      #(BIT_NS + BIT_NS / 2);
      for (b = 0; b < 8; b = b + 1) begin
        byte_value[b] = fpga_tx;
        #(BIT_NS);
      end
      if (fpga_tx !== 1'b1) $fatal(1, "FPGA response has invalid stop bit");
      #(BIT_NS / 2);
    end
  endtask

  task packet(input logic [7:0] op, input logic [15:0] address,
                        input logic [31:0] data, input bit corrupt_checksum);
    logic [7:0] check_byte;
    begin
      check_byte = 8'ha5 ^ op ^ address[7:0] ^ address[15:8] ^
                   data[7:0] ^ data[15:8] ^ data[23:16] ^ data[31:24];
      send_byte(8'ha5, 0); send_byte(op, 0);
      send_byte(address[7:0], 0); send_byte(address[15:8], 0);
      send_byte(data[7:0], 0); send_byte(data[15:8], 0);
      send_byte(data[23:16], 0); send_byte(data[31:24], 0);
      send_byte(check_byte ^ (corrupt_checksum ? 8'h01 : 8'h00), 0);
    end
  endtask

  task exchange(input logic [7:0] op, input logic [15:0] address,
                          input logic [31:0] data, input bit corrupt_checksum,
                          input logic [7:0] expect_status,
                          output logic [31:0] result);
    logic [55:0] reply;
    logic [7:0] reply_xor, reply_byte;
    integer j;
    begin
      fork
        packet(op, address, data, corrupt_checksum);
        begin
          for (j = 0; j < 7; j = j + 1) begin
            receive_byte(reply_byte);
            reply[j*8 +: 8] = reply_byte;
          end
        end
      join
      reply_xor = 0;
      for (j = 0; j < 7; j = j + 1) reply_xor = reply_xor ^ reply[j*8 +: 8];
      if (reply[7:0] !== 8'h5a || reply[15:8] !== expect_status || reply_xor !== 0)
        $fatal(1, "Bad response op=%02h addr=%04h magic=%02h status=%02h wanted=%02h xor=%02h",
               op, address, reply[7:0], reply[15:8], expect_status, reply_xor);
      result = reply[47:16];
      if (expect_status != 0 && result !== 0) $fatal(1, "Error response data must be zero");
      if (expect_status != 1 && (op == 1 || op == 2))
        expected_mmio_edges = expected_mmio_edges + 1;
      checks = checks + 1;
    end
  endtask

  task wr(input logic [15:0] address, input logic [31:0] data,
                    input logic [7:0] status);
    logic [31:0] ignored;
    begin
      exchange(2, address, data, 0, status, ignored);
      if (ignored !== 0) $fatal(1, "Write response must be zero");
    end
  endtask
  task rd(input logic [15:0] address, input logic [7:0] status,
                    output logic [31:0] result);
    begin exchange(1, address, 0, 0, status, result); end
  endtask
  task ping;
    logic [31:0] identity;
    begin
      exchange(3, 0, 0, 0, 0, identity);
      if (identity !== 32'h4e545431) $fatal(1, "Wrong bridge identity");
    end
  endtask
  task wait_status(input integer bit_number);
    logic [31:0] status;
    integer attempt;
    begin : poll
      for (attempt = 0; attempt < 20; attempt = attempt + 1) begin
        rd(4, 0, status);
        if (status[5]) $fatal(1, "Unexpected core fault");
        if (status[bit_number]) disable poll;
      end
      $fatal(1, "UART status polling timed out");
    end
  endtask

  initial begin
    repeat (8_000_000) @(posedge clk);
    $fatal(1, "tb_ntt_uart_bridge global timeout");
  end

  initial begin
    $display("INFO tb_ntt_uart_bridge: starting pin-level serial regression");
    $fflush();
    $readmemh("build/vectors/input.memh", inputs);
    $readmemh("build/vectors/expected.memh", expected);
    repeat (5) @(negedge clk); rst_n = 1'b1;
    ping();
    if (!activity || done || error) $fatal(1, "Incorrect LEDs after PING");
    ping(); // No additional host delay between complete exchanges.
    wait_status(2);
    exchange(2, 8, 123, 1, 1, value); // Corrupt write must never stage input.
    rd(4, 0, value);
    if (value[6] || !error) $fatal(1, "Checksum rejection changed MMIO state");
    exchange(8'h99, 0, 0, 0, 1, value);
    exchange(1, 16'h1004, 0, 0, 1, value);
    exchange(1, 4, 1, 0, 1, value);
    exchange(3, 4, 0, 0, 1, value);
    exchange(3, 0, 1, 0, 1, value);
    wr(0, 1, 2); // Early START is a valid packet with rejected MMIO access.
    rd(4, 0, value);
    if (!value[8]) $fatal(1, "MMIO rejection flag absent");
    wr(0, 4, 0);
    if (error || done) $fatal(1, "ZEROIZE did not clear status LEDs");

    send_byte(8'ha5, 0); send_byte(2, 0); send_byte(8, 0);
    repeat (GAP_LIMIT + CPB * 20) @(negedge clk);
    if (!error || fpga_tx !== 1'b1) $fatal(1, "Partial frame was not discarded");
    ping();
    rd(4, 0, value);
    if (value[6]) $fatal(1, "Partial request executed");
    wr(0, 4, 0);
    send_byte(8'ha5, 0); send_byte(2, 1);
    repeat (CPB * 20) @(negedge clk);
    if (!error) $fatal(1, "UART bad stop bit was not detected");
    ping();
    wr(0, 4, 0);

    // Full forward and inverse transforms, checking each arithmetic lane.
    // Cases 12/13: ramp; cases 18/19: deterministic uniform random polynomial.
    for (mode = 0; mode < 2; mode = mode + 1) begin
      $display("INFO tb_ntt_uart_bridge: checking transform mode=%0d", mode);
      $fflush();
      base0 = (12 + mode) * 256;
      base1 = (18 + mode) * 256;
      wait_status(2);
      for (i = 0; i < 256; i = i + 1) begin
        wr(8, {9'b0, inputs[base0+i]}, 0);
        if (i == 0) wr(8, 123, 2); // Preserve the already staged first share.
        wr(12, {9'b0, inputs[base1+i]}, 0);
      end
      wait_status(1);
      wr(0, mode == 0 ? 1 : 3, 0);
      wait_status(3);
      if (!done) $fatal(1, "DONE status read did not light completion LED");
      rd(20, 2, value); // Output lane 1 cannot be popped before lane 0.
      for (i = 0; i < 256; i = i + 1) begin
        rd(16, 0, output0);
        if (i == 0) begin
          rd(16, 0, duplicate);
          if (duplicate !== output0) $fatal(1, "Duplicate lane 0 read changed output");
        end
        rd(20, 0, output1);
        if (output0 !== {9'b0, expected[base0+i]} ||
            output1 !== {9'b0, expected[base1+i]})
          $fatal(1, "Serial transform mismatch mode=%0d i=%0d got=(%0d,%0d) expected=(%0d,%0d)",
                 mode, i, output0, output1, expected[base0+i], expected[base1+i]);
      end
      wait_status(2);
      if (!done) $fatal(1, "Completion LED must remain latched after drain");
      wr(0, 4, 0);
      if (error || done) $fatal(1, "ZEROIZE failed after serial transform");
    end
    wr(8, 99, 0);
    send_byte(8'ha5, 0); send_byte(2, 0);
    @(negedge clk); rst_n = 1'b0; host_tx = 1'b1;
    repeat (5) @(negedge clk);
    if (activity || error || done || fpga_tx !== 1'b1)
      $fatal(1, "Reset did not clear LEDs/serial output");
    rst_n = 1'b1;
    ping();
    rd(4, 0, value);
    if (value[8:3] != 0) $fatal(1, "Reset preserved staged/latched MMIO state");
    if (mmio_edges != expected_mmio_edges)
      $fatal(1, "MMIO requests not exactly once: actual=%0d expected=%0d", mmio_edges, expected_mmio_edges);
    $display("PASS tb_ntt_uart_bridge: %0d serial responses, %0d MMIO edges, forward/inverse lanes, corruption/timeouts/reset", checks, mmio_edges);
    $finish;
  end
endmodule
