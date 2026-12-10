// Single outstanding Ibex data transaction to the registered NTT MMIO port.
// Requests held until grant are sampled once; data/error remain aligned with valid.
module ibex_ntt_bridge #(
  parameter logic [31:0] BASE_ADDR = 32'h8000_2000
) (
  input logic clk_i, rst_ni,
  input logic req_i, write_i,
  input logic [31:0] addr_i, wdata_i,
  input logic [3:0] be_i,
  output logic gnt_o, rvalid_o, error_o,
  output logic [31:0] rdata_o
);
  logic pending_q, hit_q, accept, hit, mmio_valid, mmio_error;
  logic [31:0] mmio_data;
  assign hit = addr_i[31:12] == BASE_ADDR[31:12];
  assign gnt_o = req_i && rst_ni && !pending_q;
  assign accept = req_i && gnt_o;
  ntt_mmio u_mmio (
    .clk_i(clk_i), .rst_ni(rst_ni), .req_i(accept && hit),
    .write_i(write_i), .addr_i(addr_i[11:0]), .wdata_i(wdata_i), .wstrb_i(be_i),
    .rsp_valid_o(mmio_valid), .error_o(mmio_error), .rdata_o(mmio_data)
  );
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      pending_q <= 0; hit_q <= 0; rvalid_o <= 0; error_o <= 0; rdata_o <= 0;
    end else begin
      pending_q <= accept;
      if (accept) hit_q <= hit;
      rvalid_o <= pending_q;
      error_o <= pending_q && (!hit_q || !mmio_valid || mmio_error);
      rdata_o <= pending_q && hit_q && mmio_valid && !mmio_error ? mmio_data : 0;
    end
  end
endmodule
