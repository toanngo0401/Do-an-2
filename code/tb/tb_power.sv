`timescale 1ns/1ps
// Testbench tai dai dien de lay hoat dong chuyen mach (SAIF) cho phan tich cong suat.
// Dung voi netlist sau trien khai (functional) cua bitblt_top, cau hinh tong hop (76 800 tu).
module tb_power;
  logic clk = 0, rst_n = 0;
  logic reg_wr_en = 0, reg_rd_en = 0;
  logic [7:0]  reg_addr = 0;
  logic [31:0] reg_wdata = 0;
  logic [31:0] reg_rdata;
  logic host_en = 0, host_we = 0;
  logic [16:0] host_addr = 0;
  logic [15:0] host_wdata = 0, host_rdata;
  always #5 clk = ~clk;

  bitblt_top dut (.*);

  task automatic wr(input [7:0] a, input [31:0] d);
    @(posedge clk); reg_wr_en <= 1; reg_addr <= a; reg_wdata <= d;
    @(posedge clk); reg_wr_en <= 0;
  endtask

  task automatic wait_done;
    int guard = 0;
    repeat (3) @(posedge clk);
    reg_addr <= 8'h04; reg_rd_en <= 1;
    repeat (2) @(posedge clk);          // rdata dong bo: bo gia tri cu
    while (!reg_rdata[1] && guard < 400000) begin @(posedge clk); guard++; end
    if (!reg_rdata[1]) $display("[TB_POWER] TIMEOUT cho DONE");
    reg_rd_en <= 0;
  endtask

  task automatic run_cmd(input [2:0] cmd, input [3:0] rop);
    wr(8'h08, 0);   wr(8'h0C, 0);                    // SRC_BASE, DST_BASE
    wr(8'h10, 0);   wr(8'h14, 0);                    // SRC_X, SRC_Y
    wr(8'h18, 160); wr(8'h1C, 0);                    // DST_X, DST_Y
    wr(8'h20, 60);  wr(8'h24, 40);                   // WIDTH, HEIGHT
    wr(8'h28, 320); wr(8'h2C, 320);                  // SRC_STRIDE, DST_STRIDE
    wr(8'h30, 16'hF81F); wr(8'h34, 16'h07E0);        // COLOR_KEY, FILL_COLOR
    wr(8'h38, {28'd0, rop});                         // ROP_MODE
    wr(8'h00, {27'd0, cmd, 2'b01});                  // START + CMD
    wait_done;
  endtask

  logic [15:0] lf = 16'hACE1;
  initial begin
    repeat (10) @(posedge clk); rst_n = 1; repeat (5) @(posedge clk);
    // Nap anh ngau nhien vao 24 000 pixel dau (75 hang), khoang 240 us
    for (int i = 0; i < 24000; i++) begin
      lf = {lf[14:0], lf[15]^lf[13]^lf[12]^lf[10]};
      @(posedge clk); host_en <= 1; host_we <= 1; host_addr <= i[16:0]; host_wdata <= lf;
    end
    @(posedge clk); host_en <= 0; host_we <= 0;
    // Tai dai dien: FILL, COPY, COLORKEY_COPY, XOR, AND, NOT_DST, lap 5 lan (~1,1 ms)
    repeat (5) begin
      run_cmd(3'd1, 4'd0);   // FILL
      run_cmd(3'd0, 4'd0);   // COPY
      run_cmd(3'd2, 4'd0);   // COLORKEY_COPY
      run_cmd(3'd3, 4'd3);   // ROP XOR
      run_cmd(3'd3, 4'd1);   // ROP AND
      run_cmd(3'd3, 4'd5);   // ROP NOT_DST
    end
    // khong goi $finish: kich ban Tcl (saif.tcl) dieu khien thoi gian chay
  end
endmodule
