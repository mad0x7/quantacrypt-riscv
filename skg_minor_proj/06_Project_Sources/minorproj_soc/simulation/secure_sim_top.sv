module secure_sim_top (
  input  logic clk_i,
  input  logic rst_ni,
  output logic [3:0] led_o,
  output logic uart_tx_o,
  output logic spi_cs_no,
  output logic spi_sck_o,
  output logic spi_mosi_o,
  input  logic spi_miso_i,
  output logic boot_unlocked_o,
  output logic record_cleared_o
);
  ibex_ntt_soc #(.MEM_FILE("boot.mem"), .SECURE_BOOT(1'b1)) u_soc (
    .clk_i, .rst_ni, .led_o, .uart_tx_o, .spi_cs_no, .spi_sck_o, .spi_mosi_o, .spi_miso_i,
    .boot_unlocked_o
  );

  always_comb begin
    record_cleared_o = 1'b0;
    if (led_o == 4'hf) begin
      record_cleared_o = 1'b1;
      for (int record_word = 0; record_word < 65; record_word++) begin
        if (u_soc.mem[16384 + record_word] !== 32'b0) record_cleared_o = 1'b0;
      end
    end
  end
endmodule
