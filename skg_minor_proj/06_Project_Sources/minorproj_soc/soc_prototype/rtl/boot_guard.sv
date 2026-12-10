module boot_guard (
  input  logic        clk_i,
  input  logic        rst_ni,
  input  logic        commit_i,
  input  logic [31:0] length_i,
  input  logic [17:0] fetch_offset_i,
  input  logic [17:0] data_offset_i,
  output logic        commit_valid_o,
  output logic        unlocked_o,
  output logic        fetch_allowed_o,
  output logic        write_protected_o
);
  logic [17:0] verified_length_q;

  assign commit_valid_o = !unlocked_o && length_i >= 32'd4 &&
                          length_i <= 32'h0001_0000 && length_i[1:0] == 2'b00;
  assign fetch_allowed_o = unlocked_o && fetch_offset_i < verified_length_q;
  assign write_protected_o = unlocked_o && {data_offset_i[17:2], 2'b00} < verified_length_q;

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      unlocked_o <= 1'b0;
      verified_length_q <= '0;
    end else if (commit_i && commit_valid_o) begin
      unlocked_o <= 1'b1;
      verified_length_q <= length_i[17:0];
    end
  end
endmodule
