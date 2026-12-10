module arty_top #(
  parameter MEM_FILE = "program.mem"
) (
  input  logic       CLK100MHZ,
  input  logic       ck_rst,        // active-low reset button
  output logic [3:0] led
);
  // ---------- Clock: 100 MHz -> 50 MHz via MMCM ----------
  logic clk_fb, clk_mmcm, clk, locked;

  MMCME2_BASE #(
    .CLKIN1_PERIOD    (10.0),
    .DIVCLK_DIVIDE    (1),
    .CLKFBOUT_MULT_F  (8.0),        // VCO = 800 MHz
    .CLKOUT0_DIVIDE_F (16.0)        // 50 MHz
  ) u_mmcm (
    .CLKIN1   (CLK100MHZ),
    .CLKFBIN  (clk_fb),
    .CLKFBOUT (clk_fb),
    .CLKOUT0  (clk_mmcm),
    .LOCKED   (locked),
    .PWRDWN   (1'b0),
    .RST      (1'b0)
  );
  BUFG u_bufg (.I(clk_mmcm), .O(clk));

  // ---------- Reset: synchronise button, hold until MMCM locks ----------
  logic [2:0] rst_sync;
  logic       rst_n;
  always_ff @(posedge clk or negedge locked) begin
    if (!locked) rst_sync <= 3'b000;
    else         rst_sync <= {rst_sync[1:0], ck_rst};
  end
  assign rst_n = rst_sync[2];

  // ---------- Ibex ----------
  logic        instr_req, instr_gnt, instr_rvalid;
  logic [31:0] instr_addr, instr_rdata;
  logic        data_req, data_gnt, data_rvalid, data_we;
  logic [3:0]  data_be;
  logic [31:0] data_addr, data_wdata, data_rdata;

  ibex_top #(
    .RegFile (ibex_pkg::RegFileFPGA)
  ) u_ibex (
    .clk_i                    (clk),
    .rst_ni                   (rst_n),
    .test_en_i                (1'b0),
    .ram_cfg_icache_tag_i     ('0),
    .ram_cfg_rsp_icache_tag_o (),
    .ram_cfg_icache_data_i    ('0),
    .ram_cfg_rsp_icache_data_o(),
    .hart_id_i                (32'h0),
    .boot_addr_i              (32'h0000_0000),  // first instruction at 0x80

    .instr_req_o              (instr_req),
    .instr_gnt_i              (instr_gnt),
    .instr_rvalid_i           (instr_rvalid),
    .instr_addr_o             (instr_addr),
    .instr_rdata_i            (instr_rdata),
    .instr_rdata_intg_i       ('0),
    .instr_err_i              (1'b0),

    .data_req_o               (data_req),
    .data_gnt_i               (data_gnt),
    .data_rvalid_i            (data_rvalid),
    .data_we_o                (data_we),
    .data_be_o                (data_be),
    .data_addr_o              (data_addr),
    .data_wdata_o             (data_wdata),
    .data_wdata_intg_o        (),
    .data_rdata_i             (data_rdata),
    .data_rdata_intg_i        ('0),
    .data_err_i               (1'b0),

    .irq_software_i           (1'b0),
    .irq_timer_i              (1'b0),
    .irq_external_i           (1'b0),
    .irq_fast_i               (15'b0),
    .irq_nm_i                 (1'b0),

    .scramble_key_valid_i     (1'b0),
    .scramble_key_i           ('0),
    .scramble_nonce_i         ('0),
    .scramble_req_o           (),

    .debug_req_i              (1'b0),
    .crash_dump_o             (),
    .double_fault_seen_o      (),

    .fetch_enable_i           (4'b0101),
    .alert_minor_o            (),
    .alert_major_internal_o   (),
    .alert_major_bus_o        (),
    .core_sleep_o             (),
    .scan_rst_ni              (1'b1)
  );

  // ---------- 64 KB RAM: port A = instructions, port B = data ----------
  logic [31:0] mem [0:16383];
  initial $readmemh(MEM_FILE, mem);

  assign instr_gnt = instr_req;
  assign data_gnt  = data_req;

  // Instruction port (read only)
  always_ff @(posedge clk) begin
    instr_rvalid <= instr_req;
    if (instr_req) instr_rdata <= mem[instr_addr[15:2]];
  end

  // Data port (RAM below 0x8000_0000, LED register at 0x8000_0000)
  logic is_led;
  assign is_led = data_addr[31];

  logic [31:0] ram_rdata;
  always_ff @(posedge clk) begin
    if (data_req && !is_led) begin
      if (data_we) begin
        for (int i = 0; i < 4; i++)
          if (data_be[i]) mem[data_addr[15:2]][8*i +: 8] <= data_wdata[8*i +: 8];
      end
      ram_rdata <= mem[data_addr[15:2]];
    end
  end

  always_ff @(posedge clk) begin
    data_rvalid <= data_req;
    if (!rst_n)                              led <= 4'b0;
    else if (data_req && is_led && data_we)  led <= data_wdata[3:0];
  end

  assign data_rdata = ram_rdata;
endmodule
