`timescale 1ns/1ps
// Stop-and-wait packet transport for the existing synchronous MMIO peripheral.
// The host must receive a complete response before sending the next request.
// This ordinary serial path is outside the core's separate-share boundary.
module ntt_uart_bridge #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer BAUD = 115_200,
  parameter integer PACKET_TIMEOUT_CYCLES = CLK_HZ / 50
) (
  input  logic clk_i,
  input  logic rst_ni,
  input  logic uart_rx_i,
  output logic uart_tx_o,
  output logic activity_o,
  output logic done_o,
  output logic error_o
);
  localparam integer TIMEOUT_W = $clog2(PACKET_TIMEOUT_CYCLES + 1);
  localparam logic [TIMEOUT_W-1:0] TIMEOUT_LAST = TIMEOUT_W'(PACKET_TIMEOUT_CYCLES - 1);
  typedef enum logic [2:0] {IDLE, COLLECT, BUS_WAIT, SEND, TX_DRAIN} state_t;
  state_t state_q;
  logic rx_valid, rx_error, tx_ready, tx_valid;
  logic [7:0] rx_data, tx_data;
  logic [3:0] rx_index_q;
  logic [2:0] tx_index_q;
  logic [7:0] opcode_q, checksum_q;
  logic [15:0] address_q;
  logic [31:0] data_q;
  logic [55:0] response_q;
  logic [TIMEOUT_W-1:0] gap_q;
  logic [5:0] bus_wait_q;
  logic req_q, rsp_valid, rsp_error;
  logic [31:0] rdata;
  logic request_valid;

  ntt_uart_rx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) u_rx (
    .clk_i(clk_i), .rst_ni(rst_ni), .rx_i(uart_rx_i),
    .valid_o(rx_valid), .data_o(rx_data), .frame_error_o(rx_error)
  );
  ntt_uart_tx #(.CLK_HZ(CLK_HZ), .BAUD(BAUD)) u_tx (
    .clk_i(clk_i), .rst_ni(rst_ni), .valid_i(tx_valid), .data_i(tx_data),
    .ready_o(tx_ready), .tx_o(uart_tx_o)
  );
  ntt_mmio u_mmio (
    .clk_i(clk_i), .rst_ni(rst_ni), .req_i(req_q),
    .write_i(opcode_q == 8'h02), .addr_i(address_q[11:0]),
    .wdata_i(data_q), .wstrb_i(4'hf), .rsp_valid_o(rsp_valid),
    .rdata_o(rdata), .error_o(rsp_error)
  );

  function automatic logic [55:0] response(input logic [7:0] status,
                                           input logic [31:0] value);
    logic [7:0] check_byte;
    begin
      check_byte = 8'h5a ^ status ^ value[7:0] ^ value[15:8] ^ value[23:16] ^ value[31:24];
      response = {check_byte, value, status, 8'h5a};
    end
  endfunction

  assign tx_valid = state_q == SEND;
  assign tx_data = response_q[8*tx_index_q +: 8];
  assign request_valid = address_q[15:12] == 4'b0 &&
    ((opcode_q == 8'h01 && data_q == 32'b0) || opcode_q == 8'h02 ||
     (opcode_q == 8'h03 && address_q == 16'b0 && data_q == 32'b0));

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      state_q <= IDLE;
      rx_index_q <= '0;
      tx_index_q <= '0;
      opcode_q <= '0;
      checksum_q <= '0;
      address_q <= '0;
      data_q <= '0;
      response_q <= '0;
      gap_q <= '0;
      bus_wait_q <= '0;
      req_q <= 1'b0;
      activity_o <= 1'b0;
      done_o <= 1'b0;
      error_o <= 1'b0;
    end else begin
      req_q <= 1'b0; // Exactly one MMIO request edge for each valid packet.
      if (rx_error) error_o <= 1'b1;
      if (rx_valid && state_q != IDLE && state_q != COLLECT)
        error_o <= 1'b1; // Pipelining requests violates the transport contract.
      case (state_q)
        IDLE: begin
          gap_q <= '0;
          if (rx_valid && rx_data == 8'ha5) begin
            checksum_q <= 8'ha5;
            rx_index_q <= 4'd1;
            state_q <= COLLECT;
          end
        end
        COLLECT: begin
          if (rx_error) begin
            state_q <= IDLE;
            gap_q <= '0;
          end else if (rx_valid) begin
            gap_q <= '0;
            checksum_q <= checksum_q ^ rx_data;
            rx_index_q <= rx_index_q + 1'b1;
            case (rx_index_q)
              4'd1: opcode_q <= rx_data;
              4'd2: address_q[7:0] <= rx_data;
              4'd3: address_q[15:8] <= rx_data;
              4'd4: data_q[7:0] <= rx_data;
              4'd5: data_q[15:8] <= rx_data;
              4'd6: data_q[23:16] <= rx_data;
              4'd7: data_q[31:24] <= rx_data;
              4'd8: begin
                tx_index_q <= '0;
                if (rx_data != checksum_q || !request_valid) begin
                  response_q <= response(8'h01, 32'b0);
                  error_o <= 1'b1;
                  state_q <= SEND;
                end else if (opcode_q == 8'h03) begin
                  response_q <= response(8'h00, 32'h4e545431);
                  activity_o <= 1'b1;
                  state_q <= SEND;
                end else begin
                  req_q <= 1'b1;
                  bus_wait_q <= '0;
                  state_q <= BUS_WAIT;
                end
              end
              default: begin
                error_o <= 1'b1;
                state_q <= IDLE;
              end
            endcase
          end else if (gap_q == TIMEOUT_LAST) begin
            error_o <= 1'b1;
            state_q <= IDLE; // Incomplete packets never execute an MMIO request.
            gap_q <= '0;
          end else gap_q <= gap_q + 1'b1;
        end
        BUS_WAIT: begin
          if (rsp_valid) begin
            response_q <= response(rsp_error ? 8'h02 : 8'h00, rdata);
            if (rsp_error) error_o <= 1'b1;
            else begin
              activity_o <= 1'b1;
              if (opcode_q == 8'h01 && address_q == 16'h0004 && rdata[4])
                done_o <= 1'b1;
              if (opcode_q == 8'h02 && address_q == 16'h0000) begin
                if (data_q[2]) begin
                  error_o <= 1'b0;
                  done_o <= 1'b0;
                end else if (data_q[0]) done_o <= 1'b0;
              end
            end
            tx_index_q <= '0;
            state_q <= SEND;
          end else if (bus_wait_q == 6'd31) begin
            // The integrated MMIO responds in one clock; this is defensive.
            response_q <= response(8'h02, 32'b0);
            error_o <= 1'b1;
            tx_index_q <= '0;
            state_q <= SEND;
          end else bus_wait_q <= bus_wait_q + 1'b1;
        end
        SEND: if (tx_ready) begin
          if (tx_index_q == 3'd6) state_q <= TX_DRAIN;
          else tx_index_q <= tx_index_q + 1'b1;
        end
        TX_DRAIN: if (tx_ready) state_q <= IDLE;
        default: begin
          error_o <= 1'b1;
          state_q <= IDLE;
        end
      endcase
    end
  end
endmodule
