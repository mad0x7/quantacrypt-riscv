module spi_flash_read (
  input  logic        clk_i,
  input  logic        rst_ni,
  input  logic        start_i,
  input  logic [23:0] address_i,
  output logic        busy_o,
  output logic [31:0] word_o,
  output logic        spi_cs_no,
  output logic        spi_sck_o,
  output logic        spi_mosi_o,
  input  logic        spi_miso_i
);
  logic [1:0] phase_q;
  logic [5:0] bit_q;
  logic [31:0] tx_q, rx_q;
  logic finish_q, active_q, ready_q;
  assign spi_cs_no = !active_q;
  assign busy_o = !ready_q || active_q;

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      phase_q <= '0;
      bit_q <= '0;
      tx_q <= '0;
      rx_q <= '0;
      word_o <= '0;
      finish_q <= 1'b0;
      active_q <= 1'b0;
      ready_q <= 1'b0;
      spi_sck_o <= 1'b0;
      spi_mosi_o <= 1'b0;
    end else if (!ready_q) begin
      // STARTUPE2 can swallow initial CCLK edges. Prime it with CS deasserted.
      phase_q <= phase_q + 2'd1;
      if (phase_q == 2'd1) spi_sck_o <= 1'b1;
      if (phase_q == 2'd3) begin
        spi_sck_o <= 1'b0;
        if (bit_q == 6'd7) ready_q <= 1'b1;
        else bit_q <= bit_q + 6'd1;
      end
    end else if (!active_q) begin
      if (start_i) begin
        tx_q <= {8'h03, address_i};
        phase_q <= '0;
        bit_q <= '0;
        active_q <= 1'b1;
      end
    end else if (finish_q) begin
      finish_q <= 1'b0;
      active_q <= 1'b0;
      word_o <= {rx_q[7:0], rx_q[15:8], rx_q[23:16], rx_q[31:24]};
    end else begin
      phase_q <= phase_q + 2'd1;
      case (phase_q)
        2'd0: begin
          spi_mosi_o <= tx_q[31];
          tx_q <= {tx_q[30:0], 1'b0};
        end
        2'd1: spi_sck_o <= 1'b1;
        2'd2: rx_q <= {rx_q[30:0], spi_miso_i};
        2'd3: begin
          spi_sck_o <= 1'b0;
          bit_q <= bit_q + 6'd1;
          finish_q <= &bit_q;
        end
      endcase
    end
  end
endmodule
