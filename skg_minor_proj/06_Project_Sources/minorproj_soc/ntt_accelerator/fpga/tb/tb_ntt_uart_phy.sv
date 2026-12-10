`timescale 1ns/1ps
module tb_ntt_uart_phy;
  localparam integer CPB = 217; // round(25_000_000 / 115200)
  localparam integer BIT_NS = CPB * 40;
  logic clk = 1'b0, rst_n = 1'b0, rx_pin = 1'b1;
  logic tx_valid = 1'b0;
  logic [7:0] tx_data = 8'b0;
  wire rx_valid, rx_error, tx_ready, tx_pin;
  wire [7:0] rx_data;
  integer received = 0, framing_errors = 0, checks = 0;
  logic [7:0] last_rx;
  always #20 clk = ~clk;
  ntt_uart_rx u_rx (.clk_i(clk), .rst_ni(rst_n), .rx_i(rx_pin),
    .valid_o(rx_valid), .data_o(rx_data), .frame_error_o(rx_error));
  ntt_uart_tx u_tx (.clk_i(clk), .rst_ni(rst_n), .valid_i(tx_valid),
    .data_i(tx_data), .ready_o(tx_ready), .tx_o(tx_pin));
  always @(posedge clk) begin
    #1;
    if (rx_valid) begin received = received + 1; last_rx = rx_data; end
    if (rx_error) framing_errors = framing_errors + 1;
  end

  // Tasks are not recursive or reentrant. Static storage keeps the transmit/
  // decode pair independent of simulator handling of automatic fork contexts.
  task send_rx(input logic [7:0] value, input integer bit_clocks,
                         input bit bad_stop);
    integer b;
    begin
      @(negedge clk); rx_pin = 1'b0;
      repeat (bit_clocks) @(negedge clk);
      for (b = 0; b < 8; b = b + 1) begin
        rx_pin = value[b]; repeat (bit_clocks) @(negedge clk);
      end
      rx_pin = !bad_stop;
      repeat (bit_clocks) @(negedge clk);
      rx_pin = 1'b1;
      repeat (CPB) @(negedge clk);
    end
  endtask
  task check_rx(input logic [7:0] value, input integer bit_clocks);
    integer before_count;
    begin
      before_count = received;
      send_rx(value, bit_clocks, 0);
      if (received != before_count + 1 || last_rx !== value)
        $fatal(1, "UART RX mismatch byte=%02h divisor=%0d got=%02h count=%0d", value, bit_clocks, last_rx, received);
      checks = checks + 1;
    end
  endtask
  task decode_tx(output logic [7:0] value);
    integer b;
    begin
      @(negedge tx_pin);
      #(BIT_NS + BIT_NS / 2);
      for (b = 0; b < 8; b = b + 1) begin
        value[b] = tx_pin; #(BIT_NS);
      end
      if (tx_pin !== 1'b1) $fatal(1, "UART TX missing stop bit");
      #(BIT_NS / 2);
    end
  endtask
  task check_tx(input logic [7:0] value);
    logic [7:0] actual;
    begin
      fork
        begin
          @(negedge clk);
          if (!tx_ready) $fatal(1, "UART TX unexpectedly busy");
          tx_data = value; tx_valid = 1;
          @(negedge clk); tx_valid = 0;
        end
        decode_tx(actual);
      join
      #1;
      if (actual !== value || !tx_ready)
        $fatal(1, "UART TX mismatch byte=%02h got=%02h ready=%b", value, actual, tx_ready);
      checks = checks + 1;
    end
  endtask

  initial begin
    repeat (200_000) @(posedge clk);
    $fatal(1, "tb_ntt_uart_phy global timeout");
  end
  initial begin
    $display("INFO tb_ntt_uart_phy: starting production-baud UART regression");
    $fflush();
    repeat (5) @(negedge clk); rst_n = 1;
    check_rx(8'h00, CPB); check_rx(8'hff, CPB);
    check_rx(8'ha5, CPB); check_rx(8'h5a, CPB);
    check_rx(8'h81, CPB - 2); check_rx(8'h7e, CPB + 2);
    check_tx(8'h00); check_tx(8'hff); check_tx(8'ha5); check_tx(8'h5a);
    @(negedge clk); rx_pin = 0;
    repeat (CPB / 4) @(negedge clk); rx_pin = 1;
    repeat (CPB * 12) @(negedge clk);
    if (received != 6 || framing_errors != 0) $fatal(1, "Start glitch became a byte");
    send_rx(8'hc3, CPB, 1);
    if (received != 6 || framing_errors != 1) $fatal(1, "Bad stop handling failed");
    // A sustained low break must not flood byte/error outputs.
    @(negedge clk); rx_pin = 0;
    repeat (CPB * 40) @(negedge clk);
    if (received != 6 || framing_errors != 2) $fatal(1, "Break handling failed");
    rx_pin = 1;
    repeat (CPB * 2) @(negedge clk);
    check_rx(8'h36, CPB);
    @(negedge clk); tx_data = 8'h5a; tx_valid = 1;
    @(negedge clk); tx_valid = 0;
    repeat (CPB * 3) @(negedge clk);
    rst_n = 0;
    #1;
    if (tx_pin !== 1'b1 || !tx_ready || rx_valid || rx_error)
      $fatal(1, "Reset did not abort UART activity");
    repeat (5) @(negedge clk); rst_n = 1;
    check_tx(8'h96); check_rx(8'h69, CPB);
    $display("PASS tb_ntt_uart_phy: %0d byte checks, production divisor 217, baud mismatch, glitch/break/framing/reset", checks);
    $finish;
  end
endmodule
