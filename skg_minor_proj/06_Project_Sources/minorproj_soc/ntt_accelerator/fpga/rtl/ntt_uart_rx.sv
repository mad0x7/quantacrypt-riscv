`timescale 1ns/1ps
// Single-byte UART receiver: 8 data bits, no parity, one stop bit, LSB first.
module ntt_uart_rx #(
  parameter integer CLK_HZ = 25_000_000,
  parameter integer BAUD = 115_200
) (
  input  logic       clk_i,
  input  logic       rst_ni,
  input  logic       rx_i,
  output logic       valid_o,
  output logic [7:0] data_o,
  output logic       frame_error_o
);
  localparam integer CLKS_PER_BIT = (CLK_HZ + BAUD / 2) / BAUD;
  localparam integer COUNT_W = $clog2(CLKS_PER_BIT + 1);
  localparam logic [COUNT_W-1:0] FULL_COUNT = COUNT_W'(CLKS_PER_BIT - 1);
  localparam logic [COUNT_W-1:0] HALF_COUNT = COUNT_W'(CLKS_PER_BIT / 2 - 1);
  typedef enum logic [2:0] {IDLE, START, DATA, STOP, WAIT_HIGH} state_t;
  state_t state_q;
  (* ASYNC_REG = "TRUE" *) logic rx_meta_q, rx_sync_q;
  logic [COUNT_W-1:0] count_q;
  logic [2:0] bit_q;
  logic [7:0] shift_q;

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      rx_meta_q <= 1'b1;
      rx_sync_q <= 1'b1;
    end else begin
      rx_meta_q <= rx_i;
      rx_sync_q <= rx_meta_q;
    end
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      state_q <= IDLE;
      count_q <= '0;
      bit_q <= '0;
      shift_q <= '0;
      valid_o <= 1'b0;
      data_o <= '0;
      frame_error_o <= 1'b0;
    end else begin
      valid_o <= 1'b0;
      frame_error_o <= 1'b0;
      case (state_q)
        IDLE: if (!rx_sync_q) begin
          count_q <= HALF_COUNT;
          state_q <= START;
        end
        START: begin
          if (count_q != 0) count_q <= count_q - 1'b1;
          else if (!rx_sync_q) begin
            count_q <= FULL_COUNT;
            bit_q <= '0;
            state_q <= DATA;
          end else state_q <= IDLE; // Reject a start glitch shorter than half a bit.
        end
        DATA: begin
          if (count_q != 0) count_q <= count_q - 1'b1;
          else begin
            shift_q[bit_q] <= rx_sync_q;
            count_q <= FULL_COUNT;
            if (bit_q == 3'd7) state_q <= STOP;
            else bit_q <= bit_q + 1'b1;
          end
        end
        STOP: begin
          if (count_q != 0) count_q <= count_q - 1'b1;
          else if (rx_sync_q) begin
            valid_o <= 1'b1;
            data_o <= shift_q;
            state_q <= IDLE;
          end else begin
            frame_error_o <= 1'b1;
            state_q <= WAIT_HIGH; // A break is one error, not many false bytes.
          end
        end
        WAIT_HIGH: if (rx_sync_q) state_q <= IDLE;
        default: state_q <= IDLE;
      endcase
    end
  end
endmodule
