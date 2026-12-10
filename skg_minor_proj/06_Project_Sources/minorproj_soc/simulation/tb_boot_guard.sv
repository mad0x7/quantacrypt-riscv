module tb_boot_guard;
  logic clk = 0, rst_n = 1, commit = 0;
  logic [31:0] length = 0;
  logic [17:0] fetch_offset = 0, data_offset = 0;
  logic valid, unlocked, fetch_allowed, write_protected;
  always #5 clk = !clk;

  boot_guard dut (clk, rst_n, commit, length, fetch_offset, data_offset,
                  valid, unlocked, fetch_allowed, write_protected);

  initial begin
    #1 rst_n = 0;
    #10 rst_n = 1;
    if (unlocked || fetch_allowed || write_protected) $fatal(1, "Unexpected reset state");
    commit = 1;
    length = 7;
    #10;
    if (valid || unlocked) $fatal(1, "Misaligned length committed");
    length = 'h10004;
    #10;
    if (valid || unlocked) $fatal(1, "Oversize range committed");
    length = 16;
    #10;
    if (!unlocked || !fetch_allowed || !write_protected || valid) $fatal(1, "Commit failure");
    fetch_offset = 12;
    data_offset = 15;
    #1;
    if (!fetch_allowed || !write_protected) $fatal(1, "Last verified word not protected");
    fetch_offset = 16;
    data_offset = 16;
    length = 32;
    #10;
    if (fetch_allowed || write_protected || valid) $fatal(1, "Committed range changed");
    rst_n = 0;
    fetch_offset = 0;
    #1;
    if (unlocked || fetch_allowed) $fatal(1, "Reset failed to relock RAM execution");
    $display("PASS: reset, invalid commit, one-shot range, exact fetch and write boundaries");
    $finish;
  end
endmodule
